//! Phase 0 benchmark harness.
//!
//! Builds a baseline BM25 index (Tantivy, doc ids + term frequencies, no positions, so it
//! matches the planned index shape), then reports what the plan's cost model needs:
//! bytes per page by component, build throughput, query latency percentiles and
//! throughput. It also writes TREC run files for quality evaluation in Python.

use std::collections::{BTreeMap, HashSet};
use std::fs::File;
use std::io::{BufRead, BufReader, BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::Instant;

use anyhow::{bail, Context, Result};
use clap::{Parser, Subcommand};
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use tantivy::collector::TopDocs;
use tantivy::indexer::NoMergePolicy;
use tantivy::query::{BooleanQuery, BoostQuery, Occur, Query, TermQuery};
use tantivy::schema::{
    Field, IndexRecordOption, Schema, TextFieldIndexing, TextOptions, FAST, STORED,
};
use tantivy::{doc, Index, IndexWriter, Searcher, Term};

#[derive(Parser)]
#[command(about = "Search engine benchmark harness")]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}

#[derive(Subcommand)]
enum Cmd {
    /// Build an index from a JSONL corpus (optionally zstd-compressed) of {"id","url","text"}.
    Index {
        #[arg(long)]
        corpus: PathBuf,
        #[arg(long)]
        out: PathBuf,
        /// Stop after this many documents.
        #[arg(long)]
        limit: Option<u64>,
        #[arg(long, default_value_t = 8)]
        threads: usize,
        /// Total indexing heap across threads, in MB.
        #[arg(long, default_value_t = 2048)]
        heap_mb: usize,
    },
    /// Run queries (TSV: qid<TAB>text) against an index.
    Search {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        /// Depth for the TREC run file.
        #[arg(long, default_value_t = 1000)]
        k: usize,
        /// Write a TREC run file here.
        #[arg(long)]
        run: Option<PathBuf>,
        /// Depth used for latency measurement (a results page).
        #[arg(long, default_value_t = 10)]
        latency_k: usize,
        /// Boost for the URL field relative to body.
        #[arg(long, default_value_t = 2.0)]
        url_boost: f32,
        #[arg(long, default_value_t = 8)]
        threads: usize,
    },
}

#[derive(Deserialize)]
struct Doc {
    id: u64,
    #[serde(default)]
    url: String,
    text: String,
}

#[derive(Serialize)]
struct IndexReport {
    docs: u64,
    index_seconds: f64,
    merge_seconds: f64,
    docs_per_second: f64,
    total_bytes: u64,
    bytes_per_doc: f64,
    /// Bytes per document by on-disk component (file extension).
    components: BTreeMap<String, f64>,
}

#[derive(Serialize)]
struct SearchReport {
    queries: usize,
    latency_k: usize,
    p50_ms: f64,
    p95_ms: f64,
    p99_ms: f64,
    mean_ms: f64,
    max_ms: f64,
    threads: usize,
    throughput_qps: f64,
    run_file: Option<String>,
}

fn open_lines(path: &Path) -> Result<Box<dyn BufRead>> {
    let f = File::open(path).with_context(|| format!("open {}", path.display()))?;
    let is_zst = path.extension().is_some_and(|e| e == "zst");
    Ok(if is_zst {
        Box::new(BufReader::with_capacity(1 << 20, zstd::Decoder::new(f)?))
    } else {
        Box::new(BufReader::with_capacity(1 << 20, f))
    })
}

fn schema() -> (Schema, Field, Field, Field) {
    let indexing = TextFieldIndexing::default()
        .set_tokenizer("default")
        .set_index_option(IndexRecordOption::WithFreqs);
    let text = TextOptions::default().set_indexing_options(indexing);
    let mut sb = Schema::builder();
    let body = sb.add_text_field("body", text.clone());
    let url = sb.add_text_field("url", text);
    let id = sb.add_u64_field("id", STORED | FAST);
    (sb.build(), body, url, id)
}

fn dir_components(dir: &Path, docs: u64) -> Result<(u64, BTreeMap<String, f64>)> {
    let mut by_ext: BTreeMap<String, u64> = BTreeMap::new();
    for entry in std::fs::read_dir(dir)? {
        let entry = entry?;
        if !entry.file_type()?.is_file() {
            continue;
        }
        let name = entry.file_name().to_string_lossy().into_owned();
        let ext = match name.rsplit_once('.') {
            Some((_, e)) if !name.starts_with('.') => e.to_string(),
            _ => "other".to_string(),
        };
        *by_ext.entry(ext).or_default() += entry.metadata()?.len();
    }
    let total = by_ext.values().sum();
    let per_doc = by_ext
        .into_iter()
        .map(|(k, v)| (k, v as f64 / docs.max(1) as f64))
        .collect();
    Ok((total, per_doc))
}

fn build_index(
    corpus: &Path,
    out: &Path,
    limit: Option<u64>,
    threads: usize,
    heap_mb: usize,
) -> Result<IndexReport> {
    if out.exists() && std::fs::read_dir(out)?.next().is_some() {
        bail!("{} exists and is not empty", out.display());
    }
    std::fs::create_dir_all(out)?;
    let (schema, body, url, id) = schema();
    let index = Index::create_in_dir(out, schema)?;
    let mut writer: IndexWriter = index.writer_with_num_threads(threads, heap_mb << 20)?;
    // Merge once, explicitly, at the end; background merges would race with that.
    writer.set_merge_policy(Box::new(NoMergePolicy));

    let t0 = Instant::now();
    let mut n = 0u64;
    for line in open_lines(corpus)?.lines() {
        if limit.is_some_and(|l| n >= l) {
            break;
        }
        let d: Doc = serde_json::from_str(&line?)?;
        writer.add_document(doc!(id => d.id, body => d.text, url => d.url))?;
        n += 1;
        if n.is_multiple_of(200_000) {
            eprintln!(
                "  indexed {n} docs, {:.0} docs/s",
                n as f64 / t0.elapsed().as_secs_f64()
            );
        }
    }
    writer.commit()?;
    let index_seconds = t0.elapsed().as_secs_f64();

    // One segment, as a production shard would be, so sizes are comparable.
    let t1 = Instant::now();
    let segments = index.searchable_segment_ids()?;
    if segments.len() > 1 {
        writer.merge(&segments).wait()?;
    }
    writer.garbage_collect_files().wait()?;
    writer.wait_merging_threads()?;
    let merge_seconds = t1.elapsed().as_secs_f64();

    let (total_bytes, components) = dir_components(out, n)?;
    Ok(IndexReport {
        docs: n,
        index_seconds,
        merge_seconds,
        docs_per_second: n as f64 / index_seconds,
        total_bytes,
        bytes_per_doc: total_bytes as f64 / n.max(1) as f64,
        components,
    })
}

struct Engine {
    index: Index,
    searcher: Searcher,
    body: Field,
    url: Field,
    url_boost: f32,
}

impl Engine {
    fn open(dir: &Path, url_boost: f32) -> Result<Self> {
        let index = Index::open_in_dir(dir)?;
        let schema = index.schema();
        let body = schema.get_field("body")?;
        let url = schema.get_field("url")?;
        let searcher = index.reader()?.searcher();
        Ok(Self {
            index,
            searcher,
            body,
            url,
            url_boost,
        })
    }

    /// Disjunctive BM25 query over body and URL, built from the index's own tokenizer
    /// so punctuation in queries never becomes query syntax.
    fn query(&self, text: &str) -> Result<Box<dyn Query>> {
        let mut analyzer = self.index.tokenizer_for_field(self.body)?;
        let mut stream = analyzer.token_stream(text);
        let mut terms = Vec::new();
        let mut seen = HashSet::new();
        while stream.advance() {
            let t = stream.token().text.clone();
            if seen.insert(t.clone()) {
                terms.push(t);
            }
        }
        let mut clauses: Vec<(Occur, Box<dyn Query>)> = Vec::with_capacity(terms.len() * 2);
        for t in &terms {
            clauses.push((
                Occur::Should,
                Box::new(TermQuery::new(
                    Term::from_field_text(self.body, t),
                    IndexRecordOption::WithFreqs,
                )),
            ));
            let url_q = TermQuery::new(
                Term::from_field_text(self.url, t),
                IndexRecordOption::WithFreqs,
            );
            clauses.push((
                Occur::Should,
                Box::new(BoostQuery::new(Box::new(url_q), self.url_boost)),
            ));
        }
        Ok(Box::new(BooleanQuery::new(clauses)))
    }
}

fn read_queries(path: &Path) -> Result<Vec<(String, String)>> {
    let mut out = Vec::new();
    for line in open_lines(path)?.lines() {
        let line = line?;
        if let Some((qid, text)) = line.split_once('\t') {
            out.push((qid.to_string(), text.to_string()));
        }
    }
    Ok(out)
}

fn percentile(sorted: &[f64], p: f64) -> f64 {
    if sorted.is_empty() {
        return f64::NAN;
    }
    let i = ((p / 100.0) * (sorted.len() - 1) as f64).round() as usize;
    sorted[i]
}

fn search(
    engine: &Engine,
    queries: &[(String, String)],
    k: usize,
    run: Option<&Path>,
    latency_k: usize,
    threads: usize,
) -> Result<SearchReport> {
    // Warm the page cache and the code paths once.
    for (_, q) in queries.iter().take(50) {
        engine
            .searcher
            .search(&*engine.query(q)?, &TopDocs::with_limit(latency_k))?;
    }

    // Single-thread latency of a results page.
    let mut lat = Vec::with_capacity(queries.len());
    for (_, q) in queries {
        let t = Instant::now();
        let query = engine.query(q)?;
        engine
            .searcher
            .search(&*query, &TopDocs::with_limit(latency_k))?;
        lat.push(t.elapsed().as_secs_f64() * 1e3);
    }
    let mean_ms = lat.iter().sum::<f64>() / lat.len().max(1) as f64;
    lat.sort_by(|a, b| a.total_cmp(b));

    // Throughput with all threads.
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(threads)
        .build()?;
    let t = Instant::now();
    pool.install(|| {
        queries.par_iter().try_for_each(|(_, q)| -> Result<()> {
            engine
                .searcher
                .search(&*engine.query(q)?, &TopDocs::with_limit(latency_k))?;
            Ok(())
        })
    })?;
    let throughput_qps = queries.len() as f64 / t.elapsed().as_secs_f64();

    // Deep run for quality evaluation (not timed).
    if let Some(path) = run {
        let id_cols: Vec<_> = engine
            .searcher
            .segment_readers()
            .iter()
            .map(|sr| sr.fast_fields().u64("id"))
            .collect::<Result<_, _>>()?;
        let mut w = BufWriter::new(File::create(path)?);
        for (qid, q) in queries {
            let hits = engine
                .searcher
                .search(&*engine.query(q)?, &TopDocs::with_limit(k))?;
            for (rank, (score, addr)) in hits.iter().enumerate() {
                let docid = id_cols[addr.segment_ord as usize]
                    .first(addr.doc_id)
                    .context("missing id")?;
                writeln!(w, "{qid} Q0 {docid} {} {score} se-bench", rank + 1)?;
            }
        }
        w.flush()?;
    }

    Ok(SearchReport {
        queries: queries.len(),
        latency_k,
        p50_ms: percentile(&lat, 50.0),
        p95_ms: percentile(&lat, 95.0),
        p99_ms: percentile(&lat, 99.0),
        mean_ms,
        max_ms: lat.last().copied().unwrap_or(f64::NAN),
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
            heap_mb,
        } => {
            let report = build_index(&corpus, &out, limit, threads, heap_mb)?;
            println!("{}", serde_json::to_string_pretty(&report)?);
        }
        Cmd::Search {
            index,
            queries,
            k,
            run,
            latency_k,
            url_boost,
            threads,
        } => {
            let engine = Engine::open(&index, url_boost)?;
            let qs = read_queries(&queries)?;
            let report = search(&engine, &qs, k, run.as_deref(), latency_k, threads)?;
            println!("{}", serde_json::to_string_pretty(&report)?);
        }
    }
    Ok(())
}
