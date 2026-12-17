//! `se`: build, query, inspect and serve an index.

use std::fs::File;
use std::io::{BufRead, BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::Instant;

use anyhow::Result;
use clap::{Parser, Subcommand};
use rayon::prelude::*;
use serde::Serialize;

use se::build::{build, BuildConfig};
use se::format::FieldSpec;
use se::index::{Algo, Index};
use se::server::{serve, App};
use se::store::{
    encode_parallel, page_bytes, ChunkSampler, Kind, Model, Store, StoreMeta, StoreWriter,
};
use se::store_bench::{self, BenchConfig};
use se::util::{open_lines, percentile, read_queries};

#[derive(Parser)]
#[command(about = "Search engine: index, search, verify, text store, web UI")]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}

fn default_threads() -> usize {
    std::thread::available_parallelism().map_or(4, |n| n.get())
}

#[derive(Subcommand)]
enum Cmd {
    /// Build a segment from JSONL (optionally .zst) of {"id", "text", "url", "title", "anchor"}.
    Index {
        #[arg(long)]
        corpus: PathBuf,
        #[arg(long)]
        out: PathBuf,
        #[arg(long)]
        limit: Option<usize>,
        #[arg(long, default_value_t = default_threads())]
        threads: usize,
        /// Memory budget for in-memory inversion before spilling a run, in MB.
        #[arg(long, default_value_t = 2048)]
        mem_mb: usize,
        /// BM25F field as name:weight:b (repeatable).
        #[arg(long = "field", default_values = ["text:1:0.4", "url:10:0.75"])]
        fields: Vec<String>,
        #[arg(long, default_value_t = 0.9)]
        k1: f32,
        #[arg(long, default_value_t = 8)]
        impact_bits: u8,
        #[arg(long, default_value_t = 1024)]
        chunk_docs: usize,
        #[arg(long)]
        keep_runs: bool,
    },
    /// Run queries (TSV: qid<TAB>text); report latency and throughput, write a TREC run.
    Search {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        /// Depth of the TREC run file.
        #[arg(long, default_value_t = 1000)]
        k: usize,
        #[arg(long)]
        run: Option<PathBuf>,
        /// Depth for latency measurement (a results page).
        #[arg(long, default_value_t = 10)]
        latency_k: usize,
        #[arg(long, default_value_t = default_threads())]
        threads: usize,
        #[arg(long, default_value = "bmm")]
        algo: Algo,
        #[arg(long, default_value = "se")]
        tag: String,
    },
    /// Print index metadata.
    Info {
        #[arg(long)]
        index: PathBuf,
    },
    /// Check that MaxScore and block-max MaxScore return exactly the exhaustive top-k.
    Verify {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long, default_value_t = 100)]
        k: usize,
    },
    /// Compare page-text codecs: size, compression speed, random-access decode time.
    StoreBench {
        #[arg(long)]
        corpus: PathBuf,
        #[arg(long, default_value_t = usize::MAX)]
        limit: usize,
        #[arg(long, default_value_t = 20)]
        test_every: usize,
        /// Sampled dictionary sizes (MB) for zstd-raw and RLZ.
        #[arg(long, value_delimiter = ',', default_values_t = [16usize, 64])]
        dict_mb: Vec<usize>,
        /// Trained zstd dictionary sizes (KB).
        #[arg(long, value_delimiter = ',', default_values_t = [1024usize])]
        zstd_dict_kb: Vec<usize>,
        /// Levels tried with each trained dictionary.
        #[arg(long, value_delimiter = ',', default_values_t = [3i32, 9, 19])]
        zstd_dict_levels: Vec<i32>,
        /// Only these codecs: gzip, zstd, zstd-dict, zstd-raw, rlz (default all).
        #[arg(long, value_delimiter = ',')]
        codecs: Vec<String>,
        #[arg(long, default_value_t = 20000)]
        decode_samples: usize,
        #[arg(long, default_value_t = default_threads())]
        threads: usize,
    },
    /// Build a page-text store in corpus order (same doc ids as an index of the same corpus).
    StoreBuild {
        #[arg(long)]
        corpus: PathBuf,
        #[arg(long)]
        out: PathBuf,
        #[arg(long)]
        limit: Option<usize>,
        #[arg(long, default_value = "rlz")]
        codec: Kind,
        #[arg(long, default_value_t = 19)]
        level: i32,
        /// Sampled dictionary size for zstd-raw and RLZ, MB.
        #[arg(long, default_value_t = 64)]
        dict_mb: usize,
        /// Trained dictionary size for zstd-dict, KB.
        #[arg(long, default_value_t = 1024)]
        zstd_dict_kb: usize,
        #[arg(long, default_value_t = default_threads())]
        threads: usize,
    },
    /// Serve the web UI and JSON API.
    Serve {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        store: Option<PathBuf>,
        #[arg(long, default_value = "127.0.0.1:8080")]
        addr: std::net::SocketAddr,
        #[arg(long, default_value = "bmm")]
        algo: Algo,
    },
}

fn store_build(
    corpus: &Path,
    out: &Path,
    limit: usize,
    kind: Kind,
    level: i32,
    dict_mb: usize,
    zstd_dict_kb: usize,
) -> Result<StoreMeta> {
    let pages = || -> Result<_> {
        Ok(open_lines(corpus)?
            .lines()
            .take(limit)
            .filter(|l| l.as_ref().map_or(true, |l| !l.is_empty()))
            .map(|l| page_bytes(&l?)))
    };
    let t = Instant::now();
    let dict = match kind {
        Kind::ZstdRaw | Kind::Rlz => {
            let mut s = ChunkSampler::new(dict_mb << 20, 0x5eed);
            for p in pages()? {
                s.add(&p?);
            }
            s.dictionary(1)
        }
        Kind::ZstdDict => {
            let train: Vec<Vec<u8>> = pages()?.step_by(53).take(40_000).collect::<Result<_>>()?;
            let samples: Vec<&[u8]> = train.iter().map(|p| &p[..]).collect();
            zstd::dict::from_samples(&samples, zstd_dict_kb << 10)?
        }
        Kind::Gzip | Kind::Zstd => Vec::new(),
    };
    eprintln!(
        "  dictionary {} bytes in {:.0} s",
        dict.len(),
        t.elapsed().as_secs_f64()
    );
    let model = Model::new(kind, level, dict);
    let mut w = StoreWriter::create(out, &model)?;
    let mut batch = Vec::with_capacity(50_000);
    let mut done = 0usize;
    let mut flush = |batch: &mut Vec<Vec<u8>>, w: &mut StoreWriter| -> Result<()> {
        let (recs, lens, _) = encode_parallel(&model, batch)?;
        let raw = batch.iter().map(|p| p.len() as u64).sum();
        w.add_encoded(&recs, &lens, raw)?;
        done += batch.len();
        batch.clear();
        if done % 500_000 < 50_000 {
            eprintln!(
                "  stored {done} pages, {:.0} pages/s",
                done as f64 / t.elapsed().as_secs_f64()
            );
        }
        Ok(())
    };
    for p in pages()? {
        batch.push(p?);
        if batch.len() == 50_000 {
            flush(&mut batch, &mut w)?;
        }
    }
    if !batch.is_empty() {
        flush(&mut batch, &mut w)?;
    }
    w.finish(out, &model)
}

#[derive(Serialize)]
struct SearchReport {
    engine: &'static str,
    algo: String,
    docs: u32,
    queries: usize,
    latency_k: usize,
    p50_ms: f64,
    p95_ms: f64,
    p99_ms: f64,
    mean_ms: f64,
    max_ms: f64,
    /// Mean latency divided by pages in the index.
    ns_per_doc: f64,
    mean_terms: f64,
    mean_postings: f64,
    mean_evaluated: f64,
    threads: usize,
    throughput_qps: f64,
    run_file: Option<String>,
}

#[allow(clippy::too_many_arguments)]
fn search_cmd(
    index: &Index,
    queries: &[(String, String)],
    k: usize,
    run: Option<&Path>,
    latency_k: usize,
    threads: usize,
    algo: Algo,
    tag: &str,
) -> Result<SearchReport> {
    for (_, q) in queries.iter().take(100) {
        index.search(q, latency_k, algo);
    }
    let mut lat = Vec::with_capacity(queries.len());
    let (mut terms, mut postings, mut evaluated) = (0u64, 0u64, 0u64);
    for (_, q) in queries {
        let t = Instant::now();
        let (_, st) = index.search(q, latency_k, algo);
        lat.push(t.elapsed().as_secs_f64() * 1e3);
        terms += st.terms as u64;
        postings += st.postings;
        evaluated += st.evaluated;
    }
    let nq = queries.len().max(1) as f64;
    let mean_ms = lat.iter().sum::<f64>() / nq;
    lat.sort_by(|a, b| a.total_cmp(b));

    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(threads)
        .build()?;
    let t = Instant::now();
    pool.install(|| {
        queries.par_iter().for_each(|(_, q)| {
            index.search(q, latency_k, algo);
        })
    });
    let throughput_qps = queries.len() as f64 / t.elapsed().as_secs_f64();

    if let Some(path) = run {
        let rows: Vec<String> = pool.install(|| {
            queries
                .par_iter()
                .map(|(qid, q)| {
                    let (hits, _) = index.search(q, k, algo);
                    let mut s = String::new();
                    for (rank, h) in hits.iter().enumerate() {
                        s.push_str(&format!(
                            "{qid} Q0 {} {} {:.6} {tag}\n",
                            index.ext_id(h.doc),
                            rank + 1,
                            index.score_value(h.score)
                        ));
                    }
                    s
                })
                .collect()
        });
        let mut w = BufWriter::new(File::create(path)?);
        for r in rows {
            w.write_all(r.as_bytes())?;
        }
        w.flush()?;
    }

    Ok(SearchReport {
        engine: "se",
        algo: algo.to_string(),
        docs: index.meta.docs,
        queries: queries.len(),
        latency_k,
        p50_ms: percentile(&lat, 50.0),
        p95_ms: percentile(&lat, 95.0),
        p99_ms: percentile(&lat, 99.0),
        mean_ms,
        max_ms: lat.last().copied().unwrap_or(f64::NAN),
        ns_per_doc: mean_ms * 1e6 / index.meta.docs as f64,
        mean_terms: terms as f64 / nq,
        mean_postings: postings as f64 / nq,
        mean_evaluated: evaluated as f64 / nq,
        threads,
        throughput_qps,
        run_file: run.map(|p| p.display().to_string()),
    })
}

fn main() -> Result<()> {
    match Cli::parse().cmd {
        Cmd::Index {
            corpus,
            out,
            limit,
            threads,
            mem_mb,
            fields,
            k1,
            impact_bits,
            chunk_docs,
            keep_runs,
        } => {
            let mut cfg = BuildConfig::new(out);
            cfg.threads = threads;
            cfg.mem_mb = mem_mb;
            cfg.fields = fields
                .iter()
                .map(|f| FieldSpec::parse(f))
                .collect::<Result<_>>()?;
            cfg.k1 = k1;
            cfg.impact_bits = impact_bits;
            cfg.chunk_docs = chunk_docs;
            cfg.keep_runs = keep_runs;
            let lines = open_lines(&corpus)?
                .lines()
                .take(limit.unwrap_or(usize::MAX));
            let meta = build(&cfg, lines)?;
            println!("{}", serde_json::to_string_pretty(&meta)?);
        }
        Cmd::Search {
            index,
            queries,
            k,
            run,
            latency_k,
            threads,
            algo,
            tag,
        } => {
            let index = Index::open(&index)?;
            let qs = read_queries(&queries)?;
            let report = search_cmd(
                &index,
                &qs,
                k,
                run.as_deref(),
                latency_k,
                threads,
                algo,
                &tag,
            )?;
            println!("{}", serde_json::to_string_pretty(&report)?);
        }
        Cmd::Info { index } => {
            let index = Index::open(&index)?;
            println!("{}", serde_json::to_string_pretty(&index.meta)?);
        }
        Cmd::Verify { index, queries, k } => {
            let index = Index::open(&index)?;
            let qs = read_queries(&queries)?;
            let mut bad = 0;
            for (qid, q) in &qs {
                let (ex, _) = index.search(q, k, Algo::Exhaustive);
                for algo in [Algo::MaxScore, Algo::BlockMaxScore] {
                    let (got, _) = index.search(q, k, algo);
                    if got != ex {
                        bad += 1;
                        eprintln!("query {qid} ({algo}) differs from exhaustive");
                    }
                }
            }
            println!("verified {} queries at k={k}: {bad} mismatches", qs.len());
            if bad > 0 {
                std::process::exit(1);
            }
        }
        Cmd::StoreBench {
            corpus,
            limit,
            test_every,
            dict_mb,
            zstd_dict_kb,
            zstd_dict_levels,
            codecs,
            decode_samples,
            threads,
        } => {
            rayon::ThreadPoolBuilder::new()
                .num_threads(threads)
                .build_global()?;
            let cfg = BenchConfig {
                limit,
                test_every,
                dict_mb,
                zstd_dict_kb,
                zstd_dict_levels,
                codecs,
                decode_samples,
            };
            println!(
                "{}",
                serde_json::to_string_pretty(&store_bench::bench(&corpus, &cfg)?)?
            );
        }
        Cmd::StoreBuild {
            corpus,
            out,
            limit,
            codec,
            level,
            dict_mb,
            zstd_dict_kb,
            threads,
        } => {
            rayon::ThreadPoolBuilder::new()
                .num_threads(threads)
                .build_global()?;
            let meta = store_build(
                &corpus,
                &out,
                limit.unwrap_or(usize::MAX),
                codec,
                level,
                dict_mb,
                zstd_dict_kb,
            )?;
            println!("{}", serde_json::to_string_pretty(&meta)?);
        }
        Cmd::Serve {
            index,
            store,
            addr,
            algo,
        } => {
            let app = App {
                index: Index::open(&index)?,
                store: store.as_deref().map(Store::open).transpose()?,
                algo,
            };
            serve(app, addr)?;
        }
    }
    Ok(())
}
