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
    /// Per-range impact mass and maximum of the long lists (`rstats-R.bin`, from `se range-stats`),
    /// so router features need not decode them.
    rstats: Vec<RangeStats>,
    /// E40 (26A): the range-champion sidecar, when a bench or server opens it.
    pub e40: Option<crate::e40::Sidecar>,
    /// E42 (27A): the nomination mode of arm E and its sidecar reader.
    pub e42: crate::e42::Nomination,
    pub e42_reader: Option<crate::e42::ListReader>,
    /// 27B E48: the opt-in learned range order of the U path (None = the original route).
    pub e48: Option<crate::e48::Router>,
    /// 27B E50: keep the encoded champion frame on the reply (served engine C)
    pub e50_frame: bool,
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
        let postings = map(&dir.join(format::POSTINGS))?;
        // E17 I/O pilot (directive 23c section 8): SE_POSTINGS_ADVICE=random asks for no readahead on the postings, so a
        // fault reads only its own page; unset, the kernel's default readahead applies (every earlier measurement)
        if matches!(
            std::env::var("SE_POSTINGS_ADVICE").as_deref(),
            Ok("random") | Ok("lookahead")
        ) {
            postings.advise(memmap2::Advice::Random)?;
        }
        // 28D E65 arm R: the explicit-hint plan of C with MADV_RANDOM on the postings map (success logged)
        if crate::e65::mode().random() {
            postings.advise(memmap2::Advice::Random)?;
            crate::e65::set_random_applied();
        }
        Ok(Self {
            terms: fst::Map::new(map(&dir.join(format::TERMS))?)?,
            postings,
            docs: map(&dir.join(format::DOCS))?,
            origin: if meta.origin {
                Some(map(&dir.join(format::ORIGIN))?)
            } else {
                None
            },
            analyzer: Analyzer::english(),
            opts: QueryOpts::for_meta(&meta),
            kth: read_kths(dir)?,
            rstats: read_rstats(dir)?,
            e40: None,
            e42: crate::e42::Nomination::Original,
            e42_reader: None,
            e48: None,
            e50_frame: false,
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

    /// 28D E65: every dictionary list's payload length from block metadata must end exactly where the next list (or
    /// the file) begins; also counts single- and multi-block lists.
    pub fn e65_check_lists(&self) -> serde_json::Value {
        use fst::Streamer;
        let mut offs = Vec::new();
        let mut st = self.terms.stream();
        while let Some((_, v)) = st.next() {
            offs.push(v);
        }
        offs.sort_unstable();
        offs.dedup();
        let (mut bad, mut single, mut multi) = (0u64, 0u64, 0u64);
        let mut first_bad = None;
        for (i, &o) in offs.iter().enumerate() {
            let l = self.list_at(o);
            let d = l.data_offset(&self.postings);
            let next = offs
                .get(i + 1)
                .map(|&x| x as usize)
                .unwrap_or(self.postings.len());
            match l.payload_len() {
                Some(p) if d + p == next => {}
                p => {
                    bad += 1;
                    first_bad.get_or_insert((o, p, next - d));
                }
            }
            if l.is_single() {
                single += 1;
            } else {
                multi += 1;
            }
        }
        serde_json::json!({"lists": offs.len(), "bad": bad, "first_bad": first_bad, "single": single, "multi": multi,
            "postings_bytes": self.postings.len()})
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

    /// E43 (27A): every term's posting offset (dictionary order).
    pub(crate) fn all_offsets(&self) -> Vec<u64> {
        use fst::Streamer;
        let mut v = Vec::new();
        let mut s = self.terms.stream();
        while let Some((_, off)) = s.next() {
            v.push(off);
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
        self.search_terms(&self.query_terms(q), k, algo)
    }

    /// [`Index::search`] over already analyzed terms with their weights.
    pub fn search_terms(
        &self,
        terms: &[(String, u32)],
        k: usize,
        algo: Algo,
    ) -> (Vec<Hit>, QueryStats) {
        let mut st = QueryStats::default();
        let mut lists = Vec::new();
        for (t, w) in terms {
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
    pub(crate) fn floor_of(&self, k: usize, lists: impl Iterator<Item = (u64, u32)>) -> u32 {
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

    /// E17: the most documents a tie-complete repair or reference may return (ties at the k-th score included).
    pub const E17_TIE_CAP: usize = 1 << 16;

    /// E17 I/O pilot option C2 (E17.md section 11): with SE_POSTINGS_ADVICE=lookahead-heads, the first
    /// SE_LOOKAHEAD_KB of every list at the start of every routed range is requested before the search starts.
    pub(crate) fn prefetch_heads(
        &self,
        lists: &[(PostingList<'_>, u32)],
        nranges: u32,
        domain: &[usize],
    ) {
        self.prefetch_heads_at(lists, nranges, domain, None)
    }

    /// E68 Ld: `floor` given = skip the speculative heads of multi-block lists in the nonessential prefix at the pass's
    /// initial threshold (TopK::with_floor(m, floor).threshold() = floor); they cannot drive that pass.
    pub(crate) fn prefetch_heads_at(
        &self,
        lists: &[(PostingList<'_>, u32)],
        nranges: u32,
        domain: &[usize],
        floor: Option<u32>,
    ) {
        static ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        if !*ON
            .get_or_init(|| std::env::var("SE_POSTINGS_ADVICE").as_deref() == Ok("lookahead-heads"))
        {
            return;
        }
        let mode = crate::e65::mode();
        let bytes = mode.window(crate::postings::lookahead_bytes());
        let ndocs = self.meta.docs;
        let rl = ndocs.div_ceil(nranges.max(1));
        if mode.ranged() {
            // E65 D/F: each range's head stops at its last possible block; a single-block list is asked for once
            let skip = match floor {
                Some(f) if mode.lazy() => crate::query::nonessential_prefix(lists, f),
                _ => vec![false; lists.len()],
            };
            for (i, (l, _)) in lists.iter().enumerate() {
                if skip[i] && !l.is_single() {
                    if crate::e65::tracing() {
                        crate::e65::e68_lazy(2);
                    }
                    continue;
                }
                if l.is_single() {
                    if !domain.is_empty() {
                        l.prefetch_range(0, ndocs.max(1), bytes);
                    }
                    continue;
                }
                for &r in domain {
                    let lo = r as u32 * rl;
                    l.prefetch_range(lo, (lo + rl).min(ndocs), bytes);
                }
            }
            return;
        }
        for (l, _) in lists {
            for &r in domain {
                l.prefetch_from(r as u32 * rl, bytes);
            }
        }
    }

    /// Whether the C2 head hints run in this process (SE_POSTINGS_ADVICE=lookahead-heads).
    pub fn heads_on() -> bool {
        std::env::var("SE_POSTINGS_ADVICE").as_deref() == Ok("lookahead-heads")
    }

    /// 27C: the query's lists and (offset, weight) pairs, for the long-list classification check.
    #[allow(clippy::type_complexity)]
    pub fn e17_lists_pub(&self, q: &str) -> (Vec<(PostingList<'_>, u32)>, Vec<(u64, u32)>) {
        self.e17_lists(q)
    }

    /// E17: the query's lists (with weights) and list offsets.
    #[allow(clippy::type_complexity)]
    pub(crate) fn e17_lists(&self, q: &str) -> (Vec<(PostingList<'_>, u32)>, Vec<(u64, u32)>) {
        let mut lists = Vec::new();
        let mut offs = Vec::new();
        for (t, w) in &self.query_terms(q) {
            if let Some(off) = self.terms.get(t) {
                lists.push((
                    PostingList::parse(&self.postings, off as usize, self.meta.doc_codec),
                    *w,
                ));
                offs.push((off, *w));
            }
        }
        (lists, offs)
    }

    /// E28 (25A §7): each distinct analyzed query term's weighted impact for each given document (query weight x the
    /// document's impact in that term's list, 0 if absent), so that a hit's score is the sum of its row. Terms in query
    /// order, as E17 scores them.
    pub fn e28_contrib(&self, q: &str, docs: &[u32]) -> (Vec<String>, Vec<Vec<u32>>) {
        let mut terms = Vec::new();
        let mut rows = vec![Vec::new(); docs.len()];
        for (t, w) in &self.query_terms(q) {
            let Some(off) = self.terms.get(t) else {
                continue;
            };
            let (ds, imps) =
                PostingList::parse(&self.postings, off as usize, self.meta.doc_codec).decode_all();
            terms.push(t.clone());
            for (row, d) in rows.iter_mut().zip(docs) {
                let c = match ds.binary_search(d) {
                    Ok(i) => imps[i] * w,
                    Err(_) => 0,
                };
                row.push(c);
            }
        }
        (terms, rows)
    }

    /// E23 trace (E23.md, directive 24 Dec §6): for the first `tail` positive-bound ranges after the frozen domain in
    /// route order (route positions < `max_pos`), each query term's weighted range bound, its blocks, an estimate of
    /// its postings and the absolute 4 KiB page interval of those blocks (payload and table); plus the pages C2's head
    /// prefetch requests on the domain and each term's full domain span. Also the time to build the domain.
    #[allow(clippy::too_many_arguments)]
    pub fn e23_trace(
        &self,
        q: &str,
        nranges: u32,
        budget: u32,
        route: &[u32],
        tail: usize,
        max_pos: usize,
        la: usize,
    ) -> serde_json::Value {
        let t0 = std::time::Instant::now();
        let (lists, _) = self.e17_lists(q);
        let ub = query::range_bounds(&lists, self.meta.docs, nranges);
        let domain = query::frozen_domain(&ub, route, budget);
        let dom_us = t0.elapsed().as_secs_f64() * 1e6;
        let rl = self.meta.docs.div_ceil(nranges.max(1));
        let nr = ub.len();
        let mut tmax: Vec<Vec<u32>> = Vec::with_capacity(lists.len());
        for (l, _) in &lists {
            let mut v = vec![0u32; nr];
            l.range_max(rl, &mut v);
            tmax.push(v);
        }
        let page = |x: usize| x / 4096;
        let term_pages =
            |l: &PostingList<'_>, lo: u32, hi: u32| -> Option<(u32, [usize; 2], [usize; 2])> {
                let (nb, a, z, b0) = l.span(lo, hi)?;
                let (dabs, tabs) = l.abs_offsets(&self.postings);
                let t = l.table_bytes(nb);
                let tstart = tabs + b0 as usize * crate::format::TABLE_ENTRY;
                Some((
                    nb,
                    [page(dabs + a), page(dabs + z.max(a + 1) - 1)],
                    [page(tstart), page(tstart + t.max(1) - 1)],
                ))
            };
        let mut tail_rows = Vec::new();
        for (pos, &r) in route.iter().enumerate().take(max_pos) {
            let r = r as usize;
            if tail_rows.len() >= tail {
                break;
            }
            if r >= nr || ub[r] == 0 || domain.contains(&r) {
                continue;
            }
            let (lo, hi) = (r as u32 * rl, ((r as u32 + 1) * rl).min(self.meta.docs));
            let mut terms = Vec::new();
            for (i, (l, w)) in lists.iter().enumerate() {
                let u = tmax[i][r] as u64 * *w as u64;
                match term_pages(l, lo, hi) {
                    Some((nb, pg, tp)) if u > 0 => terms.push(serde_json::json!({"t": i, "u": u,
                        "postings": (nb as u64 * crate::codec::BLOCK as u64).min(l.df as u64), "blocks": nb, "pages": pg, "table": tp})),
                    _ => {}
                }
            }
            tail_rows.push(serde_json::json!({"pos": pos, "r": r, "ub": ub[r], "terms": terms}));
        }
        let mut c2 = Vec::new();
        let mut dom_span = Vec::new();
        for (i, (l, _)) in lists.iter().enumerate() {
            for &r in &domain {
                let (lo, hi) = (r as u32 * rl, ((r as u32 + 1) * rl).min(self.meta.docs));
                if let Some((_, a, _, _)) = l.span(lo, hi) {
                    let (dabs, _) = l.abs_offsets(&self.postings);
                    c2.push(serde_json::json!([
                        i,
                        page(dabs + a),
                        page(dabs + a + la.max(1) - 1)
                    ]));
                }
                if let Some((nb, pg, _)) = term_pages(l, lo, hi) {
                    dom_span.push(serde_json::json!([i, r, nb, pg]));
                }
            }
        }
        let terms: Vec<serde_json::Value> = lists
            .iter()
            .map(|(l, w)| serde_json::json!({"w": w, "df": l.df, "max": l.max}))
            .collect();
        serde_json::json!({"domain": domain, "domain_us": dom_us, "terms": terms, "tail": tail_rows, "c2_heads": c2, "domain_spans": dom_span})
    }

    /// E17: the frozen routed domain of a query (first `budget` route ranges with a non-zero bound).
    pub fn e17_domain(&self, q: &str, nranges: u32, budget: u32, route: &[u32]) -> Vec<usize> {
        let (lists, _) = self.e17_lists(q);
        let ub = query::range_bounds(&lists, self.meta.docs, nranges);
        query::frozen_domain(&ub, route, budget)
    }

    /// E17's B0: exact top k over a frozen domain (the k-th floor when enabled, rerun without it if it leaves
    /// fewer than k results).
    pub fn e17_exact(
        &self,
        q: &str,
        k: usize,
        nranges: u32,
        domain: &[usize],
    ) -> (Vec<Hit>, QueryStats) {
        let mut st = QueryStats::default();
        let (lists, offs) = self.e17_lists(q);
        self.prefetch_heads(&lists, nranges, domain);
        let floor = self.floor_of(k.max(1), offs.into_iter());
        let top = query::exact_ranges(
            &lists,
            self.meta.docs,
            nranges,
            domain,
            k.max(1),
            floor,
            &mut st,
        );
        if floor > 0 && !top.is_full() {
            st.floor_fallback = true;
            let top = query::exact_ranges(
                &lists,
                self.meta.docs,
                nranges,
                domain,
                k.max(1),
                0,
                &mut st,
            );
            return (top.into_sorted(), st);
        }
        (top.into_sorted(), st)
    }

    /// E17's shallow pass: retained top k of fully scored documents and one certificate per domain range.
    pub fn e17_shallow(
        &self,
        q: &str,
        m: usize,
        k: usize,
        nranges: u32,
        domain: &[usize],
    ) -> (Vec<Hit>, Vec<(usize, query::Certificate)>, QueryStats) {
        let mut st = QueryStats::default();
        let (lists, offs) = self.e17_lists(q);
        self.prefetch_heads(&lists, nranges, domain);
        let floor = self.floor_of(m.max(1), offs.into_iter());
        let (retained, certs) = query::certified_shallow(
            &lists,
            self.meta.docs,
            nranges,
            domain,
            m.max(1),
            k.max(1),
            floor,
            &mut st,
        );
        (retained.into_sorted(), certs, st)
    }

    /// E17's repair: exact top k of the given ranges among documents scoring above `floor`.
    pub fn e17_repair(
        &self,
        q: &str,
        k: usize,
        nranges: u32,
        ranges: &[usize],
        floor: u32,
    ) -> (Vec<Hit>, QueryStats) {
        let mut st = QueryStats::default();
        let (lists, _) = self.e17_lists(q);
        let top = query::exact_ranges(
            &lists,
            self.meta.docs,
            nranges,
            ranges,
            k.max(1),
            floor,
            &mut st,
        );
        let hits = top.into_sorted();
        if hits.len() < k.max(1) {
            return (hits, st);
        }
        // tie-complete, but bounded: every document scoring at least the k-th (pruning drops equal scores once the
        // heap is full, so ties at the k-th are collected in a second pass with the k-th score as floor)
        let kth = hits[k.max(1) - 1].score;
        let all = query::exact_ranges(
            &lists,
            self.meta.docs,
            nranges,
            ranges,
            Self::E17_TIE_CAP,
            kth.saturating_sub(1).max(floor),
            &mut st,
        );
        (all.into_sorted(), st)
    }

    /// Router inputs for a query: per-range score bounds and per-range impact mass.
    pub fn range_features(&self, q: &str, nranges: u32) -> (Vec<u32>, Vec<u64>) {
        let mut lists = Vec::new();
        let mut stored = Vec::new();
        let table = self.rstats.iter().find(|t| t.ranges == nranges);
        for (t, w) in self.query_terms(q) {
            if let Some(off) = self.terms.get(&t) {
                match table.and_then(|tb| tb.get(off)) {
                    Some(e) => stored.push((e, w)),
                    None => lists.push((
                        PostingList::parse(&self.postings, off as usize, self.meta.doc_codec),
                        w,
                    )),
                }
            }
        }
        if lists.is_empty() && stored.is_empty() {
            return (Vec::new(), Vec::new());
        }
        let mut ub = query::range_bounds(&lists, self.meta.docs, nranges);
        let mut mass = query::range_mass(&lists, self.meta.docs, nranges);
        for (e, w) in stored {
            for (r, (u, m)) in ub.iter_mut().zip(mass.iter_mut()).enumerate() {
                *u += e.max(r) * w;
                *m += e.mass(r) as u64 * w as u64;
            }
        }
        (ub, mass)
    }

    /// E40 (26A): [`Index::range_features`] that also keeps, per query term (query order): its weight, its table
    /// position when the table stores it, and otherwise its decoded postings (decoded once, also used for the mass).
    #[allow(clippy::type_complexity)]
    pub fn e40_features(
        &self,
        q: &str,
        nranges: u32,
    ) -> (
        Vec<u32>,
        Vec<u64>,
        Vec<(u32, Option<usize>, Option<(Vec<u32>, Vec<u32>)>)>,
    ) {
        let mut lists = Vec::new();
        let mut stored = Vec::new();
        let mut terms = Vec::new();
        let table = self.rstats.iter().find(|t| t.ranges == nranges);
        let n = self.meta.docs;
        let rl = n.div_ceil(nranges.max(1));
        let mut mass = vec![0u64; if n == 0 { 0 } else { n.div_ceil(rl) as usize }];
        for (t, w) in self.query_terms(q) {
            if let Some(off) = self.terms.get(&t) {
                match table.and_then(|tb| tb.index_of(off).map(|i| (i, tb.get(off).unwrap()))) {
                    Some((i, e)) => {
                        stored.push((e, w));
                        terms.push((w, Some(i), None));
                    }
                    None => {
                        let l =
                            PostingList::parse(&self.postings, off as usize, self.meta.doc_codec);
                        let (d, x) = l.decode_all();
                        for (&dd, &xx) in d.iter().zip(&x) {
                            mass[(dd / rl) as usize] += (xx * w) as u64;
                        }
                        lists.push((l, w));
                        terms.push((w, None, Some((d, x))));
                    }
                }
            }
        }
        if lists.is_empty() && stored.is_empty() {
            return (Vec::new(), Vec::new(), terms);
        }
        let mut ub = query::range_bounds(&lists, n, nranges);
        for (e, w) in stored {
            for (r, (u, m)) in ub.iter_mut().zip(mass.iter_mut()).enumerate() {
                *u += e.max(r) * w;
                *m += e.mass(r) as u64 * w as u64;
            }
        }
        (ub, mass, terms)
    }

    /// E40: the list offsets of the `nranges` table, in table (ascending offset) order.
    pub fn e40_table_offsets(&self, nranges: u32) -> Option<Vec<u64>> {
        let tb = self.rstats.iter().find(|t| t.ranges == nranges)?;
        let len = tb.entry_len();
        Some(
            (0..tb.lists)
                .map(|i| {
                    let p = RangeStats::HEADER + i * len;
                    u64::from_le_bytes(tb.map[p..p + 8].try_into().unwrap())
                })
                .collect(),
        )
    }

    /// E40: a posting list at an offset.
    pub fn e40_list(&self, off: u64) -> PostingList<'_> {
        PostingList::parse(&self.postings, off as usize, self.meta.doc_codec)
    }

    /// E31 (25B): checks every stored range maximum of the `nranges` table against the direct [`query::range_bounds`]
    /// of its own list (weight 1). Returns (entries checked, mismatches, stored ranges); errors if there is no table.
    pub fn e31_verify_rstats(&self, nranges: u32) -> Result<(usize, usize, usize)> {
        let tb = self
            .rstats
            .iter()
            .find(|t| t.ranges == nranges)
            .context("no range-stats table for these ranges")?;
        let len = tb.entry_len();
        let (mut checked, mut bad) = (0usize, 0usize);
        for i in 0..tb.lists {
            let p = RangeStats::HEADER + i * len;
            let off = u64::from_le_bytes(tb.map[p..p + 8].try_into().unwrap());
            let e = RangeEntry {
                e: &tb.map[p..p + len],
                stored: tb.stored,
            };
            let l = PostingList::parse(&self.postings, off as usize, self.meta.doc_codec);
            let ub = query::range_bounds(&[(l, 1)], self.meta.docs, nranges);
            checked += 1;
            if ub.len() != tb.stored || ub.iter().enumerate().any(|(r, &u)| u != e.max(r)) {
                bad += 1;
            }
        }
        Ok((checked, bad, tb.stored))
    }

    /// E31: (stored ranges, lists) of the `nranges` table, if any.
    pub fn e31_rstats_dims(&self, nranges: u32) -> Option<(usize, usize)> {
        self.rstats
            .iter()
            .find(|t| t.ranges == nranges)
            .map(|t| (t.stored, t.lists))
    }

    /// Byte lengths of the postings, terms and docs maps (E31 generation binding).
    pub fn e31_sizes(&self) -> (usize, usize, usize) {
        (
            self.postings.len(),
            self.terms.as_fst().as_bytes().len(),
            self.docs.len(),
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

/// One `rstats-R.bin`: header `SERS`, u32 ranges R, u32 ranges stored (`ndocs.div_ceil(rl)`), u32 lists,
/// then per list with at least `min_df` postings, by ascending posting offset: u64 offset,
/// R' x u32 impact mass, R' x u8 largest block maximum (what [`query::range_mass`] and
/// [`query::range_bounds`] compute for that list alone).
pub struct RangeStats {
    map: Mmap,
    ranges: u32,
    stored: usize,
    lists: usize,
}

pub struct RangeEntry<'a> {
    e: &'a [u8],
    stored: usize,
}

impl RangeEntry<'_> {
    fn mass(&self, r: usize) -> u32 {
        let i = 8 + 4 * r;
        u32::from_le_bytes(self.e[i..i + 4].try_into().unwrap())
    }
    fn max(&self, r: usize) -> u32 {
        self.e[8 + 4 * self.stored + r] as u32
    }
}

impl RangeStats {
    const HEADER: usize = 16;

    fn entry_len(&self) -> usize {
        8 + 5 * self.stored
    }

    /// E40: the position of a list in the table (the sidecar uses the same order).
    fn index_of(&self, off: u64) -> Option<usize> {
        let (n, len) = (self.lists, self.entry_len());
        let at = |i: usize| {
            let p = Self::HEADER + i * len;
            u64::from_le_bytes(self.map[p..p + 8].try_into().unwrap())
        };
        let (mut lo, mut hi) = (0usize, n);
        while lo < hi {
            let mid = (lo + hi) / 2;
            match at(mid).cmp(&off) {
                std::cmp::Ordering::Less => lo = mid + 1,
                std::cmp::Ordering::Greater => hi = mid,
                std::cmp::Ordering::Equal => return Some(mid),
            }
        }
        None
    }

    fn get(&self, off: u64) -> Option<RangeEntry<'_>> {
        let (n, len) = (self.lists, self.entry_len());
        let at = |i: usize| {
            let p = Self::HEADER + i * len;
            u64::from_le_bytes(self.map[p..p + 8].try_into().unwrap())
        };
        let (mut lo, mut hi) = (0usize, n);
        while lo < hi {
            let mid = (lo + hi) / 2;
            match at(mid).cmp(&off) {
                std::cmp::Ordering::Less => lo = mid + 1,
                std::cmp::Ordering::Greater => hi = mid,
                std::cmp::Ordering::Equal => {
                    let p = Self::HEADER + mid * len;
                    return Some(RangeEntry {
                        e: &self.map[p..p + len],
                        stored: self.stored,
                    });
                }
            }
        }
        None
    }
}

fn read_rstats(dir: &Path) -> Result<Vec<RangeStats>> {
    let mut v = Vec::new();
    for e in fs::read_dir(dir)? {
        let name = e?.file_name().to_string_lossy().into_owned();
        if !(name.starts_with("rstats-") && name.ends_with(".bin")) {
            continue;
        }
        let map = map(&dir.join(&name))?;
        anyhow::ensure!(
            map.len() >= RangeStats::HEADER && &map[..4] == b"SERS",
            "{name} is not a range-stats file"
        );
        let u = |i: usize| u32::from_le_bytes(map[i..i + 4].try_into().unwrap()) as usize;
        let (ranges, stored, lists) = (u(4) as u32, u(8), u(12));
        anyhow::ensure!(
            map.len() == RangeStats::HEADER + lists * (8 + 5 * stored),
            "{name}: size does not match its header"
        );
        v.push(RangeStats {
            map,
            ranges,
            stored,
            lists,
        });
    }
    Ok(v)
}

/// Writes `rstats-R.bin` for the lists with at least `min_df` postings; returns how many.
pub fn write_range_stats(dir: &Path, ranges: u32, min_df: u32) -> Result<usize> {
    use fst::Streamer;
    anyhow::ensure!(ranges >= 1, "ranges must be at least 1");
    let idx = Index::open(dir)?;
    let ndocs = idx.meta.docs;
    let rl = ndocs.div_ceil(ranges);
    let stored = ndocs.div_ceil(rl) as usize;
    let mut rows: Vec<(u64, Vec<u8>)> = Vec::new();
    let mut s = idx.terms.stream();
    while let Some((_, off)) = s.next() {
        let l = PostingList::parse(&idx.postings, off as usize, idx.meta.doc_codec);
        if l.df < min_df {
            continue;
        }
        let mass = query::range_mass(&[(l, 1)], ndocs, ranges);
        let ub = query::range_bounds(&[(l, 1)], ndocs, ranges);
        let mut e = Vec::with_capacity(8 + 5 * stored);
        e.extend_from_slice(&off.to_le_bytes());
        for m in &mass {
            e.extend_from_slice(
                &u32::try_from(*m)
                    .context("range mass exceeds u32")?
                    .to_le_bytes(),
            );
        }
        for u in &ub {
            e.push(u8::try_from(*u).context("block maximum exceeds u8")?);
        }
        rows.push((off, e));
    }
    rows.sort_by_key(|r| r.0);
    let mut out = Vec::with_capacity(RangeStats::HEADER + rows.len() * (8 + 5 * stored));
    out.extend_from_slice(b"SERS");
    for x in [ranges, stored as u32, rows.len() as u32] {
        out.extend_from_slice(&x.to_le_bytes());
    }
    for (_, e) in &rows {
        out.extend_from_slice(e);
    }
    fs::write(dir.join(format!("rstats-{ranges}.bin")), out)?;
    Ok(rows.len())
}
