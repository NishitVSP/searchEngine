//! E40 (26A): range champions for the ranges a query's route skipped: a quality oracle for small shards.
//!
//! For each skipped ("omitted") range and query list: a list with df below `cutoff` contributes every posting in the
//! range exactly (the short lists U already decodes); a longer list contributes its four highest-impact postings in
//! the range (impact desc, doc asc) and the fifth impact as a cap on every other document of that list in that range.
//! Per document: L = observed weighted sum, U = L + caps of the lists it was not observed in. The shard keeps its
//! best `send` documents by (-L, -U, doc) as proposals and folds every other upper bound (discarded documents, and
//! each range's unseen ceiling at its first internal id) into one minimum key. Exact full lexical scores of the
//! proposals are computed here too (oracle use only: the production path completes only the coordinator's choices).
//! This decodes whole lists and is not a timed production path.

use std::collections::HashMap;

use crate::index::Index;
use crate::query;

/// One proposal: internal doc, external id, lower and upper weighted sums, the descending nonzero missing caps, and
/// the exact full lexical score.
#[derive(Clone, Debug, serde::Serialize)]
pub struct Proposal {
    pub doc: u32,
    pub ext: u64,
    pub lo: u32,
    pub hi: u32,
    pub caps: Vec<u32>,
    pub exact: u32,
}

#[derive(Clone, Debug, Default, serde::Serialize)]
pub struct Champions {
    pub proposals: Vec<Proposal>,
    /// The best (highest) upper bound among every unproposed candidate and unseen range ceiling, as (score, doc);
    /// None if nothing off-route can score.
    pub unseen_best: Option<(u32, u32)>,
    /// Off-route known rows before the per-shard quota.
    pub known: usize,
    pub triples: usize,
    pub fallback: bool,
}

impl Index {
    /// E40 oracle on one shard for the routed `domain` (all lists decoded; small shards only).
    pub fn e40_champions(
        &self,
        q: &str,
        nranges: u32,
        domain: &[usize],
        cutoff: u32,
        width: usize,
        send: usize,
    ) -> Champions {
        let (lists, _) = self.e17_lists(q);
        let n = self.meta.docs;
        let mut out = Champions::default();
        if lists.is_empty() || n == 0 {
            return out;
        }
        if lists.len() > 16 {
            out.fallback = true;
            return out;
        }
        let rl = n.div_ceil(nranges.max(1));
        let nr = n.div_ceil(rl) as usize;
        let in_dom: Vec<bool> = (0..nr).map(|r| domain.contains(&r)).collect();
        // per list: (docs, impacts) decoded once
        let dec: Vec<(Vec<u32>, Vec<u32>, u32, bool)> = lists
            .iter()
            .map(|(l, w)| {
                let (d, i) = l.decode_all();
                (d, i, *w, l.df >= cutoff)
            })
            .collect();
        // per omitted range: observed (doc -> per-list weighted impact) and caps
        let mut rows: HashMap<u32, Vec<(usize, u32)>> = HashMap::new();
        let mut caps = vec![vec![0u32; dec.len()]; nr];
        for (t, (docs, imps, w, long)) in dec.iter().enumerate() {
            let mut per: Vec<Vec<(u32, u32)>> = vec![Vec::new(); nr];
            for (&d, &x) in docs.iter().zip(imps) {
                let r = (d / rl) as usize;
                if !in_dom[r] {
                    per[r].push((x, d));
                }
            }
            for (r, mut a) in per.into_iter().enumerate() {
                if a.is_empty() {
                    continue;
                }
                let take = if *long {
                    a.sort_unstable_by(|p, q| q.0.cmp(&p.0).then(p.1.cmp(&q.1)));
                    if a.len() > width {
                        caps[r][t] = a[width].0 * w;
                    }
                    width.min(a.len())
                } else {
                    a.len()
                };
                for &(x, d) in &a[..take] {
                    rows.entry(d).or_default().push((t, x * w));
                    out.triples += 1;
                }
            }
        }
        if out.triples > 32_768 {
            return Champions {
                fallback: true,
                triples: out.triples,
                ..Default::default()
            };
        }
        let mut known: Vec<(u32, u32, u32, Vec<u32>)> = rows
            .into_iter()
            .map(|(d, obs)| {
                let r = (d / rl) as usize;
                let lo: u32 = obs.iter().map(|x| x.1).sum();
                let mut rest: Vec<u32> = (0..dec.len())
                    .filter(|t| !obs.iter().any(|o| o.0 == *t))
                    .map(|t| caps[r][t])
                    .filter(|&c| c > 0)
                    .collect();
                rest.sort_unstable_by(|a, b| b.cmp(a));
                (d, lo, lo + rest.iter().sum::<u32>(), rest)
            })
            .collect();
        out.known = known.len();
        known.sort_unstable_by(|a, b| b.1.cmp(&a.1).then(b.2.cmp(&a.2)).then(a.0.cmp(&b.0)));
        let mut best: Option<(u32, u32)> = None;
        let mut fold = |s: u32, d: u32| {
            if s > 0 {
                best = Some(match best {
                    None => (s, d),
                    Some((bs, bd)) => {
                        if s > bs || (s == bs && d < bd) {
                            (s, d)
                        } else {
                            (bs, bd)
                        }
                    }
                });
            }
        };
        for (r, cr) in caps.iter().enumerate() {
            if !in_dom[r] {
                fold(cr.iter().sum(), r as u32 * rl);
            }
        }
        for (d, _, hi, _) in known.iter().skip(send) {
            fold(*hi, *d);
        }
        let chosen: Vec<u32> = known.iter().take(send).map(|k| k.0).collect();
        let exact = self.e40_exact(&dec, &chosen);
        out.proposals = known
            .into_iter()
            .take(send)
            .zip(exact)
            .map(|((d, lo, hi, rest), ex)| Proposal {
                doc: d,
                ext: self.ext_id(d),
                lo,
                hi,
                caps: rest,
                exact: ex,
            })
            .collect();
        out.unseen_best = best;
        let _ = query::range_bounds; // the same weighted-impact arithmetic as range_bounds
        out
    }

    fn e40_exact(&self, dec: &[(Vec<u32>, Vec<u32>, u32, bool)], docs: &[u32]) -> Vec<u32> {
        docs.iter()
            .map(|&d| {
                dec.iter()
                    .map(|(ds, is, w, _)| match ds.binary_search(&d) {
                        Ok(i) => is[i] * w,
                        Err(_) => 0,
                    })
                    .sum()
            })
            .collect()
    }
}

// ------------------------------------------------------------------------------------------- the production sidecar

/// `rc40-<R>.bin`: for every long list of the R-range table, in table order, R fixed 17-byte records: four u32
/// little-endian words ((doc - r*L) << 8 | impact; 0 = absent) for the range's four highest-impact postings (impact
/// desc, doc asc) and the fifth impact as one byte (0 = none). A 128-byte header binds it (see `write_sidecar`).
pub struct Sidecar {
    map: memmap2::Mmap,
    nr: usize,
    lists: usize,
}

pub const SIDECAR_HEADER: usize = 128;
pub const RECORD: usize = 17;

impl Sidecar {
    pub fn open(dir: &std::path::Path, nranges: u32) -> anyhow::Result<Self> {
        let f = std::fs::File::open(dir.join(format!("rc40-{nranges}.bin")))?;
        // SAFETY: the file is immutable once written.
        let map = unsafe { memmap2::Mmap::map(&f)? };
        anyhow::ensure!(
            map.len() >= SIDECAR_HEADER && &map[..4] == b"RC40",
            "not an RC40 sidecar"
        );
        let u = |i: usize| u32::from_le_bytes(map[i..i + 4].try_into().unwrap()) as usize;
        let (nr, lists) = (u(12), u(20));
        anyhow::ensure!(
            u16::from_le_bytes([map[4], map[5]]) == 1
                && u16::from_le_bytes([map[6], map[7]]) == RECORD as u16,
            "version"
        );
        anyhow::ensure!(
            map.len() == SIDECAR_HEADER + lists * nr * RECORD,
            "sidecar size does not match its header"
        );
        Ok(Self { map, nr, lists })
    }

    /// (four (offset-in-range, impact) entries, fifth impact) of list `i`, range `r`.
    #[inline]
    pub fn rec(&self, i: usize, r: usize) -> ([(u32, u32); 4], u32) {
        debug_assert!(i < self.lists && r < self.nr);
        let p = SIDECAR_HEADER + (i * self.nr + r) * RECORD;
        let b = &self.map[p..p + RECORD];
        let mut e = [(0u32, 0u32); 4];
        for (k, slot) in e.iter_mut().enumerate() {
            let w = u32::from_le_bytes(b[4 * k..4 * k + 4].try_into().unwrap());
            *slot = (w >> 8, w & 0xff);
        }
        (e, b[16] as u32)
    }
}

/// Builds `rc40-<nranges>.bin` in one streaming pass over the table's lists. Returns (lists, bytes).
pub fn write_sidecar(
    ix: &Index,
    dir: &std::path::Path,
    nranges: u32,
    short_cutoff: u32,
) -> anyhow::Result<(usize, u64)> {
    use std::io::Write;
    let offs = ix
        .e40_table_offsets(nranges)
        .ok_or_else(|| anyhow::anyhow!("no range table"))?;
    let n = ix.meta.docs;
    let rl = n.div_ceil(nranges.max(1));
    let nr = n.div_ceil(rl) as usize;
    anyhow::ensure!(rl < (1 << 24), "range length exceeds 24 bits");
    let tmp = dir.join(format!("rc40-{nranges}.bin.tmp"));
    let mut w = std::io::BufWriter::new(std::fs::File::create(&tmp)?);
    let mut hdr = vec![0u8; SIDECAR_HEADER];
    hdr[..4].copy_from_slice(b"RC40");
    hdr[4..6].copy_from_slice(&1u16.to_le_bytes());
    hdr[6..8].copy_from_slice(&(RECORD as u16).to_le_bytes());
    for (k, v) in [n, nr as u32, rl, offs.len() as u32, short_cutoff, 4]
        .iter()
        .enumerate()
    {
        hdr[8 + 4 * k..12 + 4 * k].copy_from_slice(&v.to_le_bytes());
    }
    w.write_all(&hdr)?;
    let mut top: Vec<[(u32, u32); 5]> = vec![[(0, 0); 5]; nr];
    for &off in &offs {
        let (docs, imps) = ix.e40_list(off).decode_all();
        top.iter_mut().for_each(|t| *t = [(0, 0); 5]);
        for (&d, &x) in docs.iter().zip(&imps) {
            let r = (d / rl) as usize;
            let t = &mut top[r];
            // keep five by (impact desc, doc asc); docs arrive ascending, so a tie never displaces an earlier doc
            if x > t[4].1 || t[4].1 == 0 {
                let mut k = 4;
                while k > 0 && (t[k - 1].1 < x || t[k - 1].1 == 0) {
                    t[k] = t[k - 1];
                    k -= 1;
                }
                t[k] = (d, x);
            }
        }
        for (r, t) in top.iter().enumerate() {
            let mut rec = [0u8; RECORD];
            for k in 0..4 {
                if t[k].1 > 0 {
                    let word = ((t[k].0 - r as u32 * rl) << 8) | t[k].1;
                    rec[4 * k..4 * k + 4].copy_from_slice(&word.to_le_bytes());
                }
            }
            rec[16] = t[4].1 as u8;
            w.write_all(&rec)?;
        }
    }
    w.flush()?;
    drop(w);
    std::fs::rename(&tmp, dir.join(format!("rc40-{nranges}.bin")))?;
    Ok((
        offs.len(),
        (SIDECAR_HEADER + offs.len() * nr * RECORD) as u64,
    ))
}

impl Index {
    /// E40 production nomination on one shard: the routed `domain`, the query's terms from [`Index::e40_features`]
    /// (stored lists read from the sidecar, short lists from their already-decoded postings). Same rule as
    /// [`Index::e40_champions`] with `cutoff` = the table's min-df; no exact scores (the coordinator completes them).
    #[allow(clippy::type_complexity)]
    pub fn e40_nominate(
        &self,
        terms: &[(u32, Option<usize>, Option<(Vec<u32>, Vec<u32>)>)],
        nranges: u32,
        domain: &[usize],
        sc: &Sidecar,
        send: usize,
        resolve_ext: bool,
    ) -> Champions {
        let n = self.meta.docs;
        let mut out = Champions::default();
        if terms.is_empty() || n == 0 {
            return out;
        }
        if terms.len() > 16 {
            out.fallback = true;
            return out;
        }
        let rl = n.div_ceil(nranges.max(1));
        let nr = n.div_ceil(rl) as usize;
        let mut in_dom = vec![false; nr];
        for &r in domain {
            if r < nr {
                in_dom[r] = true;
            }
        }
        let nt = terms.len();
        let mut rows: Vec<(u32, u32, u32)> = Vec::new(); // (doc, term, weighted impact)
        let mut caps = vec![0u32; nr * nt];
        for r in 0..nr {
            if in_dom[r] {
                continue;
            }
            let (lo, hi) = (r as u32 * rl, ((r as u32 + 1) * rl).min(n));
            for (t, (w, pos, dec)) in terms.iter().enumerate() {
                match (pos, dec) {
                    (Some(i), _) => {
                        let (e, fifth) = sc.rec(*i, r);
                        for &(o, x) in &e {
                            if x > 0 {
                                rows.push((lo + o, t as u32, x * w));
                            }
                        }
                        caps[r * nt + t] = fifth * w;
                    }
                    (None, Some((d, x))) => {
                        let a = d.partition_point(|&v| v < lo);
                        let b = d.partition_point(|&v| v < hi);
                        for j in a..b {
                            rows.push((d[j], t as u32, x[j] * w));
                        }
                    }
                    _ => {}
                }
            }
            if rows.len() > 32_768 {
                return Champions {
                    fallback: true,
                    triples: rows.len(),
                    ..Default::default()
                };
            }
        }
        out.triples = rows.len();
        rows.sort_unstable();
        let mut known: Vec<(u32, u32, u32, Vec<u32>)> = Vec::new();
        let mut i = 0;
        while i < rows.len() {
            let d = rows[i].0;
            let r = (d / rl) as usize;
            let mut seen = 0u32;
            let mut lo_sum = 0u32;
            while i < rows.len() && rows[i].0 == d {
                seen |= 1 << rows[i].1;
                lo_sum += rows[i].2;
                i += 1;
            }
            let mut rest: Vec<u32> = (0..nt)
                .filter(|t| seen & (1 << t) == 0)
                .map(|t| caps[r * nt + t])
                .filter(|&c| c > 0)
                .collect();
            rest.sort_unstable_by(|a, b| b.cmp(a));
            let hi = lo_sum + rest.iter().sum::<u32>();
            known.push((d, lo_sum, hi, rest));
        }
        out.known = known.len();
        known.sort_unstable_by(|a, b| b.1.cmp(&a.1).then(b.2.cmp(&a.2)).then(a.0.cmp(&b.0)));
        let mut best: Option<(u32, u32)> = None;
        let mut fold = |s: u32, d: u32| {
            if s > 0 {
                best = Some(match best {
                    None => (s, d),
                    Some((bs, bd)) => {
                        if s > bs || (s == bs && d < bd) {
                            (s, d)
                        } else {
                            (bs, bd)
                        }
                    }
                });
            }
        };
        for r in 0..nr {
            if !in_dom[r] {
                fold(caps[r * nt..(r + 1) * nt].iter().sum(), r as u32 * rl);
            }
        }
        for (d, _, hi, _) in known.iter().skip(send) {
            fold(*hi, *d);
        }
        out.proposals = known
            .into_iter()
            .take(send)
            .map(|(d, lo, hi, rest)| Proposal {
                doc: d,
                // 27A E42 `defer`: identities are resolved only for completed nominees, later
                ext: if resolve_ext { self.ext_id(d) } else { 0 },
                lo,
                hi,
                caps: rest,
                exact: 0,
            })
            .collect();
        out.unseen_best = best;
        out
    }
}
