//! E43 (27A): where routed-out relevant pages are lost, and the width-five / coordinated-fifth variants.
//!
//! [`Index::e43_nominate`] is the E40 oracle rule (density-scaled cutoff; short lists exact; per omitted range and long
//! list a set of kept postings and a residual cap) generalized over the kept set:
//! - `Width(w)`: the w highest by (impact desc, doc asc), cap = the (w+1)-th impact (w = 4 is E40);
//! - `Coord`: the top four plus an index-time fifth chosen by [`CoordTable::build`], cap = the largest unselected
//!   impact.
//!
//! It returns the full known ordering (every observed document by (−lo, −hi, doc)), the unseen key for a given send,
//! and per-target diagnostics ([`Index::e43_trace`]).

use std::collections::HashMap;

use crate::index::Index;
use crate::postings::PostingList;

/// The index-time coordinated fifth: (list ordinal, range) -> chosen fifth document, plus build statistics.
#[derive(Default)]
pub struct CoordTable {
    pub fifth: HashMap<(u32, u16), u32>,
    pub lists: usize,
    pub slots: usize,
    pub matched: usize,
    pub deeper: usize,
    pub fringe_entries: usize,
}

pub enum Sel<'a> {
    Width(usize),
    Coord(&'a CoordTable),
}

#[derive(Default, Clone, Debug)]
pub struct Known {
    pub fallback: bool,
    /// (doc, lo, hi), best first by (−lo, −hi, doc)
    pub known: Vec<(u32, u32, u32)>,
    pub triples: usize,
    /// Σ caps per omitted range (for the unseen key)
    pub range_caps: Vec<(u32, u32)>,
}

impl Known {
    /// The best unseen (bound, doc) when `send` nominees leave each shard.
    pub fn unseen(&self, send: usize) -> Option<(u32, u32)> {
        let mut best: Option<(u32, u32)> = None;
        let mut fold = |u: u32, d: u32| {
            if u > 0 && best.is_none_or(|(bu, bd)| u > bu || (u == bu && d < bd)) {
                best = Some((u, d));
            }
        };
        for &(s, start) in &self.range_caps {
            fold(s, start);
        }
        for &(d, _, hi) in self.known.iter().skip(send) {
            fold(hi, d);
        }
        best
    }
}

fn sorted_range(docs: &[u32], imps: &[u32], lo: u32, hi: u32) -> Vec<(u32, u32)> {
    let a = docs.partition_point(|&d| d < lo);
    let b = docs.partition_point(|&d| d < hi);
    let mut v: Vec<(u32, u32)> = (a..b).map(|j| (imps[j], docs[j])).collect();
    v.sort_unstable_by(|p, q| q.0.cmp(&p.0).then(p.1.cmp(&q.1)));
    v
}

impl CoordTable {
    /// Index-time pairing over every long list (df >= cutoff) of the shard: within each range, fringe ranks 5-12 of
    /// each list, documents with 2..=8 qualifying lists, unordered pairs by (max rank, rank sum, −min impact, doc, a, b),
    /// greedy acceptance when neither list's fifth slot is taken.
    pub fn build(ix: &Index, nranges: u32, cutoff: u32) -> Self {
        let n = ix.meta.docs;
        let rl = n.div_ceil(nranges.max(1));
        let nr = n.div_ceil(rl) as usize;
        let offs = ix.e43_long_offsets(cutoff);
        let mut fringe: Vec<Vec<(u32, u32, u8, u32)>> = vec![Vec::new(); nr]; // (doc, list, rank, impact)
        let mut t = CoordTable {
            lists: offs.len(),
            ..Default::default()
        };
        for (li, &off) in offs.iter().enumerate() {
            let (docs, imps) = ix.e40_list(off).decode_all();
            for (r, fr) in fringe.iter_mut().enumerate() {
                let v = sorted_range(&docs, &imps, r as u32 * rl, ((r as u32 + 1) * rl).min(n));
                if v.len() >= 5 {
                    t.slots += 1;
                }
                for (k, &(x, d)) in v.iter().enumerate().take(12).skip(4) {
                    fr.push((d, li as u32, k as u8 + 1, x));
                }
            }
        }
        for (r, fr) in fringe.iter_mut().enumerate() {
            t.fringe_entries += fr.len();
            fr.sort_unstable();
            let mut edges: Vec<(u8, u16, i64, u32, u32, u32)> = Vec::new();
            let mut i = 0;
            while i < fr.len() {
                let j = fr[i..]
                    .iter()
                    .position(|x| x.0 != fr[i].0)
                    .map_or(fr.len(), |p| i + p);
                let opts = &fr[i..j];
                if (2..=8).contains(&opts.len()) {
                    for a in 0..opts.len() {
                        for b in a + 1..opts.len() {
                            let (x, y) = (opts[a], opts[b]);
                            let (la, lb) = (x.1.min(y.1), x.1.max(y.1));
                            edges.push((
                                x.2.max(y.2),
                                x.2 as u16 + y.2 as u16,
                                -(x.3.min(y.3) as i64),
                                x.0,
                                la,
                                lb,
                            ));
                        }
                    }
                }
                i = j;
            }
            edges.sort_unstable();
            let mut taken: HashMap<u32, u32> = HashMap::new();
            for &(mr, _, _, d, a, b) in &edges {
                if !taken.contains_key(&a) && !taken.contains_key(&b) {
                    taken.insert(a, d);
                    taken.insert(b, d);
                    t.matched += 2;
                    if mr > 5 {
                        t.deeper += 1;
                    }
                }
            }
            for (l, d) in taken {
                t.fifth.insert((l, r as u16), d);
            }
        }
        t
    }
}

impl Index {
    /// Offsets of every list with df >= cutoff, in ascending offset order (the canonical list ordinal).
    pub fn e43_long_offsets(&self, cutoff: u32) -> Vec<u64> {
        let mut v: Vec<u64> = self
            .all_offsets()
            .into_iter()
            .filter(|&off| self.e40_list(off).df >= cutoff)
            .collect();
        v.sort_unstable();
        v
    }

    /// The generalized champion rule on one shard (see the module docs).
    #[allow(clippy::type_complexity)]
    pub fn e43_nominate(
        &self,
        q: &str,
        nranges: u32,
        domain: &[usize],
        cutoff: u32,
        sel: &Sel,
        ords: &HashMap<u64, u32>,
    ) -> Known {
        let (lists, offs) = self.e17_lists(q);
        let n = self.meta.docs;
        let mut out = Known::default();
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
        let dec: Vec<(Vec<u32>, Vec<u32>, u32, bool, u32)> = lists
            .iter()
            .zip(&offs)
            .map(|((l, w), (off, _))| {
                let (d, i) = l.decode_all();
                (
                    d,
                    i,
                    *w,
                    l.df >= cutoff,
                    ords.get(off).copied().unwrap_or(u32::MAX),
                )
            })
            .collect();
        let mut rows: HashMap<u32, Vec<(usize, u32)>> = HashMap::new();
        let mut caps = vec![vec![0u32; dec.len()]; nr];
        for (t, (docs, imps, w, long, ord)) in dec.iter().enumerate() {
            for r in 0..nr {
                if in_dom[r] {
                    continue;
                }
                let (lo, hi) = (r as u32 * rl, ((r as u32 + 1) * rl).min(n));
                if !*long {
                    let a = docs.partition_point(|&d| d < lo);
                    let b = docs.partition_point(|&d| d < hi);
                    for j in a..b {
                        rows.entry(docs[j]).or_default().push((t, imps[j] * w));
                        out.triples += 1;
                    }
                    continue;
                }
                let v = sorted_range(docs, imps, lo, hi);
                if v.is_empty() {
                    continue;
                }
                let kept: Vec<(u32, u32)> = match sel {
                    Sel::Width(k) => v.iter().take(*k).copied().collect(),
                    Sel::Coord(tab) => {
                        let mut k: Vec<(u32, u32)> = v.iter().take(4).copied().collect();
                        if v.len() >= 5 {
                            let pick = tab.fifth.get(&(*ord, r as u16)).copied().unwrap_or(v[4].1);
                            let p = v
                                .iter()
                                .skip(4)
                                .find(|x| x.1 == pick)
                                .copied()
                                .unwrap_or(v[4]);
                            k.push(p);
                        }
                        k
                    }
                };
                let cap = v
                    .iter()
                    .filter(|x| !kept.iter().any(|y| y.1 == x.1))
                    .map(|x| x.0)
                    .max()
                    .unwrap_or(0);
                caps[r][t] = cap * w;
                for &(x, d) in &kept {
                    rows.entry(d).or_default().push((t, x * w));
                    out.triples += 1;
                }
            }
        }
        if out.triples > 32_768 {
            return Known {
                fallback: true,
                triples: out.triples,
                ..Default::default()
            };
        }
        let mut known: Vec<(u32, u32, u32)> = rows
            .into_iter()
            .map(|(d, obs)| {
                let r = (d / rl) as usize;
                let lo: u32 = obs.iter().map(|x| x.1).sum();
                let rest: u32 = (0..dec.len())
                    .filter(|t| !obs.iter().any(|o| o.0 == *t))
                    .map(|t| caps[r][t])
                    .sum();
                (d, lo, lo + rest)
            })
            .collect();
        known.sort_unstable_by(|a, b| b.1.cmp(&a.1).then(b.2.cmp(&a.2)).then(a.0.cmp(&b.0)));
        out.known = known;
        out.range_caps = (0..nr)
            .filter(|&r| !in_dom[r])
            .map(|r| (caps[r].iter().sum(), r as u32 * rl))
            .collect();
        out
    }

    /// Per target document: per query term (query order) its weighted impact, its rank within the document's range in
    /// that list (impact desc, doc asc; 0 = absent) and whether the list is short (df < cutoff); plus the exact score.
    pub fn e43_trace(
        &self,
        q: &str,
        nranges: u32,
        cutoff: u32,
        targets: &[u32],
    ) -> Vec<serde_json::Value> {
        let (lists, _) = self.e17_lists(q);
        let n = self.meta.docs;
        let rl = n.div_ceil(nranges.max(1));
        let dec: Vec<(Vec<u32>, Vec<u32>, u32, bool)> = lists
            .iter()
            .map(|(l, w): &(PostingList, u32)| {
                let (d, i) = l.decode_all();
                (d, i, *w, l.df < cutoff)
            })
            .collect();
        targets
            .iter()
            .map(|&d| {
                let r = d / rl;
                let (lo, hi) = (r * rl, ((r + 1) * rl).min(n));
                let mut terms = Vec::new();
                let mut exact = 0u64;
                for (docs, imps, w, short) in &dec {
                    match docs.binary_search(&d) {
                        Ok(j) => {
                            let x = imps[j];
                            exact += (x * w) as u64;
                            let a = docs.partition_point(|&z| z < lo);
                            let b = docs.partition_point(|&z| z < hi);
                            let rank = 1
                                + (a..b)
                                    .filter(|&k| imps[k] > x || (imps[k] == x && docs[k] < d))
                                    .count();
                            terms.push(serde_json::json!([x * w, rank, short]));
                        }
                        Err(_) => terms.push(serde_json::json!([0, 0, short])),
                    }
                }
                serde_json::json!({"doc": d, "range": r, "exact": exact, "terms": terms})
            })
            .collect()
    }
}
