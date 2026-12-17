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
