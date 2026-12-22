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
    origin: Option<Mmap>,
    analyzer: Analyzer,
    pub opts: QueryOpts,
    /// Per depth K, the K-th largest impact of each list, by list offset (`kth.bin` for K = 10,
    /// `kth-K.bin` otherwise; written by `se kth`), smallest K first.
    kth: Vec<(usize, std::collections::HashMap<u64, u8>)>,
}

/// The K of `kth.bin`: each list's 10th largest impact. Other depths are in `kth-K.bin`.
pub const KTH: usize = 10;

/// How a query string becomes weighted terms.
#[derive(Clone, Debug, Default)]
pub struct QueryOpts {
    /// Start top-k pruning from a known lower bound on the k-th score: the largest weighted
    /// k-th impact among the query's terms (needs `kth.bin`, written by `se kth`).
    pub floor: bool,
    /// A query of 2-4 words also looks up its words joined ("home depot" -> "homedepot"),
    /// to match a site name.
    pub concat: bool,
    /// Separate fields to look query terms up in, with a weight (0: skip the field) and
    /// whether the field is exact (whole query as one token).
    pub sep_fields: Vec<(String, u32, bool)>,
}

impl QueryOpts {
    /// Defaults for an index: every separate field with weight 1, no concatenation.
    pub fn for_meta(meta: &Meta) -> Self {
        Self {
            floor: false,
            concat: false,
            sep_fields: meta
                .fields
                .iter()
                .filter(|f| f.separate)
                .map(|f| (f.name.clone(), 1, f.exact))
                .collect(),
        }
    }

    /// Applies `--concat` and `--sep-weight NAME=W` settings.
    pub fn set(&mut self, concat: bool, sep_weights: &[String]) -> Result<()> {
        self.concat = concat;
        for s in sep_weights {
            let (name, w) = s
                .split_once('=')
                .with_context(|| format!("sep weight {s:?} is not NAME=W"))?;
            let w: u32 = w.parse().with_context(|| format!("sep weight {s:?}"))?;
            match self.sep_fields.iter_mut().find(|(n, _, _)| n == name) {
                Some(e) => e.1 = w,
                None => bail!("{name:?} is not a separate field of this index"),
            }
        }
        Ok(())
    }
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
            origin: if meta.origin {
                Some(map(&dir.join(format::ORIGIN))?)
            } else {
                None
            },
            analyzer: Analyzer::english(),
            opts: QueryOpts::for_meta(&meta),
            kth: read_kths(dir)?,
            meta,
        })
    }

    /// Doc id of `doc` in the segment this one was rewritten from (itself if not rewritten).
    /// Text stores are keyed by that id.
    pub fn origin(&self, doc: u32) -> u32 {
        match &self.origin {
            Some(m) => {
                let i = doc as usize * 4;
                u32::from_le_bytes(m[i..i + 4].try_into().unwrap())
            }
            None => doc,
        }
    }

    /// Calls `f(term, list)` for every term in byte order.
    pub fn for_each_list(
        &self,
        mut f: impl FnMut(&[u8], PostingList<'_>) -> Result<()>,
    ) -> Result<()> {
        use fst::Streamer;
        let mut s = self.terms.stream();
        while let Some((t, off)) = s.next() {
            f(
                t,
                PostingList::parse(&self.postings, off as usize, self.meta.doc_codec),
            )?;
        }
        Ok(())
    }

    /// The term dictionary (term -> offset of its list).
    pub(crate) fn terms(&self) -> &fst::Map<Mmap> {
        &self.terms
    }

    /// The posting list at a dictionary offset.
    pub(crate) fn list_at(&self, off: u64) -> PostingList<'_> {
        PostingList::parse(&self.postings, off as usize, self.meta.doc_codec)
    }

    pub fn ext_ids(&self) -> Vec<u64> {
        (0..self.meta.docs).map(|d| self.ext_id(d)).collect()
    }

    pub fn analyzer(&self) -> &Analyzer {
        &self.analyzer
    }

    /// Distinct query terms with their weights (counts), in first-seen order; then, per
    /// [`QueryOpts`], the words joined, and every term's variant in each separate field.
    pub fn query_terms(&self, q: &str) -> Vec<(String, u32)> {
        let mut v: Vec<(String, u32)> = Vec::new();
        if self.meta.vectors {
            for t in q.split_whitespace() {
                match v.iter_mut().find(|(x, _)| x == t) {
                    Some(e) => e.1 += 1,
                    None => v.push((t.to_owned(), 1)),
                }
            }
            return v;
        }
        self.analyzer
            .terms(q, |t| match v.iter_mut().find(|(x, _)| x == t) {
                Some(e) => e.1 += 1,
                None => v.push((t.to_owned(), 1)),
            });
        let mut words: Vec<String> = Vec::new();
        crate::analysis::tokens(q, |t, _, _| words.push(t.to_owned()));
        if self.opts.concat && (2..=4).contains(&words.len()) {
            self.analyzer.terms(&words.concat(), |t| {
                if !v.iter().any(|(x, _)| x == t) {
                    v.push((t.to_owned(), 1));
                }
            });
        }
        // the whole query as one token, in typed and in sorted order (stopwords kept)
        let mut whole: Vec<String> = Vec::new();
        if (1..=4).contains(&words.len()) {
            let mut sorted = words.clone();
            sorted.sort();
            for joined in [words.concat(), sorted.concat()] {
                self.analyzer.terms(&joined, |t| {
                    if !whole.iter().any(|x| x == t) {
                        whole.push(t.to_owned());
                    }
                });
            }
        }
        let base = v.len();
        for (field, w, exact) in &self.opts.sep_fields {
            if *w == 0 {
                continue;
            }
            if *exact {
                for t in &whole {
                    v.push((format::sep_term(field, t), *w));
                }
            } else {
                for i in 0..base {
                    let (t, c) = (&v[i].0, v[i].1);
                    v.push((format::sep_term(field, t), c * w));
                }
            }
        }
        v
    }

    pub fn list(&self, term: &str) -> Option<PostingList<'_>> {
        let off = self.terms.get(term)?;
        Some(PostingList::parse(
            &self.postings,
            off as usize,
            self.meta.doc_codec,
        ))
    }

    pub fn search(&self, q: &str, k: usize, algo: Algo) -> (Vec<Hit>, QueryStats) {
        let mut st = QueryStats::default();
        let terms = self.query_terms(q);
        let mut lists = Vec::new();
        for (t, w) in &terms {
            if let Some(off) = self.terms.get(t) {
                let l = PostingList::parse(&self.postings, off as usize, self.meta.doc_codec);
                st.postings += l.df as u64;
                lists.push((l, *w, off));
            }
        }
        st.terms = lists.len();
        let k = k.max(1);
        let cursors =
            || -> Vec<Cursor> { lists.iter().map(|(l, w, _)| Cursor::new(*l, *w)).collect() };
        let floor = self.floor_of(k, lists.iter().map(|(_, w, off)| (*off, *w)));
        let hits = match algo {
            Algo::Exhaustive => query::exhaustive(&mut cursors(), k, &mut st),
            Algo::MaxScore => query::maxscore(&mut cursors(), k, false, &mut st),
            Algo::BlockMaxScore => {
                match query::maxscore_floor(&mut cursors(), k, true, floor, &mut st) {
                    Some(h) => h,
                    None => query::maxscore(&mut cursors(), k, true, &mut st),
                }
            }
        };
        (hits, st)
    }

    /// Starting threshold for a top-k query (0 when off or no table is deep enough): one less than
    /// the largest weight x K-th-largest impact among its lists, from the smallest table with K >= k.
    /// Each such list holds K >= k pages scoring at least that, so the k-th best score is at least
    /// that, and nothing in the true top k is skipped.
    fn floor_of(&self, k: usize, lists: impl Iterator<Item = (u64, u32)>) -> u32 {
        if !self.opts.floor {
            return 0;
        }
        let Some((_, kth)) = self.kth.iter().find(|(kk, _)| *kk >= k) else {
            return 0;
        };
        lists
            .map(|(off, w)| w * kth.get(&off).copied().unwrap_or(0) as u32)
            .max()
            .unwrap_or(0)
            .saturating_sub(1)
    }

    fn query_lists(&self, q: &str, st: &mut QueryStats) -> Vec<(PostingList<'_>, u32)> {
        let mut lists = Vec::new();
        for (t, w) in self.query_terms(q) {
            if let Some(l) = self.list(&t) {
                st.postings += l.df as u64;
                lists.push((l, w));
            }
        }
        st.terms = lists.len();
        lists
    }

    /// Anytime ranking over `nranges` doc-id ranges, visiting at most `budget` (0: no limit).
    pub fn search_anytime(
        &self,
        q: &str,
        k: usize,
        nranges: u32,
        budget: u32,
    ) -> (Vec<Hit>, QueryStats) {
        self.search_routed(q, k, nranges, budget, None)
    }

    /// Anytime ranking that visits ranges in a router's order (bound order if `route` is None).
    pub fn search_routed(
        &self,
        q: &str,
        k: usize,
        nranges: u32,
        budget: u32,
        route: Option<&[u32]>,
    ) -> (Vec<Hit>, QueryStats) {
        let mut st = QueryStats::default();
        let terms = self.query_terms(q);
        let mut lists = Vec::new();
        let mut offs = Vec::new();
        for (t, w) in &terms {
            if let Some(off) = self.terms.get(t) {
                let l = PostingList::parse(&self.postings, off as usize, self.meta.doc_codec);
                st.postings += l.df as u64;
                lists.push((l, *w));
                offs.push((off, *w));
            }
        }
        st.terms = lists.len();
        let floor = self.floor_of(k.max(1), offs.into_iter());
        let hits = query::anytime_floor(
            &lists,
            self.meta.docs,
            nranges,
            budget,
            k.max(1),
            route,
            floor,
            &mut st,
        );
        (hits, st)
    }

    /// Router inputs for a query: per-range score bounds and per-range impact mass.
    pub fn range_features(&self, q: &str, nranges: u32) -> (Vec<u32>, Vec<u64>) {
        let mut st = QueryStats::default();
        let lists = self.query_lists(q, &mut st);
        if lists.is_empty() {
            return (Vec::new(), Vec::new());
        }
        (
            query::range_bounds(&lists, self.meta.docs, nranges),
            query::range_mass(&lists, self.meta.docs, nranges),
        )
    }

    /// Range of `doc` when the segment is cut into `nranges` equal doc-id ranges.
    pub fn range_of(&self, doc: u32, nranges: u32) -> u32 {
        doc / self.meta.docs.div_ceil(nranges.max(1))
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

/// Every kth table of an index directory, smallest K first.
fn read_kths(dir: &Path) -> Result<Vec<(usize, std::collections::HashMap<u64, u8>)>> {
    let mut v = Vec::new();
    for e in fs::read_dir(dir)? {
        let name = e?.file_name().to_string_lossy().into_owned();
        let k = if name == "kth.bin" {
            Some(KTH)
        } else {
            name.strip_prefix("kth-")
                .and_then(|r| r.strip_suffix(".bin"))
                .and_then(|r| r.parse().ok())
        };
        if let Some(k) = k {
            if let Some(t) = read_kth(&dir.join(&name))? {
                v.push((k, t));
            }
        }
    }
    v.sort_by_key(|(k, _)| *k);
    Ok(v)
}

/// Reads a kth table (pairs of little-endian u64 list offset and u8 impact), if present.
fn read_kth(path: &Path) -> Result<Option<std::collections::HashMap<u64, u8>>> {
    if !path.exists() {
        return Ok(None);
    }
    let b = fs::read(path)?;
    Ok(Some(
        b.as_chunks::<9>()
            .0
            .iter()
            .map(|c| (u64::from_le_bytes(c[..8].try_into().unwrap()), c[8]))
            .collect(),
    ))
}

/// Writes the depth-`k` table for an index (`kth.bin` for k = 10, else `kth-k.bin`): each list's
/// k-th-largest impact (lists shorter than k: none).
pub fn write_kth(dir: &Path, k: usize) -> Result<usize> {
    anyhow::ensure!(k >= 1, "kth depth must be at least 1");
    use fst::Streamer;
    let idx = Index::open(dir)?;
    let mut out = Vec::new();
    let mut n = 0;
    let mut s = idx.terms.stream();
    while let Some((_, off)) = s.next() {
        let l = PostingList::parse(&idx.postings, off as usize, idx.meta.doc_codec);
        if (l.df as usize) < k {
            continue;
        }
        let (_, mut imps) = l.decode_all();
        let (_, v, _) = imps.select_nth_unstable_by(k - 1, |a, b| b.cmp(a));
        out.extend_from_slice(&off.to_le_bytes());
        out.push((*v).min(255) as u8);
        n += 1;
    }
    let name = if k == KTH {
        "kth.bin".to_string()
    } else {
        format!("kth-{k}.bin")
    };
    fs::write(dir.join(name), out)?;
    Ok(n)
}
