//! An opened segment: term dictionary, posting lists and doc table, memory-mapped.

use std::fs::{self, File};
use std::path::Path;
use std::str::FromStr;

use anyhow::{bail, Context, Result};
use memmap2::Mmap;

use crate::analysis::Analyzer;
use crate::format::{self, Meta};
use crate::postings::{Cursor, PostingList};
use crate::query::{self, Hit, QueryStats};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Algo {
    Exhaustive,
    MaxScore,
    BlockMaxScore,
}

impl FromStr for Algo {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        match s {
            "exhaustive" => Ok(Self::Exhaustive),
            "maxscore" => Ok(Self::MaxScore),
            "bmm" | "block-max-maxscore" => Ok(Self::BlockMaxScore),
            _ => Err(format!(
                "unknown algorithm {s:?}: exhaustive, maxscore or bmm"
            )),
        }
    }
}

impl std::fmt::Display for Algo {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        f.write_str(match self {
            Self::Exhaustive => "exhaustive",
            Self::MaxScore => "maxscore",
            Self::BlockMaxScore => "bmm",
        })
    }
}

fn map(path: &Path) -> Result<Mmap> {
    let f = File::open(path).with_context(|| format!("open {}", path.display()))?;
    // SAFETY: segments are immutable once written.
    Ok(unsafe { Mmap::map(&f)? })
}

pub struct Index {
    pub meta: Meta,
    terms: fst::Map<Mmap>,
    postings: Mmap,
    docs: Mmap,
    analyzer: Analyzer,
}

impl Index {
    pub fn open(dir: &Path) -> Result<Self> {
        let meta: Meta = serde_json::from_slice(
            &fs::read(dir.join(format::META))
                .with_context(|| format!("{} is not an index", dir.display()))?,
        )?;
        if meta.version != format::VERSION {
            bail!("index version {} != {}", meta.version, format::VERSION);
        }
        Ok(Self {
            terms: fst::Map::new(map(&dir.join(format::TERMS))?)?,
            postings: map(&dir.join(format::POSTINGS))?,
            docs: map(&dir.join(format::DOCS))?,
            analyzer: Analyzer::english(),
            meta,
        })
    }

    pub fn analyzer(&self) -> &Analyzer {
        &self.analyzer
    }

    /// Distinct query terms with their counts, in first-seen order.
    pub fn query_terms(&self, q: &str) -> Vec<(String, u32)> {
        let mut v: Vec<(String, u32)> = Vec::new();
        self.analyzer
            .terms(q, |t| match v.iter_mut().find(|(x, _)| x == t) {
                Some(e) => e.1 += 1,
                None => v.push((t.to_owned(), 1)),
            });
        v
    }

    pub fn list(&self, term: &str) -> Option<PostingList<'_>> {
        let off = self.terms.get(term)?;
        Some(PostingList::parse(&self.postings, off as usize))
    }

    pub fn search(&self, q: &str, k: usize, algo: Algo) -> (Vec<Hit>, QueryStats) {
        let mut st = QueryStats::default();
        let mut cursors: Vec<Cursor> = Vec::new();
        for (t, w) in self.query_terms(q) {
            if let Some(l) = self.list(&t) {
                st.postings += l.df as u64;
                cursors.push(Cursor::new(l, w));
            }
        }
        st.terms = cursors.len();
        let k = k.max(1);
        let hits = match algo {
            Algo::Exhaustive => query::exhaustive(&mut cursors, k, &mut st),
            Algo::MaxScore => query::maxscore(&mut cursors, k, false, &mut st),
            Algo::BlockMaxScore => query::maxscore(&mut cursors, k, true, &mut st),
        };
        (hits, st)
    }

    pub fn ext_id(&self, doc: u32) -> u64 {
        let i = doc as usize * 8;
        u64::from_le_bytes(self.docs[i..i + 8].try_into().unwrap())
    }

    /// BM25F score of an integer score.
    pub fn score_value(&self, s: u32) -> f64 {
        s as f64 * self.meta.score_unit
    }
}
