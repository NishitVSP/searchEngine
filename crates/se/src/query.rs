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

use crate::postings::{Cursor, END};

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
}

pub struct TopK {
    k: usize,
    heap: BinaryHeap<Reverse<(u32, Reverse<u32>)>>,
}

impl TopK {
    pub fn new(k: usize) -> Self {
        assert!(k > 0);
        Self {
            k,
            heap: BinaryHeap::with_capacity(k + 1),
        }
    }

    /// Score a new document must beat (0 until k documents are held).
    #[inline]
    pub fn threshold(&self) -> u32 {
        if self.heap.len() < self.k {
            0
        } else {
            self.heap.peek().unwrap().0 .0
        }
    }

    #[inline]
    pub fn insert(&mut self, score: u32, doc: u32) -> bool {
        let item = (score, Reverse(doc));
        if self.heap.len() < self.k {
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
    let mut top = TopK::new(k);
    if cursors.is_empty() {
        return Vec::new();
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
    let mut ne = 0usize; // lists [0, ne) are non-essential
    let mut theta = 0u32;
    let mut cur = cursors.iter().map(|c| c.doc).min().unwrap();
    while ne < n && cur != END {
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
            theta = top.threshold();
            while ne < n && ub[ne] <= theta {
                ne += 1;
            }
        }
        cur = next;
    }
    top.into_sorted()
}
