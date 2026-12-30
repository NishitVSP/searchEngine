//! `se`: build, query, inspect and serve an index.

use std::collections::HashMap;
use std::fs::File;
use std::io::{BufRead, BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::Instant;

use anyhow::{Context, Result};
use clap::{Parser, Subcommand};
use rayon::prelude::*;
use serde::Serialize;

use se::build::{build, BuildConfig};
use se::format::{DocCodec, FieldSpec};
use se::index::{Algo, Index};
use se::rewrite::{rewrite, BpConfig, OrderStep, RewriteConfig};
use se::server::serve;
use se::store::{encode_parallel, page_bytes, ChunkSampler, Kind, Model, StoreMeta, StoreWriter};
use se::store_bench::{self, BenchConfig};
use se::util::{open_lines, percentile, read_queries};

#[derive(Parser)]
#[command(about = "Search engine: index, search, verify, text store, web UI")]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}

/// FNV-1a 64 of a byte string (the loaded route model's digest, printed beside the file's sha256).
fn fnv64(b: &[u8]) -> u64 {
    let mut h: u64 = 0xcbf29ce484222325;
    for &x in b {
        h = (h ^ x as u64).wrapping_mul(0x100000001b3);
    }
    h
}

fn default_threads() -> usize {
    std::thread::available_parallelism().map_or(4, |n| n.get())
}

#[derive(Subcommand)]
#[allow(clippy::large_enum_variant)]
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
        /// BM25F field as name:weight:b, or name:weight:b:sep for a separately scored field
        /// (repeatable). Fields: text (or body), url, title, anchor, site, home, homet, concepts.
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
        /// Learned sparse input: documents carry "vector": {term: weight} (Anserini's
        /// JsonVectorCollection); impacts are the weights quantized, queries are terms verbatim.
        #[arg(long)]
        vectors: bool,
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
        /// Anytime ranking over this many doc-id ranges (0: off).
        #[arg(long, default_value_t = 0)]
        ranges: u32,
        /// With --ranges: visit at most this many ranges per query (0: until safe).
        #[arg(long, default_value_t = 0)]
        budget: u32,
        /// With --ranges: router output (qid<TAB>r1,r2,...) giving the order to visit ranges.
        #[arg(long)]
        route: Option<PathBuf>,
        /// Write each query's latency (qid<TAB>ms, query order), e.g. to compose shard fan-out.
        #[arg(long)]
        times: Option<PathBuf>,
        /// Also look up a 2-4 word query's words joined ("home depot" -> "homedepot").
        #[arg(long)]
        concat: bool,
        /// Query weight of a separate field, NAME=W (default 1 each; 0 skips it).
        #[arg(long = "sep-weight")]
        sep_weights: Vec<String>,
        /// Start top-10 pruning from the largest weighted 10th impact of the query's lists
        /// (exact results; needs kth.bin from `se kth`).
        #[arg(long)]
        floor: bool,
        /// Re-rank the top `rerank` pages with their 1-bit sketches (needs sketch.bin from
        /// `se sketch`) and the query vectors in `--qvec`: z(sketch) + fuse x z(first stage).
        #[arg(long)]
        sketch: bool,
        /// Query vectors (.npy, float32 or float16), one row per query in the queries file.
        #[arg(long)]
        qvec: Option<PathBuf>,
        #[arg(long, default_value_t = 200)]
        rerank: usize,
        #[arg(long, default_value_t = 0.25)]
        fuse: f64,
    },
    /// Router inputs: per query, per-range score bounds and impact mass (JSONL).
    RouteFeatures {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long)]
        out: PathBuf,
        /// Also write, from a TREC run of this index, the range of each listed doc.
        #[arg(long)]
        run: Option<PathBuf>,
        #[arg(long, default_value_t = default_threads())]
        threads: usize,
    },
    /// Rewrite a segment: reorder doc ids, prune, re-quantize impacts, re-encode doc ids.
    Rewrite {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        out: PathBuf,
        /// Order steps, applied in sequence: random, url, bp (comma-separated).
        #[arg(long, value_delimiter = ',')]
        order: Vec<String>,
        /// TSV of id<TAB>url, for --order url.
        #[arg(long)]
        urls: Option<PathBuf>,
        #[arg(long, default_value_t = 1)]
        seed: u64,
        #[arg(long, default_value_t = 20)]
        bp_iters: usize,
        #[arg(long, default_value_t = 16)]
        bp_leaf: usize,
        #[arg(long, default_value_t = 40)]
        bp_depth: usize,
        /// Bisect consecutive chunks of this many docs (0: all at once).
        #[arg(long, default_value_t = 0)]
        bp_chunk: usize,
        /// Keep, per page, the postings carrying this share of its impact (e.g. 0.9).
        #[arg(long)]
        prune: Option<f64>,
        #[arg(long)]
        impact_bits: Option<u8>,
        #[arg(long, default_value = "bp128")]
        codec: DocCodec,
        /// Also estimate doc-id bytes under binary interpolative coding.
        #[arg(long)]
        interpolative: bool,
        #[arg(long, default_value_t = default_threads())]
        threads: usize,
    },
    /// Join segments into one: doc ids of each source shifted by the pages before it.
    Merge {
        #[arg(long, required = true, num_args = 1..)]
        index: Vec<PathBuf>,
        #[arg(long)]
        out: PathBuf,
        #[arg(long, default_value = "bp128")]
        codec: DocCodec,
    },
    /// Write kth.bin: each list's 10th-largest impact (for `search --floor`).
    Kth {
        #[arg(long)]
        index: PathBuf,
        /// Depth: each list's k-th largest impact, a safe threshold for top-k queries with k up to it.
        #[arg(long, default_value_t = 10)]
        k: usize,
    },
    /// E12: build a Huffman-coded prefix store from token files (SETK): the code from `train`, the pages from `tokens`.
    PrefixBuild {
        /// Training pages for the code (SETK); or give `codebook` instead.
        #[arg(long)]
        train: Option<PathBuf>,
        /// A frozen code: one u8 code length per vocabulary id (written with `--save-codebook`).
        #[arg(long)]
        codebook: Option<PathBuf>,
        #[arg(long)]
        save_codebook: Option<PathBuf>,
        /// E14b: an order-1 context model (SECM, written by python/e14.py) instead of a single code.
        #[arg(long)]
        context_model: Option<PathBuf>,
        #[arg(long)]
        tokens: PathBuf,
        #[arg(long)]
        out: PathBuf,
        /// Tokenizer identity, e.g. "cross-encoder/ms-marco-MiniLM-L6-v2@fbf9045f".
        #[arg(long)]
        tokenizer: String,
        #[arg(long, default_value_t = 30522)]
        vocab: usize,
        #[arg(long, default_value_t = 192)]
        max_tokens: usize,
    },
    /// E13g: query-time evidence selection over a prefix store, timed. `requests`: qid<TAB>page page ...;
    /// `qterms`: JSONL {"qid", "terms": [[stem, idf], ...]} (the query's analyzed terms and BM25 IDF, as the shard
    /// index gives them); `vocab`: WordPiece strings, one per id. Writes "qid page changed id id ..." to `out`.
    /// Several stores are read as one, in the order given (page ids run on from one store to the next, as
    /// `se merge` numbers docs). Stores are read as random access (no read-around); `--prefetch` first asks the
    /// kernel to read all of a request's pages at once.
    E13Select {
        #[arg(long, required = true, num_args = 1..)]
        store: Vec<PathBuf>,
        #[arg(long)]
        prefetch: bool,
        #[arg(long)]
        vocab: PathBuf,
        #[arg(long)]
        qterms: PathBuf,
        #[arg(long)]
        requests: PathBuf,
        #[arg(long)]
        out: PathBuf,
    },
    /// E17: per query, B0 (exact top k over the frozen routed domain) and the certified shallow pass (pruning heap m,
    /// retained heap k, one certificate per domain range), single thread, `reps` interleaved passes, times per pass.
    /// JSONL out: qid, domain, b0 hits, retained hits, certificates, times (us), evaluated counts. Hits are
    /// [external id, score in impact units]; the index's score unit is in its meta.json.
    E17Shard {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 4)]
        budget: u32,
        #[arg(long)]
        m: usize,
        #[arg(long, default_value_t = 160)]
        k: usize,
        #[arg(long, default_value_t = 3)]
        reps: usize,
        #[arg(long)]
        floor: bool,
        /// Per-query routing budgets (lines "qid<TAB>budget"), overriding --budget for the queries listed.
        #[arg(long)]
        budgets: Option<PathBuf>,
        /// Run only "b0" or only "shallow" (separate processes for I/O accounting); any other value runs both,
        /// interleaved. Any value skips the untimed tie-complete reference. Default: both, with the reference.
        #[arg(long)]
        only: Option<String>,
        #[arg(long)]
        out: PathBuf,
    },
    /// E23 trace (crate index e23_trace): per query, the tail ranges' term bounds, blocks and page intervals.
    E23Trace {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 4)]
        budget: u32,
        /// Per-query budgets ("qid<TAB>budget"), overriding --budget
        #[arg(long)]
        budgets: Option<PathBuf>,
        #[arg(long, default_value_t = 8)]
        tail: usize,
        #[arg(long, default_value_t = 24)]
        max_pos: usize,
        /// C2's head prefetch size in KB (as SE_LOOKAHEAD_KB)
        #[arg(long, default_value_t = 32)]
        lookahead_kb: usize,
        #[arg(long)]
        out: PathBuf,
    },
    /// E20: the coordinator process (crate::e20). Sequential mode times one request at a time against the first worker
    /// and writes the selected sequences; load mode replays an arrival schedule against every worker.
    /// E24: evidence owner process: serve compressed pages of the given stores ("ID:PATH") on a Unix socket.
    E24Owner {
        #[arg(long, required = true, num_args = 1..)]
        store: Vec<String>,
        #[arg(long, default_value_t = 1)]
        generation: u32,
        #[arg(long)]
        sock: PathBuf,
    },
    /// E24: coordinator fetch over owners (manifest JSON: generation, socks, stores in merged order with owners,
    /// primary first), per request one call per owner, failover to the secondary, decode, untimed full check.
    E24Fetch {
        #[arg(long)]
        manifest: PathBuf,
        #[arg(long)]
        requests: PathBuf,
        #[arg(long, default_value_t = 2000)]
        timeout_ms: u64,
        /// read in-process from the stores instead of the owners (the monolithic control)
        #[arg(long)]
        control: bool,
        #[arg(long)]
        verify: bool,
        #[arg(long)]
        out: PathBuf,
    },
    E20Coord {
        #[arg(long, required = true, num_args = 1..)]
        store: Vec<PathBuf>,
        #[arg(long)]
        vocab: PathBuf,
        #[arg(long)]
        qterms: PathBuf,
        #[arg(long)]
        requests: PathBuf,
        /// The judge's query token ids, lines "qid<TAB>ids"
        #[arg(long)]
        qtok: PathBuf,
        /// Judge workers, host:port
        #[arg(long, required = true, num_args = 1..)]
        worker: Vec<String>,
        /// "sequential" or "load"
        #[arg(long, default_value = "sequential")]
        mode: String,
        #[arg(long, default_value_t = 0.0)]
        rate: f64,
        #[arg(long, default_value_t = 60.0)]
        seconds: f64,
        #[arg(long, default_value_t = 7)]
        seed: u64,
        #[arg(long)]
        bursty: bool,
        #[arg(long, default_value_t = 4)]
        threads: usize,
        /// Sequential mode: write the selected sequences here (se e13-select's format)
        #[arg(long)]
        selected: Option<PathBuf>,
        #[arg(long)]
        out: PathBuf,
    },
    /// E17: repairs. Requests JSONL {qid, floor, ranges}: exact top k of those ranges among documents scoring above
    /// `floor` (impact units), timed over `reps` passes. JSONL out: qid, hits, times (us).
    E17Repair {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        requests: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 160)]
        k: usize,
        #[arg(long, default_value_t = 3)]
        reps: usize,
        #[arg(long)]
        out: PathBuf,
    },
    /// E12: join prefix stores (same code) in the order given, as `se merge` joins indexes.
    PrefixCat {
        #[arg(long, required = true, num_args = 1..)]
        stores: Vec<PathBuf>,
        #[arg(long)]
        out: PathBuf,
    },
    /// E13h audit: a prefix store's page-length histogram, payload bytes by length, and its section sizes (JSON).
    PrefixStats {
        #[arg(long)]
        store: PathBuf,
    },
    /// E12: decode every page of a prefix store and compare it with a token file, id for id. Fails if the token file
    /// holds pages longer than the store keeps, unless `--allow-truncation` (a deliberately shorter store).
    PrefixCheck {
        #[arg(long)]
        store: PathBuf,
        #[arg(long)]
        tokens: PathBuf,
        #[arg(long)]
        allow_truncation: bool,
    },
    /// E12: time page lookups and decodes: sequential, `k` uniform random pages per request, or the pages listed in
    /// `ids` (one request per line, space-separated page numbers).
    PrefixBench {
        #[arg(long)]
        store: PathBuf,
        #[arg(long)]
        ids: Option<PathBuf>,
        #[arg(long, default_value_t = 160)]
        k: usize,
        #[arg(long, default_value_t = 2000)]
        requests: usize,
        #[arg(long, default_value_t = 7)]
        seed: u64,
    },
    /// Write rstats-R.bin: per-range impact mass and maximum of every list with at least
    /// `min_df` postings, so router features (`route-features`) need not decode long lists.
    RangeStats {
        #[arg(long)]
        index: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 4096)]
        min_df: u32,
    },
    /// E10 stage 0: analyzed query stems (with spans and df) or vocabulary word stems, as JSONL.
    E10Analyze {
        #[arg(long)]
        index: PathBuf,
        /// Queries TSV (qid<TAB>text): one line per query with its stems.
        #[arg(long)]
        queries: Option<PathBuf>,
        /// One word per line: its single stem (or null) and df.
        #[arg(long)]
        words: Option<PathBuf>,
        #[arg(long)]
        out: PathBuf,
    },
    /// E10 stage 0: exact literal and alternative pools (E10.md B3) for proposals
    /// (JSONL: qid, stems, weights, t_index, x), by full decoding. JSONL out.
    E10Pools {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        proposals: PathBuf,
        #[arg(long, default_value_t = 160)]
        k: usize,
        #[arg(long)]
        out: PathBuf,
        #[arg(long, default_value_t = default_threads())]
        threads: usize,
    },
    /// Write sketch.bin: each page's 1-bit embedding code, in internal doc order, from packed codes
    /// (.npy uint8, rows x bytes; row r = external id r, or ids[r] with --ids).
    Sketch {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        codes: PathBuf,
        #[arg(long)]
        ids: Option<PathBuf>,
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
    /// E28 (25A §7): exact top k on each query's frozen E17 domain with each hit's per-term weighted impacts (JSONL:
    /// qid, terms, hits [ext id, score, doc], c [[per-term impact]], sums_ok: every row sums to its hit's score).
    E28Trace {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 4)]
        budget: u32,
        #[arg(long)]
        budgets: Option<PathBuf>,
        #[arg(long, default_value_t = 320)]
        k: usize,
        #[arg(long)]
        out: PathBuf,
    },
    /// E31 (25B): verify every stored range maximum of the table against its list and write the generation manifest
    /// (DIR/e31-manifest.json) that binds the table to this index.
    E31Manifest {
        #[arg(long)]
        index: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
    },
    /// E31 exactness (untimed, one thread): per query, V/R/S/U replies compared field by field, the router's stored
    /// bounds against the direct bounds, and the single-shard plan + repair against the tie-complete exact head.
    E31Check {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 4)]
        budget: u32,
        #[arg(long)]
        budgets: Option<PathBuf>,
        #[arg(long, default_value_t = 4)]
        m: usize,
        #[arg(long, default_value_t = 160)]
        k: usize,
        #[arg(long)]
        floor: bool,
        #[arg(long)]
        manifest: Option<PathBuf>,
        #[arg(long)]
        out: PathBuf,
    },
    /// E31 bench: one long-lived process, warm-up then one measured pass of ARM with WORKERS threads (atomic ticket),
    /// per-request thread CPU and phase spans to OUT (TSV, ordinals only), a JSON header with process / cgroup
    /// counters on stdout. --arrivals: one scheduled offset (s) per measured request (open loop).
    E31Bench {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        warm: Option<PathBuf>,
        #[arg(long)]
        route: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 4)]
        budget: u32,
        #[arg(long)]
        budgets: Option<PathBuf>,
        #[arg(long, default_value_t = 4)]
        m: usize,
        #[arg(long, default_value_t = 160)]
        k: usize,
        #[arg(long)]
        floor: bool,
        #[arg(long)]
        arm: String,
        #[arg(long, default_value_t = 1)]
        workers: usize,
        #[arg(long)]
        manifest: Option<PathBuf>,
        #[arg(long)]
        arrivals: Option<PathBuf>,
        /// Per-request thread CPU only, no phase clocks.
        #[arg(long)]
        coarse: bool,
        /// 26A X11: pin worker w to CPU cpus[w % n] (comma-separated logical CPU ids).
        #[arg(long)]
        cpus: Option<String>,
        /// 27A E42, arm E only: original | legacy | defer | stream.
        #[arg(long, default_value = "original")]
        nomination: String,
        /// 27A E42: sidecar access for stream: normal | random | pread-random.
        #[arg(long, default_value = "normal")]
        champion_io: String,
        /// 27A E42: verify the champion manifest at startup (sidecar digest, geometry, sizes; timed apart).
        #[arg(long)]
        champion_manifest: Option<PathBuf>,
        /// 27A E44: interleave follow-ups: local | probe | proxy | complete1 | complete8.
        #[arg(long)]
        followup: Option<String>,
        #[arg(long, default_value_t = 16)]
        followup_lag: usize,
        /// The control: same job order and plan bookkeeping, no follow-up executed.
        #[arg(long)]
        followup_noop: bool,
        /// Only these parent ordinals get a follow-up (one per line).
        #[arg(long)]
        followup_ords: Option<PathBuf>,
        #[arg(long)]
        followup_out: Option<PathBuf>,
        /// 27B E48, arm U only: the learned range order (LightGBM text model) over the E42 sidecar blocks
        /// (--champion-io access mode; --champion-manifest verified at startup when given).
        #[arg(long)]
        route_model: Option<PathBuf>,
        /// 27C: the exact routing implementation (fast | reference).
        #[arg(long, default_value = "fast")]
        route_impl: String,
        #[arg(long)]
        out: PathBuf,
    },
    /// 25A §5 live loop: one shard as a line server on stdin/stdout. Requests (JSON per line): {"id", "op": "shallow",
    /// "q", "route", "budget", "m", "k"}, {"id", "op": "repair", "q", "ranges", "floor", "k"} or {"id", "op": "b0", "q",
    /// "route", "budget", "k"}; one JSON reply per request, flushed, with the elapsed microseconds.
    E17Serve {
        #[arg(long)]
        index: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long)]
        floor: bool,
        /// 26A: u (strict router-bound reuse with proof and retry), r (rollback) or legacy (the 25A path).
        #[arg(long, default_value = "legacy")]
        engine: String,
        #[arg(long)]
        manifest: Option<PathBuf>,
        #[arg(long)]
        stamp: Option<PathBuf>,
    },
    /// E38 (26A): the multi-worker line server over one immutable index (the shared request function of e17-serve),
    /// a bounded queue, per-request server timestamps and process counters written to --summary at end of input.
    E38Serve {
        #[arg(long)]
        index: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long)]
        floor: bool,
        #[arg(long, default_value = "u")]
        engine: String,
        #[arg(long)]
        manifest: Option<PathBuf>,
        #[arg(long)]
        stamp: Option<PathBuf>,
        #[arg(long, default_value_t = 4)]
        workers: usize,
        #[arg(long, default_value_t = 256)]
        queue: usize,
        #[arg(long)]
        summary: Option<PathBuf>,
        /// 27B E50, engine c: the champion manifest bound to this generation (verified at startup).
        #[arg(long)]
        champion_manifest: Option<PathBuf>,
        #[arg(long, default_value = "random")]
        champion_io: String,
        /// 27B E50, engine c: the logical shard this process serves (every request must name it).
        #[arg(long)]
        logical_shard: Option<u32>,
        /// E58: opt into the frozen fast I0 router inside strict U.
        #[arg(long)]
        route_model: Option<PathBuf>,
    },
    /// E58: check private, captured E38 wire replies with the reference route and exact search.
    /// 28E E68 pilot: serve every request of a query file through the U request path (arm U, original routes and
    /// budgets, no manifest), write one reply digest per ordinal, and print the resolved plan with trace counters.
    E68Pilot {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long)]
        budgets: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 4)]
        m: usize,
        #[arg(long, default_value_t = 160)]
        k: usize,
        #[arg(long)]
        out: PathBuf,
    },
    /// 28D E65: check every list's payload length against the next list's start (metadata only).
    E65Lists {
        #[arg(long)]
        index: PathBuf,
    },
    E58Audit {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        manifest: PathBuf,
        #[arg(long)]
        stamp: PathBuf,
        #[arg(long)]
        champion_manifest: Option<PathBuf>,
        #[arg(long)]
        route_model: Option<PathBuf>,
        #[arg(long)]
        requests: PathBuf,
        #[arg(long)]
        replies: PathBuf,
    },
    /// E40 (26A) v1 oracle, one shard: per query the routed domain, the accepted shallow reply (S path, proof and
    /// retry), B0 on the routed domain (R), on the domain one range wider (P = Q+4) and on the whole shard (H), and
    /// the range-champion proposals with their bounds and exact scores. Gzipped JSONL.
    E40V1 {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long)]
        budgets: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 160)]
        k: usize,
        #[arg(long, default_value_t = 4)]
        m: usize,
        #[arg(long)]
        floor: bool,
        #[arg(long)]
        cutoff: u32,
        #[arg(long)]
        out: PathBuf,
    },
    /// E39 (26A) pilot, one shard. `local`: seeds (ext<TAB>text) that live here get five terms from this shard's
    /// statistics and their 9 local neighbours. `global`: every seed's selected terms (ext<TAB>t1 t2 ...) queried here.
    /// `build`: construction accounting over sampled pages (ord<TAB>ext<TAB>text) with 1 and 4 workers.
    E39Pilot {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        mode: String,
        #[arg(long)]
        input: PathBuf,
        #[arg(long)]
        out: PathBuf,
        #[arg(long, default_value_t = 9)]
        k: usize,
    },
    /// E42 (27A): write the champion manifest (or verify it: --verify, all file digests).
    E42Manifest {
        #[arg(long)]
        index: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long)]
        verify: bool,
    },
    /// E42: every nomination mode (legacy, defer, stream with each sidecar access) against the E40 oracle per query:
    /// full nominee records, order, fallback and unseen key; the oracle decoded once per request.
    E42Check {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long)]
        budgets: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long)]
        manifest: Option<PathBuf>,
    },
    /// E44 (27A): untimed exactness of the follow-ups: each probe threshold (j = 1, 4, 16, open) and the local K-th
    /// plan with its floor against the same ranges at floor 0, filtered by the threshold; the local plan's merged top K
    /// against exhaustive scoring of the routed domain; completions against independent whole-list scores and [lo, hi].
    E44Check {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long)]
        budgets: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long)]
        manifest: Option<PathBuf>,
    },
    /// E43 (27A), one v1 shard: per query (qid<TAB>domain csv, the frozen route's domain) the generalized champion rule
    /// (--sel w4 | w5 | coord) with the full known ordering; --targets adds per-target traces. JSONL to --out.
    E43Run {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        domains: PathBuf,
        #[arg(long)]
        cutoff: u32,
        #[arg(long, default_value = "w4")]
        sel: String,
        #[arg(long, default_value_t = 8)]
        send: usize,
        #[arg(long)]
        targets: Option<PathBuf>,
        #[arg(long)]
        out: PathBuf,
    },
    /// E48 (27B): all-range interval summaries per query (queries file order) as little-endian i32 rows of
    /// se::e48 columns (OUT) with a JSON header (OUT.json); --dump N writes the first N queries' raw ranges to
    /// --dump-out for the differential check.
    E48Export {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        cutoff: u32,
        #[arg(long)]
        out: PathBuf,
        #[arg(long, default_value_t = 0)]
        dump: usize,
        #[arg(long)]
        dump_out: Option<PathBuf>,
    },
    /// E48 (27B) Gate 5: the compiled tree walk on raw little-endian f32 feature rows (COLS per row) -> f64 scores.
    E48Predict {
        #[arg(long)]
        model: PathBuf,
        #[arg(long)]
        features: PathBuf,
        #[arg(long, default_value_t = 41)]
        cols: usize,
        #[arg(long)]
        out: PathBuf,
    },
    /// E48 (27B, 27C) correctness on one shard: per request the serving-path features of the reference and the fast
    /// implementation against an independent decode-all extraction (cutoff = the table's min df): fallback codes,
    /// summaries, counts, 41-column rows, raw scores, routes; the domain size against the native route; the served
    /// U-with-model reply (proof, certified prefix, every returned hit's score recomputed independently, domain
    /// membership, external IDs); long-list classification against the range table; for the first --web requests the
    /// local whole-domain top-1/4/16 coverage of the model's domain, the native domain and the --ref-budgets domain.
    E48Check {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long)]
        budgets: PathBuf,
        #[arg(long)]
        ref_budgets: Option<PathBuf>,
        #[arg(long)]
        model: PathBuf,
        #[arg(long)]
        manifest: Option<PathBuf>,
        #[arg(long, default_value = "random")]
        champion_io: String,
        #[arg(long, default_value = "fast")]
        route_impl: String,
        #[arg(long, default_value_t = 256)]
        web: usize,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        /// partial counters every 100 requests (JSON, overwritten)
        #[arg(long)]
        progress: Option<PathBuf>,
        /// Private E61 replay only. Capture exact routed hits and both certified first waves.
        #[arg(long)]
        exact_out: Option<PathBuf>,
    },
    /// E53 (27C): the 41 E48 features of every eligible range from the decode-all extraction at --cutoff, the router
    /// statistics (stable ties) and the realized size of --budgets: little-endian rows (u32 query ordinal, u32 range,
    /// 41 f32) to --out; --compare-fast also checks the fast summaries, counts and rows against the reference.
    E53Features {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long)]
        budgets: PathBuf,
        #[arg(long)]
        cutoff: u32,
        #[arg(long)]
        out: PathBuf,
        #[arg(long)]
        compare_fast: bool,
    },
    /// E50 (27B): the direct E42 stream frame per request (no server) with independent exact scores (e43_trace) and
    /// external IDs of its nominees: JSONL {ord, digest, frame, domain, oracle: [[doc, exact, ext], ...]} (private).
    E50Direct {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long)]
        budgets: PathBuf,
        #[arg(long)]
        manifest: PathBuf,
        #[arg(long)]
        champion_manifest: PathBuf,
        #[arg(long, default_value = "random")]
        champion_io: String,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long)]
        out: PathBuf,
    },
    /// E40 (26A): build the range-champion sidecar rc40-R.bin (one streaming pass over the table's lists).
    E40Sidecar {
        #[arg(long)]
        index: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        /// Match the range-stats minimum df, scaled with shard size for E61.
        #[arg(long, default_value_t = 4096)]
        cutoff: u32,
    },
    /// E40: production nomination (sidecar + kept short lists) against the oracle (cutoff = table min-df) per query.
    E40Check {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        queries: PathBuf,
        #[arg(long)]
        route: PathBuf,
        #[arg(long)]
        budgets: PathBuf,
        #[arg(long, default_value_t = 64)]
        ranges: u32,
        #[arg(long, default_value_t = 4096)]
        cutoff: u32,
        #[arg(long)]
        manifest: Option<PathBuf>,
    },
    /// E38: stream every generation file once and write a stamp binding their digests, sizes and mtimes to the manifest.
    E38Verify {
        #[arg(long)]
        index: PathBuf,
        #[arg(long)]
        manifest: PathBuf,
        #[arg(long)]
        stamp: PathBuf,
    },
    /// E30: the production snippet's raw window for each JSONL line {key, text, query}; writes {key, start, end}
    /// (UTF-8 byte offsets into text).
    SnippetSpans {
        #[arg(long)]
        input: PathBuf,
        #[arg(long)]
        out: PathBuf,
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
        /// Also look up a 2-4 word query's words joined ("home depot" -> "homedepot").
        #[arg(long)]
        concat: bool,
        /// Query weight of a separate field, NAME=W (default 1 each; 0 skips it).
        #[arg(long = "sep-weight")]
        sep_weights: Vec<String>,
        /// Enable the loopback admin endpoints (generation swap and rollback).
        #[arg(long)]
        admin: bool,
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
    /// Anytime ranking: mean ranges visited, and share of queries the budget cut short.
    mean_ranges: f64,
    budget_hit_share: f64,
    /// With --floor: share of queries that ran again because the floor left fewer than k results.
    floor_fallback_share: f64,
    /// Major page faults (disk reads) during the one-at-a-time latency pass, per query.
    latency_major_faults: f64,
    threads: usize,
    throughput_qps: f64,
    run_file: Option<String>,
}

/// How queries are evaluated: an algorithm over the whole shard, or anytime ranking over
/// `ranges` doc-id ranges with a budget of ranges.
#[derive(Clone, Copy)]
struct Mode<'a> {
    algo: Algo,
    ranges: u32,
    budget: u32,
    /// Router output: per query id, the ranges to visit in order.
    routes: Option<&'a HashMap<String, Vec<u32>>>,
    /// Sketch re-rank of the first stage's top pages.
    rr: Option<&'a Rerank>,
}

struct Rerank {
    sketch: se::sketch::Sketch,
    tables: HashMap<String, se::sketch::QueryTable>,
    depth: usize,
    lambda: f64,
}

impl Mode<'_> {
    /// The query's top `k` as (doc, score): the first stage's, or after the sketch re-rank.
    fn run(
        &self,
        index: &Index,
        qid: &str,
        q: &str,
        k: usize,
    ) -> (Vec<(u32, f64)>, se::query::QueryStats) {
        let depth = self.rr.map_or(k, |r| r.depth.max(k));
        let (hits, st) = if self.ranges > 0 {
            let route = self.routes.and_then(|r| r.get(qid)).map(|v| v.as_slice());
            index.search_routed(q, depth, self.ranges, self.budget, route)
        } else {
            index.search(q, depth, self.algo)
        };
        let mut v: Vec<(u32, f64)> = hits
            .iter()
            .map(|h| (h.doc, index.score_value(h.score)))
            .collect();
        if let Some(rr) = self.rr {
            if let Some(t) = rr.tables.get(qid) {
                let n = rr.depth.min(v.len());
                let mut head = se::sketch::rerank(&rr.sketch, t, &v[..n], rr.lambda);
                head.extend_from_slice(&v[n..]);
                v = head;
            }
        }
        v.truncate(k);
        (v, st)
    }

    fn name(&self) -> String {
        let base = if self.ranges > 0 {
            format!(
                "anytime-r{}-b{}{}",
                self.ranges,
                self.budget,
                if self.routes.is_some() { "-routed" } else { "" }
            )
        } else {
            self.algo.to_string()
        };
        match self.rr {
            Some(r) => format!("{base}+sketch{}-fuse{}", r.depth, r.lambda),
            None => base,
        }
    }
}

/// Router output file: `qid<TAB>r1,r2,...` per line.
/// E31: requests in file order with the frozen route and budget (a precomputed domain for the B0 / REPAIR proxies).
fn e31_reqs(
    ix: &Index,
    queries: &Path,
    route: &Path,
    budget: u32,
    budgets: Option<&Path>,
    ranges: u32,
    with_domain: bool,
) -> Result<Vec<se::e31::Req>> {
    let qs = read_queries(queries)?;
    let routes = read_routes(route)?;
    let mut per: HashMap<String, u32> = HashMap::new();
    if let Some(p) = budgets {
        for line in open_lines(p)?.lines() {
            let line = line?;
            if let Some((qid, b)) = line.split_once('\t') {
                per.insert(qid.to_string(), b.trim().parse::<u32>()?);
            }
        }
    }
    let mut out = Vec::with_capacity(qs.len());
    for (qid, q) in qs {
        // an unrepresented query keeps the explicit empty route (an empty domain), never a default fixed route
        let r = routes.get(&qid).cloned().unwrap_or_default();
        anyhow::ensure!(
            r.iter().all(|&x| x < ranges),
            "route of {qid} names a range outside 0..{ranges}"
        );
        let b = *per.get(&qid).unwrap_or(&budget);
        let dom = with_domain.then(|| ix.e17_domain(&q, ranges, b, &r));
        out.push(se::e31::Req {
            q,
            route: r,
            budget: b,
            dom,
        });
    }
    Ok(out)
}

/// E31: None when the manifest validates (U may reuse the stored bounds), else the reason it may not.
fn e31_reuse(ix: &Index, dir: &Path, manifest: Option<&Path>) -> Result<Option<String>> {
    let Some(p) = manifest else {
        return Ok(Some("no manifest given".into()));
    };
    let m: se::e31::Manifest = serde_json::from_slice(&std::fs::read(p)?)?;
    se::e31::validate_manifest(ix, dir, &m)
}

fn read_routes(path: &Path) -> Result<HashMap<String, Vec<u32>>> {
    let mut m = HashMap::new();
    for line in open_lines(path)?.lines() {
        let line = line?;
        if let Some((qid, rs)) = line.split_once('\t') {
            let v = rs
                .split(',')
                .filter(|s| !s.is_empty())
                .map(|s| s.parse::<u32>())
                .collect::<std::result::Result<Vec<_>, _>>()?;
            m.insert(qid.to_string(), v);
        }
    }
    Ok(m)
}

#[allow(clippy::too_many_arguments)]
fn search_cmd(
    index: &Index,
    queries: &[(String, String)],
    k: usize,
    run: Option<&Path>,
    times: Option<&Path>,
    latency_k: usize,
    threads: usize,
    mode: Mode,
    tag: &str,
) -> Result<SearchReport> {
    for (qid, q) in queries.iter().take(100) {
        mode.run(index, qid, q, latency_k);
    }
    let mut lat = Vec::with_capacity(queries.len());
    let faults0 = se::util::major_faults();
    let (mut terms, mut postings, mut evaluated) = (0u64, 0u64, 0u64);
    let (mut ranges, mut budget_hits, mut fallbacks) = (0u64, 0u64, 0u64);
    for (qid, q) in queries {
        let t = Instant::now();
        let (_, st) = mode.run(index, qid, q, latency_k);
        lat.push(t.elapsed().as_secs_f64() * 1e3);
        terms += st.terms as u64;
        postings += st.postings;
        evaluated += st.evaluated;
        ranges += st.ranges as u64;
        budget_hits += st.budget_hit as u64;
        fallbacks += st.floor_fallback as u64;
    }
    if let Some(path) = times {
        let mut w = BufWriter::new(File::create(path)?);
        for ((qid, _), ms) in queries.iter().zip(&lat) {
            writeln!(w, "{qid}\t{ms:.4}")?;
        }
        w.flush()?;
    }
    let nq = queries.len().max(1) as f64;
    let latency_major_faults = (se::util::major_faults() - faults0) as f64 / nq;
    let mean_ms = lat.iter().sum::<f64>() / nq;
    lat.sort_by(|a, b| a.total_cmp(b));

    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(threads)
        .build()?;
    let t = Instant::now();
    pool.install(|| {
        queries.par_iter().for_each(|(qid, q)| {
            mode.run(index, qid, q, latency_k);
        })
    });
    let throughput_qps = queries.len() as f64 / t.elapsed().as_secs_f64();

    if let Some(path) = run {
        let rows: Vec<String> = pool.install(|| {
            queries
                .par_iter()
                .map(|(qid, q)| {
                    let (hits, _) = mode.run(index, qid, q, k);
                    let mut s = String::new();
                    for (rank, &(doc, score)) in hits.iter().enumerate() {
                        s.push_str(&format!(
                            "{qid} Q0 {} {} {:.6} {tag}\n",
                            index.ext_id(doc),
                            rank + 1,
                            score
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
        algo: mode.name(),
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
        mean_ranges: ranges as f64 / nq,
        budget_hit_share: budget_hits as f64 / nq,
        floor_fallback_share: fallbacks as f64 / nq,
        latency_major_faults,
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
            vectors,
        } => {
            let mut cfg = BuildConfig::new(out);
            cfg.vectors = vectors;
            cfg.threads = threads;
            cfg.mem_mb = mem_mb;
            cfg.fields = if vectors {
                vec![FieldSpec::parse("vector:1:0")?]
            } else {
                fields
                    .iter()
                    .map(|f| FieldSpec::parse(f))
                    .collect::<Result<_>>()?
            };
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
            ranges,
            budget,
            route,
            times,
            concat,
            sep_weights,
            floor,
            sketch,
            qvec,
            rerank,
            fuse,
        } => {
            let dir = index.clone();
            let mut index = Index::open(&index)?;
            index.opts.set(concat, &sep_weights)?;
            index.opts.floor = floor;
            let qs = read_queries(&queries)?;
            let routes = route.as_deref().map(read_routes).transpose()?;
            let rr = if sketch {
                let sk = se::sketch::Sketch::open(&dir)?
                    .context("--sketch: the index has no sketch.bin (se sketch)")?;
                anyhow::ensure!(
                    sk.docs() == index.meta.docs,
                    "sketch.bin has {} pages, the index {}",
                    sk.docs(),
                    index.meta.docs
                );
                let qv = se::sketch::read_query_vectors(&qvec.context("--sketch needs --qvec")?)?;
                anyhow::ensure!(
                    qv.len() == qs.len(),
                    "--qvec has {} rows for {} queries",
                    qv.len(),
                    qs.len()
                );
                anyhow::ensure!(
                    qv[0].len() == sk.dims(),
                    "query vectors have {} dims, sketches {}",
                    qv[0].len(),
                    sk.dims()
                );
                let tables = qs
                    .iter()
                    .zip(&qv)
                    .map(|((qid, _), v)| (qid.clone(), se::sketch::QueryTable::new(v)))
                    .collect();
                Some(Rerank {
                    sketch: sk,
                    tables,
                    depth: rerank,
                    lambda: fuse,
                })
            } else {
                None
            };
            let mode = Mode {
                algo,
                ranges,
                budget,
                routes: routes.as_ref(),
                rr: rr.as_ref(),
            };
            let report = search_cmd(
                &index,
                &qs,
                k,
                run.as_deref(),
                times.as_deref(),
                latency_k,
                threads,
                mode,
                &tag,
            )?;
            println!("{}", serde_json::to_string_pretty(&report)?);
        }
        Cmd::RouteFeatures {
            index,
            queries,
            ranges,
            out,
            run,
            threads,
        } => {
            let index = Index::open(&index)?;
            let qs = read_queries(&queries)?;
            let pool = rayon::ThreadPoolBuilder::new()
                .num_threads(threads)
                .build()?;
            let (t, faults0) = (std::time::Instant::now(), se::util::major_faults());
            let feats: Vec<(Vec<u32>, Vec<u64>)> = pool.install(|| {
                qs.par_iter()
                    .map(|(_, q)| index.range_features(q, ranges))
                    .collect()
            });
            let (secs, faults) = (
                t.elapsed().as_secs_f64(),
                se::util::major_faults() - faults0,
            );
            // time to compute the features (with --threads 1: per query, one at a time), not to write them
            println!(
                "{}",
                serde_json::json!({"queries": qs.len(), "threads": threads,
                    "mean_ms": secs * 1e3 / qs.len().max(1) as f64,
                    "major_faults": faults as f64 / qs.len().max(1) as f64})
            );
            let rows: Vec<String> = qs
                .iter()
                .zip(feats)
                .map(|((qid, _), (ub, mass))| {
                    serde_json::json!({"qid": qid, "ub": ub, "mass": mass}).to_string()
                })
                .collect();
            let mut w = BufWriter::new(File::create(&out)?);
            for r in rows {
                writeln!(w, "{r}")?;
            }
            w.flush()?;
            if let Some(run) = run {
                // ext id -> internal doc -> range, for the docs a run lists
                let mut by_ext = HashMap::with_capacity(index.meta.docs as usize);
                for d in 0..index.meta.docs {
                    by_ext.insert(index.ext_id(d), d);
                }
                let path = out.with_extension("ranges.tsv");
                let mut w = BufWriter::new(File::create(&path)?);
                for line in open_lines(&run)?.lines() {
                    let line = line?;
                    let f: Vec<&str> = line.split_whitespace().collect();
                    if f.len() >= 4 {
                        if let Some(&d) = f[2].parse::<u64>().ok().and_then(|e| by_ext.get(&e)) {
                            writeln!(w, "{}\t{}\t{}", f[0], f[3], index.range_of(d, ranges))?;
                        }
                    }
                }
                w.flush()?;
            }
        }
        Cmd::Merge { index, out, codec } => {
            let meta = se::merge::merge(&index, &out, codec)?;
            println!("{}", serde_json::to_string_pretty(&meta)?);
        }
        Cmd::Rewrite {
            index,
            out,
            order,
            urls,
            seed,
            bp_iters,
            bp_leaf,
            bp_depth,
            bp_chunk,
            prune,
            impact_bits,
            codec,
            interpolative,
            threads,
        } => {
            rayon::ThreadPoolBuilder::new()
                .num_threads(threads)
                .build_global()?;
            let mut steps = Vec::new();
            for s in order.iter().filter(|s| !s.is_empty() && *s != "none") {
                steps.push(match s.as_str() {
                    "random" => OrderStep::Random { seed },
                    "url" => OrderStep::Url {
                        urls: urls.clone().context("--order url needs --urls")?,
                    },
                    "bp" => OrderStep::Bisection(BpConfig {
                        iters: bp_iters,
                        leaf: bp_leaf,
                        max_depth: bp_depth,
                        chunk: bp_chunk,
                        ..BpConfig::default()
                    }),
                    other => anyhow::bail!("unknown order step {other:?}: random, url or bp"),
                });
            }
            let cfg = RewriteConfig {
                out,
                order: steps,
                prune_mass: prune,
                impact_bits,
                codec,
                estimate_interpolative: interpolative,
            };
            let meta = rewrite(&index, &cfg)?;
            println!("{}", serde_json::to_string_pretty(&meta)?);
        }
        Cmd::PrefixBuild {
            train,
            codebook,
            save_codebook,
            context_model,
            tokens,
            out,
            tokenizer,
            vocab,
            max_tokens,
        } => {
            anyhow::ensure!(
                [train.is_some(), codebook.is_some(), context_model.is_some()]
                    .iter()
                    .filter(|x| **x)
                    .count()
                    == 1,
                "give exactly one of --train, --codebook and --context-model"
            );
            let lens: Vec<u8> = match (train, codebook) {
                (None, None) => Vec::new(),
                (Some(train), None) => {
                    let mut freq = vec![0u64; vocab];
                    for p in se::prefix::read_tokens(&train)? {
                        for t in p {
                            *freq
                                .get_mut(t as usize)
                                .context("training token outside the vocabulary")? += 1;
                        }
                    }
                    se::prefix::code_lengths(&freq)
                }
                (None, Some(cb)) => {
                    std::fs::read(&cb).with_context(|| format!("read {}", cb.display()))?
                }
                _ => anyhow::bail!("give exactly one of --train and --codebook"),
            };
            if let Some(p) = save_codebook {
                std::fs::write(&p, &lens)?;
            }
            let tok_id = se::prefix::fnv1a(tokenizer.as_bytes());
            let mut w = match context_model {
                Some(cm) => {
                    let raw =
                        std::fs::read(&cm).with_context(|| format!("read {}", cm.display()))?;
                    se::prefix::PrefixWriter::with_model(
                        se::prefix::Model::Context(se::prefix::ContextModel::from_bytes(&raw)?),
                        tok_id,
                        max_tokens,
                    )?
                }
                None => se::prefix::PrefixWriter::new(&lens, tok_id, max_tokens)?,
            };
            for p in se::prefix::read_tokens(&tokens)? {
                w.push(&p[..p.len().min(max_tokens)])?;
            }
            let st = w.finish(&out)?;
            println!("{}", serde_json::to_string_pretty(&st)?);
        }
        Cmd::E13Select {
            store,
            prefetch,
            vocab,
            qterms,
            requests,
            out,
        } => {
            let parts: Vec<se::prefix::PrefixStore> = store
                .iter()
                .map(|p| se::prefix::PrefixStore::open(p))
                .collect::<Result<_>>()?;
            for p in &parts {
                p.advise_random()?;
            }
            let mut firsts = Vec::with_capacity(parts.len() + 1);
            firsts.push(0usize);
            for p in &parts {
                firsts.push(firsts.last().unwrap() + p.pages);
            }
            // global page id -> (store, page in that store)
            let at = |d: usize| -> Result<(&se::prefix::PrefixStore, usize)> {
                anyhow::ensure!(
                    d < *firsts.last().unwrap(),
                    "page {d} out of range ({} pages)",
                    firsts.last().unwrap()
                );
                let i = firsts.partition_point(|&f| f <= d) - 1;
                Ok((&parts[i], d - firsts[i]))
            };
            let vocab: Vec<String> = std::fs::read_to_string(&vocab)?
                .lines()
                .map(|l| l.to_owned())
                .collect();
            let sep = vocab
                .iter()
                .position(|t| t == ".")
                .context("vocabulary has no \".\"")? as u16;
            let mut qs: HashMap<String, Vec<(String, f64)>> = HashMap::new();
            for line in open_lines(&qterms)?.lines() {
                let v: serde_json::Value = serde_json::from_str(&line?)?;
                let mut terms = Vec::new();
                for st in v["terms"].as_array().context("terms")? {
                    terms.push((
                        st[0].as_str().context("term")?.to_owned(),
                        st[1].as_f64().context("idf")?,
                    ));
                }
                qs.insert(v["qid"].as_str().context("qid")?.to_owned(), terms);
            }
            let mut sel = se::evidence::Selector::new(vocab, sep);
            let mut w = BufWriter::new(File::create(&out)?);
            let mut buf = Vec::new();
            let (mut dec_ms, mut sel_ms, mut reqs, mut pairs, mut changed) =
                (Vec::new(), Vec::new(), 0usize, 0usize, 0usize);
            for line in open_lines(&requests)?.lines() {
                let line = line?;
                let (qid, pages) = line.split_once('\t').context("request line")?;
                let terms = qs
                    .get(qid)
                    .with_context(|| format!("no terms for query {qid}"))?;
                let pages: Vec<usize> = pages
                    .split_whitespace()
                    .map(|x| x.parse())
                    .collect::<Result<_, _>>()?;
                let t0 = std::time::Instant::now();
                if prefetch {
                    for &d in &pages {
                        let (s, i) = at(d)?;
                        s.prefetch(i)?;
                    }
                }
                let mut decoded = Vec::with_capacity(pages.len());
                for &d in &pages {
                    let (s, i) = at(d)?;
                    s.get(i, &mut buf)?;
                    decoded.push(buf.clone());
                }
                let t1 = std::time::Instant::now();
                let q = sel.query(terms);
                let mut picked = Vec::with_capacity(pages.len());
                for ids in &decoded {
                    picked.push(sel.select(&q, ids));
                }
                let t2 = std::time::Instant::now();
                dec_ms.push((t1 - t0).as_secs_f64() * 1e3);
                sel_ms.push((t2 - t1).as_secs_f64() * 1e3);
                for (&d, (ids, ch)) in pages.iter().zip(&picked) {
                    let txt: Vec<String> = ids.iter().map(|x| x.to_string()).collect();
                    writeln!(w, "{qid} {d} {} {}", *ch as u8, txt.join(" "))?;
                    changed += *ch as usize;
                }
                reqs += 1;
                pairs += pages.len();
            }
            w.flush()?;
            let mean = |v: &[f64]| v.iter().sum::<f64>() / v.len().max(1) as f64;
            let pct = |v: &[f64], p: f64| {
                let mut s = v.to_vec();
                s.sort_by(|a, b| a.total_cmp(b));
                percentile(&s, p)
            };
            let tot: Vec<f64> = dec_ms.iter().zip(&sel_ms).map(|(a, b)| a + b).collect();
            println!(
                "{}",
                serde_json::json!({"requests": reqs, "pairs": pairs, "changed": changed, "stores": parts.len(),
                "pages": firsts.last(), "prefetch": prefetch,
                "decode_ms_per_request": mean(&dec_ms), "select_ms_per_request": mean(&sel_ms),
                "select_ms_p99": pct(&sel_ms, 99.0),
                "decode_ms": {"p50": pct(&dec_ms, 50.0), "p95": pct(&dec_ms, 95.0), "p99": pct(&dec_ms, 99.0)},
                "select_ms": {"p50": pct(&sel_ms, 50.0), "p95": pct(&sel_ms, 95.0), "p99": pct(&sel_ms, 99.0)},
                "total_ms": {"mean": mean(&tot), "p50": pct(&tot, 50.0), "p95": pct(&tot, 95.0), "p99": pct(&tot, 99.0)}})
            );
        }
        Cmd::E17Shard {
            index,
            queries,
            route,
            ranges,
            budget,
            m,
            k,
            reps,
            floor,
            budgets,
            only,
            out,
        } => {
            let run_b0 = only.as_deref() != Some("shallow");
            let run_sh = only.as_deref() != Some("b0");
            let mut ix = Index::open(&index)?;
            ix.opts.floor = floor;
            let qs = read_queries(&queries)?;
            let routes = read_routes(&route)?;
            let per_query: HashMap<String, u32> = match &budgets {
                Some(p) => {
                    let mut m = HashMap::new();
                    for line in open_lines(p)?.lines() {
                        let line = line?;
                        if let Some((qid, b)) = line.split_once('\t') {
                            m.insert(qid.to_string(), b.trim().parse::<u32>()?);
                        }
                    }
                    m
                }
                None => HashMap::new(),
            };
            let doms: Vec<Vec<usize>> = qs
                .iter()
                .map(|(qid, q)| {
                    let r = routes.get(qid).cloned().unwrap_or_default();
                    ix.e17_domain(q, ranges, *per_query.get(qid).unwrap_or(&budget), &r)
                })
                .collect();
            let n = qs.len();
            let (mut b0_us, mut sh_us) = (vec![Vec::new(); n], vec![Vec::new(); n]);
            let (mut b0, mut sh) = (vec![None; n], vec![None; n]);
            for rep in 0..reps {
                for pass in 0..2 {
                    let shallow_first = (rep % 2 == 1) ^ (pass == 1);
                    if (shallow_first && !run_sh) || (!shallow_first && !run_b0) {
                        continue;
                    }
                    for (i, (_, q)) in qs.iter().enumerate() {
                        let t = std::time::Instant::now();
                        if shallow_first {
                            let r = ix.e17_shallow(q, m, k, ranges, &doms[i]);
                            sh_us[i].push(t.elapsed().as_secs_f64() * 1e6);
                            sh[i] = Some(r);
                        } else {
                            let r = ix.e17_exact(q, k, ranges, &doms[i]);
                            b0_us[i].push(t.elapsed().as_secs_f64() * 1e6);
                            b0[i] = Some(r);
                        }
                    }
                }
            }
            let mut w = BufWriter::new(File::create(&out)?);
            let hits = |v: &[se::query::Hit]| -> Vec<(u64, u32, u32)> {
                v.iter()
                    .map(|h| (ix.ext_id(h.doc), h.score, h.doc))
                    .collect()
            };
            for i in 0..n {
                let empty_b0 = (Vec::new(), se::query::QueryStats::default());
                let empty_sh = (Vec::new(), Vec::new(), se::query::QueryStats::default());
                let (bh, bst) = b0[i].as_ref().unwrap_or(&empty_b0);
                let (rh, certs, sst) = sh[i].as_ref().unwrap_or(&empty_sh);
                // tie-complete reference (untimed): every document of the domain scoring at least B0's k-th score, so
                // the coordinator can take the top k under the total order (score, then the lower external id)
                let tie_ref = if only.is_some() {
                    bh.clone()
                } else {
                    ix.e17_repair(&qs[i].1, k, ranges, &doms[i], 0).0
                };
                writeln!(
                    w,
                    "{}",
                    serde_json::json!({"qid": qs[i].0, "domain": doms[i], "b0": hits(bh), "retained": hits(rh),
                    "certs": certs, "b0_us": b0_us[i], "sh_us": sh_us[i], "b0_evaluated": bst.evaluated,
                    "sh_evaluated": sst.evaluated, "b0_fallback": bst.floor_fallback, "ref": hits(&tie_ref)})
                )?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"queries": n, "m": m, "k": k, "budget": budget, "score_unit": ix.meta.score_unit})
            );
        }
        Cmd::E23Trace {
            index,
            queries,
            route,
            ranges,
            budget,
            budgets,
            tail,
            max_pos,
            lookahead_kb,
            out,
        } => {
            let ix = Index::open(&index)?;
            let qs = read_queries(&queries)?;
            let routes = read_routes(&route)?;
            let mut per_query: HashMap<String, u32> = HashMap::new();
            if let Some(p) = &budgets {
                for line in open_lines(p)?.lines() {
                    let line = line?;
                    if let Some((qid, b)) = line.split_once('\t') {
                        per_query.insert(qid.to_string(), b.trim().parse::<u32>()?);
                    }
                }
            }
            let mut w = BufWriter::new(File::create(&out)?);
            for (qid, q) in &qs {
                let r = routes.get(qid).cloned().unwrap_or_default();
                let b = *per_query.get(qid).unwrap_or(&budget);
                let mut v = ix.e23_trace(q, ranges, b, &r, tail, max_pos, lookahead_kb * 1024);
                v["qid"] = serde_json::json!(qid);
                v["budget"] = serde_json::json!(b);
                writeln!(w, "{v}")?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"queries": qs.len(), "tail": tail, "max_pos": max_pos})
            );
        }
        Cmd::E24Owner {
            store,
            generation,
            sock,
        } => {
            let stores: Vec<(u32, PathBuf)> = store
                .iter()
                .map(|x| {
                    let (i, p) = x.split_once(':').context("--store ID:PATH")?;
                    Ok((i.parse()?, PathBuf::from(p)))
                })
                .collect::<Result<_>>()?;
            se::e24::serve(&stores, generation, &sock)?;
        }
        Cmd::E24Fetch {
            manifest,
            requests,
            timeout_ms,
            control,
            verify,
            out,
        } => {
            let m: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(&manifest)?)?;
            let generation = m["generation"].as_u64().context("generation")? as u32;
            let socks: Vec<PathBuf> = m["socks"]
                .as_array()
                .context("socks")?
                .iter()
                .map(|v| PathBuf::from(v.as_str().unwrap_or_default()))
                .collect();
            let stores: Vec<se::e24::StoreSpec> = m["stores"]
                .as_array()
                .context("stores")?
                .iter()
                .map(|v| se::e24::StoreSpec {
                    id: v["id"].as_u64().unwrap_or(0) as u32,
                    path: PathBuf::from(v["path"].as_str().unwrap_or_default()),
                    owners: v["owners"]
                        .as_array()
                        .map(|a| a.iter().map(|x| x.as_u64().unwrap_or(0) as usize).collect())
                        .unwrap_or_default(),
                })
                .collect();
            let reqs: Vec<Vec<usize>> = open_lines(&requests)?
                .lines()
                .map(|l| {
                    let l = l?;
                    let ids = l.split('\t').nth(1).unwrap_or("");
                    Ok(ids
                        .split_whitespace()
                        .map(|x| x.parse())
                        .collect::<Result<Vec<usize>, _>>()?)
                })
                .collect::<Result<_>>()?;
            let mut r = se::e24::fetch(
                &stores,
                &socks,
                &reqs,
                generation,
                std::time::Duration::from_millis(timeout_ms),
                control,
                verify,
            )?;
            r.latencies_ms.sort_by(|a, b| a.total_cmp(b));
            let mean = r.latencies_ms.iter().sum::<f64>() / r.latencies_ms.len().max(1) as f64;
            let j = serde_json::json!({
                "control": control, "requests": r.requests, "pages": r.pages, "bytes": r.bytes, "owner_calls": r.owner_calls,
                "failovers": r.failovers, "drops": r.drops, "owners_marked_down": r.owners_marked_down,
                "checked": r.checked, "mismatches": r.mismatches,
                "lat_ms": {"mean": mean, "p50": percentile(&r.latencies_ms, 50.0), "p95": percentile(&r.latencies_ms, 95.0),
                           "p99": percentile(&r.latencies_ms, 99.0), "max": r.latencies_ms.last().copied().unwrap_or(0.0)}
            });
            std::fs::write(&out, serde_json::to_string_pretty(&j)?)?;
            println!("{j}");
        }
        Cmd::E20Coord {
            store,
            vocab,
            qterms,
            requests,
            qtok,
            worker,
            mode,
            rate,
            seconds,
            seed,
            bursty,
            threads,
            selected,
            out,
        } => {
            let vocab: Vec<String> = std::fs::read_to_string(&vocab)?
                .lines()
                .map(|l| l.to_owned())
                .collect();
            let c = std::sync::Arc::new(se::e20::Coord::open(&store, vocab)?);
            let jobs = std::sync::Arc::new(se::e20::read_jobs(&requests, &qterms, &qtok)?);
            let recs = if mode == "sequential" {
                se::e20::sequential(&c, &jobs, &worker[0], selected.as_ref())?
            } else {
                let arr = se::e20::schedule(rate, seconds, bursty, seed);
                se::e20::load(c.clone(), jobs.clone(), &worker, &arr, threads)?
            };
            let mut w = BufWriter::new(File::create(&out)?);
            for r in &recs {
                writeln!(w, "{r}")?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"mode": mode, "requests": recs.len(), "jobs": jobs.len(), "workers": worker.len()})
            );
        }
        Cmd::E17Repair {
            index,
            queries,
            requests,
            ranges,
            k,
            reps,
            out,
        } => {
            let ix = Index::open(&index)?;
            let qs: HashMap<String, String> = read_queries(&queries)?.into_iter().collect();
            let mut reqs = Vec::new();
            for line in open_lines(&requests)?.lines() {
                let v: serde_json::Value = serde_json::from_str(&line?)?;
                let qid = v["qid"].as_str().context("qid")?.to_owned();
                let floor = v["floor"].as_u64().context("floor")? as u32;
                let rs: Vec<usize> = v["ranges"]
                    .as_array()
                    .context("ranges")?
                    .iter()
                    .map(|x| x.as_u64().unwrap() as usize)
                    .collect();
                reqs.push((qid, floor, rs));
            }
            let mut us = vec![Vec::new(); reqs.len()];
            let mut res = vec![None; reqs.len()];
            for _ in 0..reps {
                for (i, (qid, floor, rs)) in reqs.iter().enumerate() {
                    let q = qs.get(qid).with_context(|| format!("no query {qid}"))?;
                    let t = std::time::Instant::now();
                    let r = ix.e17_repair(q, k, ranges, rs, *floor);
                    us[i].push(t.elapsed().as_secs_f64() * 1e6);
                    res[i] = Some(r);
                }
            }
            let mut w = BufWriter::new(File::create(&out)?);
            for (i, (qid, floor, rs)) in reqs.iter().enumerate() {
                let (h, st) = res[i].as_ref().unwrap();
                let hits: Vec<(u64, u32, u32)> = h
                    .iter()
                    .map(|x| (ix.ext_id(x.doc), x.score, x.doc))
                    .collect();
                writeln!(
                    w,
                    "{}",
                    serde_json::json!({"qid": qid, "floor": floor, "ranges": rs, "hits": hits, "us": us[i], "evaluated": st.evaluated})
                )?;
            }
            w.flush()?;
        }
        Cmd::PrefixCat { stores, out } => {
            let parts: Vec<se::prefix::PrefixStore> = stores
                .iter()
                .map(|p| se::prefix::PrefixStore::open(p))
                .collect::<Result<_>>()?;
            let first = parts.first().context("no stores")?;
            let stored = first.model().stored().to_vec();
            for (p, path) in parts.iter().zip(&stores) {
                anyhow::ensure!(
                    p.model().stored() == stored.as_slice()
                        && p.tokenizer == first.tokenizer
                        && p.max_tokens == first.max_tokens,
                    "{} has a different code, tokenizer or maximum",
                    path.display()
                );
            }
            let model = match &stored[..4] {
                b"SECM" => {
                    se::prefix::Model::Context(se::prefix::ContextModel::from_bytes(&stored)?)
                }
                _ => se::prefix::Model::Static(se::prefix::Code::new(&stored)?),
            };
            let mut w =
                se::prefix::PrefixWriter::with_model(model, first.tokenizer, first.max_tokens)?;
            let mut buf = Vec::new();
            for p in &parts {
                for d in 0..p.pages {
                    p.get(d, &mut buf)?;
                    w.push(&buf)?;
                }
            }
            println!("{}", serde_json::to_string_pretty(&w.finish(&out)?)?);
        }
        Cmd::PrefixStats { store } => {
            let s = se::prefix::PrefixStore::open(&store)?;
            let mut hist = vec![0u64; 256];
            let mut bytes_by_len = vec![0u64; 256];
            for d in 0..s.pages {
                let n = s.count(d);
                hist[n] += 1;
                bytes_by_len[n] += s.payload_bytes(d)? as u64;
            }
            let (head, table, offs, counts, payload) = s.sections();
            let tokens: u64 = hist.iter().enumerate().map(|(n, c)| n as u64 * c).sum();
            println!(
                "{}",
                serde_json::json!({"pages": s.pages, "max_tokens": s.max_tokens, "tokens": tokens,
                "header_and_model": head, "group_table": table, "offsets": offs, "counts": counts, "payload": payload,
                "file_bytes": head + table + offs + counts + payload,
                "payload_bits_per_token": payload as f64 * 8.0 / tokens.max(1) as f64,
                "count_histogram": hist, "payload_bytes_by_count": bytes_by_len})
            );
        }
        Cmd::PrefixCheck {
            store,
            tokens,
            allow_truncation,
        } => {
            let s = se::prefix::PrefixStore::open(&store)?;
            let want = se::prefix::read_tokens(&tokens)?;
            anyhow::ensure!(
                want.len() == s.pages,
                "store has {} pages, token file {}",
                s.pages,
                want.len()
            );
            let (mut out, mut exact, mut truncated) = (Vec::new(), 0usize, 0usize);
            for (d, p) in want.iter().enumerate() {
                s.get(d, &mut out)?;
                truncated += (p.len() > s.max_tokens) as usize;
                if out == p[..p.len().min(s.max_tokens)] {
                    exact += 1;
                }
            }
            println!(
                "{}",
                serde_json::json!({"pages": want.len(), "exact": exact, "all_exact": exact == want.len(),
                "max_tokens": s.max_tokens, "pages_longer_than_store": truncated})
            );
            anyhow::ensure!(exact == want.len(), "{} pages differ", want.len() - exact);
            // a store shorter than its token file would pass the comparison above on a truncated prefix
            anyhow::ensure!(
                truncated == 0 || allow_truncation,
                "{truncated} pages have more tokens than the store keeps ({}); rebuild with --max-tokens or pass --allow-truncation",
                s.max_tokens
            );
        }
        Cmd::PrefixBench {
            store,
            ids,
            k,
            requests,
            seed,
        } => {
            let s = se::prefix::PrefixStore::open(&store)?;
            let reqs: Vec<Vec<usize>> = match ids {
                Some(p) => open_lines(&p)?
                    .lines()
                    .map(|l| {
                        Ok(l?
                            .split_whitespace()
                            .map(|x| x.parse())
                            .collect::<Result<Vec<usize>, _>>()?)
                    })
                    .collect::<Result<_>>()?,
                None => {
                    let mut x = seed.max(1);
                    (0..requests)
                        .map(|_| {
                            (0..k)
                                .map(|_| {
                                    x ^= x << 13;
                                    x ^= x >> 7;
                                    x ^= x << 17;
                                    (x % s.pages as u64) as usize
                                })
                                .collect()
                        })
                        .collect()
                }
            };
            let cpu = || {
                let t = std::fs::read_to_string("/proc/self/stat").unwrap_or_default();
                let f: Vec<&str> = t
                    .rsplit(')')
                    .next()
                    .unwrap_or("")
                    .split_whitespace()
                    .collect();
                (f.get(11).and_then(|x| x.parse::<u64>().ok()).unwrap_or(0)
                    + f.get(12).and_then(|x| x.parse::<u64>().ok()).unwrap_or(0))
                    as f64
                    * 10.0
            };
            let mut out = Vec::with_capacity(s.max_tokens);
            // sequential decode throughput over the whole store
            let t = std::time::Instant::now();
            let mut toks = 0usize;
            for d in 0..s.pages {
                s.get(d, &mut out)?;
                toks += out.len();
            }
            let seq_s = t.elapsed().as_secs_f64();
            // per request: lookup, payload touch, decode, timed apart
            let (f0, c0) = (se::util::major_faults(), cpu());
            let (mut look, mut read, mut dec, mut tot) =
                (Vec::new(), Vec::new(), Vec::new(), Vec::new());
            let mut bytes = 0usize;
            let mut sink = 0u64;
            for r in &reqs {
                let t0 = std::time::Instant::now();
                let spans: Vec<(&[u8], usize)> =
                    r.iter().map(|&d| s.locate(d)).collect::<Result<_>>()?;
                let t1 = std::time::Instant::now();
                for (b, _) in &spans {
                    sink = sink.wrapping_add(b.iter().map(|&x| x as u64).sum::<u64>());
                    bytes += b.len();
                }
                let t2 = std::time::Instant::now();
                for (b, n) in &spans {
                    s.model().decode(b, *n, &mut out)?;
                    sink = sink.wrapping_add(out.len() as u64);
                }
                let t3 = std::time::Instant::now();
                look.push((t1 - t0).as_secs_f64() * 1e3);
                read.push((t2 - t1).as_secs_f64() * 1e3);
                dec.push((t3 - t2).as_secs_f64() * 1e3);
                tot.push((t3 - t0).as_secs_f64() * 1e3);
            }
            let (faults, cpu_ms) = (se::util::major_faults() - f0, cpu() - c0);
            let stat = |v: &mut Vec<f64>| {
                v.sort_by(|a, b| a.total_cmp(b));
                let m = v.iter().sum::<f64>() / v.len().max(1) as f64;
                serde_json::json!({"mean": m, "p50": percentile(v, 50.0), "p95": percentile(v, 95.0), "p99": percentile(v, 99.0)})
            };
            let n = reqs.len().max(1) as f64;
            println!(
                "{}",
                serde_json::to_string_pretty(&serde_json::json!({
                    "pages": s.pages, "sequential_tokens_per_s": toks as f64 / seq_s, "sequential_pages_per_s": s.pages as f64 / seq_s,
                    "requests": reqs.len(), "pages_per_request": reqs.iter().map(|r| r.len()).sum::<usize>() as f64 / n,
                    "lookup_ms": stat(&mut look), "payload_ms": stat(&mut read), "decode_ms": stat(&mut dec), "total_ms": stat(&mut tot),
                    "payload_bytes_per_request": bytes as f64 / n, "major_faults_per_request": faults as f64 / n,
                    "cpu_ms_per_request": cpu_ms / n, "sink": sink % 2,
                }))?
            );
        }
        Cmd::RangeStats {
            index,
            ranges,
            min_df,
        } => {
            let n = se::index::write_range_stats(&index, ranges, min_df)?;
            println!("{{\"lists\": {n}}}");
        }
        Cmd::Kth { index, k } => {
            let n = se::index::write_kth(&index, k)?;
            println!("{{\"lists\": {n}}}");
        }
        Cmd::E10Analyze {
            index,
            queries,
            words,
            out,
        } => {
            let ix = Index::open(&index)?;
            let mut w = BufWriter::new(File::create(&out)?);
            if let Some(q) = queries {
                for (qid, text) in read_queries(&q)? {
                    let stems = se::e10::analyze_query(&ix, &text);
                    writeln!(
                        w,
                        "{}",
                        serde_json::json!({"qid": qid, "text": text, "stems": stems})
                    )?;
                }
            }
            if let Some(words) = words {
                for line in open_lines(&words)?.lines() {
                    let word = line?;
                    let r = se::e10::analyze_word(&ix, word.trim());
                    writeln!(
                        w,
                        "{}",
                        serde_json::json!({"word": word.trim(), "stem": r.as_ref().map(|x| &x.0), "df": r.map_or(0, |x| x.1)})
                    )?;
                }
            }
            w.flush()?;
            println!("{{\"docs\": {}}}", ix.meta.docs);
        }
        Cmd::E10Pools {
            index,
            proposals,
            k,
            out,
            threads,
        } => {
            let ix = Index::open(&index)?;
            let props: Vec<serde_json::Value> = open_lines(&proposals)?
                .lines()
                .map(|l| Ok(serde_json::from_str(&l?)?))
                .collect::<Result<_>>()?;
            let pool = rayon::ThreadPoolBuilder::new()
                .num_threads(threads)
                .build()?;
            let rows: Vec<String> = pool.install(|| {
                props
                    .par_iter()
                    .map(|p| {
                        let stems: Vec<String> = p["stems"].as_array().map_or(vec![], |a| {
                            a.iter()
                                .filter_map(|v| v.as_str().map(str::to_owned))
                                .collect()
                        });
                        let weights: Vec<u32> = p["weights"].as_array().map_or(vec![], |a| {
                            a.iter()
                                .filter_map(|v| v.as_u64().map(|x| x as u32))
                                .collect()
                        });
                        let t = p["t_index"].as_u64().map(|x| x as usize);
                        let x = p["x"].as_str();
                        let (pp, aa) = se::e10::pools(&ix, &stems, &weights, t, x, k);
                        let enc = |v: &[se::e10::PoolEntry]| {
                            v.iter()
                                .map(|e| {
                                    serde_json::json!([
                                        e.ext, e.doc, e.score, e.mask, e.has_t, e.has_x
                                    ])
                                })
                                .collect::<Vec<_>>()
                        };
                        serde_json::json!({"qid": p["qid"], "p": enc(&pp), "a": enc(&aa)})
                            .to_string()
                    })
                    .collect()
            });
            let mut w = BufWriter::new(File::create(&out)?);
            for r in rows {
                writeln!(w, "{r}")?;
            }
            w.flush()?;
            println!("{{\"queries\": {}}}", props.len());
        }
        Cmd::Sketch { index, codes, ids } => {
            let ix = Index::open(&index)?;
            let missing = se::sketch::write(&ix, &index, &codes, ids.as_deref())?;
            println!("{{\"pages\": {}, \"missing\": {missing}}}", ix.meta.docs);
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
        Cmd::E31Manifest { index, ranges } => {
            let ix = Index::open(&index)?;
            let m = se::e31::build_manifest(&ix, &index, ranges)?;
            std::fs::write(
                index.join("e31-manifest.json"),
                serde_json::to_vec_pretty(&m)?,
            )?;
            println!("{}", serde_json::to_string(&m)?);
        }
        Cmd::E31Check {
            index,
            queries,
            route,
            ranges,
            budget,
            budgets,
            m,
            k,
            floor,
            manifest,
            out,
        } => {
            use se::e31::{Arm, Opts, Phases};
            let mut ix = Index::open(&index)?;
            ix.opts.floor = floor;
            let reuse = e31_reuse(&ix, &index, manifest.as_deref())?;
            let reqs = e31_reqs(
                &ix,
                &queries,
                &route,
                budget,
                budgets.as_deref(),
                ranges,
                false,
            )?;
            let o = Opts {
                m,
                k,
                nranges: ranges,
            };
            let mut w = BufWriter::new(File::create(&out)?);
            let mut sum: HashMap<&str, u64> = HashMap::new();
            for (i, r) in reqs.iter().enumerate() {
                let mut ph = Phases::default();
                let mut get = |a: Arm| {
                    ix.e31_request(
                        &r.q,
                        a,
                        &r.route,
                        r.budget,
                        o,
                        reuse.is_none(),
                        None,
                        false,
                        &mut ph,
                    )
                };
                let (v, rr, ss, uu) = (get(Arm::V)?, get(Arm::R)?, get(Arm::S)?, get(Arm::U)?);
                let (ub_router, ub_direct) = ix.e31_bounds_pair(&r.q, ranges);
                let (single_ok, repaired) = ix.e31_single_shard_ok(&r.q, &rr, o);
                let t0 = se::e31::thread_ns();
                let js = serde_json::to_vec(
                    &serde_json::json!({"hits": rr.hits, "certs": rr.certs, "domain": rr.domain}),
                )?;
                let ser_ns = se::e31::thread_ns().saturating_sub(t0);
                let same_domain =
                    v.domain == rr.domain && rr.domain == ss.domain && ss.domain == uu.domain;
                let same_first = v.first == rr.first
                    && rr.first == ss.first
                    && ss.first == uu.first
                    && v.first_certs == rr.first_certs
                    && rr.first_certs == ss.first_certs
                    && ss.first_certs == uu.first_certs;
                let same_accepted = rr.hits == ss.hits
                    && ss.hits == uu.hits
                    && rr.certs == ss.certs
                    && ss.certs == uu.certs
                    && rr.digest == ss.digest
                    && ss.digest == uu.digest
                    && rr.retried == ss.retried
                    && ss.retried == uu.retried;
                let same_feat = rr.feat == ss.feat && ss.feat == uu.feat;
                let v_matches_r = rr.retried || (v.hits == rr.hits && v.certs == rr.certs);
                let bounds_equal = ub_router == ub_direct;
                for (key, bad) in [
                    ("domain_mismatch", !same_domain),
                    ("first_mismatch", !same_first),
                    ("accepted_mismatch", !same_accepted),
                    ("feature_mismatch", !same_feat),
                    ("v_vs_r_mismatch", !v_matches_r),
                    ("bounds_mismatch", !bounds_equal),
                    ("single_shard_mismatch", !single_ok),
                    ("unproven_after_retry", !rr.proof_ok),
                    ("retried", rr.retried),
                    ("v_unproven", !v.proof_first),
                    ("u_bypass", uu.bypass),
                ] {
                    *sum.entry(key).or_default() += bad as u64;
                }
                *sum.entry("queries").or_default() += 1;
                *sum.entry("serialize_ns").or_default() += ser_ns;
                *sum.entry("reply_json_bytes").or_default() += js.len() as u64;
                *sum.entry("repaired_ranges").or_default() += repaired as u64;
                writeln!(
                    w,
                    "{}",
                    serde_json::json!({"ord": i, "budget": r.budget, "ndomain": rr.domain.len(),
                    "nhits": rr.hits.len(), "retried": rr.retried, "v_proof": v.proof_first, "same_domain": same_domain,
                    "same_first": same_first, "same_accepted": same_accepted, "same_feat": same_feat, "bounds_equal": bounds_equal,
                    "single_shard_ok": single_ok, "repaired_ranges": repaired, "serialize_ns": ser_ns, "reply_json_bytes": js.len(),
                    "digest": format!("{:016x}", rr.digest)})
                )?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"summary": sum, "u_reuse_rejected": reuse})
            );
        }
        Cmd::E31Bench {
            index,
            queries,
            warm,
            route,
            ranges,
            budget,
            budgets,
            m,
            k,
            floor,
            arm,
            workers,
            manifest,
            arrivals,
            coarse,
            cpus,
            nomination,
            champion_io,
            champion_manifest,
            followup,
            followup_lag,
            followup_noop,
            followup_ords,
            followup_out,
            route_model,
            route_impl,
            out,
        } => {
            use se::e31::{Arm, Opts};
            let cpus: Vec<usize> = match &cpus {
                Some(c) => c
                    .split(',')
                    .map(|x| x.trim().parse::<usize>())
                    .collect::<std::result::Result<Vec<_>, _>>()?,
                None => Vec::new(),
            };
            let a: Arm = arm.parse()?;
            let t_open = Instant::now();
            let mut ix = Index::open(&index)?;
            ix.opts.floor = floor;
            let reuse = e31_reuse(&ix, &index, manifest.as_deref())?;
            let mut champion_verify_s = None;
            let mut advice_ok = None;
            let mut model_digest: Option<(u64, usize, usize)> = None;
            if a == Arm::E {
                ix.e40 = Some(se::e40::Sidecar::open(&index, ranges)?);
                ix.e42 = nomination.parse()?;
                if let Some(mp) = &champion_manifest {
                    let t = Instant::now();
                    se::e42::verify_manifest(&ix, &index, mp, ranges, false)?;
                    champion_verify_s = Some(t.elapsed().as_secs_f64());
                }
                if ix.e42 == se::e42::Nomination::Stream {
                    let rd = se::e42::ListReader::open(&index, ranges, champion_io.parse()?)?;
                    advice_ok = Some(rd.advice_ok);
                    ix.e42_reader = Some(rd);
                }
            }
            if let Some(mp) = &route_model {
                anyhow::ensure!(a == Arm::U, "--route-model applies to arm U");
                if let Some(cm) = &champion_manifest {
                    let t = Instant::now();
                    se::e42::verify_manifest(&ix, &index, cm, ranges, false)?;
                    champion_verify_s = Some(t.elapsed().as_secs_f64());
                }
                let rd = se::e42::ListReader::open(&index, ranges, champion_io.parse()?)?;
                advice_ok = Some(rd.advice_ok);
                let text = std::fs::read_to_string(mp)?;
                let forest = se::e48::Forest::parse(&text)?;
                anyhow::ensure!(
                    forest.features == 41,
                    "the route model must take the 41 E48 features"
                );
                model_digest = Some((fnv64(text.as_bytes()), text.len(), forest.trees.len()));
                ix.e48 = Some(se::e48::Router {
                    forest,
                    reader: rd,
                    imp: route_impl.parse()?,
                });
            }
            let proxy = matches!(a, Arm::B0 | Arm::Repair);
            let reqs = e31_reqs(
                &ix,
                &queries,
                &route,
                budget,
                budgets.as_deref(),
                ranges,
                proxy,
            )?;
            let wreqs = match &warm {
                Some(p) => e31_reqs(&ix, p, &route, budget, budgets.as_deref(), ranges, proxy)?,
                None => Vec::new(),
            };
            let sched: Option<Vec<f64>> = match &arrivals {
                Some(p) => Some(
                    open_lines(p)?
                        .lines()
                        .map(|l| Ok(l?.trim().parse::<f64>()?))
                        .collect::<Result<Vec<_>>>()?,
                ),
                None => None,
            };
            let o = Opts {
                m,
                k,
                nranges: ranges,
            };
            let setup_s = t_open.elapsed().as_secs_f64();
            let t_warm = Instant::now();
            let cw0 = se::e31::process_ns();
            if !wreqs.is_empty() {
                se::e31::run_pass_pinned(
                    &ix,
                    &wreqs,
                    a,
                    o,
                    reuse.is_none(),
                    workers,
                    None,
                    !coarse,
                    &cpus,
                )?;
            }
            let warm_cpu = se::e31::process_ns() - cw0;
            let warm_s = t_warm.elapsed().as_secs_f64();
            let mut fstats = serde_json::Value::Null;
            let (rows, c0, c1, wall, wcpu) = match &followup {
                None => se::e31::run_pass_pinned(
                    &ix,
                    &reqs,
                    a,
                    o,
                    reuse.is_none(),
                    workers,
                    sched.as_deref(),
                    !coarse,
                    &cpus,
                )?,
                Some(kind) => {
                    anyhow::ensure!(
                        sched.is_none() && cpus.is_empty(),
                        "follow-ups run closed-loop and unpinned"
                    );
                    let kind: se::e44::Kind = kind.parse()?;
                    let ords: Option<std::collections::HashSet<usize>> = match &followup_ords {
                        Some(p) => Some(
                            open_lines(p)?
                                .lines()
                                .map(|l| Ok(l?.trim().parse::<usize>()?))
                                .collect::<Result<_>>()?,
                        ),
                        None => None,
                    };
                    let elig = |i: usize| ords.as_ref().is_none_or(|s| s.contains(&i));
                    let (rows, frows, c0, c1, wall) = se::e44::run(
                        &ix,
                        &reqs,
                        a,
                        o,
                        reuse.is_none(),
                        workers,
                        kind,
                        followup_lag,
                        followup_noop,
                        &elig,
                    )?;
                    if let Some(fp) = &followup_out {
                        let mut w = BufWriter::new(File::create(fp)?);
                        writeln!(w, "{}", se::e44::FROW_HEADER)?;
                        for r in &frows {
                            writeln!(w, "{}", r.tsv())?;
                        }
                        w.flush()?;
                    }
                    let by_j: Vec<(usize, usize)> = [1usize, 4, 16, 0, o.k]
                        .iter()
                        .map(|&j| (j, frows.iter().filter(|r| r.j == j && r.nonempty).count()))
                        .collect();
                    fstats = serde_json::json!({"kind": format!("{kind:?}"), "lag": followup_lag, "noop": followup_noop,
                        "followups": frows.len(), "nonempty": frows.iter().filter(|r| r.nonempty).count(),
                        "ranges": frows.iter().map(|r| r.nranges).sum::<usize>(), "targets": frows.iter().map(|r| r.targets).sum::<usize>(),
                        "thread_ns": frows.iter().map(|r| r.thread_ns).sum::<u64>(), "wait_ns": frows.iter().map(|r| r.wait_ns).sum::<u64>(),
                        "by_j": by_j});
                    (rows, c0, c1, wall, Vec::new())
                }
            };
            let (settled, settle_samples) = se::e31::settled_counters();
            let mut w = BufWriter::new(File::create(&out)?);
            writeln!(w, "{}", se::e31::ROW_HEADER)?;
            for r in &rows {
                writeln!(w, "{}", r.tsv())?;
            }
            w.flush()?;
            let sum_thread: u64 = rows.iter().map(|r| r.thread_ns).sum();
            println!(
                "{}",
                serde_json::json!({"arm": arm, "workers": workers, "requests": rows.len(), "warm_requests": wreqs.len(),
                    "coarse": coarse, "open_loop": sched.is_some(), "m": m, "k": k, "ranges": ranges,
                    "u_reuse_rejected": reuse, "bypass": rows.iter().filter(|r| r.bypass).count(),
                    "retried": rows.iter().filter(|r| r.retried).count(),
                    "unproven_first": rows.iter().filter(|r| !r.proof_first).count(),
                    "unproven_final": rows.iter().filter(|r| !r.proof_ok).count(),
                    "wall_ns": wall, "process_cpu_ns": c1.process_cpu_ns - c0.process_cpu_ns, "sum_request_thread_ns": sum_thread,
                    "worker_loop_thread_ns": wcpu, "setup_s": setup_s, "warm_s": warm_s, "warm_process_cpu_ns": warm_cpu,
                    "before": c0, "after": c1, "settled": settled, "settle_samples": settle_samples, "cpus": cpus,
                    "nomination": nomination, "champion_io": champion_io, "champion_verify_s": champion_verify_s,
                    "champion_advice_ok": advice_ok, "followup": fstats,
                    "route_model": route_model.as_ref().map(|p| p.display().to_string()),
                    "route_impl": route_model.as_ref().map(|_| route_impl.clone()),
                    "route_model_fnv64": model_digest.map(|d| format!("{:016x}", d.0)), "route_model_bytes": model_digest.map(|d| d.1),
                    "route_model_trees": model_digest.map(|d| d.2),
                    "router_calls": se::e48::ROUTER_CALLS.load(std::sync::atomic::Ordering::Relaxed),
                    "router_fallback_lists": se::e48::ROUTER_FALLBACK_LISTS.load(std::sync::atomic::Ordering::Relaxed),
                    "router_fallback_triples": se::e48::ROUTER_FALLBACK_TRIPLES.load(std::sync::atomic::Ordering::Relaxed),
                    "router_empty": se::e48::ROUTER_EMPTY.load(std::sync::atomic::Ordering::Relaxed)})
            );
        }
        Cmd::E17Serve {
            index,
            ranges,
            floor,
            engine,
            manifest,
            stamp,
        } => {
            let srv = se::e38::Server::open(
                &index,
                ranges,
                floor,
                engine.parse()?,
                manifest.as_deref(),
                stamp.as_deref(),
            )?;
            let stdin = std::io::stdin();
            let mut out = std::io::stdout().lock();
            for line in stdin.lock().lines() {
                let line = line?;
                let v: serde_json::Value = serde_json::from_str(&line)
                    .unwrap_or_else(|e| serde_json::json!({"id": null, "op": "invalid", "parse_error": e.to_string()}));
                let reply = srv.handle(&v);
                writeln!(out, "{reply}")?;
                out.flush()?;
            }
        }
        Cmd::E68Pilot {
            index,
            queries,
            route,
            budgets,
            ranges,
            m,
            k,
            out,
        } => {
            use se::e31::{Arm, Opts, Phases};
            let mut ix = Index::open(&index)?;
            ix.opts.floor = true;
            let reqs = e31_reqs(&ix, &queries, &route, 4, Some(&budgets), ranges, false)?;
            let o = Opts {
                m,
                k,
                nranges: ranges,
            };
            let mut w = BufWriter::new(File::create(&out)?);
            let mut retried = 0u64;
            for (i, r) in reqs.iter().enumerate() {
                let mut ph = Phases::default();
                let rep = ix.e31_request(
                    &r.q,
                    Arm::U,
                    &r.route,
                    r.budget,
                    o,
                    false,
                    None,
                    false,
                    &mut ph,
                )?;
                retried += rep.retried as u64;
                writeln!(
                    w,
                    "{}\t{:016x}\t{}\t{}",
                    i, rep.digest, rep.retried as u8, rep.proof_ok as u8
                )?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"requests": reqs.len(), "retried": retried, "plan": se::e65::plan_json()})
            );
        }
        Cmd::E65Lists { index } => {
            let ix = Index::open(&index)?;
            println!("{}", ix.e65_check_lists());
        }
        Cmd::E58Audit {
            index,
            manifest,
            stamp,
            champion_manifest,
            route_model,
            requests,
            replies,
        } => {
            let mut srv = se::e38::Server::open(
                &index,
                64,
                true,
                se::e38::Engine::U,
                Some(&manifest),
                Some(&stamp),
            )?;
            if let Some(mp) = route_model {
                se::e58::bind(
                    &mut srv,
                    &index,
                    &mp,
                    champion_manifest
                        .as_deref()
                        .context("missing champion manifest")?,
                    &stamp,
                    se::e48::RouteImpl::Reference,
                )?;
            }
            println!("{}", se::e58::audit(&srv, &requests, &replies)?);
        }
        Cmd::E38Serve {
            index,
            ranges,
            floor,
            engine,
            manifest,
            stamp,
            workers,
            queue,
            summary,
            champion_manifest,
            champion_io,
            logical_shard,
            route_model,
        } => {
            let t_start = Instant::now();
            let eng: se::e38::Engine = engine.parse()?;
            let mut srv = se::e38::Server::open(
                &index,
                ranges,
                floor,
                eng,
                manifest.as_deref(),
                stamp.as_deref(),
            )?;
            if let Some(mp) = &route_model {
                anyhow::ensure!(
                    logical_shard.is_none() && champion_io == "random" && floor,
                    "E58 needs U, floor and random advice"
                );
                se::e58::bind(
                    &mut srv,
                    &index,
                    mp,
                    champion_manifest
                        .as_deref()
                        .context("missing champion manifest")?,
                    stamp.as_deref().context("missing generation stamp")?,
                    se::e48::RouteImpl::Fast,
                )?;
            } else if eng == se::e38::Engine::C {
                srv = srv.with_champions(
                    &index,
                    champion_manifest
                        .as_deref()
                        .context("engine c needs --champion-manifest")?,
                    stamp.as_deref(),
                    champion_io.parse()?,
                    logical_shard.context("engine c needs --logical-shard")?,
                )?;
            } else {
                anyhow::ensure!(
                    champion_manifest.is_none() && logical_shard.is_none(),
                    "champion flags need engine c"
                );
            }
            eprintln!(
                "{}",
                serde_json::json!({"ready": true, "generation": srv.generation, "reuse": srv.reuse_ok, "engine": engine,
                    "startup_s": t_start.elapsed().as_secs_f64(), "champion_verify_s": srv.champion_verify_s,
                    "route_model": route_model.as_ref().map(|_| se::e58::MODEL_ID)})
            );
            se::e38::serve(&srv, workers, queue, summary.as_deref())?;
        }
        Cmd::E40V1 {
            index,
            queries,
            route,
            budgets,
            ranges,
            k,
            m,
            floor,
            cutoff,
            out,
        } => {
            use se::e31::{Arm, Opts, Phases};
            let mut ix = Index::open(&index)?;
            ix.opts.floor = floor;
            let reqs = e31_reqs(&ix, &queries, &route, 4, Some(&budgets), ranges, false)?;
            let qs = read_queries(&queries)?;
            let f = File::create(&out)?;
            let mut w = BufWriter::new(flate2::write::GzEncoder::new(
                f,
                flate2::Compression::fast(),
            ));
            let h3 = |v: &[se::query::Hit]| {
                v.iter()
                    .map(|h| serde_json::json!([h.score, h.doc, ix.ext_id(h.doc)]))
                    .collect::<Vec<_>>()
            };
            let (mut fallback, mut retried) = (0usize, 0usize);
            for ((qid, _), r) in qs.iter().zip(&reqs) {
                let mut ph = Phases::default();
                let rep = ix.e31_request(
                    &r.q,
                    Arm::S,
                    &r.route,
                    r.budget,
                    Opts {
                        m,
                        k,
                        nranges: ranges,
                    },
                    false,
                    None,
                    false,
                    &mut ph,
                )?;
                retried += rep.retried as usize;
                let (b0, _) = ix.e17_exact(&r.q, k, ranges, &rep.domain);
                let dom4 = ix.e17_domain(&r.q, ranges, (r.budget + 1).min(64), &r.route);
                let (p4, _) = ix.e17_exact(&r.q, k, ranges, &dom4);
                let full = ix.e17_domain(&r.q, ranges, 0, &(0..ranges).collect::<Vec<u32>>());
                let (hh, _) = ix.e17_exact(&r.q, k, ranges, &full);
                let ch = ix.e40_champions(&r.q, ranges, &rep.domain, cutoff, 4, 8);
                fallback += ch.fallback as usize;
                let shallow: Vec<_> = rep
                    .hits
                    .iter()
                    .map(|x| serde_json::json!([x.1, x.2, x.0]))
                    .collect();
                writeln!(
                    w,
                    "{}",
                    serde_json::json!({"qid": qid, "budget": r.budget, "domain": rep.domain, "retried": rep.retried,
                    "shallow": shallow, "certs": rep.certs, "b0": h3(&b0), "p4": h3(&p4), "h": h3(&hh), "champ": ch})
                )?;
            }
            w.into_inner()
                .map_err(|e| anyhow::anyhow!("{e}"))?
                .finish()?;
            println!(
                "{}",
                serde_json::json!({"queries": qs.len(), "score_unit": ix.meta.score_unit, "docs": ix.meta.docs, "cutoff": cutoff,
                "fallback": fallback, "retried": retried})
            );
        }
        Cmd::E39Pilot {
            index,
            mode,
            input,
            out,
            k,
        } => {
            let ix = Index::open(&index)?;
            let mut w = BufWriter::new(File::create(&out)?);
            let lines: Vec<String> = open_lines(&input)?.lines().collect::<Result<_, _>>()?;
            match mode.as_str() {
                "local" => {
                    let here: HashMap<u64, u32> =
                        (0..ix.meta.docs).map(|d| (ix.ext_id(d), d)).collect();
                    for l in &lines {
                        let (e, text) = l.split_once('\t').context("ext<TAB>text")?;
                        let ext: u64 = e.parse()?;
                        if !here.contains_key(&ext) {
                            continue;
                        }
                        let t0 = Instant::now();
                        let tf = se::e39::prefix_terms(&ix, text, 240);
                        let t1 = Instant::now();
                        let sel = se::e39::select_terms(&ix, &tf, 5);
                        let t2 = Instant::now();
                        let terms: Vec<String> = sel.iter().map(|x| x.0.clone()).collect();
                        let hits = se::e39::neighbours(&ix, &terms, k);
                        let t3 = Instant::now();
                        writeln!(
                            w,
                            "{}",
                            serde_json::json!({"seed": ext, "terms": terms, "weights": sel.iter().map(|x| x.1).collect::<Vec<_>>(),
                            "hits": hits, "extract_ns": (t1 - t0).as_nanos() as u64, "select_ns": (t2 - t1).as_nanos() as u64,
                            "query_ns": (t3 - t2).as_nanos() as u64})
                        )?;
                    }
                }
                "global" => {
                    for l in &lines {
                        let (e, ts) = l.split_once('\t').context("ext<TAB>terms")?;
                        let terms: Vec<String> = ts.split_whitespace().map(str::to_owned).collect();
                        let t0 = Instant::now();
                        let hits = se::e39::neighbours(&ix, &terms, k);
                        writeln!(
                            w,
                            "{}",
                            serde_json::json!({"seed": e.parse::<u64>()?, "hits": hits, "query_ns": t0.elapsed().as_nanos() as u64})
                        )?;
                    }
                }
                "build" => {
                    let pages: Vec<(u32, u64, &str)> = lines
                        .iter()
                        .map(|l| {
                            let mut it = l.splitn(3, '\t');
                            Ok((
                                it.next().unwrap().parse()?,
                                it.next().unwrap().parse()?,
                                it.next().unwrap_or(""),
                            ))
                        })
                        .collect::<Result<_>>()?;
                    let one = |p: &(u32, u64, &str)| -> serde_json::Value {
                        let t0 = Instant::now();
                        let tf = se::e39::prefix_terms(&ix, p.2, 240);
                        let t1 = Instant::now();
                        let sel = se::e39::select_terms(&ix, &tf, 5);
                        let t2 = Instant::now();
                        let terms: Vec<String> = sel.iter().map(|x| x.0.clone()).collect();
                        let q: Vec<(String, u32)> = terms.iter().map(|t| (t.clone(), 1)).collect();
                        let (hits, _) = ix.search_terms(&q, k, Algo::BlockMaxScore);
                        let t3 = Instant::now();
                        let ids: Vec<u32> = hits
                            .iter()
                            .map(|h| h.doc)
                            .filter(|&d| d != p.0)
                            .take(8)
                            .collect();
                        let t4 = Instant::now();
                        let mut rec = [0u8; 32];
                        for (i, d) in ids.iter().enumerate() {
                            rec[4 * i..4 * i + 4].copy_from_slice(&d.to_le_bytes());
                        }
                        std::hint::black_box(&rec);
                        let t5 = Instant::now();
                        serde_json::json!({"ord": p.0, "len": p.2.len(), "edges": ids.len(), "extract_ns": (t1 - t0).as_nanos() as u64,
                            "select_ns": (t2 - t1).as_nanos() as u64, "query_ns": (t3 - t2).as_nanos() as u64,
                            "map_ns": (t4 - t3).as_nanos() as u64, "write_ns": (t5 - t4).as_nanos() as u64})
                    };
                    let c0 = se::e31::process_ns();
                    let t = Instant::now();
                    let rows: Vec<_> = pages.iter().map(one).collect();
                    let (wall1, cpu1) = (
                        t.elapsed().as_secs_f64(),
                        (se::e31::process_ns() - c0) as f64 / 1e9,
                    );
                    let pool = rayon::ThreadPoolBuilder::new().num_threads(4).build()?;
                    let c0 = se::e31::process_ns();
                    let t = Instant::now();
                    let n4 = pool.install(|| pages.par_iter().map(one).count());
                    let (wall4, cpu4) = (
                        t.elapsed().as_secs_f64(),
                        (se::e31::process_ns() - c0) as f64 / 1e9,
                    );
                    for r in &rows {
                        writeln!(w, "{r}")?;
                    }
                    println!(
                        "{}",
                        serde_json::json!({"pages": pages.len(), "wall_1": wall1, "cpu_1": cpu1, "pages_per_s_1": pages.len() as f64 / wall1,
                        "pages_4": n4, "wall_4": wall4, "cpu_4": cpu4, "pages_per_s_4": n4 as f64 / wall4})
                    );
                }
                _ => anyhow::bail!("mode: local | global | build"),
            }
            w.flush()?;
        }
        Cmd::E42Manifest {
            index,
            ranges,
            verify,
        } => {
            let ix = Index::open(&index)?;
            let mp = index.join(format!("rc40-{ranges}.manifest.json"));
            let t = Instant::now();
            if verify {
                se::e42::verify_manifest(&ix, &index, &mp, ranges, true)?;
                println!(
                    "{}",
                    serde_json::json!({"verified": true, "full": true, "wall_s": t.elapsed().as_secs_f64()})
                );
            } else {
                let cutoff = ix
                    .e40_table_offsets(ranges)
                    .unwrap_or_default()
                    .iter()
                    .map(|&o| ix.e40_list(o).df)
                    .min()
                    .unwrap_or(1);
                let v = se::e42::write_manifest(&ix, &index, ranges, cutoff)?;
                println!(
                    "{}",
                    serde_json::json!({"written": mp, "cutoff": cutoff, "lists": v["lists"], "wall_s": t.elapsed().as_secs_f64()})
                );
            }
        }
        Cmd::E42Check {
            index,
            queries,
            route,
            budgets,
            ranges,
            manifest,
        } => {
            use se::e31::{Arm, Opts, Phases};
            use se::e42::{ChampionIo, ListReader, Nominees};
            let mut ix = Index::open(&index)?;
            ix.opts.floor = true;
            let sc = se::e40::Sidecar::open(&index, ranges)?;
            let readers = [
                ChampionIo::Normal,
                ChampionIo::Random,
                ChampionIo::PreadRandom,
            ]
            .map(|io| ListReader::open(&index, ranges, io));
            let readers: Vec<ListReader> = readers.into_iter().collect::<Result<_>>()?;
            let reuse = e31_reuse(&ix, &index, manifest.as_deref())?;
            let reqs = e31_reqs(&ix, &queries, &route, 4, Some(&budgets), ranges, false)?;
            let cutoff = ix
                .e40_table_offsets(ranges)
                .unwrap_or_default()
                .iter()
                .map(|&o| ix.e40_list(o).df)
                .min()
                .unwrap_or(1);
            let names = [
                "legacy",
                "defer",
                "stream-normal",
                "stream-random",
                "stream-pread-random",
            ];
            let mut diff = [0usize; 5];
            let (mut fallback, mut nonempty, mut frame_bytes, mut ext_mismatch) =
                (0usize, 0usize, 0usize, 0usize);
            for r in &reqs {
                let mut ph = Phases::default();
                let rep = ix.e31_request(
                    &r.q,
                    Arm::U,
                    &r.route,
                    r.budget,
                    Opts {
                        m: 4,
                        k: 160,
                        nranges: ranges,
                    },
                    reuse.is_none(),
                    None,
                    false,
                    &mut ph,
                )?;
                let (_, _, terms) = ix.e40_features(&r.q, ranges);
                let orc = ix.e40_champions(&r.q, ranges, &rep.domain, cutoff, 4, 8);
                let want = Nominees::from_champions(&orc);
                let legacy = ix.e40_nominate(&terms, ranges, &rep.domain, &sc, 8, true);
                ext_mismatch += legacy
                    .proposals
                    .iter()
                    .zip(&orc.proposals)
                    .filter(|(a, b)| a.ext != b.ext || a.caps != b.caps)
                    .count();
                let got = [
                    Nominees::from_champions(&legacy),
                    Nominees::from_champions(&ix.e40_nominate(
                        &terms,
                        ranges,
                        &rep.domain,
                        &sc,
                        8,
                        false,
                    )),
                    se::e42::stream(&ix, &terms, ranges, &rep.domain, &readers[0], 8)?,
                    se::e42::stream(&ix, &terms, ranges, &rep.domain, &readers[1], 8)?,
                    se::e42::stream(&ix, &terms, ranges, &rep.domain, &readers[2], 8)?,
                ];
                let key = |n: &Nominees| (n.fallback, n.top.clone(), n.unseen);
                for (j, g) in got.iter().enumerate() {
                    // the frame round-trips too
                    let mut b = Vec::new();
                    se::e42::encode(g, &mut b);
                    let back = se::e42::decode(&b)?;
                    if key(g) != key(&want) || key(&back) != key(&want) {
                        diff[j] += 1;
                    }
                }
                fallback += want.fallback as usize;
                nonempty += !want.top.is_empty() as usize;
                let mut b = Vec::new();
                frame_bytes += se::e42::encode(&want, &mut b);
            }
            let per: serde_json::Map<String, serde_json::Value> = names
                .iter()
                .zip(diff)
                .map(|(n, d)| (n.to_string(), serde_json::json!(d)))
                .collect();
            println!(
                "{}",
                serde_json::json!({"queries": reqs.len(), "cutoff": cutoff, "different": per, "fallback": fallback,
                "nonempty": nonempty, "legacy_ext_or_caps_mismatch": ext_mismatch, "mean_frame_bytes": frame_bytes as f64 / reqs.len().max(1) as f64,
                "advice_ok": readers.iter().map(|r| r.advice_ok).collect::<Vec<_>>(), "reuse_rejected": reuse})
            );
        }
        Cmd::E44Check {
            index,
            queries,
            route,
            budgets,
            ranges,
            manifest,
        } => {
            use se::e31::{Arm, Opts, Phases};
            let mut ix = Index::open(&index)?;
            ix.opts.floor = true;
            ix.e40 = Some(se::e40::Sidecar::open(&index, ranges)?);
            ix.e42 = se::e42::Nomination::Stream;
            ix.e42_reader = Some(se::e42::ListReader::open(
                &index,
                ranges,
                se::e42::ChampionIo::Normal,
            )?);
            let reuse = e31_reuse(&ix, &index, manifest.as_deref())?;
            let reqs = e31_reqs(&ix, &queries, &route, 4, Some(&budgets), ranges, false)?;
            let o = Opts {
                m: 4,
                k: 160,
                nranges: ranges,
            };
            let rl = ix.meta.docs.div_ceil(ranges);
            let (mut probes, mut probe_bad, mut local_bad, mut comp, mut comp_bad, mut nonempty) =
                (0usize, 0usize, 0usize, 0usize, 0usize, [0usize; 5]);
            for r in &reqs {
                let mut ph = Phases::default();
                let rep = ix.e31_request(
                    &r.q,
                    Arm::E,
                    &r.route,
                    r.budget,
                    o,
                    reuse.is_none(),
                    None,
                    false,
                    &mut ph,
                )?;
                for (slot, j) in [1usize, 4, 16, 0, 160].into_iter().enumerate() {
                    let kth = if j == 0 {
                        None
                    } else {
                        rep.hits.get(j - 1).map(|h| (h.1, h.2))
                    };
                    let (need, floor) = se::e44::plan(&rep, kth, rl);
                    if need.is_empty() {
                        continue;
                    }
                    nonempty[slot] += 1;
                    probes += 1;
                    let (a, _) = ix.e17_repair(&r.q, 160, ranges, &need, floor);
                    let (b, _) = ix.e17_repair(&r.q, 160, ranges, &need, 0);
                    let keep = |h: &[se::query::Hit]| -> Vec<(u32, u32)> {
                        let mut v: Vec<(u32, u32)> = h
                            .iter()
                            .map(|x| (x.score, x.doc))
                            .filter(|&(sc, d)| match kth {
                                None => true,
                                Some((t, td)) => sc > t || (sc == t && d <= td),
                            })
                            .collect();
                        v.sort_unstable_by(|x, y| y.0.cmp(&x.0).then(x.1.cmp(&y.1)));
                        v.truncate(160);
                        v
                    };
                    if keep(&a) != keep(&b) {
                        probe_bad += 1;
                    }
                }
                let (ok, _) = ix.e31_single_shard_ok(&r.q, &rep, o);
                local_bad += (!ok) as usize;
                let docs: Vec<u32> = rep.nominees.iter().map(|x| x.0).collect();
                if !docs.is_empty() {
                    let sc = ix.e44_complete(&r.q, &docs)?;
                    let (_, rows) = ix.e28_contrib(&r.q, &docs);
                    for ((x, &e), row) in rep.nominees.iter().zip(&sc).zip(&rows) {
                        comp += 1;
                        let want: u64 = row.iter().map(|&v| v as u64).sum();
                        if e != want || e < x.1 as u64 || e > x.2 as u64 {
                            comp_bad += 1;
                        }
                    }
                }
            }
            println!(
                "{}",
                serde_json::json!({"queries": reqs.len(), "probe_plans": probes, "probe_mismatch": probe_bad,
                "nonempty_by_j": {"1": nonempty[0], "4": nonempty[1], "16": nonempty[2], "open": nonempty[3], "local160": nonempty[4]},
                "local_plan_mismatch": local_bad, "completions": comp, "completion_mismatch": comp_bad, "reuse_rejected": reuse})
            );
        }
        Cmd::E43Run {
            index,
            queries,
            domains,
            cutoff,
            sel,
            send,
            targets,
            out,
        } => {
            let ix = Index::open(&index)?;
            let t = Instant::now();
            let longs = ix.e43_long_offsets(cutoff);
            let ords: HashMap<u64, u32> = longs
                .iter()
                .enumerate()
                .map(|(i, &o)| (o, i as u32))
                .collect();
            let tab = if sel == "coord" {
                Some(se::e43::CoordTable::build(&ix, 64, cutoff))
            } else {
                None
            };
            let build_s = t.elapsed().as_secs_f64();
            let s = match sel.as_str() {
                "w4" => se::e43::Sel::Width(4),
                "w5" => se::e43::Sel::Width(5),
                "coord" => se::e43::Sel::Coord(tab.as_ref().unwrap()),
                _ => anyhow::bail!("--sel w4 | w5 | coord"),
            };
            let qs: HashMap<String, String> = read_queries(&queries)?.into_iter().collect();
            let mut tg: HashMap<String, Vec<u32>> = HashMap::new();
            if let Some(p) = &targets {
                for l in open_lines(p)?.lines() {
                    let l = l?;
                    let (q, ds) = l.split_once('\t').context("qid<TAB>docs")?;
                    tg.insert(
                        q.to_string(),
                        ds.split(',')
                            .filter(|x| !x.is_empty())
                            .map(|x| x.parse())
                            .collect::<Result<_, _>>()?,
                    );
                }
            }
            let mut w = BufWriter::new(File::create(&out)?);
            for l in open_lines(&domains)?.lines() {
                let l = l?;
                let (qid, ds) = l.split_once('\t').context("qid<TAB>domain")?;
                let dom: Vec<usize> = ds
                    .split(',')
                    .filter(|x| !x.is_empty())
                    .map(|x| x.parse())
                    .collect::<Result<_, _>>()?;
                let q = qs.get(qid).context("query missing")?;
                let k = ix.e43_nominate(q, 64, &dom, cutoff, &s, &ords);
                let top: Vec<(u32, u32, u32)> = k.known.iter().take(send).copied().collect();
                let ids: Vec<u32> = top.iter().map(|x| x.0).collect();
                let ex: Vec<u64> = ix
                    .e43_trace(q, 64, cutoff, &ids)
                    .iter()
                    .map(|v| v["exact"].as_u64().unwrap())
                    .collect();
                let (ub, _) = ix.range_features(q, 64);
                let mut rec = serde_json::json!({"qid": qid, "fallback": k.fallback, "triples": k.triples, "unseen": k.unseen(send), "ub": ub,
                    "top": top.iter().zip(&ex).map(|(x, e)| serde_json::json!([x.0, x.1, x.2, e, ix.ext_id(x.0)])).collect::<Vec<_>>()});
                if let Some(ds) = tg.get(qid) {
                    let rank: Vec<Option<usize>> = ds
                        .iter()
                        .map(|d| k.known.iter().position(|x| x.0 == *d).map(|p| p + 1))
                        .collect();
                    rec["targets"] = serde_json::json!({"docs": ds, "known_rank": rank, "trace": ix.e43_trace(q, 64, cutoff, ds),
                        "known": k.known.len()});
                }
                writeln!(w, "{rec}")?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"sel": sel, "long_lists": longs.len(), "build_s": build_s,
                "coord": tab.as_ref().map(|t| serde_json::json!({"slots": t.slots, "matched": t.matched, "deeper": t.deeper, "fringe": t.fringe_entries, "assigned": t.fifth.len()}))})
            );
        }
        Cmd::E48Export {
            index,
            queries,
            cutoff,
            out,
            dump,
            dump_out,
        } => {
            use rayon::prelude::*;
            let ix = Index::open(&index)?;
            let t = Instant::now();
            let qs = read_queries(&queries)?;
            let n = ix.meta.docs;
            let rl = n.div_ceil(64);
            let nr = n.div_ceil(rl) as usize;
            let rows: Vec<(Vec<[i32; 31]>, u8, Option<serde_json::Value>)> = qs
                .par_iter()
                .enumerate()
                .map(|(qi, (_, q))| {
                    let e = ix.e48_extract(q, 64, cutoff, qi < dump);
                    let mut v = vec![[0i32; 31]; nr];
                    let c = if e.ranges.is_empty() { Vec::new() } else { se::e48::interval_counts(&e.ranges) };
                    let ii = |x: u32| i32::try_from(x).expect("i32");
                    let il = |x: i64| i32::try_from(x).expect("i32");
                    for (r, row) in v.iter_mut().enumerate() {
                        row[0] = qi as i32;
                        row[1] = r as i32;
                        row[2] = e.fallback as i32;
                        if let Some(x) = e.ranges.get(r) {
                            for (j, &k) in [1usize, 2, 4, 8, 16].iter().enumerate() {
                                row[3 + j] = x.lower.get(k - 1).map_or(0, |p| ii(p.0));
                                row[8 + j] = x.upper.get(k - 1).map_or(0, |p| ii(p.0));
                            }
                            row[13] = ii(x.s);
                            row[14] = ii(x.obs);
                            row[15] = ii(x.triples);
                            row[16] = ii(x.multi);
                            row[17] = ii(x.second_max);
                            row[18] = ii(x.lower.iter().take(4).map(|p| p.0).sum());
                            let (lc, uc, ml, mu) = c[r];
                            for i in 0..3 {
                                row[19 + i] = ii(lc[i]);
                                row[22 + i] = ii(uc[i]);
                                row[25 + i] = il(ml[i]);
                                row[28 + i] = il(mu[i]);
                            }
                        }
                    }
                    let raw = e.raw.as_ref().map(|raw| {
                        serde_json::json!({"qord": qi, "fallback": e.fallback, "ranges": raw.iter().enumerate().map(|(r, (caps, obs))| {
                            let x = &e.ranges[r];
                            serde_json::json!({"first": r as u32 * rl, "stop": ((r as u32 + 1) * rl).min(n), "caps": caps,
                                "obs": obs, "lower": x.lower, "upper": x.upper, "counts": [c[r].0, c[r].1, c[r].2, c[r].3]})
                        }).collect::<Vec<_>>()})
                    });
                    (v, e.fallback, raw)
                })
                .collect();
            let mut w = BufWriter::new(File::create(&out)?);
            let mut fnv: u64 = 0xcbf29ce484222325;
            let mut fb = [0usize; 3];
            for (v, f, _) in &rows {
                fb[*f as usize] += 1;
                for row in v {
                    for x in row {
                        for b in x.to_le_bytes() {
                            fnv = (fnv ^ b as u64).wrapping_mul(0x100000001b3);
                        }
                        w.write_all(&x.to_le_bytes())?;
                    }
                }
            }
            w.flush()?;
            if let Some(p) = &dump_out {
                let mut d = BufWriter::new(File::create(p)?);
                for (_, _, raw) in &rows {
                    if let Some(r) = raw {
                        writeln!(d, "{r}")?;
                    }
                }
                d.flush()?;
            }
            let cols = [
                "qord",
                "range",
                "fallback",
                "L1",
                "L2",
                "L4",
                "L8",
                "L16",
                "U1",
                "U2",
                "U4",
                "U8",
                "U16",
                "S",
                "obs",
                "triples",
                "multi",
                "second_max",
                "sumL4",
                "lc1",
                "lc4",
                "lc16",
                "uc1",
                "uc4",
                "uc16",
                "mL1",
                "mL4",
                "mL16",
                "mU1",
                "mU4",
                "mU16",
            ];
            let head = serde_json::json!({"columns": cols, "queries": qs.len(), "ranges": nr, "docs": n, "range_len": rl,
                "cutoff": cutoff, "rows": qs.len() * nr, "fnv64": format!("{fnv:016x}"),
                "fallback": {"none": fb[0], "lists": fb[1], "triples": fb[2]}, "wall_s": t.elapsed().as_secs_f64()});
            std::fs::write(out.with_extension("json"), format!("{head}\n"))?;
            println!("{head}");
        }
        Cmd::E48Predict {
            model,
            features,
            cols,
            out,
        } => {
            let f = se::e48::Forest::parse(&std::fs::read_to_string(&model)?)?;
            anyhow::ensure!(f.features <= cols, "model wants {} features", f.features);
            let raw = std::fs::read(&features)?;
            anyhow::ensure!(raw.len() % (4 * cols) == 0, "feature file size");
            let x: Vec<f32> = raw
                .as_chunks::<4>()
                .0
                .iter()
                .map(|b| f32::from_le_bytes(*b))
                .collect();
            let t = Instant::now();
            let mut w = BufWriter::new(File::create(&out)?);
            let n = x.len() / cols;
            for row in x.chunks_exact(cols) {
                w.write_all(&f.predict(row).to_le_bytes())?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"rows": n, "trees": f.trees.len(), "features": f.features, "ns_per_row": t.elapsed().as_nanos() as f64 / n.max(1) as f64})
            );
        }
        Cmd::E48Check {
            index,
            queries,
            route,
            budgets,
            ref_budgets,
            model,
            manifest,
            champion_io,
            route_impl,
            web,
            ranges,
            progress,
            exact_out,
        } => {
            use se::e31::{Arm, Opts, Phases};
            use se::e48::RouteImpl;
            let mut ix = Index::open(&index)?;
            ix.opts.floor = true;
            let reuse = e31_reuse(&ix, &index, manifest.as_deref())?;
            let table: std::collections::HashSet<u64> = ix
                .e40_table_offsets(ranges)
                .unwrap_or_default()
                .into_iter()
                .collect();
            let cutoff = table.iter().map(|&o| ix.e40_list(o).df).min().unwrap_or(1);
            let reqs = e31_reqs(&ix, &queries, &route, 4, Some(&budgets), ranges, false)?;
            let mut export = exact_out.map(File::create).transpose()?.map(BufWriter::new);
            let rreqs = match &ref_budgets {
                Some(b) => Some(e31_reqs(&ix, &queries, &route, 4, Some(b), ranges, false)?),
                None => None,
            };
            let text = std::fs::read_to_string(&model)?;
            let forest = se::e48::Forest::parse(&text)?;
            anyhow::ensure!(
                forest.features == 41,
                "the route model must take the 41 E48 features"
            );
            let imp: RouteImpl = route_impl.parse()?;
            ix.e48 = Some(se::e48::Router {
                forest,
                reader: se::e42::ListReader::open(&index, ranges, champion_io.parse()?)?,
                imp,
            });
            let mut c: std::collections::BTreeMap<&str, u64> = std::collections::BTreeMap::new();
            let add = |c: &mut std::collections::BTreeMap<&str, u64>, k: &'static str, v: u64| {
                *c.entry(k).or_insert(0) += v
            };
            let (mut ref_ns, mut fast_ns, mut ref_cpu, mut fast_cpu) = (0u128, 0u128, 0u64, 0u64);
            let mut cov = [[0usize; 3]; 3];
            let mut cov_den = [0usize; 3];
            let mut q_web = 0usize;
            let rl = ix.meta.docs.div_ceil(ranges);
            let flush = |c: &std::collections::BTreeMap<&str, u64>, n: usize| -> Result<()> {
                if let Some(p) = &progress {
                    std::fs::write(
                        p,
                        serde_json::to_vec(
                            &serde_json::json!({"requests_done": n, "counters": c}),
                        )?,
                    )?;
                }
                Ok(())
            };
            for (i, r) in reqs.iter().enumerate() {
                add(&mut c, "requests", 1);
                let rt = ix.e48.as_ref().unwrap();
                let (ub, mass, terms) = ix.e40_features(&r.q, ranges);
                // long-list classification: stored in the table exactly when df >= the table cutoff
                let (lists, offs) = ix.e17_lists_pub(&r.q);
                for ((l, _), (off, _)) in lists.iter().zip(&offs) {
                    add(&mut c, "lists_checked", 1);
                    if (l.df >= cutoff) != table.contains(off) {
                        add(&mut c, "long_list_classification_mismatch", 1);
                    }
                }
                let (t0, c0) = (Instant::now(), se::e31::thread_ns());
                let dr = se::e48::route_detail(
                    ix.meta.docs,
                    &terms,
                    ranges,
                    &ub,
                    &mass,
                    &r.route,
                    r.budget,
                    rt,
                    RouteImpl::Reference,
                    true,
                )?;
                ref_ns += t0.elapsed().as_nanos();
                ref_cpu += se::e31::thread_ns().saturating_sub(c0);
                let (t1, c1) = (Instant::now(), se::e31::thread_ns());
                let df = se::e48::route_detail(
                    ix.meta.docs,
                    &terms,
                    ranges,
                    &ub,
                    &mass,
                    &r.route,
                    r.budget,
                    rt,
                    RouteImpl::Fast,
                    true,
                )?;
                fast_ns += t1.elapsed().as_nanos();
                fast_cpu += se::e31::thread_ns().saturating_sub(c1);
                let ex = ix.e48_extract(&r.q, ranges, cutoff, false);
                if dr.routed.fallback != 0 {
                    add(&mut c, "fallback", 1);
                }
                if dr.routed.fallback != df.routed.fallback || dr.routed.fallback != ex.fallback {
                    add(&mut c, "fallback_code_mismatch", 1);
                }
                if dr.routed.fallback == 0 && !dr.sums.is_empty() {
                    add(&mut c, "summaries_checked", dr.sums.len() as u64);
                    if dr.sums != ex.ranges {
                        add(&mut c, "reference_vs_decode_summary_mismatch", 1);
                    }
                    if df.sums != dr.sums {
                        add(&mut c, "fast_vs_reference_summary_mismatch", 1);
                    }
                    if df.counts != dr.counts || dr.counts != se::e48::interval_counts(&ex.ranges) {
                        add(&mut c, "count_mismatch", 1);
                    }
                    let same_rows = dr.rows.len() == df.rows.len()
                        && dr.rows.iter().zip(&df.rows).all(|(a, b)| {
                            a.0 == b.0
                                && a.2.to_bits() == b.2.to_bits()
                                && a.1
                                    .iter()
                                    .zip(&b.1)
                                    .all(|(x, y)| x.to_bits() == y.to_bits())
                        });
                    if !same_rows {
                        add(&mut c, "row_or_score_mismatch", 1);
                    }
                    add(&mut c, "rows_checked", dr.rows.len() as u64);
                } else if dr.routed.fallback == 0 {
                    add(&mut c, "empty_queries", 1);
                }
                if dr.routed.route != df.routed.route {
                    add(&mut c, "route_mismatch", 1);
                }
                let d_n = se::query::frozen_domain(&ub, &r.route, r.budget);
                let d_i = se::query::frozen_domain(&ub, &df.routed.route, r.budget);
                if d_n.len() != d_i.len() {
                    add(&mut c, "size_changed", 1);
                }
                if d_n != d_i {
                    add(&mut c, "route_changed_domain", 1);
                }
                // the served reply with the model (the chosen implementation)
                let mut ph = Phases::default();
                let rep = ix.e31_request(
                    &r.q,
                    Arm::U,
                    &r.route,
                    r.budget,
                    Opts {
                        m: 4,
                        k: 160,
                        nranges: ranges,
                    },
                    reuse.is_none(),
                    None,
                    false,
                    &mut ph,
                )?;
                if rep.bypass {
                    add(&mut c, "bypass", 1);
                }
                if !rep.proof_ok {
                    add(&mut c, "unproved", 1);
                }
                if rep.domain != d_i {
                    add(&mut c, "served_domain_mismatch", 1);
                }
                let (exact, _) = ix.e17_exact(&r.q, 160, ranges, &d_i);
                let cert = rep.certs.iter().filter_map(|(_, x)| *x).max().unwrap_or(0);
                let got: Vec<(u32, u32)> = rep
                    .hits
                    .iter()
                    .map(|h| (h.1, h.2))
                    .filter(|h| h.0 > cert)
                    .collect();
                let want: Vec<(u32, u32)> = exact
                    .iter()
                    .map(|h| (h.score, h.doc))
                    .filter(|h| h.0 > cert)
                    .collect();
                if got != want {
                    add(&mut c, "certified_prefix_mismatch", 1);
                }
                add(&mut c, "certified_prefix_hits", got.len() as u64);
                let exact_of: HashMap<u32, u32> = exact.iter().map(|h| (h.doc, h.score)).collect();
                let outside: Vec<u32> = rep
                    .hits
                    .iter()
                    .map(|h| h.2)
                    .filter(|d| !exact_of.contains_key(d))
                    .collect();
                let indep: HashMap<u32, u64> = if outside.is_empty() {
                    HashMap::new()
                } else {
                    ix.e43_trace(&r.q, ranges, cutoff, &outside)
                        .iter()
                        .map(|v| {
                            (
                                v["doc"].as_u64().unwrap() as u32,
                                v["exact"].as_u64().unwrap(),
                            )
                        })
                        .collect()
                };
                let mut seen = std::collections::HashSet::new();
                let dom: std::collections::HashSet<usize> = d_i.iter().copied().collect();
                for h in &rep.hits {
                    if !seen.insert(h.2) {
                        add(&mut c, "duplicate_hit", 1);
                    }
                    if !dom.contains(&((h.2 / rl) as usize)) {
                        add(&mut c, "hit_outside_domain", 1);
                    }
                    if ix.ext_id(h.2) != h.0 {
                        add(&mut c, "external_id_mismatch", 1);
                    }
                    match exact_of.get(&h.2) {
                        Some(&x) => {
                            add(&mut c, "hits_checked_in_160", 1);
                            if x != h.1 {
                                add(&mut c, "score_mismatch", 1);
                            }
                        }
                        None => {
                            add(&mut c, "hits_checked_outside_160", 1);
                            if indep.get(&h.2).copied() != Some(h.1 as u64) {
                                add(&mut c, "score_mismatch", 1);
                            }
                        }
                    }
                }
                if let Some(w) = &mut export {
                    let base = &rreqs.as_ref().context("need reference budgets")?[i];
                    anyhow::ensure!(reuse.is_none() && base.q == r.q, "invalid E61 inputs");
                    let router = ix.e48.take();
                    let native = ix.e31_request(
                        &r.q,
                        Arm::U,
                        &base.route,
                        base.budget,
                        Opts {
                            m: 4,
                            k: 160,
                            nranges: ranges,
                        },
                        true,
                        None,
                        false,
                        &mut Phases::default(),
                    )?;
                    ix.e48 = router;
                    anyhow::ensure!(native.proof_ok && !native.bypass, "R3 proof failed");
                    let b0: Vec<_> = exact
                        .iter()
                        .map(|h| (ix.ext_id(h.doc), h.score, h.doc))
                        .collect();
                    writeln!(
                        w,
                        "{}",
                        serde_json::json!({"ord":i,"b0":b0,"domain":d_i,"native":native.domain,
                            "I0":[rep.hits,rep.certs,rep.retried],
                            "R3":[native.hits,native.certs,native.retried]})
                    )?;
                }
                if i < web {
                    q_web += 1;
                    let full = ix.e17_domain(&r.q, ranges, 0, &(0..ranges).collect::<Vec<u32>>());
                    let (h16, _) = ix.e17_exact(&r.q, 16, ranges, &full);
                    let d_r = match &rreqs {
                        Some(v) => se::query::frozen_domain(&ub, &v[i].route, v[i].budget),
                        None => d_n.clone(),
                    };
                    for (j, &k) in [1usize, 4, 16].iter().enumerate() {
                        for h in h16.iter().take(k) {
                            let rg = (h.doc / rl) as usize;
                            cov_den[j] += 1;
                            cov[0][j] += d_n.contains(&rg) as usize;
                            cov[1][j] += d_i.contains(&rg) as usize;
                            cov[2][j] += d_r.contains(&rg) as usize;
                        }
                    }
                }
                if (i + 1) % 100 == 0 {
                    flush(&c, i + 1)?;
                    eprintln!(
                        "{}",
                        serde_json::json!({"requests_done": i + 1, "counters": c})
                    );
                }
            }
            if let Some(w) = &mut export {
                w.flush()?;
            }
            flush(&c, reqs.len())?;
            let frac = |a: usize, b: usize| if b == 0 { 0.0 } else { a as f64 / b as f64 };
            let covj = |k: usize| {
                [
                    frac(cov[k][0], cov_den[0]),
                    frac(cov[k][1], cov_den[1]),
                    frac(cov[k][2], cov_den[2]),
                ]
            };
            let n = reqs.len().max(1) as f64;
            let bad = [
                "long_list_classification_mismatch",
                "fallback_code_mismatch",
                "reference_vs_decode_summary_mismatch",
                "fast_vs_reference_summary_mismatch",
                "count_mismatch",
                "row_or_score_mismatch",
                "route_mismatch",
                "size_changed",
                "bypass",
                "unproved",
                "served_domain_mismatch",
                "certified_prefix_mismatch",
                "duplicate_hit",
                "hit_outside_domain",
                "external_id_mismatch",
                "score_mismatch",
            ];
            let clean = bad.iter().all(|k| c.get(k).copied().unwrap_or(0) == 0);
            println!(
                "{}",
                serde_json::json!({"requests": reqs.len(), "cutoff": cutoff, "table_lists": table.len(), "counters": c, "clean": clean,
                "u_reuse_rejected": reuse, "route_impl_served": route_impl, "model_fnv64": format!("{:016x}", fnv64(text.as_bytes())),
                "reference_wall_ms_mean": ref_ns as f64 / 1e6 / n, "fast_wall_ms_mean": fast_ns as f64 / 1e6 / n,
                "reference_thread_cpu_ms_mean": ref_cpu as f64 / 1e6 / n, "fast_thread_cpu_ms_mean": fast_cpu as f64 / 1e6 / n,
                "web": {"queries": q_web, "den": cov_den, "local_cov_native": covj(0), "local_cov_I": covj(1), "local_cov_ref_budget": covj(2)}})
            );
        }
        Cmd::E53Features {
            index,
            queries,
            route,
            budgets,
            cutoff,
            out,
            compare_fast,
        } => {
            let ix = Index::open(&index)?;
            let reqs = e31_reqs(&ix, &queries, &route, 4, Some(&budgets), 64, false)?;
            let mut w = BufWriter::new(File::create(&out)?);
            let (mut rows_n, mut fb, mut sum_bad, mut cnt_bad, mut row_bad, mut checked) =
                (0usize, 0usize, 0usize, 0usize, 0usize, 0usize);
            let n = ix.meta.docs;
            let rl = n.div_ceil(64);
            for (qi, r) in reqs.iter().enumerate() {
                let e = ix.e48_extract(&r.q, 64, cutoff, compare_fast);
                if e.fallback != 0 {
                    fb += 1;
                    continue;
                }
                if e.ranges.is_empty() {
                    continue;
                }
                let (ub, mass) = ix.range_features(&r.q, 64);
                let nr = e.ranges.len();
                anyhow::ensure!(ub.len() == nr, "range count");
                let counts = se::e48::interval_counts(&e.ranges);
                let m11 = se::e48::router_features(&ub, &mass);
                let b = se::query::frozen_domain(&ub, &r.route, r.budget).len();
                let big_b = ub.iter().copied().max().unwrap_or(0).max(1) as f64;
                let mut posn = vec![usize::MAX; nr];
                for (p, &x) in r.route.iter().enumerate() {
                    if (x as usize) < nr {
                        posn[x as usize] = p;
                    }
                }
                let fast = if compare_fast {
                    let raw = e.raw.as_ref().unwrap();
                    let mut fs = Vec::with_capacity(nr);
                    for (ri, (caps, obs)) in raw.iter().enumerate() {
                        let mut rows: Vec<(u32, u32, u32)> = obs
                            .iter()
                            .flat_map(|(d, ts)| ts.iter().map(move |&(t, x)| (*d, t, x)))
                            .collect();
                        rows.sort_unstable();
                        let first = ri as u32 * rl;
                        let f = se::e48::summary_fast(first, (first + rl).min(n), caps, &rows)?;
                        checked += 1;
                        if f.to_range_sum() != e.ranges[ri] {
                            sum_bad += 1;
                        }
                        fs.push(f);
                    }
                    if se::e48::counts_fast(&fs) != counts {
                        cnt_bad += 1;
                    }
                    Some(fs)
                } else {
                    None
                };
                for rg in 0..nr {
                    if ub[rg] == 0 {
                        continue;
                    }
                    let f = se::e48::features41(
                        &m11[rg],
                        posn[rg],
                        nr,
                        b,
                        big_b,
                        &e.ranges[rg],
                        &counts[rg],
                    );
                    if let Some(fs) = &fast {
                        let g = se::e48::features41_fast(
                            &m11[rg],
                            posn[rg],
                            nr,
                            b,
                            big_b,
                            &fs[rg],
                            &counts[rg],
                        );
                        if f.iter().zip(&g).any(|(x, y)| x.to_bits() != y.to_bits()) {
                            row_bad += 1;
                        }
                    }
                    w.write_all(&(qi as u32).to_le_bytes())?;
                    w.write_all(&(rg as u32).to_le_bytes())?;
                    for x in f {
                        w.write_all(&x.to_le_bytes())?;
                    }
                    rows_n += 1;
                }
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"queries": reqs.len(), "rows": rows_n, "fallback": fb, "cutoff": cutoff,
                "fast_ranges_checked": checked, "fast_summary_mismatch": sum_bad, "fast_count_mismatch": cnt_bad, "fast_row_mismatch": row_bad})
            );
        }
        Cmd::E50Direct {
            index,
            queries,
            route,
            budgets,
            manifest,
            champion_manifest,
            champion_io,
            ranges,
            out,
        } => {
            use se::e31::{Arm, Opts, Phases};
            let mut ix = Index::open(&index)?;
            ix.opts.floor = true;
            let reuse = e31_reuse(&ix, &index, Some(&manifest))?;
            anyhow::ensure!(reuse.is_none(), "the manifest does not validate: {reuse:?}");
            se::e42::verify_manifest(&ix, &index, &champion_manifest, ranges, false)?;
            ix.e40 = Some(se::e40::Sidecar::open(&index, ranges)?);
            ix.e42 = se::e42::Nomination::Stream;
            ix.e42_reader = Some(se::e42::ListReader::open(
                &index,
                ranges,
                champion_io.parse()?,
            )?);
            ix.e50_frame = true;
            let cutoff = ix
                .e40_table_offsets(ranges)
                .unwrap_or_default()
                .iter()
                .map(|&o| ix.e40_list(o).df)
                .min()
                .unwrap_or(1);
            let reqs = e31_reqs(&ix, &queries, &route, 4, Some(&budgets), ranges, false)?;
            let mut w = BufWriter::new(File::create(&out)?);
            for (i, r) in reqs.iter().enumerate() {
                let mut ph = Phases::default();
                let rep = ix.e31_request(
                    &r.q,
                    Arm::E,
                    &r.route,
                    r.budget,
                    Opts {
                        m: 4,
                        k: 160,
                        nranges: ranges,
                    },
                    true,
                    None,
                    false,
                    &mut ph,
                )?;
                let frame = rep.frame.clone().unwrap_or_default();
                let ids: Vec<u32> = rep.nominees.iter().map(|x| x.0).collect();
                let tr = ix.e43_trace(&r.q, ranges, cutoff, &ids);
                let oracle: Vec<serde_json::Value> = ids
                    .iter()
                    .zip(&tr)
                    .map(|(d, t)| serde_json::json!([d, t["exact"], ix.ext_id(*d)]))
                    .collect();
                writeln!(
                    w,
                    "{}",
                    serde_json::json!({"ord": i, "digest": format!("{:016x}", rep.digest), "frame": se::e50::hex(&frame),
                    "domain": rep.domain, "proof_ok": rep.proof_ok, "oracle": oracle})
                )?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"requests": reqs.len(), "cutoff": cutoff})
            );
        }
        Cmd::E40Sidecar {
            index,
            ranges,
            cutoff,
        } => {
            let ix = Index::open(&index)?;
            let t = Instant::now();
            let c0 = se::e31::process_ns();
            let (lists, bytes) = se::e40::write_sidecar(&ix, &index, ranges, cutoff)?;
            println!(
                "{}",
                serde_json::json!({"lists": lists, "bytes": bytes, "bytes_per_page": bytes as f64 / ix.meta.docs as f64,
                "wall_s": t.elapsed().as_secs_f64(), "cpu_s": (se::e31::process_ns() - c0) as f64 / 1e9})
            );
        }
        Cmd::E40Check {
            index,
            queries,
            route,
            budgets,
            ranges,
            cutoff,
            manifest,
        } => {
            use se::e31::{Arm, Opts, Phases};
            let mut ix = Index::open(&index)?;
            ix.opts.floor = true;
            ix.e40 = Some(se::e40::Sidecar::open(&index, ranges)?);
            let reuse = e31_reuse(&ix, &index, manifest.as_deref())?;
            let reqs = e31_reqs(&ix, &queries, &route, 4, Some(&budgets), ranges, false)?;
            // cutoff 0: the table's own min df (stored lists are exactly the "long" ones)
            let cutoff = if cutoff == 0 {
                ix.e40_table_offsets(ranges)
                    .unwrap_or_default()
                    .iter()
                    .map(|&o| ix.e40_list(o).df)
                    .min()
                    .unwrap_or(1)
            } else {
                cutoff
            };
            let (mut same, mut diff, mut fallback, mut props) = (0usize, 0usize, 0usize, 0usize);
            for r in &reqs {
                let mut ph = Phases::default();
                let rep = ix.e31_request(
                    &r.q,
                    Arm::U,
                    &r.route,
                    r.budget,
                    Opts {
                        m: 4,
                        k: 160,
                        nranges: ranges,
                    },
                    reuse.is_none(),
                    None,
                    false,
                    &mut ph,
                )?;
                let (_, _, terms) = ix.e40_features(&r.q, ranges);
                let prod = ix.e40_nominate(
                    &terms,
                    ranges,
                    &rep.domain,
                    ix.e40.as_ref().unwrap(),
                    8,
                    true,
                );
                let orc = ix.e40_champions(&r.q, ranges, &rep.domain, cutoff, 4, 8);
                fallback += (prod.fallback || orc.fallback) as usize;
                props += prod.proposals.len();
                let key = |c: &se::e40::Champions| {
                    (
                        c.proposals
                            .iter()
                            .map(|p| (p.doc, p.lo, p.hi, p.caps.clone()))
                            .collect::<Vec<_>>(),
                        c.unseen_best,
                    )
                };
                if key(&prod) == key(&orc) {
                    same += 1
                } else {
                    diff += 1
                }
            }
            println!(
                "{}",
                serde_json::json!({"queries": reqs.len(), "cutoff": cutoff, "identical": same, "different": diff, "fallback": fallback,
                "mean_proposals": props as f64 / reqs.len().max(1) as f64, "reuse_rejected": reuse})
            );
        }
        Cmd::E38Verify {
            index,
            manifest,
            stamp,
        } => {
            let v = se::e38::verify_generation(&index, &manifest, &stamp)?;
            println!(
                "{}",
                serde_json::json!({"files": v["files"].as_array().map(|a| a.len()), "checked_against_manifest": v["checked_against_manifest"]})
            );
        }
        Cmd::E28Trace {
            index,
            queries,
            route,
            ranges,
            budget,
            budgets,
            k,
            out,
        } => {
            let ix = Index::open(&index)?;
            let qs = read_queries(&queries)?;
            let routes = read_routes(&route)?;
            let mut per_query: HashMap<String, u32> = HashMap::new();
            if let Some(p) = &budgets {
                for line in open_lines(p)?.lines() {
                    let line = line?;
                    if let Some((qid, b)) = line.split_once('\t') {
                        per_query.insert(qid.to_string(), b.trim().parse::<u32>()?);
                    }
                }
            }
            let mut w = BufWriter::new(File::create(&out)?);
            let (mut bad, mut n) = (0usize, 0usize);
            for (qid, q) in &qs {
                let r = routes.get(qid).cloned().unwrap_or_default();
                let dom = ix.e17_domain(q, ranges, *per_query.get(qid).unwrap_or(&budget), &r);
                let (hits, _) = ix.e17_exact(q, k, ranges, &dom);
                let docs: Vec<u32> = hits.iter().map(|h| h.doc).collect();
                let (terms, c) = ix.e28_contrib(q, &docs);
                let ok = hits
                    .iter()
                    .zip(&c)
                    .all(|(h, row)| row.iter().sum::<u32>() == h.score);
                bad += usize::from(!ok);
                n += 1;
                let hv: Vec<(u64, u32, u32)> = hits
                    .iter()
                    .map(|h| (ix.ext_id(h.doc), h.score, h.doc))
                    .collect();
                writeln!(
                    w,
                    "{}",
                    serde_json::json!({"qid": qid, "terms": terms, "hits": hv, "c": c, "sums_ok": ok})
                )?;
            }
            w.flush()?;
            println!(
                "{}",
                serde_json::json!({"queries": n, "rows_not_summing": bad, "score_unit": ix.meta.score_unit})
            );
        }
        Cmd::SnippetSpans { input, out } => {
            let an = se::analysis::Analyzer::english();
            let mut w = BufWriter::new(File::create(&out)?);
            let mut n = 0usize;
            for line in std::io::BufRead::lines(std::io::BufReader::new(File::open(&input)?)) {
                let v: serde_json::Value = serde_json::from_str(&line?)?;
                let text = v["text"].as_str().context("text")?;
                let terms: std::collections::HashSet<String> = an
                    .term_list(v["query"].as_str().context("query")?)
                    .into_iter()
                    .collect();
                let (start, end, _) = se::server::snippet_window(&an, text, &terms);
                writeln!(
                    w,
                    "{}",
                    serde_json::json!({"key": v["key"], "start": start, "end": end})
                )?;
                n += 1;
            }
            w.flush()?;
            println!("{}", serde_json::json!({"lines": n}));
        }
        Cmd::Serve {
            index,
            store,
            addr,
            algo,
            concat,
            sep_weights,
            admin,
        } => {
            let app =
                se::server::open_generation(&index, store.as_deref(), algo, concat, &sep_weights)?;
            serve(app, addr, admin, concat, sep_weights)?;
        }
    }
    Ok(())
}
