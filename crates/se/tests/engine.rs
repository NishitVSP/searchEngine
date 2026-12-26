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
fn pruning_thresholds_do_not_depend_on_the_range_size() {
    use se::rewrite::prune_thresholds;
    let docs = corpus(3000, 37);
    let (src, src_dir) = build_index("prune-ranges", &docs, 64);
    let whole = prune_thresholds(&src, 0.9, u64::MAX).unwrap();
    assert_eq!(whole.len(), docs.len());
    assert!(whole.iter().any(|&t| t > 0));
    for range in [1, 97, 5_000] {
        assert_eq!(
            prune_thresholds(&src, 0.9, range).unwrap(),
            whole,
            "range {range}"
        );
    }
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

/// A site's homepage must beat pages that repeat the site's name until BM25F saturates: the
/// separate `home` field scores outside that ceiling. Concatenation finds a two-word name.
#[test]
fn separate_home_field_finds_the_homepage() {
    let out = tmp("home");
    let mut lines = Vec::new();
    for i in 0..200u64 {
        let spam = "github ".repeat(20);
        lines.push(serde_json::json!({"id": i, "url": format!("https://spam{i}.example/github-github-login/"),
            "text": format!("{spam} sign in to github today"), "site": format!("spam{i}")}).to_string());
    }
    lines.push(serde_json::json!({"id": 900, "url": "https://github.com/", "text": "where the world builds software",
        "site": "github", "home": "github", "homet": "github"}).to_string());
    lines.push(serde_json::json!({"id": 901, "url": "https://www.homedepot.com/", "text": "tools and garden supplies",
        "site": "homedepot", "home": "homedepot homedepot", "homet": "homedepot homedepot"}).to_string());
    for i in 0..50u64 {
        lines.push(serde_json::json!({"id": 1000 + i, "url": format!("https://blog{i}.example/home-depot-coupons"),
            "text": "home depot coupons home depot deals home depot", "site": format!("blog{i}")}).to_string());
    }
    let mut cfg = BuildConfig::new(&out);
    cfg.threads = 2;
    cfg.quiet = true;
    cfg.fields = [
        "text:1:0.4",
        "url:10:0.75",
        "home:0.25:0:exact",
        "homet:0.25:0:sep",
    ]
    .iter()
    .map(|f| se::format::FieldSpec::parse(f).unwrap())
    .collect();
    build(&cfg, lines.into_iter().map(Ok)).unwrap();
    let mut index = Index::open(&out).unwrap();
    let top = |index: &Index, q: &str| {
        let (hits, _) = index.search(q, 1, Algo::BlockMaxScore);
        index.ext_id(hits[0].doc)
    };
    // the home fields off: some spam page scores at least as high as the homepage (saturation)
    index
        .opts
        .set(false, &["home=0".to_string(), "homet=0".to_string()])
        .unwrap();
    let (hits, _) = index.search("github", 1000, Algo::Exhaustive);
    let home = hits
        .iter()
        .find(|h| index.ext_id(h.doc) == 900)
        .unwrap()
        .score;
    let spam = hits
        .iter()
        .filter(|h| index.ext_id(h.doc) != 900)
        .map(|h| h.score)
        .max()
        .unwrap();
    assert!(spam >= home, "spam {spam} home {home}");
    // either home field on: the homepage is first, strictly
    for on in [["home=1", "homet=0"], ["home=0", "homet=1"]] {
        let on: Vec<String> = on.iter().map(|s| s.to_string()).collect();
        index.opts.set(false, &on).unwrap();
        let (hits, _) = index.search("github", 2, Algo::BlockMaxScore);
        assert_eq!(index.ext_id(hits[0].doc), 900, "{on:?}");
        assert!(hits[0].score > hits[1].score);
    }
    // a two-word name: the exact field joins the query (its query weight sets the boost's
    // size, its field weight how term frequency saturates); per-term matching needs --concat
    index
        .opts
        .set(false, &["home=3".to_string(), "homet=0".to_string()])
        .unwrap();
    assert_eq!(top(&index, "home depot"), 901);
    index
        .opts
        .set(false, &["home=0".to_string(), "homet=1".to_string()])
        .unwrap();
    assert_ne!(top(&index, "home depot"), 901);
    index
        .opts
        .set(true, &["home=0".to_string(), "homet=1".to_string()])
        .unwrap();
    assert_eq!(top(&index, "home depot"), 901);
    // the exact field does not fire on a longer query that only contains the name
    index
        .opts
        .set(false, &["home=1".to_string(), "homet=0".to_string()])
        .unwrap();
    let terms: Vec<String> = index
        .query_terms("github login help")
        .into_iter()
        .map(|(t, _)| t)
        .collect();
    assert!(!terms.iter().any(|t| t.ends_with(":github")), "{terms:?}");
    // exactness of block-max pruning is unaffected by the extra terms
    for q in ["github", "home depot", "github login", "depot"] {
        let (ex, _) = index.search(q, 10, Algo::Exhaustive);
        let (bmm, _) = index.search(q, 10, Algo::BlockMaxScore);
        assert_eq!(bmm, ex, "query {q:?}");
    }
    assert!(
        se::format::FieldSpec::parse("home:1:0:sep")
            .unwrap()
            .separate
    );
    assert!(se::format::FieldSpec::parse("home:1:0:x").is_err());
    std::fs::remove_dir_all(out).unwrap();
}

#[test]
fn vector_input_scores_by_given_weights() {
    // learned sparse input: impacts linear in the given weights, queries verbatim with repeats
    let out = tmp("vectors");
    let docs = [
        r###"{"id": "7", "vector": {"apple": 100, "##s": 40, "pie": 10}}"###,
        r###"{"id": "8", "vector": {"apple": 10, "pie": 90}}"###,
        r###"{"id": 9, "vector": {"Apple": 255, "tart": 3, "zero": 0.2}}"###,
    ];
    let lines: Vec<std::io::Result<String>> = docs.iter().map(|d| Ok(d.to_string())).collect();
    let mut cfg = BuildConfig::new(&out);
    cfg.vectors = true;
    cfg.fields = vec![se::format::FieldSpec::parse("vector:1:0").unwrap()];
    cfg.quiet = true;
    let meta = build(&cfg, lines.into_iter()).unwrap();
    assert!(meta.vectors);
    assert_eq!(meta.postings, 7); // "zero" (weight 0.2) is dropped
    let index = Index::open(&out).unwrap();
    let ids = |hits: Vec<se::query::Hit>| -> Vec<u64> {
        hits.iter().map(|h| index.ext_id(h.doc)).collect()
    };
    // "apple" is case-sensitive and not stemmed: doc 9's "Apple" does not match
    let (hits, _) = index.search("apple", 10, Algo::Exhaustive);
    assert_eq!(ids(hits), vec![7, 8]);
    // one "apple" (100 vs 10) loses to five "pie" repeats (5 x 90 vs 5 x 10 + 100)
    let (hits, _) = index.search("apple pie pie pie pie pie", 10, Algo::Exhaustive);
    assert_eq!(ids(hits), vec![8, 7]);
    let (hits, _) = index.search("##s", 10, Algo::BlockMaxScore);
    assert_eq!(ids(hits), vec![7]);
    std::fs::remove_dir_all(out).unwrap();
}

#[test]
fn merging_a_segment_with_itself_doubles_every_hit() {
    let docs = corpus(3000, 11);
    let (index, out) = build_index("merge-src", &docs, 64);
    let merged_dir = tmp("merge-out");
    let meta = se::merge::merge(
        &[out.clone(), out.clone()],
        &merged_dir,
        se::format::DocCodec::Bp128,
    )
    .unwrap();
    assert_eq!(meta.docs, 2 * index.meta.docs);
    assert_eq!(meta.postings, 2 * index.meta.postings);
    let merged = Index::open(&merged_dir).unwrap();
    assert_eq!(merged.ext_id(index.meta.docs), index.ext_id(0));
    let mut r = Rng(5);
    for _ in 0..200 {
        let n = 1 + (r.next() % 5) as usize;
        let q: Vec<String> = (0..n).map(|_| format!("w{}", r.zipf(400))).collect();
        let q = q.join(" ");
        let (one, _) = index.search(&q, 10, Algo::Exhaustive);
        let (two, _) = merged.search(&q, 20, Algo::BlockMaxScore);
        let doubled: Vec<u32> = scores(&one).iter().flat_map(|&s| [s, s]).collect();
        assert_eq!(scores(&two), doubled, "query {q:?}");
    }
    std::fs::remove_dir_all(out).unwrap();
    std::fs::remove_dir_all(merged_dir).unwrap();
}

#[test]
fn a_kth_impact_floor_never_changes_results() {
    let docs = corpus(6000, 13);
    let (_, out) = build_index("floor", &docs, 64);
    se::index::write_kth(&out, 10).unwrap();
    se::index::write_kth(&out, 200).unwrap();
    let mut index = Index::open(&out).unwrap();
    let mut r = Rng(9);
    let mut floored = 0;
    for _ in 0..400 {
        let n = 1 + (r.next() % 6) as usize;
        let q: Vec<String> = (0..n).map(|_| format!("w{}", r.zipf(300))).collect();
        let q = q.join(" ");
        // k = 10 uses kth.bin; 50 and 200 use kth-200.bin (a deeper table is still a safe bound)
        for k in [10, 50, 200] {
            index.opts.floor = false;
            let (plain, _) = index.search(&q, k, Algo::BlockMaxScore);
            let (any_plain, _) = index.search_anytime(&q, k, 16, 5);
            index.opts.floor = true;
            let (with, st) = index.search(&q, k, Algo::BlockMaxScore);
            let (any_with, _) = index.search_anytime(&q, k, 16, 5);
            assert_eq!(with, plain, "exhaustive, k {k}, query {q:?}");
            assert_eq!(
                any_with, any_plain,
                "anytime with a budget, k {k}, query {q:?}"
            );
            floored += (st.evaluated > 0) as usize;
        }
    }
    assert!(floored > 0);
    std::fs::remove_dir_all(out).unwrap();
}

#[test]
fn stored_range_stats_give_the_same_router_features() {
    let docs = corpus(5000, 31);
    let (index, out) = build_index("rstats", &docs, 64);
    let mut r = Rng(37);
    let queries: Vec<String> = (0..200)
        .map(|_| {
            let n = 1 + (r.next() % 6) as usize;
            (0..n)
                .map(|_| format!("w{}", r.zipf(400)))
                .collect::<Vec<_>>()
                .join(" ")
        })
        .collect();
    let want: Vec<_> = queries
        .iter()
        .map(|q| index.range_features(q, 64))
        .collect();
    let want7: Vec<_> = queries.iter().map(|q| index.range_features(q, 7)).collect();
    drop(index);
    // every list stored at 64 ranges; some lists stored at 7 (the rest decoded as before)
    assert!(se::index::write_range_stats(&out, 64, 1).unwrap() > 0);
    let n7 = se::index::write_range_stats(&out, 7, 40).unwrap();
    assert!(n7 > 0);
    let index = Index::open(&out).unwrap();
    for (i, q) in queries.iter().enumerate() {
        assert_eq!(
            index.range_features(q, 64),
            want[i],
            "query {q:?} at 64 ranges"
        );
        assert_eq!(
            index.range_features(q, 7),
            want7[i],
            "query {q:?} at 7 ranges"
        );
        // no table for 16 ranges: computed from the lists
        assert_eq!(index.range_features(q, 16).1.len(), 16);
    }
    std::fs::remove_dir_all(out).unwrap();
}

/// Directive 24 Dec §5.2: more than E17_TIE_CAP (65,536) documents tied at the k-th score, ranges visited in reverse
/// route order. With the global key (score desc, shard ordinal, internal id asc), the winners among ties are the
/// lowest internal ids; a tie-complete repair (bounded at the cap) and B0 must both keep them.
#[test]
fn e17_huge_ties_keep_the_global_winners() {
    let n = Index::E17_TIE_CAP + 4_464; // 70,000 documents, all "tie" once: identical scores
    let out = tmp("huge-ties");
    let lines: Vec<std::io::Result<String>> = (0..n)
        .map(|i| Ok(serde_json::json!({"id": 1000 + i, "text": "tie", "url": ""}).to_string()))
        .collect();
    let mut cfg = BuildConfig::new(&out);
    cfg.threads = 4;
    cfg.chunk_docs = 8192;
    cfg.mem_mb = 64;
    cfg.quiet = true;
    build(&cfg, lines.into_iter()).unwrap();
    let ix = Index::open(&out).unwrap();
    let ranges: Vec<usize> = (0..64).rev().collect();
    let key = |h: &se::query::Hit| (std::cmp::Reverse(h.score), h.doc);
    // B0 over the whole shard in reverse route order: exactly the 160 lowest ids
    let (b0, _) = ix.e17_exact("tie", 160, 64, &ranges);
    assert_eq!(b0.len(), 160);
    let s0 = b0[0].score;
    assert!(b0.iter().all(|h| h.score == s0), "all tied");
    let mut ids: Vec<u32> = b0.iter().map(|h| h.doc).collect();
    ids.sort_unstable();
    assert_eq!(
        ids,
        (0..160).collect::<Vec<u32>>(),
        "B0 keeps the lowest ids among ties"
    );
    // tie-complete repair: bounded at the cap, and the global top 160 by full key are inside it
    let (rep, _) = ix.e17_repair("tie", 160, 64, &ranges, 0);
    assert!(rep.len() <= Index::E17_TIE_CAP, "bounded");
    assert!(rep.len() >= 160);
    let mut r = rep.clone();
    r.sort_by_key(key);
    let top: Vec<u32> = r.iter().take(160).map(|h| h.doc).collect();
    assert_eq!(
        top,
        (0..160).collect::<Vec<u32>>(),
        "repair keeps the global winners among {} ties",
        n
    );
    let _ = std::fs::remove_dir_all(&out);
}

/// E31 (25B): V, R, S and U give the same domain, first pass, accepted reply and certificates on random queries
/// (duplicated and absent terms, short and long lists, mixed stored and decoded lists, ragged last range, K above the
/// number of hits, floors from outside the domain); the hybrid retry is exercised; every accepted reply passes the
/// single-shard plan + repair check against the tie-complete exact head; a foreign table with identical dimensions is
/// rejected by the manifest and U then falls back to the direct bounds with the same reply.
#[test]
fn e31_bound_sources_agree_and_retries_are_exact() {
    use se::e31::{Arm, Opts, Phases};
    let docs = corpus(4093, 71); // 4,093 documents: the last of 64 ranges is ragged
    let (_, out) = build_index("e31", &docs, 64);
    se::index::write_kth(&out, 10).unwrap();
    se::index::write_kth(&out, 200).unwrap();
    assert!(se::index::write_range_stats(&out, 64, 30).unwrap() > 0); // long lists stored, short ones decoded
    let mut ix = Index::open(&out).unwrap();
    ix.opts.floor = true;
    let man = se::e31::build_manifest(&ix, &out, 64).unwrap();
    assert_eq!(man.mismatches, 0);
    assert!(man.verified_entries > 0 && man.verified_entries == man.lists);
    std::fs::write(
        out.join("e31-manifest.json"),
        serde_json::to_vec(&man).unwrap(),
    )
    .unwrap();
    assert_eq!(se::e31::validate_manifest(&ix, &out, &man).unwrap(), None);
    let mut r = Rng(1234);
    let (mut retried, mut checked, mut unproven_v) = (0, 0, 0);
    for i in 0..400 {
        let n = 1 + (r.next() % 6) as usize;
        let mut words: Vec<String> = (0..n).map(|_| format!("w{}", r.zipf(400))).collect();
        if i % 9 == 0 {
            words.push(words[0].clone()); // a duplicated term
        }
        if i % 11 == 0 {
            words.push("absentword".into());
        }
        let q = words.join(" ");
        let mut route: Vec<u32> = (0..64).collect();
        for j in (1..64).rev() {
            route.swap(j, (r.next() % (j as u64 + 1)) as usize);
        }
        let budget = (r.next() % 9) as u32; // 0 = every range
        for (m, k) in [(4, 160), (4, 7), (1, 3)] {
            let o = Opts { m, k, nranges: 64 };
            let mut ph = Phases::default();
            let mut get = |a: Arm| {
                ix.e31_request(&q, a, &route, budget, o, true, None, true, &mut ph)
                    .unwrap()
            };
            let (v, rr, ss, uu) = (get(Arm::V), get(Arm::R), get(Arm::S), get(Arm::U));
            assert!(!uu.bypass, "U must reuse the validated table");
            assert_eq!(rr.domain, v.domain, "{q:?}");
            assert_eq!(ss.domain, rr.domain, "{q:?}");
            assert_eq!(uu.domain, rr.domain, "{q:?}");
            assert_eq!(
                (&rr.first, &rr.first_certs),
                (&v.first, &v.first_certs),
                "{q:?}"
            );
            assert_eq!(
                (&ss.first, &ss.first_certs),
                (&rr.first, &rr.first_certs),
                "{q:?}"
            );
            assert_eq!(
                (&uu.first, &uu.first_certs),
                (&rr.first, &rr.first_certs),
                "{q:?}"
            );
            assert_eq!(
                (&ss.hits, &ss.certs, ss.retried),
                (&rr.hits, &rr.certs, rr.retried),
                "{q:?}"
            );
            assert_eq!(
                (&uu.hits, &uu.certs, uu.retried, uu.digest),
                (&rr.hits, &rr.certs, rr.retried, rr.digest),
                "{q:?}"
            );
            assert_eq!((ss.feat, uu.feat), (rr.feat, rr.feat));
            assert!(rr.proof_ok, "accepted replies are proven: {q:?}");
            let (ub, direct) = ix.e31_bounds_pair(&q, 64);
            assert_eq!(ub, direct, "{q:?}");
            let (ok, _) = ix.e31_single_shard_ok(&q, &rr, o);
            assert!(
                ok,
                "single-shard plan + repair equals the exact head: {q:?} m {m} k {k}"
            );
            retried += rr.retried as usize;
            unproven_v += (!v.proof_first) as usize;
            checked += 1;
        }
    }
    assert!(checked == 1200);
    assert!(
        retried > 0,
        "at least one floor-run reply must fail its local proof and be rerun"
    );
    assert_eq!(retried, unproven_v);
    // a foreign table with the same dimensions: rejected, and U falls back to the direct bounds
    let docs2 = corpus(4093, 72);
    let (_, out2) = build_index("e31-foreign", &docs2, 64);
    se::index::write_range_stats(&out2, 64, 30).unwrap();
    drop(ix);
    std::fs::copy(out2.join("rstats-64.bin"), out.join("rstats-64.bin")).unwrap();
    let mut ix = Index::open(&out).unwrap();
    ix.opts.floor = true;
    let why = se::e31::validate_manifest(&ix, &out, &man).unwrap();
    assert!(why.is_some(), "a swapped table must be rejected");
    let o = Opts {
        m: 4,
        k: 160,
        nranges: 64,
    };
    let mut ph = Phases::default();
    let a = ix
        .e31_request(
            "w1 w2 w3",
            Arm::U,
            &(0..64).collect::<Vec<_>>(),
            4,
            o,
            false,
            None,
            true,
            &mut ph,
        )
        .unwrap();
    let b = ix
        .e31_request(
            "w1 w2 w3",
            Arm::S,
            &(0..64).collect::<Vec<_>>(),
            4,
            o,
            false,
            None,
            true,
            &mut ph,
        )
        .unwrap();
    assert!(a.bypass && !b.bypass);
    assert_eq!((a.hits, a.certs, a.domain), (b.hits, b.certs, b.domain));
    std::fs::remove_dir_all(out).unwrap();
    std::fs::remove_dir_all(out2).unwrap();
}

/// E40 (26A): the RC40 sidecar's production nomination (stored lists' four champions and fifth impact, short lists'
/// kept postings) equals the whole-list oracle with cutoff = the table's min df, for random queries and domains; the
/// E arm leaves U's reply unchanged; a truncated sidecar is refused.
#[test]
fn e40_sidecar_nomination_equals_oracle() {
    use se::e31::{Arm, Opts, Phases};
    let docs = corpus(4093, 71);
    let (_, out) = build_index("e40", &docs, 64);
    se::index::write_kth(&out, 10).unwrap();
    se::index::write_kth(&out, 200).unwrap();
    assert!(se::index::write_range_stats(&out, 64, 30).unwrap() > 0);
    let mut ix = Index::open(&out).unwrap();
    ix.opts.floor = true;
    let cutoff = ix
        .e40_table_offsets(64)
        .unwrap()
        .iter()
        .map(|&o| ix.e40_list(o).df)
        .min()
        .unwrap();
    let (lists, bytes) = se::e40::write_sidecar(&ix, &out, 64, cutoff).unwrap();
    assert_eq!(
        bytes as usize,
        se::e40::SIDECAR_HEADER + lists * 64 * se::e40::RECORD
    );
    ix.e40 = Some(se::e40::Sidecar::open(&out, 64).unwrap());
    let mut r = Rng(4040);
    let (mut nonempty, mut same) = (0, 0);
    for _ in 0..300 {
        let n = 1 + (r.next() % 6) as usize;
        let q = (0..n)
            .map(|_| format!("w{}", r.zipf(400)))
            .collect::<Vec<_>>()
            .join(" ");
        let mut route: Vec<u32> = (0..64).collect();
        for j in (1..64).rev() {
            route.swap(j, (r.next() % (j as u64 + 1)) as usize);
        }
        let budget = 1 + (r.next() % 8) as u32;
        let o = Opts {
            m: 4,
            k: 160,
            nranges: 64,
        };
        let mut ph = Phases::default();
        let u = ix
            .e31_request(&q, Arm::U, &route, budget, o, true, None, true, &mut ph)
            .unwrap();
        let e = ix
            .e31_request(&q, Arm::E, &route, budget, o, true, None, true, &mut ph)
            .unwrap();
        assert_eq!(
            (u.digest, &u.domain),
            (e.digest, &e.domain),
            "nomination must not change U's reply: {q:?}"
        );
        let (_, _, terms) = ix.e40_features(&q, 64);
        let prod = ix.e40_nominate(&terms, 64, &u.domain, ix.e40.as_ref().unwrap(), 8, true);
        let orc = ix.e40_champions(&q, 64, &u.domain, cutoff, 4, 8);
        let key = |c: &se::e40::Champions| {
            (
                c.fallback,
                c.proposals
                    .iter()
                    .map(|p| (p.doc, p.lo, p.hi, p.caps.clone()))
                    .collect::<Vec<_>>(),
                c.unseen_best,
            )
        };
        assert_eq!(key(&prod), key(&orc), "{q:?} budget {budget}");
        nonempty += !orc.proposals.is_empty() as usize;
        same += 1;
    }
    assert!(
        nonempty > 100,
        "the fixture must exercise nomination ({nonempty})"
    );
    assert_eq!(same, 300);
    // a truncated sidecar is refused
    let p = out.join("rc40-64.bin");
    let b = std::fs::read(&p).unwrap();
    std::fs::write(&p, &b[..b.len() - 1]).unwrap();
    assert!(se::e40::Sidecar::open(&out, 64).is_err());
}

/// E42 (27A): streaming nomination with deferred identities equals the whole-list oracle in every sidecar access mode
/// (full records, order, fallback, unseen key); the C frame round-trips; a one-byte-changed sidecar fails the manifest.
#[test]
fn e42_stream_equals_oracle_and_manifest_binds() {
    use se::e31::{Arm, Opts, Phases};
    use se::e42::{ChampionIo, ListReader, Nominees};
    let docs = corpus(4093, 71);
    let (_, out) = build_index("e42", &docs, 64);
    se::index::write_kth(&out, 10).unwrap();
    se::index::write_kth(&out, 200).unwrap();
    assert!(se::index::write_range_stats(&out, 64, 30).unwrap() > 0);
    let mut ix = Index::open(&out).unwrap();
    ix.opts.floor = true;
    let cutoff = ix
        .e40_table_offsets(64)
        .unwrap()
        .iter()
        .map(|&o| ix.e40_list(o).df)
        .min()
        .unwrap();
    se::e40::write_sidecar(&ix, &out, 64, cutoff).unwrap();
    se::e42::write_manifest(&ix, &out, 64, cutoff).unwrap();
    let man = out.join("rc40-64.manifest.json");
    se::e42::verify_manifest(&ix, &out, &man, 64, true).unwrap();
    let readers: Vec<ListReader> = [
        ChampionIo::Normal,
        ChampionIo::Random,
        ChampionIo::PreadRandom,
    ]
    .into_iter()
    .map(|io| ListReader::open(&out, 64, io).unwrap())
    .collect();
    let mut r = Rng(4242);
    let mut nonempty = 0;
    for _ in 0..300 {
        let n = 1 + (r.next() % 6) as usize;
        let q = (0..n)
            .map(|_| format!("w{}", r.zipf(400)))
            .collect::<Vec<_>>()
            .join(" ");
        let mut route: Vec<u32> = (0..64).collect();
        for j in (1..64).rev() {
            route.swap(j, (r.next() % (j as u64 + 1)) as usize);
        }
        let budget = 1 + (r.next() % 8) as u32;
        let mut ph = Phases::default();
        let u = ix
            .e31_request(
                &q,
                Arm::U,
                &route,
                budget,
                Opts {
                    m: 4,
                    k: 160,
                    nranges: 64,
                },
                true,
                None,
                true,
                &mut ph,
            )
            .unwrap();
        let (_, _, terms) = ix.e40_features(&q, 64);
        let want = Nominees::from_champions(&ix.e40_champions(&q, 64, &u.domain, cutoff, 4, 8));
        for rd in &readers {
            let got = se::e42::stream(&ix, &terms, 64, &u.domain, rd, 8).unwrap();
            assert_eq!(
                (got.fallback, &got.top, got.unseen),
                (want.fallback, &want.top, want.unseen),
                "{q:?}"
            );
            let mut b = Vec::new();
            se::e42::encode(&got, &mut b);
            let back = se::e42::decode(&b).unwrap();
            assert_eq!(
                (back.fallback, back.top, back.unseen),
                (want.fallback, want.top.clone(), want.unseen)
            );
        }
        nonempty += !want.top.is_empty() as usize;
    }
    assert!(nonempty > 100);
    let mut bad = vec![1u8, 4, 1, 0];
    bad.extend_from_slice(&[0; 8]);
    bad.extend_from_slice(&[0; 12]);
    assert!(se::e42::decode(&bad).is_err(), "unknown flag accepted");
    let p = out.join("rc40-64.bin");
    let mut b = std::fs::read(&p).unwrap();
    b[200] ^= 1;
    std::fs::write(&p, &b).unwrap();
    assert!(
        se::e42::verify_manifest(&ix, &out, &man, 64, false).is_err(),
        "stale sidecar accepted"
    );
}
