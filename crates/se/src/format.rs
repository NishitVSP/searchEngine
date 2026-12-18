//! On-disk segment layout.
//!
//! A segment is a directory:
//! - `meta.json`: [`Meta`]
//! - `terms.fst`: term -> byte offset of its posting list in `postings.bin`
//! - `postings.bin`: posting lists, see [`crate::postings`]
//! - `docs.bin`: external id of each internal doc id, u64 little-endian
//!
//! A posting list starts with `varint df` and `u16 list_max` (largest impact). If `df <= 128`
//! one block follows: `u8 bits_doc, u8 bits_imp`, then doc-id gaps and `impact - 1` values,
//! both scalar bit-packed. Otherwise a table of `ceil(df/128)` entries of
//! [`TABLE_ENTRY`] bytes (`u32 last_doc, u32 data_offset, u16 block_max, u8 bits_doc,
//! u8 bits_imp`) is followed by the block data: full blocks SIMD-BP128 (doc ids as deltas from
//! the previous block's last doc), the final partial block scalar bit-packed.

use anyhow::{bail, Context, Result};
use serde::{Deserialize, Serialize};

pub const VERSION: u32 = 1;
pub const META: &str = "meta.json";
pub const TERMS: &str = "terms.fst";
pub const POSTINGS: &str = "postings.bin";
pub const DOCS: &str = "docs.bin";
/// Present after reordering: for each doc id, its doc id in the source segment (u32 LE), so
/// text stores built in corpus order still line up.
pub const ORIGIN: &str = "origin.bin";
pub const TABLE_ENTRY: usize = 12;

/// How doc ids of multi-block lists are coded. Single-block lists (df <= 128) are always
/// scalar bit-packed gaps.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum DocCodec {
    /// SIMD-BP128 deltas (scalar for the final partial block); `bits_doc` is the bit width.
    #[default]
    Bp128,
    /// Elias-Fano per block; `bits_doc` is `0x80 | low bits`.
    EliasFano,
    /// Per block, whichever of SIMD-BP128 and Elias-Fano is smaller (flagged as above).
    Hybrid,
}

impl std::str::FromStr for DocCodec {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        match s {
            "bp128" => Ok(Self::Bp128),
            "ef" | "elias-fano" => Ok(Self::EliasFano),
            "hybrid" => Ok(Self::Hybrid),
            _ => Err(format!("unknown doc codec {s:?}: bp128, ef or hybrid")),
        }
    }
}

/// A field indexed into BM25F: JSON key, weight, and length-normalization `b`.
///
/// A `separate` field is indexed as its own terms ([`sep_term`]), with their own idf and
/// saturation, so its score adds on top of the content score instead of sharing BM25F's
/// ceiling. Used for evidence like "this page is the homepage of a site with this name".
/// Query terms are looked up in it one by one; an `exact` field is looked up only with the
/// whole query joined into one token (in typed order and sorted), so it matches when the
/// query *is* the field's value, e.g. "google maps" against the token `googlemaps`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct FieldSpec {
    pub name: String,
    pub weight: f32,
    pub b: f32,
    #[serde(default)]
    pub separate: bool,
    #[serde(default)]
    pub exact: bool,
}

impl FieldSpec {
    /// Parses `name:weight:b[:sep|:exact]`, e.g. `text:1:0.4`, `home:0.25:0:exact`.
    pub fn parse(s: &str) -> Result<Self> {
        let p: Vec<&str> = s.split(':').collect();
        let (separate, exact) = match p.get(3) {
            None => (false, false),
            Some(&"sep") => (true, false),
            Some(&"exact") => (true, true),
            Some(x) => bail!("field spec {s:?}: unknown flag {x:?} (sep or exact)"),
        };
        if p.len() < 3 || p.len() > 4 {
            bail!("field spec {s:?} is not name:weight:b[:sep]");
        }
        Ok(Self {
            name: p[0].to_string(),
            weight: p[1].parse().context("field weight")?,
            b: p[2].parse().context("field b")?,
            separate,
            exact,
        })
    }
}

/// The dictionary term for `term` in the separate field `field`: a prefix byte no token can
/// contain keeps it apart from content terms.
pub fn sep_term(field: &str, term: &str) -> String {
    format!("\u{1}{field}:{term}")
}

/// Index bytes by component.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Bytes {
    pub doc_ids: u64,
    pub impacts: u64,
    /// List headers and block tables (skip and block-max data).
    pub list_meta: u64,
    pub dictionary: u64,
    pub doc_table: u64,
}

impl Bytes {
    pub fn total(&self) -> u64 {
        self.doc_ids + self.impacts + self.list_meta + self.dictionary + self.doc_table
    }
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct BuildStats {
    pub threads: usize,
    pub runs: usize,
    pub invert_seconds: f64,
    pub merge_seconds: f64,
    pub docs_per_second: f64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Meta {
    pub version: u32,
    pub docs: u32,
    pub terms: u64,
    pub postings: u64,
    pub fields: Vec<FieldSpec>,
    pub avg_field_len: Vec<f64>,
    pub k1: f32,
    pub impact_bits: u8,
    /// An impact of q stands for a BM25F score of `q * score_unit`.
    pub score_unit: f64,
    pub bytes: Bytes,
    pub bytes_per_doc: f64,
    pub build: BuildStats,
    #[serde(default)]
    pub doc_codec: DocCodec,
    /// Whether `origin.bin` maps doc ids back to the source segment's.
    #[serde(default)]
    pub origin: bool,
    /// How this segment was derived from another (order, pruning), if it was.
    #[serde(default)]
    pub rewrite: Option<serde_json::Value>,
    /// Built from given term weights (learned sparse vectors) instead of text: impacts are
    /// the weights quantized, and a query is whitespace-separated terms taken verbatim, where a
    /// repeated term counts once per repeat (Anserini's pre-encoded query format).
    #[serde(default)]
    pub vectors: bool,
}
