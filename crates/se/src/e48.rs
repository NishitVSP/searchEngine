//! E48 (27B, REGISTRY-27B.md): per-range competing score intervals for routing.
//!
//! [`Index::e48_extract`] applies the E40 width-four champion rule to **every** range of a shard (no excluded
//! domain): short lists (df < cutoff) contribute every posting; a long list contributes its four best postings per
//! range by (impact desc, doc asc) and the fifth impact as the residual cap. For an observed document L is the sum of
//! its observed weighted impacts and U = L + the caps of the terms not observed for it; every unobserved page lies in
//! [0, S] with S the sum of the range's caps.
//!
//! Per range the best [`K`] lower keys and the best [`K`] upper keys (keys (−score, doc); zero scores excluded; the
//! upper list adds up to K unobserved pages at S with the smallest unused IDs of the range). [`interval_counts`] then
//! gives, for k in [`KS`], how many of the shard's first k places the range must win (own L against every other
//! range's U) and can win (own U against every other L), plus the margins against the outside k-th key. These are
//! bounds on the shard-local top k only; they never change U's proof or its range ordering.

use std::collections::HashMap;

use crate::index::Index;

pub const K: usize = 16;
pub const KS: [usize; 3] = [1, 4, 16];
pub const MAX_LISTS: usize = 16;
pub const MAX_TRIPLES: usize = 32_768;

/// One range's interval summary.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct RangeSum {
    /// (score, doc), best first by (−score, doc), at most K, scores > 0
    pub lower: Vec<(u32, u32)>,
    pub upper: Vec<(u32, u32)>,
    pub s: u32,
    pub obs: u32,
    pub triples: u32,
    pub multi: u32,
    pub second_max: u32,
}

/// Per range: (lower counts at KS, upper counts at KS, own best L − outside k-th U, own best U − outside k-th L).
pub type Counts = ([u32; 3], [u32; 3], [i64; 3], [i64; 3]);

/// 0 = none, 1 = more than 16 query lists, 2 = more than 32,768 triples over all ranges.
#[derive(Default, Debug)]
pub struct Extract {
    pub fallback: u8,
    pub triples: usize,
    pub ranges: Vec<RangeSum>,
    /// optional raw per-range data for the differential check: caps per term, and per doc its (term, impact) pairs
    pub raw: Option<Vec<RawRange>>,
}

/// A range's caps per term and its observed docs with their (term, weighted impact) pairs.
pub type RawRange = (Vec<u32>, Vec<(u32, Vec<(u32, u32)>)>);

/// One query term in the serving representation of `Index::e40_features`: weight, table ordinal, decoded postings.
pub type ServingTerm = (u32, Option<usize>, Option<(Vec<u32>, Vec<u32>)>);

/// The registered fallback reason: 1 = more than 16 query lists, 2 = more than 32,768 triples, 0 = none.
pub fn fallback_code(lists: usize, triples: usize) -> u8 {
    if lists > MAX_LISTS {
        1
    } else if triples > MAX_TRIPLES {
        2
    } else {
        0
    }
}

fn key_sort(v: &mut [(u32, u32)]) {
    v.sort_unstable_by(|a, b| b.0.cmp(&a.0).then(a.1.cmp(&b.1)));
}

/// A range's summary from its caps and observations (`obs`: doc -> [(term, weighted impact)], every impact > 0).
pub fn range_summary(
    first: u32,
    stop: u32,
    caps: &[u32],
    obs: &[(u32, Vec<(u32, u32)>)],
) -> RangeSum {
    assert!(first < stop, "geometry");
    let s: u64 = caps.iter().map(|&c| c as u64).sum();
    let s32 = u32::try_from(s).expect("cap sum overflow");
    let mut out = RangeSum {
        s: s32,
        obs: obs.len() as u32,
        ..Default::default()
    };
    let mut lower = Vec::with_capacity(obs.len());
    let mut upper = Vec::with_capacity(obs.len() + K);
    let mut seen: Vec<u32> = Vec::with_capacity(obs.len());
    for (d, terms) in obs {
        assert!(*d >= first && *d < stop, "doc outside range");
        assert!(
            !terms.is_empty() && terms.iter().all(|t| t.1 > 0),
            "nonpositive observation"
        );
        out.triples += terms.len() as u32;
        let lo: u64 = terms.iter().map(|t| t.1 as u64).sum();
        let covered: u64 = terms.iter().map(|t| caps[t.0 as usize] as u64).sum();
        let hi = lo + s - covered;
        if terms.len() >= 2 {
            out.multi += 1;
            let mut c: Vec<u32> = terms.iter().map(|t| t.1).collect();
            c.sort_unstable_by(|a, b| b.cmp(a));
            out.second_max = out.second_max.max(c[1]);
        }
        lower.push((u32::try_from(lo).expect("score overflow"), *d));
        upper.push((u32::try_from(hi).expect("score overflow"), *d));
        seen.push(*d);
    }
    if s32 > 0 {
        seen.sort_unstable();
        let mut found = 0;
        let mut j = 0;
        let mut d = first;
        while d < stop && found < K {
            while j < seen.len() && seen[j] < d {
                j += 1;
            }
            if j < seen.len() && seen[j] == d {
                d += 1;
                continue;
            }
            upper.push((s32, d));
            found += 1;
            d += 1;
        }
    }
    lower.retain(|x| x.0 > 0);
    upper.retain(|x| x.0 > 0);
    key_sort(&mut lower);
    key_sort(&mut upper);
    lower.truncate(K);
    upper.truncate(K);
    out.lower = lower;
    out.upper = upper;
    out
}

/// The enclosing local counts and margins of every range (the 2K shortcut: removing one range removes at most K
/// entries of the first 2K, so the first K remaining competitors are exact).
pub fn interval_counts(rows: &[RangeSum]) -> Vec<Counts> {
    // (−score, doc, range) best first
    let global = |upper: bool| -> Vec<(u32, u32, usize)> {
        let mut g: Vec<(u32, u32, usize)> = rows
            .iter()
            .enumerate()
            .flat_map(|(r, x)| {
                let v = if upper { &x.upper } else { &x.lower };
                v.iter().take(K).map(move |&(sc, d)| (sc, d, r))
            })
            .collect();
        g.sort_unstable_by(|a, b| b.0.cmp(&a.0).then(a.1.cmp(&b.1)));
        g.truncate(2 * K);
        g
    };
    let (gl, gu) = (global(false), global(true));
    rows.iter()
        .enumerate()
        .map(|(r, x)| {
            let side = |own: &[(u32, u32)], other: &[(u32, u32, usize)]| -> ([u32; 3], [i64; 3]) {
                let opp: Vec<(u32, u32)> = other
                    .iter()
                    .filter(|t| t.2 != r)
                    .take(K)
                    .map(|t| (t.0, t.1))
                    .collect();
                let mut sel: Vec<(u32, u32, bool)> = own
                    .iter()
                    .take(K)
                    .map(|&(s, d)| (s, d, true))
                    .chain(opp.iter().map(|&(s, d)| (s, d, false)))
                    .collect();
                sel.sort_unstable_by(|a, b| b.0.cmp(&a.0).then(a.1.cmp(&b.1)).then(b.2.cmp(&a.2)));
                sel.truncate(K);
                let best = own.first().map_or(0, |t| t.0) as i64;
                let mut c = [0u32; 3];
                let mut m = [0i64; 3];
                for (i, &k) in KS.iter().enumerate() {
                    c[i] = sel.iter().take(k).filter(|t| t.2).count() as u32;
                    m[i] = best - opp.get(k - 1).map_or(0, |t| t.0) as i64;
                }
                (c, m)
            };
            let (lc, ml) = side(&x.lower, &gu);
            let (uc, mu) = side(&x.upper, &gl);
            (lc, uc, ml, mu)
        })
        .collect()
}

impl Index {
    /// The all-range E40 width-four extraction of one query on one shard (see the module docs).
    pub fn e48_extract(&self, q: &str, nranges: u32, cutoff: u32, keep_raw: bool) -> Extract {
        let (lists, _) = self.e17_lists(q);
        let n = self.meta.docs;
        let mut out = Extract::default();
        if lists.is_empty() || n == 0 {
            return out;
        }
        if fallback_code(lists.len(), 0) != 0 {
            out.fallback = fallback_code(lists.len(), 0);
            return out;
        }
        let rl = n.div_ceil(nranges.max(1));
        let nr = n.div_ceil(rl) as usize;
        let mut obs: Vec<HashMap<u32, Vec<(u32, u32)>>> = vec![HashMap::new(); nr];
        let mut caps = vec![vec![0u32; lists.len()]; nr];
        for (t, (l, w)) in lists.iter().enumerate() {
            let (docs, imps) = l.decode_all();
            let long = l.df >= cutoff;
            let mut a = 0usize;
            for (r, ob) in obs.iter_mut().enumerate() {
                let hi = ((r as u32 + 1) * rl).min(n);
                let b = a + docs[a..].partition_point(|&d| d < hi);
                if !long {
                    for j in a..b {
                        let x = imps[j].checked_mul(*w).expect("impact overflow");
                        if x > 0 {
                            ob.entry(docs[j]).or_default().push((t as u32, x));
                            out.triples += 1;
                        }
                    }
                } else if b > a {
                    let mut v: Vec<(u32, u32)> = (a..b).map(|j| (imps[j], docs[j])).collect();
                    key_sort(&mut v);
                    for &(x, d) in v.iter().take(4) {
                        let x = x.checked_mul(*w).expect("impact overflow");
                        if x > 0 {
                            ob.entry(d).or_default().push((t as u32, x));
                            out.triples += 1;
                        }
                    }
                    caps[r][t] = v
                        .get(4)
                        .map_or(0, |p| p.0.checked_mul(*w).expect("cap overflow"));
                }
                a = b;
            }
        }
        if fallback_code(lists.len(), out.triples) != 0 {
            out.fallback = fallback_code(lists.len(), out.triples);
            return out;
        }
        let mut raw = Vec::new();
        out.ranges = (0..nr)
            .map(|r| {
                let mut o: Vec<(u32, Vec<(u32, u32)>)> = obs[r].drain().collect();
                o.sort_unstable_by_key(|x| x.0);
                let first = r as u32 * rl;
                let stop = ((r as u32 + 1) * rl).min(n);
                let s = range_summary(first, stop, &caps[r], &o);
                if keep_raw {
                    raw.push((caps[r].clone(), o));
                }
                s
            })
            .collect();
        if keep_raw {
            out.raw = Some(raw);
        }
        out
    }
}

// ---------------------------------------------------------------------------------------------------------------
// Serving path (Gate 5): a LightGBM text-model tree walk, the router's historical statistics, and the all-range
// features computed from the E42 sidecar blocks (stored lists) plus the decoded short lists, before domain selection.
// ---------------------------------------------------------------------------------------------------------------

/// One regression tree: internal nodes (feature, threshold, decision type, children; a negative child is ~leaf).
#[derive(Clone, Debug, Default)]
pub struct Tree {
    feat: Vec<u16>,
    thr: Vec<f64>,
    dt: Vec<u8>,
    left: Vec<i32>,
    right: Vec<i32>,
    leaf: Vec<f64>,
}

/// A LightGBM text model restricted to numerical splits (categorical or linear trees are rejected).
#[derive(Clone, Debug, Default)]
pub struct Forest {
    pub trees: Vec<Tree>,
    pub features: usize,
}

impl Forest {
    pub fn parse(text: &str) -> anyhow::Result<Self> {
        use anyhow::{bail, ensure, Context};
        let mut f = Forest::default();
        let mut max_feat: Option<usize> = None;
        let mut cur: Option<HashMap<String, String>> = None;
        let mut blocks: Vec<HashMap<String, String>> = Vec::new();
        for line in text.lines() {
            let line = line.trim();
            if line.starts_with("Tree=") {
                if let Some(b) = cur.take() {
                    blocks.push(b);
                }
                cur = Some(HashMap::new());
                continue;
            }
            if line == "end of trees" {
                if let Some(b) = cur.take() {
                    blocks.push(b);
                }
                break;
            }
            if let Some((k, v)) = line.split_once('=') {
                match &mut cur {
                    Some(b) => {
                        b.insert(k.to_string(), v.to_string());
                    }
                    None => {
                        if k == "max_feature_idx" {
                            max_feat = Some(v.parse()?);
                        }
                        if k == "num_class" || k == "num_tree_per_iteration" {
                            ensure!(v == "1", "{k} must be 1");
                        }
                    }
                }
            }
        }
        f.features = max_feat.context("max_feature_idx")? + 1;
        let nums = |b: &HashMap<String, String>, k: &str| -> anyhow::Result<Vec<f64>> {
            b.get(k)
                .with_context(|| format!("tree field {k}"))?
                .split_whitespace()
                .map(|x| Ok(x.parse::<f64>()?))
                .collect()
        };
        for b in &blocks {
            let nl: usize = b.get("num_leaves").context("num_leaves")?.parse()?;
            if b.get("num_cat").is_some_and(|v| v != "0")
                || b.get("is_linear").is_some_and(|v| v != "0")
            {
                bail!("categorical or linear trees are not supported");
            }
            let leaf = nums(b, "leaf_value")?;
            ensure!(leaf.len() == nl, "leaf count");
            let mut t = Tree {
                leaf,
                ..Default::default()
            };
            if nl > 1 {
                let feat = nums(b, "split_feature")?;
                let thr = nums(b, "threshold")?;
                let dt = nums(b, "decision_type")?;
                let left = nums(b, "left_child")?;
                let right = nums(b, "right_child")?;
                ensure!(
                    [feat.len(), thr.len(), dt.len(), left.len(), right.len()]
                        .iter()
                        .all(|&x| x == nl - 1),
                    "node arrays"
                );
                for &d in &dt {
                    ensure!(d as u8 & 1 == 0, "categorical split");
                    ensure!(((d as u8) >> 2) & 3 <= 2, "missing type");
                }
                for &x in feat.iter() {
                    ensure!((x as usize) < f.features, "split feature outside the model");
                }
                for &c in left.iter().chain(&right) {
                    let c = c as i64;
                    ensure!(
                        (c >= 0 && (c as usize) < nl - 1) || (c < 0 && ((!c) as usize) < nl),
                        "child index"
                    );
                }
                t.feat = feat.iter().map(|&x| x as u16).collect();
                t.thr = thr;
                t.dt = dt.iter().map(|&x| x as u8).collect();
                t.left = left.iter().map(|&x| x as i32).collect();
                t.right = right.iter().map(|&x| x as i32).collect();
            }
            f.trees.push(t);
        }
        ensure!(!f.trees.is_empty(), "no trees");
        Ok(f)
    }

    /// The raw score (sum of leaf values); features arrive as f32, compared as f64 (LightGBM's numerical decision,
    /// including its zero / NaN missing handling).
    pub fn predict(&self, x: &[f32]) -> f64 {
        let mut s = 0.0f64;
        for t in &self.trees {
            if t.feat.is_empty() {
                s += t.leaf[0];
                continue;
            }
            let mut node: i32 = 0;
            while node >= 0 {
                let i = node as usize;
                let mut v = x[t.feat[i] as usize] as f64;
                let missing = (t.dt[i] >> 2) & 3;
                if v.is_nan() && missing != 2 {
                    v = 0.0;
                }
                let default_left = t.dt[i] & 2 != 0;
                node = if (missing == 1 && v.abs() <= 1e-35) || (missing == 2 && v.is_nan()) {
                    if default_left {
                        t.left[i]
                    } else {
                        t.right[i]
                    }
                } else if v <= t.thr[i] {
                    t.left[i]
                } else {
                    t.right[i]
                };
            }
            s += t.leaf[(!node) as usize];
        }
        s
    }
}

/// The 11 historical router statistics of `router.features(ub, mass)` (float64), ranks with ties by range ID (a stable
/// rule; numpy's default sort can order ties differently, a documented train/serve difference).
pub fn router_features(ub: &[u32], mass: &[u64]) -> Vec<[f64; 11]> {
    let nr = ub.len();
    let rank = |v: &[f64]| -> Vec<f64> {
        let mut idx: Vec<usize> = (0..v.len()).collect();
        idx.sort_by(|&a, &b| v[b].partial_cmp(&v[a]).unwrap().then(a.cmp(&b)));
        let mut r = vec![0.0; v.len()];
        for (pos, &i) in idx.iter().enumerate() {
            r[i] = pos as f64 / nr as f64;
        }
        r
    };
    let u: Vec<f64> = ub.iter().map(|&x| x as f64).collect();
    let m: Vec<f64> = mass.iter().map(|&x| x as f64).collect();
    let umax = u.iter().cloned().fold(f64::MIN, f64::max);
    let msum: f64 = m.iter().sum();
    let ubn: Vec<f64> = u.iter().map(|x| x / umax.max(1.0)).collect();
    let mn: Vec<f64> = m.iter().map(|x| x / msum.max(1.0)).collect();
    let (ru, rm) = (rank(&u), rank(&m));
    let hi = ubn.iter().filter(|&&x| x > 0.9).count() as f64;
    (0..nr)
        .map(|i| {
            [
                ubn[i],
                ru[i],
                mn[i],
                rm[i],
                m[i].ln_1p(),
                u[i].ln_1p(),
                (u[i] == umax) as u8 as f64,
                umax,
                msum.ln_1p(),
                hi,
                mn[i] * nr as f64,
            ]
        })
        .collect()
}

/// The 41 registered E48 features of range `r` (f64 before the f32 cast).
pub fn features41(
    m11: &[f64; 11],
    pos: usize,
    nr: usize,
    b: usize,
    big_b: f64,
    x: &RangeSum,
    c: &Counts,
) -> [f32; 41] {
    let mut v = [0f64; 41];
    v[..11].copy_from_slice(m11);
    v[11] = pos as f64 / (nr.saturating_sub(1)).max(1) as f64;
    v[12] = b as f64 / nr as f64;
    for (j, &k) in [1usize, 2, 4, 8, 16].iter().enumerate() {
        v[13 + j] = x.lower.get(k - 1).map_or(0.0, |p| p.0 as f64) / big_b;
        v[18 + j] = x.upper.get(k - 1).map_or(0.0, |p| p.0 as f64) / big_b;
    }
    v[23] = x.s as f64 / big_b;
    v[24] = (x.obs as f64).ln_1p();
    v[25] = (x.triples as f64).ln_1p();
    v[26] = (x.multi as f64).ln_1p();
    v[27] = x.second_max as f64 / big_b;
    // 27C: fold from +0.0 (an empty f64 sum is -0.0 in Rust; Python and the training matrices use +0.0)
    v[28] = x
        .lower
        .iter()
        .take(4)
        .map(|p| p.0 as f64)
        .fold(0.0, |a, b| a + b)
        / (4.0 * big_b);
    for (i, &k) in KS.iter().enumerate() {
        v[29 + 4 * i] = c.0[i] as f64 / k as f64;
        v[30 + 4 * i] = c.1[i] as f64 / k as f64;
        v[31 + 4 * i] = c.2[i] as f64 / big_b;
        v[32 + 4 * i] = c.3[i] as f64 / big_b;
    }
    let mut out = [0f32; 41];
    for (o, x) in out.iter_mut().zip(v) {
        *o = x as f32;
    }
    out
}

/// A range summary from (doc, term, weighted impact) rows sorted by doc (the serving path's grouping).
pub fn range_summary_rows(
    first: u32,
    stop: u32,
    caps: &[u32],
    rows: &[(u32, u32, u32)],
) -> RangeSum {
    let mut obs: Vec<(u32, Vec<(u32, u32)>)> = Vec::new();
    let mut i = 0;
    while i < rows.len() {
        let d = rows[i].0;
        let mut v = Vec::new();
        while i < rows.len() && rows[i].0 == d {
            v.push((rows[i].1, rows[i].2));
            i += 1;
        }
        obs.push((d, v));
    }
    range_summary(first, stop, caps, &obs)
}

/// The opt-in E48 router of the U request path: model, sidecar block reader, budget convention.
pub struct Router {
    pub forest: Forest,
    pub reader: crate::e42::ListReader,
    /// 27C: which exact implementation the serving path uses
    pub imp: RouteImpl,
}

impl Router {
    /// Bytes of one list's 64-range sidecar block.
    pub fn reader_block_len(&self) -> usize {
        self.reader.block_len()
    }
}

/// What the router did for one request.
#[derive(Clone, Debug, Default)]
pub struct Routed {
    pub route: Vec<u32>,
    pub fallback: u8,
    pub triples: usize,
}

/// Which exact implementation computes the per-range summaries and interval counts (27C E53).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RouteImpl {
    /// the 27B reference: `range_summary` per range and `interval_counts` (allocating, kept for property tests)
    Reference,
    /// streaming summaries into bounded 16-key arrays and shared outside competitors (no per-range allocation)
    Fast,
}

impl std::str::FromStr for RouteImpl {
    type Err = anyhow::Error;
    fn from_str(s: &str) -> anyhow::Result<Self> {
        Ok(match s {
            "reference" => RouteImpl::Reference,
            "fast" => RouteImpl::Fast,
            _ => anyhow::bail!("--route-impl: reference | fast"),
        })
    }
}

/// Process-wide router counters (27C): invocations and fallbacks by reason, for the bench summary.
pub static ROUTER_CALLS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
pub static ROUTER_FALLBACK_LISTS: std::sync::atomic::AtomicU64 =
    std::sync::atomic::AtomicU64::new(0);
pub static ROUTER_FALLBACK_TRIPLES: std::sync::atomic::AtomicU64 =
    std::sync::atomic::AtomicU64::new(0);
pub static ROUTER_EMPTY: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

/// Everything one routing call decided, optionally with its intermediate data for checks.
#[derive(Clone, Debug, Default)]
pub struct RouteDetail {
    pub routed: Routed,
    pub sums: Vec<RangeSum>,
    pub counts: Vec<Counts>,
    /// (range, the 41 features, raw score) per eligible range, in range order
    pub rows: Vec<(u32, [f32; 41], f64)>,
}

/// A range summary in fixed storage: packed keys ((u32::MAX − score) << 32 | doc), best (smallest) first.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct FastSum {
    pub lower: [u64; K],
    pub nl: u8,
    pub upper: [u64; K],
    pub nu: u8,
    pub s: u32,
    pub obs: u32,
    pub triples: u32,
    pub multi: u32,
    pub second_max: u32,
}

#[inline]
pub fn pack(score: u32, doc: u32) -> u64 {
    (((u32::MAX - score) as u64) << 32) | doc as u64
}

#[inline]
pub fn unpack(k: u64) -> (u32, u32) {
    (u32::MAX - (k >> 32) as u32, k as u32)
}

/// Insert into a sorted bounded array of at most K keys (smaller = better); a full array discards worse keys.
#[inline]
fn bounded_insert(a: &mut [u64; K], n: &mut u8, key: u64) {
    let len = *n as usize;
    if len == K && key >= a[K - 1] {
        return;
    }
    let i = a[..len].partition_point(|&x| x < key);
    let end = if len == K { K - 1 } else { len };
    a.copy_within(i..end, i + 1);
    a[i] = key;
    if len < K {
        *n += 1;
    }
}

impl FastSum {
    pub fn to_range_sum(&self) -> RangeSum {
        RangeSum {
            lower: self.lower[..self.nl as usize]
                .iter()
                .map(|&k| unpack(k))
                .collect(),
            upper: self.upper[..self.nu as usize]
                .iter()
                .map(|&k| unpack(k))
                .collect(),
            s: self.s,
            obs: self.obs,
            triples: self.triples,
            multi: self.multi,
            second_max: self.second_max,
        }
    }
    #[inline]
    fn lower_score(&self, rank: usize) -> u32 {
        if rank <= self.nl as usize {
            unpack(self.lower[rank - 1]).0
        } else {
            0
        }
    }
    #[inline]
    fn upper_score(&self, rank: usize) -> u32 {
        if rank <= self.nu as usize {
            unpack(self.upper[rank - 1]).0
        } else {
            0
        }
    }
}

/// One streaming pass over a range's (doc, term, weighted impact) rows sorted by (doc, term): the same summary as
/// [`range_summary`] (validated: a (doc, term) pair at most once, every impact > 0, docs inside the range).
pub fn summary_fast(
    first: u32,
    stop: u32,
    caps: &[u32],
    rows: &[(u32, u32, u32)],
) -> anyhow::Result<FastSum> {
    anyhow::ensure!(first < stop, "geometry");
    let s64: u64 = caps.iter().map(|&c| c as u64).sum();
    let s = u32::try_from(s64).map_err(|_| anyhow::anyhow!("cap sum overflow"))?;
    let mut out = FastSum {
        s,
        ..Default::default()
    };
    let mut unseen = 0usize;
    let mut next_free = first; // the smallest ID not yet scanned for unused-ID emission
    let emit_gap = |out: &mut FastSum, upto: u32, unseen: &mut usize, next_free: &mut u32| {
        while *unseen < K && *next_free < upto {
            bounded_insert(&mut out.upper, &mut out.nu, pack(s, *next_free));
            *unseen += 1;
            *next_free += 1;
        }
        *next_free = (*next_free).max(upto);
    };
    let mut i = 0;
    while i < rows.len() {
        let d = rows[i].0;
        anyhow::ensure!(d >= first && d < stop, "doc outside range");
        if s > 0 {
            emit_gap(&mut out, d, &mut unseen, &mut next_free);
        }
        next_free = next_free.max(d + 1);
        let (mut lo, mut covered, mut terms) = (0u64, 0u64, 0u32);
        let (mut top1, mut top2) = (0u32, 0u32);
        let mut last_t: Option<u32> = None;
        while i < rows.len() && rows[i].0 == d {
            let (_, t, x) = rows[i];
            anyhow::ensure!(x > 0, "nonpositive observation");
            anyhow::ensure!(last_t != Some(t), "a posting counted twice");
            anyhow::ensure!((t as usize) < caps.len(), "term index");
            last_t = Some(t);
            lo += x as u64;
            covered += caps[t as usize] as u64;
            terms += 1;
            if x >= top1 {
                top2 = top1;
                top1 = x;
            } else if x > top2 {
                top2 = x;
            }
            i += 1;
        }
        out.obs += 1;
        out.triples += terms;
        if terms >= 2 {
            out.multi += 1;
            out.second_max = out.second_max.max(top2);
        }
        let hi = lo + s64 - covered;
        let lo32 = u32::try_from(lo).map_err(|_| anyhow::anyhow!("score overflow"))?;
        let hi32 = u32::try_from(hi).map_err(|_| anyhow::anyhow!("score overflow"))?;
        if lo32 > 0 {
            bounded_insert(&mut out.lower, &mut out.nl, pack(lo32, d));
        }
        if hi32 > 0 {
            bounded_insert(&mut out.upper, &mut out.nu, pack(hi32, d));
        }
    }
    if s > 0 {
        emit_gap(&mut out, stop, &mut unseen, &mut next_free);
    }
    Ok(out)
}

/// The interval counts of [`interval_counts`] from fixed summaries: the best 32 keys of each side are built once from
/// the per-range heads; a range that owns none of the first 16 reuses them as its outside competitors.
pub fn counts_fast(rows: &[FastSum]) -> Vec<Counts> {
    use std::cmp::Reverse;
    use std::collections::BinaryHeap;
    let nr = rows.len();
    let best32 = |upper: bool| -> Vec<(u64, usize)> {
        let mut h: BinaryHeap<Reverse<(u64, usize, usize)>> = BinaryHeap::with_capacity(nr);
        for (r, x) in rows.iter().enumerate() {
            let (a, n) = if upper {
                (&x.upper, x.nu)
            } else {
                (&x.lower, x.nl)
            };
            if n > 0 {
                h.push(Reverse((a[0], r, 0)));
            }
        }
        let mut out = Vec::with_capacity(2 * K);
        while out.len() < 2 * K {
            let Some(Reverse((k, r, i))) = h.pop() else {
                break;
            };
            out.push((k, r));
            let x = &rows[r];
            let (a, n) = if upper {
                (&x.upper, x.nu)
            } else {
                (&x.lower, x.nl)
            };
            if i + 1 < n as usize {
                h.push(Reverse((a[i + 1], r, i + 1)));
            }
        }
        out
    };
    let (gl, gu) = (best32(false), best32(true));
    assert!(nr <= 64, "more than 64 ranges");
    let mask = |g: &[(u64, usize)]| g.iter().take(K).fold(0u64, |m, &(_, r)| m | (1u64 << r));
    let (ml, mu) = (mask(&gl), mask(&gu));
    let mut out = Vec::with_capacity(nr);
    let mut buf = [0u64; K];
    for (r, x) in rows.iter().enumerate() {
        let side =
            |own: &[u64], g: &[(u64, usize)], m: u64, buf: &mut [u64; K]| -> ([u32; 3], [i64; 3]) {
                let mut no = 0usize;
                if m & (1u64 << r) == 0 {
                    // not among the owners of the first K: the common first K are its outside competitors
                    for &(k, _) in g.iter().take(K) {
                        buf[no] = k;
                        no += 1;
                    }
                } else {
                    for &(k, t) in g.iter() {
                        if t != r {
                            buf[no] = k;
                            no += 1;
                            if no == K {
                                break;
                            }
                        }
                    }
                }
                let out_keys = &buf[..no];
                let best = own.first().map_or(0, |&k| unpack(k).0) as i64;
                let mut c = [0u32; 3];
                let mut mg = [0i64; 3];
                for (j, &k) in KS.iter().enumerate() {
                    mg[j] = best - out_keys.get(k - 1).map_or(0, |&q| unpack(q).0) as i64;
                }
                if !own.is_empty() && !(no == K && own[0] > out_keys[K - 1]) {
                    // truncated two-way merge of the first K
                    let (mut a, mut b, mut taken, mut own_n) = (0usize, 0usize, 0usize, 0u32);
                    while taken < K && (a < own.len() || b < no) {
                        let take_own = b >= no || (a < own.len() && own[a] < out_keys[b]);
                        if take_own {
                            a += 1;
                            own_n += 1;
                        } else {
                            b += 1;
                        }
                        taken += 1;
                        for (j, &k) in KS.iter().enumerate() {
                            if taken == k {
                                c[j] = own_n;
                            }
                        }
                    }
                    for (j, &k) in KS.iter().enumerate() {
                        if taken < k {
                            c[j] = own_n;
                        }
                    }
                }
                (c, mg)
            };
        let (lc, mlg) = side(&x.lower[..x.nl as usize], &gu, mu, &mut buf);
        let (uc, mug) = side(&x.upper[..x.nu as usize], &gl, ml, &mut buf);
        out.push((lc, uc, mlg, mug));
    }
    out
}

/// The 41 features from a fixed summary (identical arithmetic to [`features41`]).
pub fn features41_fast(
    m11: &[f64; 11],
    pos: usize,
    nr: usize,
    b: usize,
    big_b: f64,
    x: &FastSum,
    c: &Counts,
) -> [f32; 41] {
    let mut v = [0f64; 41];
    v[..11].copy_from_slice(m11);
    v[11] = pos as f64 / (nr.saturating_sub(1)).max(1) as f64;
    v[12] = b as f64 / nr as f64;
    for (j, &k) in [1usize, 2, 4, 8, 16].iter().enumerate() {
        v[13 + j] = x.lower_score(k) as f64 / big_b;
        v[18 + j] = x.upper_score(k) as f64 / big_b;
    }
    v[23] = x.s as f64 / big_b;
    v[24] = (x.obs as f64).ln_1p();
    v[25] = (x.triples as f64).ln_1p();
    v[26] = (x.multi as f64).ln_1p();
    v[27] = x.second_max as f64 / big_b;
    v[28] = (1..=4)
        .map(|k| x.lower_score(k) as f64)
        .fold(0.0, |a, b| a + b)
        / (4.0 * big_b);
    for (i, &k) in KS.iter().enumerate() {
        v[29 + 4 * i] = c.0[i] as f64 / k as f64;
        v[30 + 4 * i] = c.1[i] as f64 / k as f64;
        v[31 + 4 * i] = c.2[i] as f64 / big_b;
        v[32 + 4 * i] = c.3[i] as f64 / big_b;
    }
    let mut out = [0f32; 41];
    for (o, x) in out.iter_mut().zip(v) {
        *o = x as f32;
    }
    out
}

/// Per-worker reusable buffers of the routing call: (rows, fast summaries, sidecar blocks).
type RouteScratch = (Vec<(u32, u32, u32)>, Vec<FastSum>, Vec<u8>);

thread_local! {
    static ROUTE_SCRATCH: std::cell::RefCell<RouteScratch> =
        const { std::cell::RefCell::new((Vec::new(), Vec::new(), Vec::new())) };
}

/// All-range extraction from the serving representation: `terms` as returned by `Index::e40_features` (stored lists
/// by table ordinal = sidecar ordinal; others decoded), then the I order of the eligible ranges, then the rest of
/// the original route. Falls back to the original route above 16 lists or 32,768 triples.
#[allow(clippy::too_many_arguments)]
pub fn route_from_sidecar(
    ndocs: u32,
    terms: &[ServingTerm],
    nranges: u32,
    ub: &[u32],
    mass: &[u64],
    route: &[u32],
    budget: u32,
    rt: &Router,
) -> anyhow::Result<(Routed, Vec<RangeSum>)> {
    let d = route_detail(
        ndocs,
        terms,
        nranges,
        ub,
        mass,
        route,
        budget,
        rt,
        RouteImpl::Reference,
        true,
    )?;
    Ok((d.routed, d.sums))
}

/// The routing call with a chosen implementation; `keep` returns summaries, counts and feature rows for checks.
#[allow(clippy::too_many_arguments)]
pub fn route_detail(
    ndocs: u32,
    terms: &[ServingTerm],
    nranges: u32,
    ub: &[u32],
    mass: &[u64],
    route: &[u32],
    budget: u32,
    rt: &Router,
    imp: RouteImpl,
    keep: bool,
) -> anyhow::Result<RouteDetail> {
    use std::sync::atomic::Ordering::Relaxed;
    ROUTER_CALLS.fetch_add(1, Relaxed);
    let mut out = RouteDetail {
        routed: Routed {
            route: route.to_vec(),
            ..Default::default()
        },
        ..Default::default()
    };
    if terms.is_empty() || ndocs == 0 {
        ROUTER_EMPTY.fetch_add(1, Relaxed);
        return Ok(out);
    }
    if terms.len() > MAX_LISTS {
        out.routed.fallback = 1;
        ROUTER_FALLBACK_LISTS.fetch_add(1, Relaxed);
        return Ok(out);
    }
    let rl = ndocs.div_ceil(nranges.max(1));
    let nr = ndocs.div_ceil(rl) as usize;
    anyhow::ensure!(
        ub.len() == nr && mass.len() == nr,
        "router inputs do not match the range count"
    );
    ROUTE_SCRATCH.with(|sc| -> anyhow::Result<RouteDetail> {
        let sc = &mut *sc.borrow_mut();
        let (rows, fsums, blocks) = (&mut sc.0, &mut sc.1, &mut sc.2);
        let blen = rt.reader_block_len();
        blocks.clear();
        let mut block_of = [usize::MAX; MAX_LISTS];
        let mut buf = Vec::new();
        for (t, (_, pos, _)) in terms.iter().enumerate() {
            if let Some(i) = pos {
                block_of[t] = blocks.len() / blen.max(1);
                let b = rt.reader.block(*i, &mut buf)?;
                blocks.extend_from_slice(b);
            }
        }
        let mut cur = [0usize; MAX_LISTS];
        let mut caps = [0u32; MAX_LISTS];
        let mut sums: Vec<RangeSum> = Vec::new();
        fsums.clear();
        for r in 0..nr {
            let (lo, hi) = (r as u32 * rl, ((r as u32 + 1) * rl).min(ndocs));
            rows.clear();
            for (t, (w, _, dec)) in terms.iter().enumerate() {
                caps[t] = 0;
                if block_of[t] != usize::MAX {
                    let base = block_of[t] * blen;
                    let p =
                        &blocks[base + r * crate::e40::RECORD..base + (r + 1) * crate::e40::RECORD];
                    for k in 0..4 {
                        let x = u32::from_le_bytes(p[4 * k..4 * k + 4].try_into().unwrap());
                        let (o, imp_) = (x >> 8, x & 0xff);
                        if imp_ > 0 {
                            rows.push((lo + o, t as u32, imp_ * w));
                        }
                    }
                    caps[t] = p[16] as u32 * w;
                } else if let Some((d, x)) = dec {
                    let a = cur[t];
                    let e = a + d[a..].partition_point(|&v| v < hi);
                    for j in a..e {
                        if x[j] > 0 {
                            rows.push((d[j], t as u32, x[j] * w));
                        }
                    }
                    cur[t] = e;
                }
            }
            out.routed.triples += rows.len();
            if out.routed.triples > MAX_TRIPLES {
                out.routed.fallback = 2;
                ROUTER_FALLBACK_TRIPLES.fetch_add(1, Relaxed);
                out.sums.clear();
                return Ok(std::mem::take(&mut out));
            }
            rows.sort_unstable();
            match imp {
                RouteImpl::Reference => {
                    sums.push(range_summary_rows(lo, hi, &caps[..terms.len()], rows))
                }
                RouteImpl::Fast => fsums.push(summary_fast(lo, hi, &caps[..terms.len()], rows)?),
            }
        }
        let counts = match imp {
            RouteImpl::Reference => interval_counts(&sums),
            RouteImpl::Fast => counts_fast(fsums),
        };
        let m11 = router_features(ub, mass);
        let b = crate::query::frozen_domain(ub, route, budget).len();
        let big_b = ub.iter().copied().max().unwrap_or(0).max(1) as f64;
        let mut posn = [usize::MAX; 64];
        anyhow::ensure!(nr <= 64, "more than 64 ranges");
        for (p, &r) in route.iter().enumerate() {
            if (r as usize) < nr {
                posn[r as usize] = p;
            }
        }
        let mut scored: Vec<(f64, usize, u32)> = Vec::with_capacity(nr);
        for r in 0..nr {
            if ub[r] == 0 {
                continue;
            }
            anyhow::ensure!(posn[r] != usize::MAX, "route is not a permutation");
            let f = match imp {
                RouteImpl::Reference => {
                    features41(&m11[r], posn[r], nr, b, big_b, &sums[r], &counts[r])
                }
                RouteImpl::Fast => {
                    features41_fast(&m11[r], posn[r], nr, b, big_b, &fsums[r], &counts[r])
                }
            };
            let sc = rt.forest.predict(&f);
            if keep {
                out.rows.push((r as u32, f, sc));
            }
            scored.push((sc, posn[r], r as u32));
        }
        scored.sort_by(|a, b| {
            b.0.partial_cmp(&a.0)
                .unwrap()
                .then(a.1.cmp(&b.1))
                .then(a.2.cmp(&b.2))
        });
        let mut seen = 0u64;
        let mut head: Vec<u32> = Vec::with_capacity(route.len());
        for x in &scored {
            seen |= 1u64 << x.2;
            head.push(x.2);
        }
        head.extend(
            route
                .iter()
                .copied()
                .filter(|&r| (r as usize) >= nr || seen & (1u64 << r) == 0),
        );
        out.routed.route = head;
        if keep {
            out.sums = match imp {
                RouteImpl::Reference => sums,
                RouteImpl::Fast => fsums.iter().map(|x| x.to_range_sum()).collect(),
            };
            out.counts = counts;
        }
        Ok(out)
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    struct Rng(u64);
    impl Rng {
        fn next(&mut self, m: u64) -> u64 {
            self.0 ^= self.0 << 13;
            self.0 ^= self.0 >> 7;
            self.0 ^= self.0 << 17;
            self.0 % m
        }
    }

    #[test]
    fn fallback_thresholds() {
        assert_eq!(fallback_code(16, 32_768), 0);
        assert_eq!(fallback_code(17, 0), 1);
        assert_eq!(fallback_code(16, 32_769), 2);
        assert_eq!(fallback_code(0, 0), 0);
    }

    #[test]
    fn summary_matches_reference_cases() {
        let s = range_summary(7, 10, &[4, 2], &[(7, vec![(0, 8)]), (9, vec![(1, 9)])]);
        assert_eq!(s.lower, vec![(9, 9), (8, 7)]);
        assert_eq!(s.upper, vec![(13, 9), (10, 7), (6, 8)]);
        let s = range_summary(5, 6, &[3], &[(5, vec![(0, 7)])]);
        assert_eq!(
            (s.lower.clone(), s.upper.clone()),
            (vec![(7, 5)], vec![(7, 5)])
        );
        let s = range_summary(5, 6, &[0], &[]);
        assert!(s.lower.is_empty() && s.upper.is_empty());
    }

    #[test]
    fn counts_enclose_every_exact_choice() {
        // three ranges of two docs; per doc an interval [a, b]; sampled exact scores inside every interval
        let mut g = Rng(4801);
        for _ in 0..2000 {
            let iv: Vec<(u32, u32)> = (0..6)
                .map(|_| {
                    let (a, b) = (g.next(5) as u32, g.next(5) as u32);
                    (a.min(b), a.max(b))
                })
                .collect();
            let rows: Vec<RangeSum> = (0..3)
                .map(|r| {
                    let mut lo: Vec<(u32, u32)> = (0..2)
                        .map(|j| (iv[2 * r + j].0, (2 * r + j) as u32))
                        .filter(|x| x.0 > 0)
                        .collect();
                    let mut hi: Vec<(u32, u32)> = (0..2)
                        .map(|j| (iv[2 * r + j].1, (2 * r + j) as u32))
                        .filter(|x| x.0 > 0)
                        .collect();
                    key_sort(&mut lo);
                    key_sort(&mut hi);
                    RangeSum {
                        lower: lo,
                        upper: hi,
                        ..Default::default()
                    }
                })
                .collect();
            let c = interval_counts(&rows);
            for _ in 0..20 {
                let mut exact: Vec<(u32, u32, usize)> = (0..6)
                    .map(|d| {
                        let (a, b) = iv[d];
                        (a + g.next((b - a + 1) as u64) as u32, d as u32, d / 2)
                    })
                    .filter(|x| x.0 > 0)
                    .collect();
                exact.sort_unstable_by(|a, b| b.0.cmp(&a.0).then(a.1.cmp(&b.1)));
                for (r, cr) in c.iter().enumerate() {
                    for (i, &k) in KS.iter().enumerate() {
                        let z = exact.iter().take(k).filter(|x| x.2 == r).count() as u32;
                        assert!(
                            cr.0[i] <= z && z <= cr.1[i],
                            "{r} k{k}: {} {z} {}",
                            cr.0[i],
                            cr.1[i]
                        );
                    }
                }
            }
        }
    }

    #[test]
    fn two_k_shortcut_with_a_full_range() {
        let full: Vec<(u32, u32)> = (0..16).map(|d| (10, d)).collect();
        let rows = vec![
            RangeSum {
                lower: full.clone(),
                upper: full,
                ..Default::default()
            },
            RangeSum {
                lower: vec![(9, 16)],
                upper: vec![(9, 16)],
                ..Default::default()
            },
        ];
        let c = interval_counts(&rows);
        assert_eq!((c[0].0, c[0].1), ([1, 4, 16], [1, 4, 16]));
        assert_eq!((c[1].0, c[1].1), ([0, 0, 0], [0, 0, 0]));
    }

    #[test]
    fn unused_ids_skip_observed_and_stop_at_range_end() {
        let s = range_summary(0, 20, &[5], &[(0, vec![(0, 9)]), (2, vec![(0, 6)])]);
        let unseen: Vec<u32> = s.upper.iter().filter(|x| x.0 == 5).map(|x| x.1).collect();
        assert_eq!(unseen.len(), 14); // 16 unseen candidates, two places taken by the observed docs
        assert_eq!(&unseen[..3], &[1, 3, 4]);
        let s = range_summary(18, 20, &[5], &[]);
        assert_eq!(s.upper, vec![(5, 18), (5, 19)]);
    }

    #[test]
    fn fast_summary_equals_reference_on_random_ranges() {
        let mut g = Rng(53002);
        for case in 0..10_000u64 {
            let nterms = 1 + g.next(6) as usize;
            let first = g.next(50) as u32;
            let len = 1 + g.next(if case % 7 == 0 { 3 } else { 60 }) as u32;
            let stop = first + len;
            let caps: Vec<u32> = (0..nterms)
                .map(|_| if g.next(3) == 0 { 0 } else { g.next(9) as u32 })
                .collect();
            let mut rows: Vec<(u32, u32, u32)> = Vec::new();
            for d in first..stop {
                for t in 0..nterms as u32 {
                    if g.next(4) == 0 {
                        // repeated maxima and equal contributions are common
                        rows.push((d, t, 1 + g.next(if case % 3 == 0 { 2 } else { 9 }) as u32));
                    }
                }
            }
            rows.sort_unstable();
            let reference = range_summary_rows(first, stop, &caps, &rows);
            let fast = summary_fast(first, stop, &caps, &rows)
                .unwrap()
                .to_range_sum();
            assert_eq!(fast, reference, "case {case}");
        }
    }

    #[test]
    fn fast_summary_rejects_duplicates_and_overflow() {
        assert!(summary_fast(0, 4, &[1, 1], &[(1, 0, 3), (1, 0, 3)]).is_err());
        assert!(summary_fast(0, 4, &[1], &[(5, 0, 3)]).is_err());
        assert!(summary_fast(0, 4, &[1], &[(1, 0, 0)]).is_err());
        assert!(summary_fast(0, 4, &[u32::MAX, 2], &[]).is_err());
        assert!(summary_fast(0, 4, &[0, 0], &[(1, 0, u32::MAX), (1, 1, 2)]).is_err());
        // last partial range: unused IDs stop at the exclusive end
        let f = summary_fast(18, 20, &[5], &[]).unwrap();
        assert_eq!(f.to_range_sum().upper, vec![(5, 18), (5, 19)]);
    }

    fn rand_sums(g: &mut Rng, nr: usize) -> Vec<RangeSum> {
        (0..nr)
            .map(|r| {
                let mut lo: Vec<(u32, u32)> = Vec::new();
                let mut hi: Vec<(u32, u32)> = Vec::new();
                for i in 0..g.next(25) {
                    let d = (100 * r as u64 + i) as u32;
                    let a = g.next(7) as u32;
                    let b = a + g.next(4) as u32;
                    if a > 0 {
                        lo.push((a, d));
                    }
                    if b > 0 {
                        hi.push((b, d));
                    }
                }
                key_sort(&mut lo);
                key_sort(&mut hi);
                lo.truncate(K);
                hi.truncate(K);
                RangeSum {
                    lower: lo,
                    upper: hi,
                    ..Default::default()
                }
            })
            .collect()
    }

    fn to_fast(x: &RangeSum) -> FastSum {
        let mut f = FastSum::default();
        for &(s, d) in &x.lower {
            f.lower[f.nl as usize] = pack(s, d);
            f.nl += 1;
        }
        for &(s, d) in &x.upper {
            f.upper[f.nu as usize] = pack(s, d);
            f.nu += 1;
        }
        f
    }

    #[test]
    fn fast_counts_equal_reference_counts() {
        let mut g = Rng(53001);
        for it in 0..2000 {
            let nr = if it % 100 == 0 {
                64
            } else {
                1 + g.next(9) as usize
            };
            let sums = rand_sums(&mut g, nr);
            let fast: Vec<FastSum> = sums.iter().map(to_fast).collect();
            assert_eq!(counts_fast(&fast), interval_counts(&sums), "iteration {it}");
        }
        // one range holding the 40 best keys of both sides, another with a single worse key
        let full: Vec<(u32, u32)> = (0..16).map(|d| (90, d)).collect();
        let sums = vec![
            RangeSum {
                lower: full.clone(),
                upper: full,
                ..Default::default()
            },
            RangeSum {
                lower: vec![(2, 40)],
                upper: vec![(3, 40)],
                ..Default::default()
            },
            RangeSum::default(),
        ];
        let fast: Vec<FastSum> = sums.iter().map(to_fast).collect();
        assert_eq!(counts_fast(&fast), interval_counts(&sums));
    }

    #[test]
    fn bounded_insert_keeps_the_best_sixteen_in_order() {
        let mut g = Rng(7);
        for _ in 0..500 {
            let mut a = [0u64; K];
            let mut n = 0u8;
            let mut all = Vec::new();
            for d in 0..(g.next(40) as u32) {
                let k = pack(g.next(5) as u32 + 1, d);
                all.push(k);
                bounded_insert(&mut a, &mut n, k);
            }
            all.sort_unstable();
            all.truncate(K);
            assert_eq!(&a[..n as usize], &all[..]);
        }
    }

    #[test]
    fn route_impl_parse_rejects_unknown() {
        assert_eq!("fast".parse::<RouteImpl>().unwrap(), RouteImpl::Fast);
        assert_eq!(
            "reference".parse::<RouteImpl>().unwrap(),
            RouteImpl::Reference
        );
        assert!("quick".parse::<RouteImpl>().is_err());
    }
}
