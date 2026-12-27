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
    v[28] = x.lower.iter().take(4).map(|p| p.0 as f64).sum::<f64>() / (4.0 * big_b);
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
}

/// What the router did for one request.
#[derive(Clone, Debug, Default)]
pub struct Routed {
    pub route: Vec<u32>,
    pub fallback: u8,
    pub triples: usize,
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
    let mut out = Routed {
        route: route.to_vec(),
        ..Default::default()
    };
    if terms.is_empty() || ndocs == 0 {
        return Ok((out, Vec::new()));
    }
    if terms.len() > MAX_LISTS {
        out.fallback = 1;
        return Ok((out, Vec::new()));
    }
    let rl = ndocs.div_ceil(nranges.max(1));
    let nr = ndocs.div_ceil(rl) as usize;
    anyhow::ensure!(
        ub.len() == nr && mass.len() == nr,
        "router inputs do not match the range count"
    );
    let mut buf = Vec::new();
    let mut blocks: Vec<Option<Vec<u8>>> = Vec::with_capacity(terms.len());
    for (_, pos, _) in terms {
        blocks.push(match pos {
            Some(i) => Some(rt.reader.block(*i, &mut buf)?.to_vec()),
            None => None,
        });
    }
    let mut cur = vec![0usize; terms.len()];
    let mut rows: Vec<(u32, u32, u32)> = Vec::new();
    let mut caps = vec![0u32; terms.len()];
    let mut sums = Vec::with_capacity(nr);
    for r in 0..nr {
        let (lo, hi) = (r as u32 * rl, ((r as u32 + 1) * rl).min(ndocs));
        rows.clear();
        for (t, (w, _, dec)) in terms.iter().enumerate() {
            caps[t] = 0;
            if let Some(b) = &blocks[t] {
                let p = &b[r * crate::e40::RECORD..(r + 1) * crate::e40::RECORD];
                for k in 0..4 {
                    let x = u32::from_le_bytes(p[4 * k..4 * k + 4].try_into().unwrap());
                    let (o, imp) = (x >> 8, x & 0xff);
                    if imp > 0 {
                        rows.push((lo + o, t as u32, imp * w));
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
        out.triples += rows.len();
        if out.triples > MAX_TRIPLES {
            out.fallback = 2;
            return Ok((out, Vec::new()));
        }
        rows.sort_unstable();
        sums.push(range_summary_rows(lo, hi, &caps, &rows));
    }
    let counts = interval_counts(&sums);
    let m11 = router_features(ub, mass);
    let b = crate::query::frozen_domain(ub, route, budget).len();
    let big_b = ub.iter().copied().max().unwrap_or(0).max(1) as f64;
    let mut posn = vec![usize::MAX; nr];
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
        let f = features41(&m11[r], posn[r], nr, b, big_b, &sums[r], &counts[r]);
        scored.push((rt.forest.predict(&f), posn[r], r as u32));
    }
    scored.sort_by(|a, b| {
        b.0.partial_cmp(&a.0)
            .unwrap()
            .then(a.1.cmp(&b.1))
            .then(a.2.cmp(&b.2))
    });
    let head: Vec<u32> = scored.iter().map(|x| x.2).collect();
    let mut seen = vec![false; nr];
    for &r in &head {
        seen[r as usize] = true;
    }
    out.route = head
        .into_iter()
        .chain(
            route
                .iter()
                .copied()
                .filter(|&r| (r as usize) >= nr || !seen[r as usize]),
        )
        .collect();
    Ok((out, sums))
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
}
