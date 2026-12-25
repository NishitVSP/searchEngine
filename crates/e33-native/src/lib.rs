//! E33 (25B §6, REGISTRY-25B.md): `python/e27_features.py::features` for one request in one call, so the frozen
//! selector's features need no Python loop. Same arithmetic in the same order: f64 intermediates, CPython 3.12's
//! compensated `sum()` (Neumaier) where the reference sums floats, one cast to f32 at the end. Rows `[from, n)` only.
//!
//! Inputs: the query's token ids (special ids 0, 100-103 removed here, as the reference does), the documents' tokens
//! flat with `n + 1` monotone boundaries (each document at most 192 tokens), the n BM25 scores in canonical order.

use std::collections::{HashMap, HashSet};

/// CPython 3.12 `sum()` over floats starting from the int 0: Neumaier compensation, the compensation added once at the
/// end when non-zero and finite.
fn py_sum(xs: impl Iterator<Item = f64>) -> f64 {
    let (mut f, mut c) = (0.0f64, 0.0f64);
    for x in xs {
        let t = f + x;
        if f.abs() >= x.abs() {
            c += (f - t) + x;
        } else {
            c += (x - t) + f;
        }
        f = t;
    }
    if c != 0.0 && c.is_finite() {
        f += c;
    }
    f
}

pub const NFEAT: usize = 22;
const SPECIAL: [u32; 5] = [0, 100, 101, 102, 103];

/// The 22 features of rows `[from, n)`, written row-major into `out` (`(n - from) * 22` f32). Errors: 1 bad pool, 2
/// bad boundaries, 3 output too small.
pub fn features(
    q: &[u32],
    toks: &[u32],
    bounds: &[u32],
    bm: &[f64],
    from: usize,
    out: &mut [f32],
) -> i32 {
    let n = bm.len();
    if n > 320 || bounds.len() != n + 1 {
        return 1;
    }
    if n == 0 {
        return 0;
    }
    if bounds[0] != 0
        || bounds.windows(2).any(|w| w[0] > w[1] || w[1] - w[0] > 192)
        || bounds[n] as usize != toks.len()
    {
        return 2;
    }
    if out.len() < n.saturating_sub(from) * NFEAT {
        return 3;
    }
    let qf: Vec<u32> = q.iter().copied().filter(|x| !SPECIAL.contains(x)).collect();
    let mut uq: Vec<u32> = qf.clone();
    uq.sort_unstable();
    uq.dedup();
    let slot: HashMap<u32, usize> = uq.iter().enumerate().map(|(i, &x)| (x, i)).collect();
    let pairs: HashSet<(u32, u32)> = qf.windows(2).map(|w| (w[0], w[1])).collect();
    let npairs = pairs.len();
    let sizes = uq.len().max(1) as f64;
    let doc = |i: usize| &toks[bounds[i] as usize..bounds[i + 1] as usize];
    // document frequency over the pool of each distinct query token
    let mut df = vec![0usize; uq.len()];
    let mut seen = vec![usize::MAX; uq.len()];
    for i in 0..n {
        for &x in doc(i) {
            if let Some(&s) = slot.get(&x) {
                if seen[s] != i {
                    seen[s] = i;
                    df[s] += 1;
                }
            }
        }
    }
    let nf = n as f64;
    let w: Vec<f64> = df
        .iter()
        .map(|&d| 1.0 + ((nf + 1.0) / (1.0 + d as f64)).ln())
        .collect();
    let total = {
        let t = py_sum(w.iter().copied()); // sorted(uq) order = slot order
        if t == 0.0 {
            1.0
        } else {
            t
        }
    };
    let scale = bm[0].max(1e-12);
    let mut freq: HashMap<u64, usize> = HashMap::new();
    for &b in bm {
        *freq.entry(b.to_bits()).or_default() += 1;
    }
    let mut hit: Vec<(usize, usize)> = Vec::with_capacity(192);
    let mut cnt = vec![0usize; uq.len()];
    let mut live = vec![0usize; uq.len()];
    for (row, ix) in (from..n).enumerate() {
        let d = doc(ix);
        let score = bm[ix];
        hit.clear();
        for (pos, &x) in d.iter().enumerate() {
            if let Some(&s) = slot.get(&x) {
                hit.push((pos, s));
            }
        }
        cnt.iter_mut().for_each(|c| *c = 0);
        for &(_, s) in &hit {
            cnt[s] += 1;
        }
        let distinct = cnt.iter().filter(|&&c| c > 0).count();
        let first = hit.first().map_or(193usize, |h| h.0);
        // tightest window covering every distinct matched piece (the reference's two pointers)
        let mut span = 193usize;
        live.iter_mut().for_each(|c| *c = 0);
        let (mut nlive, mut left) = (0usize, 0usize);
        for &(pos, s) in &hit {
            if live[s] == 0 {
                nlive += 1;
            }
            live[s] += 1;
            while nlive == distinct {
                let (start, z) = hit[left];
                span = span.min(pos - start + 1);
                live[z] -= 1;
                if live[z] == 0 {
                    nlive -= 1;
                }
                left += 1;
            }
        }
        let mut adjset: HashSet<(u32, u32)> = HashSet::new();
        if npairs > 0 {
            for p in d.windows(2) {
                let k = (p[0], p[1]);
                if pairs.contains(&k) {
                    adjset.insert(k);
                }
            }
        }
        let adj = adjset.len();
        let prev = bm[ix.saturating_sub(1)];
        let nxt = bm[(ix + 1).min(n - 1)];
        let xs: Vec<usize> = (0..uq.len()).filter(|&s| cnt[s] > 0).collect(); // sorted(c): slot order
        let mut head = vec![false; uq.len()];
        let mut tail = vec![false; uq.len()];
        for (pos, &x) in d.iter().enumerate() {
            if let Some(&s) = slot.get(&x) {
                if pos < 32 {
                    head[s] = true;
                }
                if pos >= 96 {
                    tail[s] = true;
                }
            }
        }
        let ld = d.len();
        let f = [
            (ix as f64 + 1.0) / 320.0,
            ((ix + 1) as f64).ln_1p(),
            nf / 320.0,
            qf.len() as f64 / 32.0,
            uq.len() as f64 / 32.0,
            score / scale,
            (prev - score) / scale,
            (score - nxt) / scale,
            freq[&score.to_bits()] as f64 / nf,
            (score - bm[159.min(n - 1)]) / scale,
            ld as f64 / 192.0,
            xs.len() as f64 / sizes,
            hit.len() as f64 / ld.max(1) as f64,
            (if xs.is_empty() {
                0.0
            } else {
                py_sum(xs.iter().map(|&s| w[s]))
            }) / total,
            (if xs.is_empty() {
                0.0
            } else {
                py_sum(xs.iter().map(|&s| w[s] * cnt[s].min(3) as f64))
            }) / (3.0 * total),
            xs.iter()
                .map(|&s| w[s])
                .fold(None, |m: Option<f64>, v| {
                    Some(m.map_or(v, |m| if v > m { v } else { m }))
                })
                .unwrap_or(0.0)
                / total,
            head.iter().filter(|&&b| b).count() as f64 / sizes,
            tail.iter().filter(|&&b| b).count() as f64 / sizes,
            first as f64 / 193.0,
            span as f64 / 193.0,
            xs.len() as f64 / span as f64,
            adj as f64 / npairs.max(1) as f64,
        ];
        for (k, v) in f.iter().enumerate() {
            out[row * NFEAT + k] = *v as f32;
        }
    }
    0
}

/// C ABI for ctypes: one call per request.
///
/// # Safety
/// All pointers must be valid for the given lengths; `out` must hold `(n - from) * 22` floats.
#[no_mangle]
pub unsafe extern "C" fn e33_features(
    q: *const u32,
    nq: usize,
    toks: *const u32,
    ntoks: usize,
    bounds: *const u32,
    bm: *const f64,
    n: usize,
    from: usize,
    out: *mut f32,
    nout: usize,
) -> i32 {
    let (q, toks) = (
        std::slice::from_raw_parts(q, nq),
        std::slice::from_raw_parts(toks, ntoks),
    );
    let bounds = std::slice::from_raw_parts(bounds, n + 1);
    let bm = std::slice::from_raw_parts(bm, n);
    let out = std::slice::from_raw_parts_mut(out, nout);
    features(q, toks, bounds, bm, from, out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn neumaier_matches_cpython() {
        // CPython 3.12: sum([1e100, 1.0, -1e100, 1.0]) == 2.0 (a plain left-to-right sum gives 1.0)
        assert_eq!(py_sum([1e100, 1.0, -1e100, 1.0].into_iter()), 2.0);
        assert_eq!(py_sum([0.1; 10].into_iter()), 1.0);
    }

    #[test]
    fn empty_and_tiny_pools() {
        let mut out = vec![0f32; 22 * 2];
        assert_eq!(features(&[101, 5, 102], &[], &[0], &[], 0, &mut out), 0);
        assert_eq!(
            features(
                &[5, 6],
                &[5, 7, 6, 5, 6],
                &[0, 3, 5],
                &[3.0, 2.0],
                0,
                &mut out
            ),
            0
        );
        assert_eq!(out[19], 3.0 / 193.0); // doc 0: tokens 5 7 6, both pieces, span 3
        assert_eq!(out[22 + 21], 1.0); // doc 1: the pair (5, 6) is adjacent
        assert_eq!(features(&[5], &[1; 193], &[0, 193], &[1.0], 0, &mut out), 2);
    }
}
