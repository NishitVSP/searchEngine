//! E39 (26A): the reduced two-wave lexical neighbour pilot and its construction accounting.
//!
//! A seed's neighbours come from its own text, independent of the query: the analyzed terms of its first 240 raw tokens,
//! the five highest by (1 + ln tf) x ln((N + 1) / (df + 1)) on the seed's own shard (df < 2 ignored, ties by term
//! bytes), queried as a weight-1 lexical query (exact block-max top k).

use crate::index::Algo;
use crate::index::Index;

/// The first `max_tokens` raw tokens' analyzed terms with their counts, first-seen order.
pub fn prefix_terms(ix: &Index, text: &str, max_tokens: usize) -> Vec<(String, u32)> {
    let mut end = 0usize;
    let mut n = 0usize;
    crate::analysis::tokens(text, |_, _, e| {
        if n < max_tokens {
            end = e;
            n += 1;
        }
    });
    let mut v: Vec<(String, u32)> = Vec::new();
    ix.analyzer()
        .terms(&text[..end], |t| match v.iter_mut().find(|(x, _)| x == t) {
            Some(e) => e.1 += 1,
            None => v.push((t.to_owned(), 1)),
        });
    v
}

/// The five selected terms (weight 1 each) and their weights (1 + ln tf) x ln((N+1)/(df+1)).
pub fn select_terms(ix: &Index, tf: &[(String, u32)], want: usize) -> Vec<(String, f64)> {
    let n = ix.meta.docs as f64;
    let mut c: Vec<(String, f64)> = tf
        .iter()
        .filter_map(|(t, f)| {
            let df = ix.list(t).map(|l| l.df).unwrap_or(0);
            (df >= 2).then(|| {
                (
                    t.clone(),
                    (1.0 + (*f as f64).ln()) * ((n + 1.0) / (df as f64 + 1.0)).ln(),
                )
            })
        })
        .collect();
    c.sort_by(|a, b| b.1.total_cmp(&a.1).then(a.0.as_bytes().cmp(b.0.as_bytes())));
    c.truncate(want);
    c
}

/// Top-k lexical neighbours as (external id, score, internal doc).
pub fn neighbours(ix: &Index, terms: &[String], k: usize) -> Vec<(u64, u32, u32)> {
    let q: Vec<(String, u32)> = terms.iter().map(|t| (t.clone(), 1)).collect();
    let (hits, _) = ix.search_terms(&q, k, Algo::BlockMaxScore);
    hits.iter()
        .map(|h| (ix.ext_id(h.doc), h.score, h.doc))
        .collect()
}
