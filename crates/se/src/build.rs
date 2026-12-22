//! External-memory indexer.
//!
//! Pass 1 (invert): a reader thread streams JSONL lines in batches; workers tokenize chunks of
//! documents in parallel into chunk-local inverted lists, which are appended to one in-memory
//! run. When the run's estimated size passes the memory budget it is sorted by term and spilled
//! to disk. Memory stays bounded whatever the corpus size.
//!
//! Pass 2 (merge): a k-way merge over the runs produces each term's full list in doc-id order.
//! With global statistics known (N, df, average field lengths), each posting gets a BM25F
//! score, quantized to an integer impact, and the list is block-encoded.
//!
//! BM25F (Robertson and Zaragoza's simple form): `tf' = sum_f w_f * tf_f / (1 - b_f +
//! b_f * len_f / avglen_f)`, `score = idf * tf' / (k1 + tf')`, `idf = ln(1 + (N - df + 0.5) /
//! (df + 0.5))`. With one field this is Lucene's BM25. Impacts are `round(score / unit)`
//! clamped to `[1, 2^bits - 1]`, where `unit` is the largest possible idf over `2^bits - 1`.

use std::borrow::Cow;
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::fs::{self, File};
use std::io::{BufReader, BufWriter, Read, Write};
use std::path::{Path, PathBuf};
use std::sync::mpsc::sync_channel;
use std::time::Instant;

use anyhow::{anyhow, bail, Context, Result};
use hashbrown::hash_map::Entry;
use hashbrown::HashMap;
use rayon::prelude::*;
use serde::Deserialize;

use crate::analysis::{url_text, Analyzer, StemCache};
use crate::codec::{
    bits_for, ef_encode, ef_len, pack_scalar, packed_len, put_varint, read_varint, write_varint,
    Simd, BLOCK, EF_FLAG,
};
use crate::format::{self, BuildStats, Bytes, DocCodec, FieldSpec, Meta, TABLE_ENTRY};

#[derive(Clone, Debug)]
pub struct BuildConfig {
    pub out: PathBuf,
    pub threads: usize,
    /// Memory budget for the in-memory run before it spills to disk.
    pub mem_mb: usize,
    pub fields: Vec<FieldSpec>,
    pub k1: f32,
    pub impact_bits: u8,
    /// Documents per parallel work item.
    pub chunk_docs: usize,
    pub keep_runs: bool,
    pub quiet: bool,
    /// Learned sparse input: each document gives `"vector": {term: weight}`, indexed verbatim
    /// with impacts linear in the weight (no BM25); see [`Meta::vectors`].
    pub vectors: bool,
}

impl BuildConfig {
    pub fn new(out: impl Into<PathBuf>) -> Self {
        Self {
            out: out.into(),
            threads: std::thread::available_parallelism().map_or(4, |n| n.get()),
            mem_mb: 2048,
            fields: vec![
                FieldSpec::parse("text:1:0.4").unwrap(),
                FieldSpec::parse("url:10:0.75").unwrap(),
            ],
            k1: 0.9,
            impact_bits: 8,
            chunk_docs: 1024,
            keep_runs: false,
            quiet: false,
            vectors: false,
        }
    }
}

#[derive(Deserialize)]
struct RawDoc<'a> {
    #[serde(deserialize_with = "num_or_str")]
    id: u64,
    #[serde(default, borrow)]
    url: Cow<'a, str>,
    #[serde(default, borrow)]
    title: Cow<'a, str>,
    #[serde(default, borrow)]
    text: Cow<'a, str>,
    #[serde(default, borrow)]
    anchor: Cow<'a, str>,
    /// Site name from the URL (registrable domain label, subdomain labels).
    #[serde(default, borrow)]
    site: Cow<'a, str>,
    /// The site name on a site's root page, empty elsewhere.
    #[serde(default, borrow)]
    home: Cow<'a, str>,
    /// The site name's words on a site's root page (for per-term matching).
    #[serde(default, borrow)]
    homet: Cow<'a, str>,
    /// Concept tokens from a page's embedding, each repeated by its quantized activation
    /// (CONCEPTS.md), scored as a separate field next to the words.
    #[serde(default, borrow)]
    concepts: Cow<'a, str>,
    /// Learned sparse vector, term -> weight (Anserini's JsonVectorCollection).
    #[serde(default)]
    vector: Option<std::collections::HashMap<String, f64>>,
}

/// A document id given as a number or as a numeric string ("id": "42").
fn num_or_str<'de, D: serde::Deserializer<'de>>(d: D) -> std::result::Result<u64, D::Error> {
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum Id {
        N(u64),
        S(String),
    }
    match Id::deserialize(d)? {
        Id::N(n) => Ok(n),
        Id::S(s) => s.parse().map_err(serde::de::Error::custom),
    }
}

impl RawDoc<'_> {
    fn field(&self, name: &str) -> &str {
        match name {
            "url" => url_text(&self.url),
            "title" => &self.title,
            "text" | "body" => &self.text,
            "anchor" => &self.anchor,
            "site" => &self.site,
            "home" => &self.home,
            "homet" => &self.homet,
            "concepts" => &self.concepts,
            _ => "",
        }
    }
}

/// Postings of one term: doc ids, and per doc one term frequency per field (stride = fields).
#[derive(Default)]
struct Acc {
    docs: Vec<u32>,
    tfs: Vec<u16>,
}

struct Chunk {
    terms: HashMap<String, Acc>,
    lens: Vec<u32>,
    ids: Vec<u64>,
    /// Largest vector weight in the chunk (vector input only).
    max_w: u16,
}

fn invert_chunk(
    lines: &[String],
    base: u32,
    fields: &[FieldSpec],
    an: &Analyzer,
    vectors: bool,
) -> Result<Chunk> {
    let nf = fields.len();
    let mut terms: HashMap<String, Acc> = HashMap::new();
    let mut lens = Vec::with_capacity(lines.len() * nf);
    let mut ids = Vec::with_capacity(lines.len());
    if vectors {
        let max_w = invert_vectors(lines, base, &mut terms, &mut lens, &mut ids)?;
        return Ok(Chunk {
            terms,
            lens,
            ids,
            max_w,
        });
    }
    STEMS.with_borrow_mut(|cache| -> Result<()> {
        invert_docs(
            lines, base, fields, an, cache, &mut terms, &mut lens, &mut ids,
        )
    })?;
    Ok(Chunk {
        terms,
        lens,
        ids,
        max_w: 0,
    })
}

/// Vector input: terms verbatim, the rounded weight (saturating at u16) in place of a term
/// frequency; weights below 0.5 are dropped. Returns the largest weight.
fn invert_vectors(
    lines: &[String],
    base: u32,
    terms: &mut HashMap<String, Acc>,
    lens: &mut Vec<u32>,
    ids: &mut Vec<u64>,
) -> Result<u16> {
    let mut max_w = 0u16;
    for (i, line) in lines.iter().enumerate() {
        let doc = base + i as u32;
        let d: RawDoc = serde_json::from_str(line)
            .with_context(|| format!("document {doc}: not a JSON object with an id"))?;
        ids.push(d.id);
        let mut len = 0u32;
        for (t, w) in d.vector.iter().flatten() {
            let w = w.round().clamp(0.0, u16::MAX as f64) as u16;
            if w == 0 {
                continue;
            }
            max_w = max_w.max(w);
            len = len.saturating_add(w as u32);
            let acc = terms.entry_ref(t.as_str()).or_default();
            acc.docs.push(doc);
            acc.tfs.push(w);
        }
        lens.push(len);
    }
    Ok(max_w)
}

thread_local! {
    static STEMS: std::cell::RefCell<StemCache> = std::cell::RefCell::new(StemCache::new());
}

#[allow(clippy::too_many_arguments)]
fn invert_docs(
    lines: &[String],
    base: u32,
    fields: &[FieldSpec],
    an: &Analyzer,
    cache: &mut StemCache,
    terms: &mut HashMap<String, Acc>,
    lens: &mut Vec<u32>,
    ids: &mut Vec<u64>,
) -> Result<()> {
    let nf = fields.len();
    for (i, line) in lines.iter().enumerate() {
        let doc = base + i as u32;
        let d: RawDoc = serde_json::from_str(line)
            .with_context(|| format!("document {doc}: not a JSON object with a numeric id"))?;
        ids.push(d.id);
        for (fi, spec) in fields.iter().enumerate() {
            let mut len = 0u32;
            let mut key = String::new();
            an.terms_cached(d.field(&spec.name), cache, |t| {
                len += 1;
                let t = if spec.separate {
                    key = format::sep_term(&spec.name, t);
                    key.as_str()
                } else {
                    t
                };
                let acc = terms.entry_ref(t).or_default();
                if acc.docs.last() != Some(&doc) {
                    acc.docs.push(doc);
                    acc.tfs.extend(std::iter::repeat_n(0u16, nf));
                }
                let k = acc.tfs.len() - nf + fi;
                acc.tfs[k] = acc.tfs[k].saturating_add(1);
            });
            lens.push(len);
        }
    }
    Ok(())
}

fn spill(
    run: &mut HashMap<String, Acc>,
    dir: &Path,
    runs: &mut Vec<PathBuf>,
    pool: &rayon::ThreadPool,
) -> Result<()> {
    let path = dir.join(format!("run-{:04}.bin", runs.len()));
    let mut entries: Vec<(String, Acc)> = std::mem::take(run).into_iter().collect();
    pool.install(|| entries.par_sort_unstable_by(|a, b| a.0.cmp(&b.0)));
    let mut w = BufWriter::with_capacity(1 << 22, File::create(&path)?);
    let mut buf = Vec::with_capacity(1 << 16);
    for (t, a) in &entries {
        buf.clear();
        put_varint(&mut buf, t.len() as u64);
        buf.extend_from_slice(t.as_bytes());
        put_varint(&mut buf, a.docs.len() as u64);
        let mut prev = 0u32;
        for &d in &a.docs {
            put_varint(&mut buf, (d - prev) as u64);
            prev = d;
        }
        for &tf in &a.tfs {
            put_varint(&mut buf, tf as u64);
        }
        w.write_all(&buf)?;
    }
    write_varint(&mut w, 0)?;
    w.flush()?;
    runs.push(path);
    Ok(())
}

struct RunReader {
    r: BufReader<File>,
    term: Vec<u8>,
    n: usize,
}

impl RunReader {
    fn open(path: &Path) -> Result<Self> {
        Ok(Self {
            r: BufReader::with_capacity(1 << 20, File::open(path)?),
            term: Vec::new(),
            n: 0,
        })
    }

    /// Reads the next term header; false at the end of the run.
    fn advance(&mut self) -> Result<bool> {
        let len = read_varint(&mut self.r)? as usize;
        if len == 0 {
            return Ok(false);
        }
        self.term.resize(len, 0);
        self.r.read_exact(&mut self.term)?;
        self.n = read_varint(&mut self.r)? as usize;
        Ok(true)
    }

    fn read_postings(&mut self, nf: usize, docs: &mut Vec<u32>, tfs: &mut Vec<u16>) -> Result<()> {
        let mut prev = 0u32;
        for _ in 0..self.n {
            prev += read_varint(&mut self.r)? as u32;
            docs.push(prev);
        }
        for _ in 0..self.n * nf {
            tfs.push(read_varint(&mut self.r)? as u16);
        }
        Ok(())
    }
}

/// Block-encodes one posting list (layout in [`crate::format`]).
#[derive(Default)]
pub(crate) struct Encoder {
    simd: Simd,
    tmp: Vec<u32>,
    gaps: Vec<u32>,
    pub(crate) codec: DocCodec,
}

impl Encoder {
    pub(crate) fn new(codec: DocCodec) -> Self {
        Self {
            codec,
            ..Self::default()
        }
    }

    pub(crate) fn encode(
        &mut self,
        docs: &[u32],
        imps: &[u32],
        out: &mut Vec<u8>,
        bytes: &mut Bytes,
    ) {
        debug_assert!(out.is_empty() && !docs.is_empty() && docs.len() == imps.len());
        let df = docs.len();
        put_varint(out, df as u64);
        let list_max = *imps.iter().max().unwrap();
        out.extend_from_slice(&(list_max as u16).to_le_bytes());

        if df <= BLOCK {
            out.extend_from_slice(&[0, 0]);
            let hdr = out.len();
            bytes.list_meta += hdr as u64;
            self.gaps.clear();
            let mut prev = 0u32;
            for &d in docs {
                self.gaps.push(d - prev);
                prev = d;
            }
            let bd = bits_for(*self.gaps.iter().max().unwrap());
            pack_scalar(&self.gaps, bd, out);
            let mid = out.len();
            self.tmp.clear();
            self.tmp.extend(imps.iter().map(|&q| q - 1));
            let bi = bits_for(*self.tmp.iter().max().unwrap());
            pack_scalar(&self.tmp, bi, out);
            out[hdr - 2] = bd;
            out[hdr - 1] = bi;
            bytes.doc_ids += (mid - hdr) as u64;
            bytes.impacts += (out.len() - mid) as u64;
            return;
        }

        let nb = df.div_ceil(BLOCK);
        let table = out.len();
        out.resize(table + nb * TABLE_ENTRY, 0);
        bytes.list_meta += out.len() as u64;
        let data = out.len();
        let mut initial = 0u32;
        for (b, (dc, ic)) in docs.chunks(BLOCK).zip(imps.chunks(BLOCK)).enumerate() {
            let off = (out.len() - data) as u32;
            let block_max = *ic.iter().max().unwrap();
            self.tmp.clear();
            self.tmp.extend(ic.iter().map(|&q| q - 1));
            let s0 = out.len();
            let (bd, bi, s1);
            let use_ef = match self.codec {
                DocCodec::Bp128 => false,
                DocCodec::EliasFano => true,
                DocCodec::Hybrid => {
                    let bp_len = if dc.len() == BLOCK {
                        16 * self.simd.bits_sorted(initial, dc) as usize
                    } else {
                        let mut prev = initial;
                        let mut max_gap = 0;
                        for &d in dc {
                            max_gap = max_gap.max(d - prev);
                            prev = d;
                        }
                        packed_len(dc.len(), bits_for(max_gap))
                    };
                    ef_len(initial, dc) < bp_len
                }
            };
            if use_ef {
                bd = ef_encode(initial, dc, out) | EF_FLAG;
                s1 = out.len();
                bi = if dc.len() == BLOCK {
                    self.simd.pack(&self.tmp, out)
                } else {
                    let b = bits_for(*self.tmp.iter().max().unwrap());
                    pack_scalar(&self.tmp, b, out);
                    b
                };
            } else if dc.len() == BLOCK {
                bd = self.simd.pack_sorted(initial, dc, out);
                s1 = out.len();
                bi = self.simd.pack(&self.tmp, out);
            } else {
                self.gaps.clear();
                let mut prev = initial;
                for &d in dc {
                    self.gaps.push(d - prev);
                    prev = d;
                }
                bd = bits_for(*self.gaps.iter().max().unwrap());
                pack_scalar(&self.gaps, bd, out);
                s1 = out.len();
                bi = bits_for(*self.tmp.iter().max().unwrap());
                pack_scalar(&self.tmp, bi, out);
            }
            bytes.doc_ids += (s1 - s0) as u64;
            bytes.impacts += (out.len() - s1) as u64;
            let last = *dc.last().unwrap();
            let e = table + b * TABLE_ENTRY;
            out[e..e + 4].copy_from_slice(&last.to_le_bytes());
            out[e + 4..e + 8].copy_from_slice(&off.to_le_bytes());
            out[e + 8..e + 10].copy_from_slice(&(block_max as u16).to_le_bytes());
            out[e + 10] = bd;
            out[e + 11] = bi;
            initial = last;
        }
    }
}

struct Scorer {
    nf: usize,
    n: f64,
    k1: f64,
    w: Vec<f64>,
    b: Vec<f64>,
    avg: Vec<f64>,
    unit: f64,
    levels: u32,
    /// Vector input: the impact is the given weight (in `tfs`) quantized, not BM25.
    linear: bool,
}

impl Scorer {
    fn impacts(&self, docs: &[u32], tfs: &[u16], lens: &[u32], out: &mut Vec<u32>) {
        if self.linear {
            out.clear();
            out.extend(
                tfs.iter()
                    .map(|&w| ((w as f64 / self.unit).round() as u32).clamp(1, self.levels)),
            );
            return;
        }
        let df = docs.len() as f64;
        let idf = (1.0 + (self.n - df + 0.5) / (df + 0.5)).ln();
        out.clear();
        for (j, &d) in docs.iter().enumerate() {
            let mut tfx = 0.0f64;
            for f in 0..self.nf {
                let tf = tfs[j * self.nf + f];
                if tf > 0 {
                    let len = lens[d as usize * self.nf + f] as f64;
                    let norm = 1.0 - self.b[f] + self.b[f] * len / self.avg[f];
                    tfx += self.w[f] * tf as f64 / norm;
                }
            }
            let score = idf * tfx / (self.k1 + tfx);
            out.push(((score / self.unit).round() as u32).clamp(1, self.levels));
        }
    }
}

/// Builds a segment in `cfg.out` from JSONL lines `{"id": u64, "text": ..., "url": ...}`.
pub fn build<I>(cfg: &BuildConfig, lines: I) -> Result<Meta>
where
    I: Iterator<Item = std::io::Result<String>> + Send + 'static,
{
    if !(1..=16).contains(&cfg.impact_bits) {
        bail!("impact bits must be 1..=16");
    }
    if cfg.fields.is_empty() {
        bail!("no fields to index");
    }
    if cfg.out.exists() && fs::read_dir(&cfg.out)?.next().is_some() {
        bail!("{} exists and is not empty", cfg.out.display());
    }
    let runs_dir = cfg.out.join("runs");
    fs::create_dir_all(&runs_dir)?;
    let nf = cfg.fields.len();
    let an = Analyzer::english();
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(cfg.threads)
        .build()?;

    // Pass 1: invert into sorted runs.
    let batch_docs = cfg.chunk_docs * cfg.threads * 2;
    let (tx, rx) = sync_channel::<std::io::Result<Vec<String>>>(2);
    let reader = std::thread::spawn(move || {
        let mut batch = Vec::with_capacity(batch_docs);
        for line in lines {
            match line {
                Ok(l) if l.is_empty() => {}
                Ok(l) => {
                    batch.push(l);
                    if batch.len() == batch_docs {
                        let full = std::mem::replace(&mut batch, Vec::with_capacity(batch_docs));
                        if tx.send(Ok(full)).is_err() {
                            return;
                        }
                    }
                }
                Err(e) => {
                    let _ = tx.send(Err(e));
                    return;
                }
            }
        }
        if !batch.is_empty() {
            let _ = tx.send(Ok(batch));
        }
    });

    let t0 = Instant::now();
    let budget = cfg.mem_mb << 20;
    let posting_bytes = 4 + 2 * nf;
    let mut lens: Vec<u32> = Vec::new();
    let mut ids: Vec<u64> = Vec::new();
    let mut run: HashMap<String, Acc> = HashMap::new();
    let mut run_postings = 0usize;
    let mut runs: Vec<PathBuf> = Vec::new();
    let mut next_report = 500_000usize;
    let mut max_w = 0u16;
    for batch in rx {
        let batch = batch?;
        let base = u32::try_from(ids.len()).context("more than 2^32 documents in one segment")?;
        let chunk_docs = cfg.chunk_docs;
        let chunks: Vec<Chunk> = pool.install(|| {
            batch
                .par_chunks(chunk_docs)
                .enumerate()
                .map(|(ci, ls)| {
                    invert_chunk(
                        ls,
                        base + (ci * chunk_docs) as u32,
                        &cfg.fields,
                        &an,
                        cfg.vectors,
                    )
                })
                .collect::<Result<_>>()
        })?;
        for c in chunks {
            max_w = max_w.max(c.max_w);
            lens.extend_from_slice(&c.lens);
            ids.extend_from_slice(&c.ids);
            for (t, a) in c.terms {
                run_postings += a.docs.len();
                match run.entry(t) {
                    Entry::Occupied(mut e) => {
                        let r = e.get_mut();
                        r.docs.extend_from_slice(&a.docs);
                        r.tfs.extend_from_slice(&a.tfs);
                    }
                    Entry::Vacant(e) => {
                        e.insert(a);
                    }
                }
            }
        }
        if run_postings * posting_bytes * 2 + run.len() * 96 > budget {
            spill(&mut run, &runs_dir, &mut runs, &pool)?;
            run_postings = 0;
        }
        if !cfg.quiet && ids.len() >= next_report {
            eprintln!(
                "  inverted {} docs, {:.0} docs/s, {} runs",
                ids.len(),
                ids.len() as f64 / t0.elapsed().as_secs_f64(),
                runs.len()
            );
            next_report += 500_000;
        }
    }
    reader
        .join()
        .map_err(|_| anyhow!("corpus reader thread panicked"))?;
    let docs = ids.len();
    if docs == 0 {
        bail!("corpus is empty");
    }
    if !run.is_empty() || runs.is_empty() {
        spill(&mut run, &runs_dir, &mut runs, &pool)?;
    }
    let invert_seconds = t0.elapsed().as_secs_f64();

    // Global statistics.
    let n = docs as f64;
    let mut avg = vec![0f64; nf];
    for row in lens.chunks(nf) {
        for (a, &l) in avg.iter_mut().zip(row) {
            *a += l as f64;
        }
    }
    for a in &mut avg {
        *a /= n;
    }
    let levels = (1u32 << cfg.impact_bits) - 1;
    let max_idf = (1.0 + (n - 1.0 + 0.5) / 1.5).ln();
    let scorer = Scorer {
        nf,
        n,
        k1: cfg.k1 as f64,
        w: cfg.fields.iter().map(|f| f.weight as f64).collect(),
        b: cfg.fields.iter().map(|f| f.b as f64).collect(),
        avg: avg.clone(),
        unit: if cfg.vectors {
            max_w.max(1) as f64 / levels as f64
        } else {
            max_idf / levels as f64
        },
        levels,
        linear: cfg.vectors,
    };

    // Pass 2: merge runs, score, encode.
    let t1 = Instant::now();
    let mut readers = runs
        .iter()
        .map(|p| RunReader::open(p))
        .collect::<Result<Vec<_>>>()?;
    let mut heap = BinaryHeap::new();
    for (i, r) in readers.iter_mut().enumerate() {
        if r.advance()? {
            heap.push(Reverse((r.term.clone(), i)));
        }
    }
    let mut fst = fst::MapBuilder::new(BufWriter::with_capacity(
        1 << 20,
        File::create(cfg.out.join(format::TERMS))?,
    ))?;
    let mut pw = BufWriter::with_capacity(1 << 22, File::create(cfg.out.join(format::POSTINGS))?);
    let mut enc = Encoder::default();
    let mut bytes = Bytes::default();
    let (mut pdocs, mut ptfs, mut imps, mut list) =
        (Vec::new(), Vec::new(), Vec::new(), Vec::new());
    let (mut offset, mut terms, mut postings) = (0u64, 0u64, 0u64);
    while let Some(Reverse((term, _))) = heap.peek() {
        let term = term.clone();
        pdocs.clear();
        ptfs.clear();
        while let Some(Reverse((t, i))) = heap.peek() {
            if *t != term {
                break;
            }
            let i = *i;
            heap.pop();
            readers[i].read_postings(nf, &mut pdocs, &mut ptfs)?;
            if readers[i].advance()? {
                heap.push(Reverse((readers[i].term.clone(), i)));
            }
        }
        scorer.impacts(&pdocs, &ptfs, &lens, &mut imps);
        list.clear();
        enc.encode(&pdocs, &imps, &mut list, &mut bytes);
        fst.insert(&term, offset)?;
        pw.write_all(&list)?;
        offset += list.len() as u64;
        terms += 1;
        postings += pdocs.len() as u64;
    }
    fst.finish()?;
    pw.flush()?;
    drop(readers);
    if !cfg.keep_runs {
        fs::remove_dir_all(&runs_dir)?;
    }

    let mut dw = BufWriter::new(File::create(cfg.out.join(format::DOCS))?);
    for id in &ids {
        dw.write_all(&id.to_le_bytes())?;
    }
    dw.flush()?;
    let merge_seconds = t1.elapsed().as_secs_f64();

    bytes.dictionary = fs::metadata(cfg.out.join(format::TERMS))?.len();
    bytes.doc_table = fs::metadata(cfg.out.join(format::DOCS))?.len();
    let meta = Meta {
        version: format::VERSION,
        docs: docs as u32,
        terms,
        postings,
        fields: cfg.fields.clone(),
        avg_field_len: avg,
        k1: cfg.k1,
        impact_bits: cfg.impact_bits,
        score_unit: scorer.unit,
        bytes_per_doc: bytes.total() as f64 / n,
        bytes,
        build: BuildStats {
            threads: cfg.threads,
            runs: runs.len(),
            invert_seconds,
            merge_seconds,
            docs_per_second: n / (invert_seconds + merge_seconds),
        },
        doc_codec: format::DocCodec::Bp128,
        origin: false,
        rewrite: None,
        vectors: cfg.vectors,
    };
    fs::write(
        cfg.out.join(format::META),
        serde_json::to_vec_pretty(&meta)?,
    )?;
    Ok(meta)
}
