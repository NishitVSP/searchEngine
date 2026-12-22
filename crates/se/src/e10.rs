//! E10 stage 0 tooling (E10.md, E10-ADDENDUM.md): exact candidate pools for matched substitution,
//! computed by full decoding, with no cells or bounds, as the reference for later stages.
//!
//! - [`analyze_query`]: a query's analyzed stems in first-seen order, with counts, collection df and the
//!   byte spans of every original token that produced each stem (for deletion variants).
//! - [`analyze_word`]: one vocabulary string's single stem (if it analyzes to exactly one) and its df.
//! - [`pools`]: for a proposal (stems with weights, the literal t, the alternate x), the literal pool P (top k
//!   of S) and the alternative pool A (top k of valid V) of E10 B3. P and A are each ordered by score,
//!   then lower internal doc id. Weighted integer impacts. Local idf `ln((N+1)/(df+0.5))` sets the x-to-t LUT.

use std::collections::HashMap;

use serde::Serialize;

use crate::index::Index;

#[derive(Serialize)]
pub struct QueryStem {
    pub stem: String,
    pub count: u32,
    pub df: u32,
    pub spans: Vec<(usize, usize)>,
}

/// Stems of `q` (index analyzer), first-seen order.
pub fn analyze_query(index: &Index, q: &str) -> Vec<QueryStem> {
    let mut v: Vec<QueryStem> = Vec::new();
    index
        .analyzer()
        .terms_with_spans(q, |t, s, e| match v.iter_mut().find(|x| x.stem == t) {
            Some(x) => {
                x.count += 1;
                x.spans.push((s, e));
            }
            None => v.push(QueryStem {
                stem: t.to_owned(),
                count: 1,
                df: index.list(t).map_or(0, |l| l.df),
                spans: vec![(s, e)],
            }),
        });
    v
}

/// The single stem a vocabulary string analyzes to (None for stopwords or several tokens) and its df.
pub fn analyze_word(index: &Index, w: &str) -> Option<(String, u32)> {
    let terms = index.analyzer().term_list(w);
    if terms.len() != 1 {
        return None;
    }
    let df = index.list(&terms[0]).map_or(0, |l| l.df);
    Some((terms[0].clone(), df))
}

#[derive(Clone, Debug, Serialize)]
pub struct PoolEntry {
    pub ext: u64,
    pub doc: u32,
    pub score: u64,
    pub mask: u32,
    pub has_t: bool,
    pub has_x: bool,
}

fn idf(n: u32, df: u32) -> f64 {
    ((n as f64 + 1.0) / (df as f64 + 0.5)).ln()
}

/// E10 B3's monotone LUT: x impact in t units, f(0)=0, f(i)=clamp(floor(i*I_t/I_x+0.5),1,255).
pub fn lut(n: u32, df_t: u32, df_x: u32) -> [u32; 256] {
    let ratio = idf(n, df_t) / idf(n, df_x);
    let mut f = [0u32; 256];
    for (i, v) in f.iter_mut().enumerate().skip(1) {
        *v = ((i as f64 * ratio + 0.5).floor() as i64).clamp(1, 255) as u32;
    }
    f
}

fn top_k(mut v: Vec<PoolEntry>, k: usize) -> Vec<PoolEntry> {
    v.sort_by(|a, b| b.score.cmp(&a.score).then(a.doc.cmp(&b.doc)));
    v.truncate(k);
    v
}

/// P and A for one query. `stems`/`weights` in query order; `t` indexes the literal among them; `x` is
/// the alternate stem (None: disabled, P is ordinary BM25 over all stems and A is empty).
pub fn pools(
    index: &Index,
    stems: &[String],
    weights: &[u32],
    t: Option<usize>,
    x: Option<&str>,
    k: usize,
) -> (Vec<PoolEntry>, Vec<PoolEntry>) {
    let n = index.meta.docs;
    // per touched doc: R (anchors), i_t, mask, i_x
    #[derive(Default, Clone, Copy)]
    struct Acc {
        r: u64,
        it: u32,
        ix: u32,
        mask: u32,
    }
    let mut acc: HashMap<u32, Acc> = HashMap::new();
    let mut anchor_bit = 0u32;
    for (j, (s, &w)) in stems.iter().zip(weights).enumerate() {
        let is_t = t == Some(j);
        let Some(l) = index.list(s) else {
            if !is_t {
                anchor_bit += 1;
            }
            continue;
        };
        let (docs, imps) = l.decode_all();
        for (&d, &i) in docs.iter().zip(&imps) {
            let a = acc.entry(d).or_default();
            if is_t {
                a.it = i;
            } else {
                a.r += w as u64 * i as u64;
                if anchor_bit < 32 {
                    a.mask |= 1 << anchor_bit;
                }
            }
        }
        if !is_t {
            anchor_bit += 1;
        }
    }
    let wt = t.map_or(0, |j| weights[j]) as u64;
    let mut a_pool = Vec::new();
    if let (Some(tj), Some(xs)) = (t, x) {
        if let Some(lx) = index.list(xs) {
            let df_t = index.list(&stems[tj]).map_or(0, |l| l.df);
            let f = lut(n, df_t, lx.df);
            let (docs, imps) = lx.decode_all();
            for (&d, &i) in docs.iter().zip(&imps) {
                let e = acc.entry(d).or_default();
                e.ix = i;
                if e.r > 0 && e.it == 0 && i > 0 {
                    a_pool.push(PoolEntry {
                        ext: index.ext_id(d),
                        doc: d,
                        score: e.r + wt * f[i.min(255) as usize] as u64,
                        mask: e.mask,
                        has_t: false,
                        has_x: true,
                    });
                }
            }
        }
    }
    let p: Vec<PoolEntry> = acc
        .iter()
        .filter_map(|(&d, a)| {
            let s = a.r + wt * a.it as u64;
            (s > 0).then(|| PoolEntry {
                ext: index.ext_id(d),
                doc: d,
                score: s,
                mask: a.mask,
                has_t: a.it > 0,
                has_x: a.ix > 0,
            })
        })
        .collect();
    (top_k(p, k), top_k(a_pool, k))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn lut_is_monotone_and_saturates() {
        let f = lut(1_000_000, 1_000, 10_000);
        assert_eq!(f[0], 0);
        assert!(f.windows(2).all(|w| w[0] <= w[1]));
        assert!(f[1..].iter().all(|&v| (1..=255).contains(&v)));
        let g = lut(1_000_000, 10, 100_000); // rare t, common x: x impacts scaled up and capped
        assert_eq!(g[255], 255);
    }
}
