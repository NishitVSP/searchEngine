//! End to end: build a random corpus, check posting lists against the corpus and check that
//! MaxScore and block-max MaxScore return exactly the exhaustive top-k.

use std::collections::BTreeSet;
use std::path::PathBuf;

use se::build::{build, BuildConfig};
use se::index::{Algo, Index};
use se::postings::{Cursor, END};

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    /// Roughly Zipfian word index in [0, n).
    fn zipf(&mut self, n: u64) -> u64 {
        let u = (self.next() % 1_000_000) as f64 / 1_000_000.0;
        ((n as f64).powf(u) - 1.0) as u64 % n
    }
}

fn tmp(name: &str) -> PathBuf {
    let p = std::env::temp_dir().join(format!("se-test-{name}-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&p);
    p
}

fn corpus(docs: usize, seed: u64) -> Vec<Vec<String>> {
    let mut r = Rng(seed);
    (0..docs)
        .map(|_| {
            let len = 1 + (r.next() % 60) as usize;
            (0..len).map(|_| format!("w{}", r.zipf(400))).collect()
        })
        .collect()
}

fn build_index(name: &str, docs: &[Vec<String>], mem_mb: usize) -> (Index, PathBuf) {
    let out = tmp(name);
    let lines: Vec<std::io::Result<String>> = docs
        .iter()
        .enumerate()
        .map(|(i, words)| {
            let url = if i % 7 == 0 {
                format!("https://www.w{}.com/", i % 13)
            } else {
                String::new()
            };
            Ok(
                serde_json::json!({"id": 1000 + i, "text": words.join(" "), "url": url})
                    .to_string(),
            )
        })
        .collect();
    let mut cfg = BuildConfig::new(&out);
    cfg.threads = 4;
    cfg.chunk_docs = 64;
    cfg.mem_mb = mem_mb;
    cfg.quiet = true;
    build(&cfg, lines.into_iter()).unwrap();
    (Index::open(&out).unwrap(), out)
}

#[test]
fn postings_match_corpus() {
    let docs = corpus(3000, 42);
    // mem_mb = 0 forces a spill after every batch, so the merge sees many runs.
    let (index, out) = build_index("postings", &docs, 0);
    assert!(index.meta.build.runs > 1);
    assert_eq!(index.meta.docs, 3000);
    assert_eq!(index.ext_id(0), 1000);
    assert_eq!(index.ext_id(2999), 3999);
    let mut r = Rng(9);
    for w in ["w0", "w1", "w5", "w50", "w399"] {
        let want: Vec<u32> = docs
            .iter()
            .enumerate()
            .filter(|(i, d)| {
                d.iter().any(|x| x == w) || (i % 7 == 0 && format!("w{}", i % 13) == w)
            })
            .map(|(i, _)| i as u32)
            .collect();
        let Some(list) = index.list(w) else {
            assert!(want.is_empty());
            continue;
        };
        let mut c = Cursor::new(list, 1);
        let mut got = Vec::new();
        while c.doc != END {
            got.push(c.doc);
            c.next();
        }
        assert_eq!(got, want, "term {w}");

        // next_geq lands on the first doc >= target.
        let mut c = Cursor::new(list, 1);
        let mut target = 0u32;
        while target < 3100 {
            c.next_geq(target);
            let expect = want.iter().copied().find(|&d| d >= target).unwrap_or(END);
            assert_eq!(c.doc, expect, "term {w} target {target}");
            target += 1 + (r.next() % 40) as u32;
        }
    }
    std::fs::remove_dir_all(out).unwrap();
}

#[test]
fn pruned_algorithms_are_exact() {
    let docs = corpus(5000, 7);
    let (index, out) = build_index("exact", &docs, 64);
    let mut r = Rng(3);
    for _ in 0..300 {
        let n = 1 + (r.next() % 6) as usize;
        let q: Vec<String> = (0..n).map(|_| format!("w{}", r.zipf(400))).collect();
        let q = q.join(" ");
        for k in [1, 10, 100] {
            let (ex, _) = index.search(&q, k, Algo::Exhaustive);
            let (ms, _) = index.search(&q, k, Algo::MaxScore);
            let (bmm, st) = index.search(&q, k, Algo::BlockMaxScore);
            assert_eq!(ms, ex, "maxscore, query {q:?} k {k}");
            assert_eq!(bmm, ex, "bmm, query {q:?} k {k}");
            assert!(st.evaluated <= st.postings);
        }
    }
    std::fs::remove_dir_all(out).unwrap();
}

/// Hits as (external id, score) sorted, so indexes with different doc orders compare equal.
fn ext_hits(index: &Index, hits: &[se::query::Hit]) -> Vec<(u64, u32)> {
    let mut v: Vec<(u64, u32)> = hits
        .iter()
        .map(|h| (index.ext_id(h.doc), h.score))
        .collect();
    v.sort();
    v
}

fn scores(hits: &[se::query::Hit]) -> Vec<u32> {
    hits.iter().map(|h| h.score).collect()
}

#[test]
fn rewrites_preserve_results() {
    use se::format::DocCodec;
    use se::rewrite::{rewrite, BpConfig, OrderStep, RewriteConfig};
    let docs = corpus(4000, 11);
    let (src, src_dir) = build_index("rw-src", &docs, 64);
    let variants = [
        (
            "rw-random-ef",
            vec![OrderStep::Random { seed: 5 }],
            DocCodec::EliasFano,
        ),
        (
            "rw-bp",
            vec![OrderStep::Bisection(BpConfig {
                leaf: 8,
                ..BpConfig::default()
            })],
            DocCodec::Bp128,
        ),
        (
            "rw-bp-hybrid",
            vec![OrderStep::Bisection(BpConfig {
                leaf: 8,
                ..BpConfig::default()
            })],
            DocCodec::Hybrid,
        ),
        (
            "rw-bp-chunked-ef",
            vec![
                OrderStep::Random { seed: 9 },
                OrderStep::Bisection(BpConfig {
                    leaf: 8,
                    chunk: 1500,
                    ..BpConfig::default()
                }),
            ],
            DocCodec::EliasFano,
        ),
    ];
    for (name, order, codec) in variants {
        let out = tmp(name);
        let cfg = RewriteConfig {
            out: out.clone(),
            order,
            prune_mass: None,
            impact_bits: None,
            codec,
            estimate_interpolative: true,
        };
        let meta = rewrite(&src_dir, &cfg).unwrap();
        assert_eq!(meta.postings, src.meta.postings, "{name}");
        let dst = Index::open(&out).unwrap();
        // every doc keeps its external id, and origin maps back to the source doc
        for d in 0..dst.meta.docs {
            assert_eq!(dst.ext_id(d), src.ext_id(dst.origin(d)), "{name}");
        }
        let mut r = Rng(17);
        for _ in 0..150 {
            let n = 1 + (r.next() % 5) as usize;
            let q: Vec<String> = (0..n).map(|_| format!("w{}", r.zipf(400))).collect();
            let q = q.join(" ");
            // all matches (more than the 4000 docs), so ties at a cut-off cannot differ
            let (a, _) = src.search(&q, 10_000, Algo::Exhaustive);
            let (b, _) = dst.search(&q, 10_000, Algo::Exhaustive);
            assert_eq!(ext_hits(&src, &a), ext_hits(&dst, &b), "{name} {q:?}");
            let (c, _) = dst.search(&q, 10, Algo::BlockMaxScore);
            let (e, _) = dst.search(&q, 10, Algo::Exhaustive);
            assert_eq!(c, e, "{name} bmm {q:?}");
        }
        std::fs::remove_dir_all(out).unwrap();
    }
    std::fs::remove_dir_all(src_dir).unwrap();
}

#[test]
fn anytime_without_budget_is_safe() {
    let docs = corpus(5000, 23);
    let (index, out) = build_index("anytime", &docs, 64);
    let mut r = Rng(29);
    for _ in 0..200 {
        let n = 1 + (r.next() % 6) as usize;
        let q: Vec<String> = (0..n).map(|_| format!("w{}", r.zipf(400))).collect();
        let q = q.join(" ");
        for (k, ranges) in [(1, 7), (10, 16), (10, 64), (100, 32)] {
            let (ex, _) = index.search(&q, k, Algo::Exhaustive);
            let (at, st) = index.search_anytime(&q, k, ranges, 0);
            assert_eq!(
                scores(&at),
                scores(&ex),
                "query {q:?} k {k} ranges {ranges}"
            );
            assert!(!st.budget_hit);
            // a budget only ever lowers or keeps each rank's score
            let (b, _) = index.search_anytime(&q, k, ranges, 2);
            assert!(b.iter().zip(&ex).all(|(x, y)| x.score <= y.score));
        }
    }
    std::fs::remove_dir_all(out).unwrap();
}

#[test]
fn pruning_keeps_the_heaviest_postings() {
    use se::rewrite::{rewrite, RewriteConfig};
    let docs = corpus(2000, 31);
    let (src, src_dir) = build_index("prune-src", &docs, 64);
    let out = tmp("prune-90");
    let cfg = RewriteConfig {
        out: out.clone(),
        order: vec![],
        prune_mass: Some(0.9),
        impact_bits: None,
        codec: Default::default(),
        estimate_interpolative: false,
    };
    let meta = rewrite(&src_dir, &cfg).unwrap();
    assert!(meta.postings < src.meta.postings);
    assert!(meta.postings as f64 > 0.3 * src.meta.postings as f64);
    // pruned postings only ever lower scores
    let dst = Index::open(&out).unwrap();
    let (a, _) = src.search("w3 w17", 50, Algo::Exhaustive);
    let (b, _) = dst.search("w3 w17", 50, Algo::Exhaustive);
    assert!(b.len() <= a.len());
    std::fs::remove_dir_all(out).unwrap();
    std::fs::remove_dir_all(src_dir).unwrap();
}

#[test]
fn bm25_prefers_rare_terms_and_url_matches() {
    let docs: Vec<Vec<String>> = vec![
        "common common common rare"
            .split(' ')
            .map(String::from)
            .collect(),
        "common filler filler filler"
            .split(' ')
            .map(String::from)
            .collect(),
        "filler filler".split(' ').map(String::from).collect(),
    ];
    let mut docs = docs;
    for _ in 0..50 {
        docs.push(vec!["common".into(), "filler".into()]);
    }
    let (index, out) = build_index("bm25", &docs, 64);
    let (hits, _) = index.search("rare common", 3, Algo::Exhaustive);
    assert_eq!(hits[0].doc, 0);
    // doc 0 has url w0.com: a query for "w0" finds it through the url field only
    let (hits, _) = index.search("w0", 10, Algo::BlockMaxScore);
    let found: BTreeSet<u32> = hits.iter().map(|h| h.doc).collect();
    assert!(found.contains(&0));
    std::fs::remove_dir_all(out).unwrap();
}
