//! Search engine library (Phase 1).
//!
//! - [`ack_gate`]: round-29 optional grant clock with ACK-bounded recovery (experimental; unused by default).
//! - [`admission`]: 28J optional first-wave admission gate (experimental; unused by default).
//! - [`analysis`]: tokenizer, English stopwords, Porter2 stemming. Same pipeline for pages and queries.
//! - [`build`]: external-memory indexer. Inverts batches in memory, spills sorted runs, merges them
//!   into one immutable segment with quantized BM25F impacts.
//! - [`postings`]: on-disk posting lists (SIMD-BP128 blocks of 128, block-max metadata) and cursors.
//! - [`query`]: exhaustive OR, MaxScore and block-max MaxScore top-k.
//! - [`index`]: opens a segment and runs queries.
//! - [`merge`]: joins segments into one (doc ids shifted, lists concatenated).
//! - [`store`]: compressed page text (gzip, zstd, zstd with dictionary, RLZ) for snippets.

pub mod ack_gate;
pub mod admission;
pub mod analysis;
pub mod build;
pub mod codec;
pub mod e10;
pub mod e20;
pub mod e24;
pub mod e31;
pub mod e38;
pub mod e39;
pub mod e40;
pub mod e42;
pub mod e43;
pub mod e44;
pub mod e48;
pub mod e50;
pub mod e58;
pub mod e65;
pub mod evidence;
pub mod format;
pub mod frame;
pub mod index;
pub mod merge;
pub mod postings;
pub mod prefix;
pub mod query;
pub mod rewrite;
pub mod server;
pub mod sketch;
pub mod store;
pub mod store_bench;
pub mod util;
