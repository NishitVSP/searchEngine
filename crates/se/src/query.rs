//! Top-k disjunctive query evaluation over quantized impacts.
//!
//! - [`exhaustive`]: document-at-a-time OR; scores every candidate. The reference.
//! - [`maxscore`]: MaxScore (Turtle and Flood 1995). Lists sorted by upper bound; once the
//!   top-k threshold exceeds the sum of the smallest bounds, those lists stop generating
//!   candidates and are only probed. With `block_max`, per-block maxima (Ding and Suel 2011)
//!   tighten the bound before probing: block-max MaxScore.
//!
//! Both are exact: they return the same scores as [`exhaustive`]. Ties go to the lower doc id.

use std::cmp::Reverse;
use std::collections::BinaryHeap;

use crate::postings::{Cursor, PostingList, END};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Hit {
    pub doc: u32,
    pub score: u32,
}

#[derive(Clone, Copy, Debug, Default)]
pub struct QueryStats {
    /// Query terms found in the index.
    pub terms: usize,
    /// Total postings in their lists.
    pub postings: u64,
    /// Candidate documents scored.
    pub evaluated: u64,
    /// Doc-id ranges visited (anytime ranking).
    pub ranges: u32,
    /// Whether the work budget stopped the query before it was safe to stop.
    pub budget_hit: bool,
    /// Whether a starting threshold left fewer than k results, so the query ran again without it.
    pub floor_fallback: bool,
}

pub struct TopK {
    k: usize,
    heap: BinaryHeap<Reverse<(u32, Reverse<u32>)>>,
    /// Documents must score above this to enter (a known lower bound on the k-th score, minus one).
    floor: u32,
}

impl TopK {
    pub fn new(k: usize) -> Self {
        Self::with_floor(k, 0)
    }

    /// A top-k that admits only scores above `floor`. If `floor` is below the true k-th score,
    /// the result is exactly the unfloored one, and pruning can start from `floor` at once.
    pub fn with_floor(k: usize, floor: u32) -> Self {
        assert!(k > 0);
        Self {
            k,
            heap: BinaryHeap::with_capacity(k + 1),
            floor,
        }
    }

    /// Whether k documents are held.
    pub fn is_full(&self) -> bool {
        self.heap.len() >= self.k
    }

    /// Score a new document must beat (the floor until k documents are held).
    #[inline]
    pub fn threshold(&self) -> u32 {
        if self.heap.len() < self.k {
            self.floor
        } else {
            self.heap.peek().unwrap().0 .0
        }
    }

    /// Tie-safe pruning threshold for candidates with doc id >= `lo` (directive 24 Dec §5.2). The heap's key is
    /// (score, lowest doc id), so once full, a candidate scoring exactly the k-th score still enters when its id is
    /// below the held minimum's: equality must then be kept (threshold - 1). Not full: the floor.
    #[inline]
    pub fn tie_threshold(&self, lo: u32) -> u32 {
        if self.heap.len() < self.k {
            self.floor
        } else {
            let (s, Reverse(d)) = self.heap.peek().unwrap().0;
            if d > lo {
                s.saturating_sub(1)
            } else {
                s
            }
        }
    }

    #[inline]
    pub fn insert(&mut self, score: u32, doc: u32) -> bool {
        let item = (score, Reverse(doc));
        if score <= self.floor {
            false
        } else if self.heap.len() < self.k {
            self.heap.push(Reverse(item));
            true
        } else if item > self.heap.peek().unwrap().0 {
            self.heap.pop();
            self.heap.push(Reverse(item));
            true
        } else {
            false
        }
    }

    pub fn into_sorted(self) -> Vec<Hit> {
        let mut v: Vec<Hit> = self
            .heap
            .into_iter()
            .map(|Reverse((score, Reverse(doc)))| Hit { doc, score })
            .collect();
        v.sort_by(|a, b| b.score.cmp(&a.score).then(a.doc.cmp(&b.doc)));
        v
    }
}

pub fn exhaustive(cursors: &mut [Cursor], k: usize, st: &mut QueryStats) -> Vec<Hit> {
    let mut top = TopK::new(k);
    loop {
        let cur = cursors.iter().map(|c| c.doc).min().unwrap_or(END);
        if cur == END {
            break;
        }
        let mut score = 0;
        for c in cursors.iter_mut() {
            if c.doc == cur {
                score += c.score();
                c.next();
            }
        }
        st.evaluated += 1;
        top.insert(score, cur);
    }
    top.into_sorted()
}

pub fn maxscore(
    cursors: &mut [Cursor],
    k: usize,
    block_max: bool,
    st: &mut QueryStats,
) -> Vec<Hit> {
    maxscore_floor(cursors, k, block_max, 0, st).expect("no floor")
}

/// MaxScore starting from a threshold `floor` (see [`TopK::with_floor`]). None if fewer than k
/// documents score above it: the caller then runs again without it.
pub fn maxscore_floor(
    cursors: &mut [Cursor],
    k: usize,
    block_max: bool,
    floor: u32,
    st: &mut QueryStats,
) -> Option<Vec<Hit>> {
    let mut top = TopK::with_floor(k, floor);
    maxscore_into(cursors, &mut top, END, block_max, st);
    if floor > 0 && !top.is_full() {
        st.floor_fallback = true;
        return None;
    }
    Some(top.into_sorted())
}

/// MaxScore over the docs below `hi` (cursors already positioned at the range start), adding to
/// an existing top-k.
pub fn maxscore_into(
    cursors: &mut [Cursor],
    top: &mut TopK,
    hi: u32,
    block_max: bool,
    st: &mut QueryStats,
) {
    maxscore_into_ties(cursors, top, hi, block_max, false, st)
}

/// [`maxscore_into`]; with `tie_safe`, every early stop keeps candidates scoring exactly the k-th score while they
/// can still win the tie by a lower doc id (E17's B0 and repairs: results then follow the global key exactly).
pub fn maxscore_into_ties(
    cursors: &mut [Cursor],
    top: &mut TopK,
    hi: u32,
    block_max: bool,
    tie_safe: bool,
    st: &mut QueryStats,
) {
    if cursors.is_empty() {
        return;
    }
    let thr = |top: &TopK, lo: u32| {
        if tie_safe {
            top.tie_threshold(lo)
        } else {
            top.threshold()
        }
    };
    cursors.sort_by_key(|c| c.max_score());
    let n = cursors.len();
    let mut ub = Vec::with_capacity(n);
    let mut acc = 0u32;
    for c in cursors.iter() {
        acc += c.max_score();
        ub.push(acc);
    }
    let mut bm = vec![0u32; n];
    let start = cursors.iter().map(|c| c.doc).min().unwrap_or(END);
    let mut theta = thr(top, start);
    let mut ne = 0usize; // lists [0, ne) are non-essential
    while ne < n && ub[ne] <= theta {
        ne += 1;
    }
    let mut cur = cursors[ne.min(n - 1)..]
        .iter()
        .map(|c| c.doc)
        .min()
        .unwrap_or(END);
    while ne < n && cur < hi {
        let mut score = 0u32;
        let mut next = END;
        for c in cursors[ne..].iter_mut() {
            if c.doc == cur {
                score += c.score();
                c.next();
            }
            if c.doc < next {
                next = c.doc;
            }
        }
        st.evaluated += 1;
        if ne > 0 {
            let mut bound = score + ub[ne - 1];
            if block_max && bound > theta {
                bound = score;
                for i in 0..ne {
                    bm[i] = cursors[i].block_max_geq(cur) * cursors[i].weight;
                    bound += bm[i];
                }
            }
            for i in (0..ne).rev() {
                if bound <= theta {
                    break;
                }
                let part = if block_max {
                    bm[i]
                } else {
                    cursors[i].max_score()
                };
                let c = &mut cursors[i];
                c.next_geq(cur);
                bound -= part;
                if c.doc == cur {
                    let s = c.score();
                    score += s;
                    bound += s;
                }
            }
        }
        if top.insert(score, cur) {
            theta = thr(top, cur);
            while ne < n && ub[ne] <= theta {
                ne += 1;
            }
        }
        cur = next;
    }
}

/// Anytime ranking over doc-id ranges (Mackenzie, Petri and Moffat, TOIS 2021; B08). The shard
/// is cut into `nranges` equal ranges of doc ids; after graph bisection these are topical
/// clusters. Each range gets an upper bound from per-range maxima of the query's lists, and
/// ranges are visited from the highest bound down. Stops when the next bound cannot beat the
/// current k-th score (safe: same scores as exhaustive) or after `budget` ranges (0: no
/// budget), which caps the work per query.
pub fn anytime(
    lists: &[(PostingList<'_>, u32)],
    ndocs: u32,
    nranges: u32,
    budget: u32,
    k: usize,
    st: &mut QueryStats,
) -> Vec<Hit> {
    anytime_ordered(lists, ndocs, nranges, budget, k, None, st)
}

/// Per-range upper bounds of a query (sum over its lists of weight x range maximum).
pub fn range_bounds(lists: &[(PostingList<'_>, u32)], ndocs: u32, nranges: u32) -> Vec<u32> {
    let rl = ndocs.div_ceil(nranges.max(1));
    let nr = ndocs.div_ceil(rl) as usize;
    let mut ub = vec![0u32; nr];
    let mut tmp = vec![0u32; nr];
    for (l, w) in lists {
        tmp.fill(0);
        l.range_max(rl, &mut tmp);
        for (u, t) in ub.iter_mut().zip(&tmp) {
            *u += t * w;
        }
    }
    ub
}

/// Per-range impact mass of a query: sum over its lists of weight x impacts of the postings in
/// each range (what a statistical router such as ReDDE or CORI estimates from term statistics).
pub fn range_mass(lists: &[(PostingList<'_>, u32)], ndocs: u32, nranges: u32) -> Vec<u64> {
    let rl = ndocs.div_ceil(nranges.max(1));
    let nr = ndocs.div_ceil(rl) as usize;
    let mut mass = vec![0u64; nr];
    for (l, w) in lists {
        let (docs, imps) = l.decode_all();
        for (d, q) in docs.into_iter().zip(imps) {
            mass[(d / rl) as usize] += (q * w) as u64;
        }
    }
    mass
}

/// [`anytime`] with an optional visiting order from a router. With an order, ranges whose bound
/// cannot beat the current k-th score are skipped (not counted against the budget) instead of
/// ending the query, since a router's order is not sorted by bound.
pub fn anytime_ordered(
    lists: &[(PostingList<'_>, u32)],
    ndocs: u32,
    nranges: u32,
    budget: u32,
    k: usize,
    route: Option<&[u32]>,
    st: &mut QueryStats,
) -> Vec<Hit> {
    anytime_floor(lists, ndocs, nranges, budget, k, route, 0, st)
}

/// [`anytime_ordered`] starting from a threshold `floor`; if the ranges visited leave fewer than
/// k documents above it, runs again without it, so the result is the same as without a floor.
#[allow(clippy::too_many_arguments)]
pub fn anytime_floor(
    lists: &[(PostingList<'_>, u32)],
    ndocs: u32,
    nranges: u32,
    budget: u32,
    k: usize,
    route: Option<&[u32]>,
    floor: u32,
    st: &mut QueryStats,
) -> Vec<Hit> {
    let top = anytime_into(lists, ndocs, nranges, budget, k, route, floor, st);
    if floor > 0 && !top.is_full() {
        st.floor_fallback = true;
        st.budget_hit = false;
        return anytime_into(lists, ndocs, nranges, budget, k, route, 0, st).into_sorted();
    }
    top.into_sorted()
}

#[allow(clippy::too_many_arguments)]
fn anytime_into(
    lists: &[(PostingList<'_>, u32)],
    ndocs: u32,
    nranges: u32,
    budget: u32,
    k: usize,
    route: Option<&[u32]>,
    floor: u32,
    st: &mut QueryStats,
) -> TopK {
    let mut top = TopK::with_floor(k, floor);
    if lists.is_empty() || ndocs == 0 {
        return top;
    }
    let rl = ndocs.div_ceil(nranges.max(1));
    let ub = range_bounds(lists, ndocs, nranges);
    let nr = ub.len();
    let order: Vec<usize> = match route {
        Some(o) => o
            .iter()
            .map(|&r| r as usize)
            .filter(|&r| r < nr && ub[r] > 0)
            .collect(),
        None => {
            let mut o: Vec<usize> = (0..nr).filter(|&r| ub[r] > 0).collect();
            o.sort_by_key(|&r| (std::cmp::Reverse(ub[r]), r));
            o
        }
    };
    let mut visited = 0u32;
    for &r in &order {
        if budget > 0 && visited >= budget {
            st.budget_hit = true;
            break;
        }
        if ub[r] <= top.threshold() {
            if route.is_some() {
                continue;
            }
            break;
        }
        visited += 1;
        st.ranges += 1;
        let lo = r as u32 * rl;
        let hi = (lo + rl).min(ndocs);
        let mut cursors: Vec<Cursor> = lists
            .iter()
            .map(|(l, w)| {
                let mut c = Cursor::new(*l, *w);
                c.next_geq(lo);
                c
            })
            .collect();
        maxscore_into(&mut cursors, &mut top, hi, true, st);
    }
    top
}

// ---------------------------------------------------------------- E17: certified shallow search (E17.md)

/// What a shallow pass may have left out of one range: `None` when nothing was omitted, `Some(u)` when every
/// omitted document of the range scores at most `u` (impact units of this index).
pub type Certificate = Option<u32>;

/// The frozen routed domain: the first `budget` ranges in `route` order that have a non-zero bound. Unlike
/// [`anytime_ordered`], a range skipped as non-competitive still counts, so the domain does not depend on k.
pub fn frozen_domain(ub: &[u32], route: &[u32], budget: u32) -> Vec<usize> {
    route
        .iter()
        .map(|&r| r as usize)
        .filter(|&r| r < ub.len() && ub[r] > 0)
        .take(if budget == 0 {
            usize::MAX
        } else {
            budget as usize
        })
        .collect()
}

fn range_cursors<'a>(lists: &[(PostingList<'a>, u32)], lo: u32, hi: u32) -> Vec<Cursor<'a>> {
    range_cursors_at(lists, lo, hi, None)
}

/// E68 Ld: the initially nonessential stable prefix at `theta` (the same stable ascending sort and prefix sums as
/// `maxscore_cert_into`), as a per-list flag.
pub(crate) fn nonessential_prefix(lists: &[(PostingList<'_>, u32)], theta: u32) -> Vec<bool> {
    let mut order: Vec<usize> = (0..lists.len()).collect();
    order.sort_by_key(|&i| lists[i].0.max * lists[i].1);
    let mut flag = vec![false; lists.len()];
    let mut acc = 0u32;
    for &i in &order {
        acc += lists[i].0.max * lists[i].1;
        if acc > theta {
            break;
        }
        flag[i] = true;
    }
    flag
}

fn range_cursors_at<'a>(
    lists: &[(PostingList<'a>, u32)],
    lo: u32,
    hi: u32,
    theta: Option<u32>,
) -> Vec<Cursor<'a>> {
    if let (true, Some(th)) = (crate::e65::mode().lazy(), theta) {
        // 28E E68 Ld: streams nonessential at this range's entry start metadata-only; the rest exactly as D
        static HEADS: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        let heads = *HEADS.get_or_init(crate::index::Index::heads_on);
        let lazy = nonessential_prefix(lists, th);
        return lists
            .iter()
            .zip(lazy)
            .map(|((l, w), z)| {
                if z {
                    if let Some(c) = Cursor::deferred(*l, *w, lo, hi) {
                        return c;
                    }
                }
                Cursor::new_at(*l, *w, lo, hi, heads)
            })
            .collect();
    }
    if crate::e65::mode().ranged() {
        // 28D E65 D/F: start at the first possible block (identical cursor state)
        static HEADS: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        let heads = *HEADS.get_or_init(crate::index::Index::heads_on);
        return lists
            .iter()
            .map(|(l, w)| Cursor::new_at(*l, *w, lo, hi, heads))
            .collect();
    }
    lists
        .iter()
        .map(|(l, w)| {
            let mut c = Cursor::new(*l, *w);
            c.next_geq(lo);
            c
        })
        .collect()
}

/// Exact top-k over the given ranges, admitting only scores above `floor` (B0 with a frozen domain, and E17's
/// repair with the global threshold as floor). No fallback: with a floor, fewer than k results is the answer.
pub fn exact_ranges(
    lists: &[(PostingList<'_>, u32)],
    ndocs: u32,
    nranges: u32,
    ranges: &[usize],
    k: usize,
    floor: u32,
    st: &mut QueryStats,
) -> TopK {
    let mut top = TopK::with_floor(k, floor);
    if lists.is_empty() || ndocs == 0 {
        return top;
    }
    let rl = ndocs.div_ceil(nranges.max(1));
    let ub = range_bounds(lists, ndocs, nranges);
    for &r in ranges {
        // tie-safe: a range whose bound equals the k-th score is kept while its first doc id can win the tie
        if r >= ub.len() || ub[r] <= top.tie_threshold(r as u32 * rl) {
            continue;
        }
        st.ranges += 1;
        let lo = r as u32 * rl;
        let mut cursors = range_cursors(lists, lo, (lo + rl).min(ndocs));
        maxscore_into_ties(&mut cursors, &mut top, (lo + rl).min(ndocs), true, true, st);
    }
    top
}

/// E17's shallow pass over a frozen domain: block-max MaxScore pruned by a heap of `m` (started at `floor`, a valid
/// lower bound of the shard's m-th score or 0), while every fully scored document is also offered to a retained heap
/// of `k`. Returns the retained heap and one certificate per domain range: a range skipped whole gets its bound; a
/// visited range gets the pruning threshold at its end (monotone, so it bounds every earlier omission in it, floor
/// included), or `None` if the threshold was still 0 (nothing could be pruned).
#[allow(clippy::too_many_arguments)]
pub fn certified_shallow(
    lists: &[(PostingList<'_>, u32)],
    ndocs: u32,
    nranges: u32,
    domain: &[usize],
    m: usize,
    k: usize,
    floor: u32,
    st: &mut QueryStats,
) -> (TopK, Vec<(usize, Certificate)>) {
    if lists.is_empty() || ndocs == 0 {
        return (TopK::new(k), domain.iter().map(|&r| (r, None)).collect());
    }
    let ub = range_bounds(lists, ndocs, nranges);
    certified_shallow_with_bounds(lists, ndocs, nranges, domain, m, k, floor, st, &ub)
}

/// E31 (25B): [`certified_shallow`] with the per-range bounds supplied by the caller (the direct [`range_bounds`]
/// shared with the domain, or the router's verified stored maxima). `ub` must equal `range_bounds(lists, ..)`; the
/// thresholds, heap order, ties, floor and certificate semantics are those of [`certified_shallow`].
#[allow(clippy::too_many_arguments)]
pub fn certified_shallow_with_bounds(
    lists: &[(PostingList<'_>, u32)],
    ndocs: u32,
    nranges: u32,
    domain: &[usize],
    m: usize,
    k: usize,
    floor: u32,
    st: &mut QueryStats,
    ub: &[u32],
) -> (TopK, Vec<(usize, Certificate)>) {
    let mut shallow = TopK::with_floor(m, floor);
    let mut retained = TopK::new(k);
    let mut certs = Vec::with_capacity(domain.len());
    if lists.is_empty() || ndocs == 0 {
        return (retained, domain.iter().map(|&r| (r, None)).collect());
    }
    let rl = ndocs.div_ceil(nranges.max(1));
    for &r in domain {
        if r >= ub.len() {
            continue;
        }
        if ub[r] <= shallow.threshold() {
            certs.push((r, Some(ub[r])));
            continue;
        }
        st.ranges += 1;
        let lo = r as u32 * rl;
        let mut cursors =
            range_cursors_at(lists, lo, (lo + rl).min(ndocs), Some(shallow.threshold()));
        maxscore_cert_into(
            &mut cursors,
            &mut shallow,
            &mut retained,
            (lo + rl).min(ndocs),
            st,
        );
        let t = shallow.threshold();
        certs.push((r, if t == 0 { None } else { Some(t) }));
    }
    (retained, certs)
}

/// [`maxscore_into`] (block-max) with a second, retained heap that receives every fully scored document.
fn maxscore_cert_into(
    cursors: &mut [Cursor],
    top: &mut TopK,
    retained: &mut TopK,
    hi: u32,
    st: &mut QueryStats,
) {
    if cursors.is_empty() {
        return;
    }
    cursors.sort_by_key(|c| c.max_score());
    let n = cursors.len();
    let mut ub = Vec::with_capacity(n);
    let mut acc = 0u32;
    for c in cursors.iter() {
        acc += c.max_score();
        ub.push(acc);
    }
    let mut bm = vec![0u32; n];
    let mut theta = top.threshold();
    let mut ne = 0usize;
    while ne < n && ub[ne] <= theta {
        ne += 1;
    }
    // 28E E68 pilot (untimed trace only): which initially nonessential multi-block cursors a completion probe reaches
    let trace = crate::e65::tracing();
    let ne0 = ne;
    let mut probed = if trace { vec![false; n] } else { Vec::new() };
    let mut cur = cursors[ne.min(n - 1)..]
        .iter()
        .map(|c| c.doc)
        .min()
        .unwrap_or(END);
    while ne < n && cur < hi {
        let mut score = 0u32;
        let mut next = END;
        for c in cursors[ne..].iter_mut() {
            if c.doc == cur {
                score += c.score();
                c.next();
            }
            if c.doc < next {
                next = c.doc;
            }
        }
        st.evaluated += 1;
        let mut complete = true;
        if ne > 0 {
            let mut bound = score + ub[ne - 1];
            if bound > theta {
                bound = score;
                for i in 0..ne {
                    bm[i] = cursors[i].block_max_geq(cur) * cursors[i].weight;
                    bound += bm[i];
                }
            }
            let mut i = ne;
            while i > 0 {
                if bound <= theta {
                    complete = false; // lists [0, i) were not probed: the score is partial
                    break;
                }
                i -= 1;
                if trace {
                    probed[i] = true;
                }
                let c = &mut cursors[i];
                c.next_geq(cur);
                bound -= bm[i];
                if c.doc == cur {
                    let s = c.score();
                    score += s;
                    bound += s;
                }
            }
        }
        if complete {
            retained.insert(score, cur);
        }
        if top.insert(score, cur) {
            theta = top.threshold();
            while ne < n && ub[ne] <= theta {
                ne += 1;
            }
        }
        cur = next;
    }
    if trace {
        let multi: Vec<bool> = cursors.iter().map(|c| c.is_multi()).collect();
        crate::e65::e68_range(&multi, ne0, &probed);
    }
}
