//! Rewrites a segment into a new one: reorders doc ids, prunes postings, re-quantizes impacts
//! and re-encodes doc ids. Impacts keep the source's global statistics, so scores of the
//! postings that survive are unchanged (up to re-quantization).
//!
//! Orders, applied in sequence:
//! - `random`: a shuffle (the worst case for compression).
//! - `url`: sort by reversed host then path (`com.example.www/a/b`), Silvestri 2007.
//! - `bp`: recursive graph bisection (Dhulipala et al., KDD 2016; A13), optionally on chunks of
//!   the current order so memory stays bounded.
//!
//! Static pruning (document-centric, C02): each page keeps its highest-impact postings that
//! together carry at least `prune_mass` of its total impact.

use std::cell::RefCell;
use std::collections::HashMap;
use std::fs::{self, File};
use std::io::{BufRead, BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::Instant;

use anyhow::{bail, Context, Result};
use rayon::prelude::*;
use serde::Serialize;

use crate::analysis::url_text;
use crate::build::Encoder;
use crate::codec::{interpolative_bits, BLOCK};
use crate::format::{self, Bytes, DocCodec, Meta};
use crate::index::Index;
use crate::util::open_lines;

#[derive(Clone, Debug, Serialize)]
pub struct BpConfig {
    pub iters: usize,
    /// Stop splitting below this many docs.
    pub leaf: usize,
    pub max_depth: usize,
    /// Bisect consecutive chunks of this many docs independently (0: all at once).
    pub chunk: usize,
    /// Ignore terms with fewer postings (they cannot gain).
    pub min_df: u32,
}

impl Default for BpConfig {
    fn default() -> Self {
        Self {
            iters: 20,
            leaf: 16,
            max_depth: 40,
            chunk: 0,
            min_df: 2,
        }
    }
}

#[derive(Clone, Debug, Serialize)]
#[serde(tag = "step", rename_all = "kebab-case")]
pub enum OrderStep {
    Random { seed: u64 },
    Url { urls: PathBuf },
    Bisection(BpConfig),
}

#[derive(Clone, Debug)]
pub struct RewriteConfig {
    pub out: PathBuf,
    pub order: Vec<OrderStep>,
    pub prune_mass: Option<f64>,
    pub impact_bits: Option<u8>,
    pub codec: DocCodec,
    pub estimate_interpolative: bool,
}

#[derive(Serialize)]
struct RewriteInfo {
    source: String,
    order: Vec<OrderStep>,
    order_seconds: Vec<f64>,
    prune_mass: Option<f64>,
    prune_seconds: f64,
    postings_before: u64,
    postings_after: u64,
    impact_bits: u8,
    codec: DocCodec,
    write_seconds: f64,
    /// Doc-id bytes binary interpolative coding would need on the same blocks (estimate).
    interpolative_doc_id_bytes: Option<u64>,
}

// ---------------------------------------------------------------- orders

fn shuffle(order: &mut [u32], seed: u64) {
    let mut s = seed | 1;
    for i in (1..order.len()).rev() {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        order.swap(i, (s % (i as u64 + 1)) as usize);
    }
}

/// `com.example.www/path`: pages of a site, and sites of a domain, become neighbours.
pub fn url_key(url: &str) -> String {
    let s = url_text(url);
    let (host, path) = s.split_once('/').map_or((s, ""), |(h, p)| (h, p));
    let host = host.split(':').next().unwrap_or(host);
    let mut k: String = host.rsplit('.').collect::<Vec<_>>().join(".");
    k.push('/');
    k.push_str(path);
    k
}

fn url_order(src: &Index, cur: &[u32], urls: &Path) -> Result<Vec<u32>> {
    let mut by_id: HashMap<u64, String> = HashMap::with_capacity(cur.len());
    for line in open_lines(urls)?.lines() {
        let line = line?;
        if let Some((id, url)) = line.split_once('\t') {
            if let Ok(id) = id.parse() {
                by_id.insert(id, url_key(url));
            }
        }
    }
    let mut keyed: Vec<(&str, u32)> = cur
        .iter()
        .map(|&d| (by_id.get(&src.ext_id(d)).map_or("", |s| s.as_str()), d))
        .collect();
    keyed.par_sort_by(|a, b| a.0.cmp(b.0));
    Ok(keyed.into_iter().map(|(_, d)| d).collect())
}

// ---------------------------------------------------------------- graph bisection

/// Forward index of one chunk: local doc -> compact term ids.
struct Fwd {
    off: Vec<u64>,
    terms: Vec<u32>,
    nterms: usize,
}

impl Fwd {
    #[inline]
    fn terms(&self, d: u32) -> &[u32] {
        &self.terms[self.off[d as usize] as usize..self.off[d as usize + 1] as usize]
    }
}

/// Docs at positions `[c0, c1)` of the current order, with their terms of df >= `min_df`.
fn forward(src: &Index, pos_of: &[u32], c0: usize, c1: usize, min_df: u32) -> Result<Fwd> {
    let m = c1 - c0;
    let mut count = vec![0u32; m + 1];
    src.for_each_list(|_, l| {
        if l.df >= min_df {
            for d in l.decode_all().0 {
                let p = pos_of[d as usize] as usize;
                if (c0..c1).contains(&p) {
                    count[p - c0] += 1;
                }
            }
        }
        Ok(())
    })?;
    let mut off = vec![0u64; m + 1];
    for i in 0..m {
        off[i + 1] = off[i] + count[i] as u64;
    }
    let mut fill: Vec<u64> = off[..m].to_vec();
    let mut terms = vec![0u32; off[m] as usize];
    let mut nterms = 0u32;
    src.for_each_list(|_, l| {
        if l.df < min_df {
            return Ok(());
        }
        let mut used = false;
        for d in l.decode_all().0 {
            let p = pos_of[d as usize] as usize;
            if (c0..c1).contains(&p) {
                let f = &mut fill[p - c0];
                terms[*f as usize] = nterms;
                *f += 1;
                used = true;
            }
        }
        if used {
            nterms += 1;
        }
        Ok(())
    })?;
    Ok(Fwd {
        off,
        terms,
        nterms: nterms as usize,
    })
}

#[derive(Default)]
struct Bufs {
    deg_l: Vec<u32>,
    deg_r: Vec<u32>,
    gain_lr: Vec<f32>,
    gain_rl: Vec<f32>,
    touched: Vec<u32>,
}

impl Bufs {
    fn ensure(&mut self, n: usize) {
        if self.deg_l.len() < n {
            self.deg_l.resize(n, 0);
            self.deg_r.resize(n, 0);
            self.gain_lr.resize(n, 0.0);
            self.gain_rl.resize(n, 0.0);
        }
    }
}

thread_local! {
    static BUFS: RefCell<Bufs> = RefCell::new(Bufs::default());
}

/// Nodes this large get their own buffers and parallel gain computation; smaller ones run
/// sequentially on a thread-local buffer (never across a rayon call, so no re-entry).
const PAR_NODE: usize = 1 << 16;

/// Estimated bits for a term's postings in a partition of `n` docs holding `deg` of them.
#[inline]
fn cost(deg: f32, n: f32) -> f32 {
    if deg <= 0.0 {
        0.0
    } else {
        deg * (n / (deg + 1.0)).log2()
    }
}

fn partition(fwd: &Fwd, docs: &mut [u32], iters: usize, b: &mut Bufs, par: bool) {
    let Bufs {
        deg_l,
        deg_r,
        gain_lr,
        gain_rl,
        touched,
    } = b;
    let h = docs.len() / 2;
    let (nl, nr) = (h as f32, (docs.len() - h) as f32);
    touched.clear();
    for (i, &d) in docs.iter().enumerate() {
        for &t in fwd.terms(d) {
            let t = t as usize;
            if deg_l[t] == 0 && deg_r[t] == 0 {
                touched.push(t as u32);
            }
            if i < h {
                deg_l[t] += 1
            } else {
                deg_r[t] += 1
            }
        }
    }
    let mut gl: Vec<(f32, u32)> = Vec::with_capacity(h);
    let mut gr: Vec<(f32, u32)> = Vec::with_capacity(docs.len() - h);
    for _ in 0..iters {
        for &t in touched.iter() {
            let t = t as usize;
            let (a, c) = (deg_l[t] as f32, deg_r[t] as f32);
            let base = cost(a, nl) + cost(c, nr);
            gain_lr[t] = base - cost(a - 1.0, nl) - cost(c + 1.0, nr);
            gain_rl[t] = base - cost(a + 1.0, nl) - cost(c - 1.0, nr);
        }
        let (g_lr, g_rl): (&[f32], &[f32]) = (gain_lr, gain_rl);
        let gain = |d: u32, g: &[f32]| fwd.terms(d).iter().map(|&t| g[t as usize]).sum::<f32>();
        if par {
            gl = docs[..h].par_iter().map(|&d| (gain(d, g_lr), d)).collect();
            gr = docs[h..].par_iter().map(|&d| (gain(d, g_rl), d)).collect();
            gl.par_sort_unstable_by(|x, y| y.0.total_cmp(&x.0));
            gr.par_sort_unstable_by(|x, y| y.0.total_cmp(&x.0));
        } else {
            gl.clear();
            gr.clear();
            gl.extend(docs[..h].iter().map(|&d| (gain(d, g_lr), d)));
            gr.extend(docs[h..].iter().map(|&d| (gain(d, g_rl), d)));
            gl.sort_unstable_by(|x, y| y.0.total_cmp(&x.0));
            gr.sort_unstable_by(|x, y| y.0.total_cmp(&x.0));
        }
        let mut swaps = 0;
        while swaps < gl.len().min(gr.len()) && gl[swaps].0 + gr[swaps].0 > 0.0 {
            for &t in fwd.terms(gl[swaps].1) {
                deg_l[t as usize] -= 1;
                deg_r[t as usize] += 1;
            }
            for &t in fwd.terms(gr[swaps].1) {
                deg_r[t as usize] -= 1;
                deg_l[t as usize] += 1;
            }
            swaps += 1;
        }
        if swaps == 0 {
            break;
        }
        for i in 0..gl.len() {
            docs[i] = if i < swaps { gr[i].1 } else { gl[i].1 };
        }
        for i in 0..gr.len() {
            docs[h + i] = if i < swaps { gl[i].1 } else { gr[i].1 };
        }
    }
    for &t in touched.iter() {
        deg_l[t as usize] = 0;
        deg_r[t as usize] = 0;
    }
}

fn bp_rec(fwd: &Fwd, docs: &mut [u32], depth: usize, cfg: &BpConfig) {
    if docs.len() <= cfg.leaf.max(2) || depth >= cfg.max_depth {
        return;
    }
    if docs.len() >= PAR_NODE {
        let mut b = Bufs::default();
        b.ensure(fwd.nterms);
        partition(fwd, docs, cfg.iters, &mut b, true);
    } else {
        BUFS.with_borrow_mut(|b| {
            b.ensure(fwd.nterms);
            partition(fwd, docs, cfg.iters, b, false)
        });
    }
    let (l, r) = docs.split_at_mut(docs.len() / 2);
    rayon::join(
        || bp_rec(fwd, l, depth + 1, cfg),
        || bp_rec(fwd, r, depth + 1, cfg),
    );
}

fn bisection(src: &Index, cur: &[u32], cfg: &BpConfig) -> Result<Vec<u32>> {
    let n = cur.len();
    let chunk = if cfg.chunk == 0 { n } else { cfg.chunk };
    let mut pos_of = vec![0u32; n];
    for (p, &d) in cur.iter().enumerate() {
        pos_of[d as usize] = p as u32;
    }
    let mut out = Vec::with_capacity(n);
    for c0 in (0..n).step_by(chunk) {
        let c1 = (c0 + chunk).min(n);
        let fwd = forward(src, &pos_of, c0, c1, cfg.min_df)?;
        let mut local: Vec<u32> = (0..(c1 - c0) as u32).collect();
        bp_rec(&fwd, &mut local, 0, cfg);
        out.extend(local.iter().map(|&i| cur[c0 + i as usize]));
        eprintln!("  bisected docs {c0}..{c1} ({} postings)", fwd.terms.len());
    }
    Ok(out)
}

// ---------------------------------------------------------------- pruning

/// Postings held in memory at once while computing pruning thresholds (1 byte each).
pub const PRUNE_RANGE_POSTINGS: u64 = 1 << 30;

/// Per page, the smallest impact it keeps so that kept impacts carry >= `mass` of its total.
///
/// Pages are taken in consecutive doc-id ranges holding at most `range_postings` postings, with
/// one decode pass over the index per range, so memory stays bounded at any index size (a 40M-page
/// shard has ~8B postings). The thresholds do not depend on the range size.
pub fn prune_thresholds(src: &Index, mass: f64, range_postings: u64) -> Result<Vec<u8>> {
    if src.meta.impact_bits > 8 {
        bail!("pruning needs impacts of at most 8 bits");
    }
    let n = src.meta.docs as usize;
    let mut count = vec![0u32; n];
    src.for_each_list(|_, l| {
        for d in l.decode_all().0 {
            count[d as usize] += 1;
        }
        Ok(())
    })?;
    let mut thr = vec![0u8; n];
    let mut lo = 0usize;
    while lo < n {
        let (mut hi, mut total) = (lo, 0u64);
        while hi < n && (hi == lo || total + count[hi] as u64 <= range_postings) {
            total += count[hi] as u64;
            hi += 1;
        }
        let m = hi - lo;
        let mut off = vec![0u64; m + 1];
        for i in 0..m {
            off[i + 1] = off[i] + count[lo + i] as u64;
        }
        let mut fill: Vec<u64> = off[..m].to_vec();
        let mut imps = vec![0u8; off[m] as usize];
        src.for_each_list(|_, l| {
            let (docs, q) = l.decode_all();
            let a = docs.partition_point(|&d| (d as usize) < lo);
            for (&d, &q) in docs[a..].iter().zip(&q[a..]) {
                let d = d as usize;
                if d >= hi {
                    break;
                }
                let f = &mut fill[d - lo];
                imps[*f as usize] = q as u8;
                *f += 1;
            }
            Ok(())
        })?;
        drop(fill);
        thr[lo..hi]
            .par_iter_mut()
            .enumerate()
            .for_each(|(i, t)| *t = threshold(&imps[off[i] as usize..off[i + 1] as usize], mass));
        if lo > 0 || hi < n {
            eprintln!("  pruning thresholds for docs {lo}..{hi}");
        }
        lo = hi;
    }
    Ok(thr)
}

/// The smallest impact in `s` such that impacts at or above it carry >= `mass` of the total.
fn threshold(s: &[u8], mass: f64) -> u8 {
    let mut hist = [0u32; 256];
    let mut total = 0u64;
    for &q in s {
        hist[q as usize] += 1;
        total += q as u64;
    }
    let target = mass * total as f64;
    let mut kept = 0u64;
    for q in (1..256).rev() {
        kept += q as u64 * hist[q] as u64;
        if kept as f64 >= target {
            return q as u8;
        }
    }
    0
}

// ---------------------------------------------------------------- rewrite

pub fn rewrite(src_dir: &Path, cfg: &RewriteConfig) -> Result<Meta> {
    let src = Index::open(src_dir)?;
    if cfg.out.exists() && fs::read_dir(&cfg.out)?.next().is_some() {
        bail!("{} exists and is not empty", cfg.out.display());
    }
    fs::create_dir_all(&cfg.out)?;
    let n = src.meta.docs as usize;

    let mut order: Vec<u32> = (0..n as u32).collect();
    let mut order_seconds = Vec::new();
    for step in &cfg.order {
        let t = Instant::now();
        order = match step {
            OrderStep::Random { seed } => {
                shuffle(&mut order, *seed);
                order
            }
            OrderStep::Url { urls } => url_order(&src, &order, urls)?,
            OrderStep::Bisection(c) => bisection(&src, &order, c)?,
        };
        order_seconds.push(t.elapsed().as_secs_f64());
        eprintln!(
            "  order step done in {:.1} s",
            order_seconds.last().unwrap()
        );
    }
    let mut new_of = vec![0u32; n];
    for (new, &old) in order.iter().enumerate() {
        new_of[old as usize] = new as u32;
    }

    let t = Instant::now();
    let thr = match cfg.prune_mass {
        Some(m) => Some(prune_thresholds(&src, m, PRUNE_RANGE_POSTINGS)?),
        None => None,
    };
    let prune_seconds = t.elapsed().as_secs_f64();

    let src_levels = (1u32 << src.meta.impact_bits) - 1;
    let bits = cfg.impact_bits.unwrap_or(src.meta.impact_bits);
    if !(1..=src.meta.impact_bits).contains(&bits) {
        bail!("impact bits must be 1..={}", src.meta.impact_bits);
    }
    let levels = (1u32 << bits) - 1;
    let requant = |q: u32| -> u32 {
        if levels == src_levels {
            q
        } else {
            ((q as f64 * levels as f64 / src_levels as f64).round() as u32).max(1)
        }
    };

    let t = Instant::now();
    let mut fstb = fst::MapBuilder::new(BufWriter::with_capacity(
        1 << 20,
        File::create(cfg.out.join(format::TERMS))?,
    ))?;
    let mut pw = BufWriter::with_capacity(1 << 22, File::create(cfg.out.join(format::POSTINGS))?);
    let mut enc = Encoder::new(cfg.codec);
    let mut bytes = Bytes::default();
    let (mut list, mut pairs) = (Vec::new(), Vec::<(u32, u32)>::new());
    let (mut nd, mut ni) = (Vec::new(), Vec::new());
    let (mut offset, mut terms, mut postings, mut before, mut interp) =
        (0u64, 0u64, 0u64, 0u64, 0u64);
    src.for_each_list(|term, l| {
        let (docs, imps) = l.decode_all();
        before += docs.len() as u64;
        pairs.clear();
        for (&d, &q) in docs.iter().zip(&imps) {
            if let Some(t) = &thr {
                if q < t[d as usize] as u32 {
                    continue;
                }
            }
            pairs.push((new_of[d as usize], requant(q)));
        }
        if pairs.is_empty() {
            return Ok(());
        }
        pairs.sort_unstable_by_key(|p| p.0);
        nd.clear();
        ni.clear();
        nd.extend(pairs.iter().map(|p| p.0));
        ni.extend(pairs.iter().map(|p| p.1));
        if cfg.estimate_interpolative {
            let mut lo = 0u32;
            for block in nd.chunks(BLOCK) {
                let hi = *block.last().unwrap();
                interp += interpolative_bits(block, lo, hi);
                lo = hi + 1;
            }
        }
        list.clear();
        enc.encode(&nd, &ni, &mut list, &mut bytes);
        fstb.insert(term, offset)?;
        pw.write_all(&list)?;
        offset += list.len() as u64;
        terms += 1;
        postings += nd.len() as u64;
        Ok(())
    })?;
    fstb.finish()?;
    pw.flush()?;

    let mut dw = BufWriter::new(File::create(cfg.out.join(format::DOCS))?);
    let mut ow = BufWriter::new(File::create(cfg.out.join(format::ORIGIN))?);
    for &old in &order {
        dw.write_all(&src.ext_id(old).to_le_bytes())?;
        ow.write_all(&src.origin(old).to_le_bytes())?;
    }
    dw.flush()?;
    ow.flush()?;
    let write_seconds = t.elapsed().as_secs_f64();

    bytes.dictionary = fs::metadata(cfg.out.join(format::TERMS))?.len();
    bytes.doc_table = fs::metadata(cfg.out.join(format::DOCS))?.len();
    let info = RewriteInfo {
        source: src_dir.display().to_string(),
        order: cfg.order.clone(),
        order_seconds,
        prune_mass: cfg.prune_mass,
        prune_seconds,
        postings_before: before,
        postings_after: postings,
        impact_bits: bits,
        codec: cfg.codec,
        write_seconds,
        interpolative_doc_id_bytes: cfg.estimate_interpolative.then_some(interp.div_ceil(8)),
    };
    let meta = Meta {
        version: format::VERSION,
        docs: n as u32,
        terms,
        postings,
        fields: src.meta.fields.clone(),
        avg_field_len: src.meta.avg_field_len.clone(),
        k1: src.meta.k1,
        impact_bits: bits,
        score_unit: src.meta.score_unit * src_levels as f64 / levels as f64,
        bytes_per_doc: bytes.total() as f64 / n as f64,
        bytes,
        build: src.meta.build.clone(),
        doc_codec: cfg.codec,
        origin: true,
        rewrite: Some(serde_json::to_value(&info)?),
        vectors: src.meta.vectors,
    };
    fs::write(
        cfg.out.join(format::META),
        serde_json::to_vec_pretty(&meta)?,
    )
    .context("write meta")?;
    Ok(meta)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn url_keys_group_sites() {
        assert_eq!(url_key("https://www.example.com/a/b"), "com.example/a/b");
        assert_eq!(
            url_key("http://blog.example.com:8080/x"),
            "com.example.blog/x"
        );
        assert_eq!(url_key("example.org"), "org.example/");
    }

    #[test]
    fn bisection_separates_two_topics() {
        // 64 docs over two disjoint vocabularies (docs 0..32 topic A, 32..64 topic B), starting
        // mixed: the left half holds 20 A and 12 B. BP should put each topic in one half.
        let mut off = vec![0u64];
        let mut terms = Vec::new();
        for d in 0..64u32 {
            let base = if d < 32 { 0 } else { 10 };
            for t in base..base + 10 {
                terms.push(t);
            }
            off.push(terms.len() as u64);
        }
        let fwd = Fwd {
            off,
            terms,
            nterms: 20,
        };
        let mut docs: Vec<u32> = (0..20).chain(32..44).chain(20..32).chain(44..64).collect();
        let cfg = BpConfig {
            leaf: 4,
            ..BpConfig::default()
        };
        bp_rec(&fwd, &mut docs, 0, &cfg);
        let left: Vec<bool> = docs[..32].iter().map(|&d| d < 32).collect();
        assert!(left.iter().all(|&p| p == left[0]), "{docs:?}");
        let mut sorted = docs.clone();
        sorted.sort();
        assert_eq!(sorted, (0..64).collect::<Vec<_>>());
    }
}
