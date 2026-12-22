//! E13g query-time evidence selection (E13.md): what the judge reads of a long page.
//!
//! The page's first 64 WordPieces, then ".", then the span of at most 127 later WordPieces (within the stored first
//! 240) that best matches the query's terms, when it beats the text W192 would show there by a margin; otherwise the
//! first 192 WordPieces. A port of `lead_plus_evidence` in python/e13.py: same windows, scores and tie-breaking.
//!
//! Speed: words are analyzed once and cached as interned stem ids (a single-piece word by its vocabulary id), so a
//! request costs array lookups, not stemming; query terms are matched by a scan of the query's few stem ids.
use hashbrown::HashMap;

use crate::analysis::Analyzer;

/// A query's analyzed terms and BM25 IDF, in the order given (the first copy of a repeated term counts).
pub struct Query {
    ids: Vec<u32>,
    idf: Vec<f64>,
    total: f64,
}

pub struct Selector {
    pub lead: usize,
    pub span: usize,
    pub stride: usize,
    pub margin: f64,
    sep: u16,
    analyzer: Analyzer,
    vocab: Vec<String>,
    cont: Vec<bool>,
    stem_ids: HashMap<String, u32>,
    piece: Vec<Option<Box<[u32]>>>,
    words: HashMap<String, Box<[u32]>>,
    // per-page scratch
    word: String,
    flat: Vec<u16>,
    starts: Vec<u32>,
    tf: Vec<u32>,
    order: Vec<u16>,
    seen: Vec<bool>,
    sorder: Vec<u16>,
}

const STEMS_MAX: usize = 1 << 22;
const WORDS_MAX: usize = 1 << 20;

fn intern(stem_ids: &mut HashMap<String, u32>, t: &str) -> u32 {
    if let Some(&i) = stem_ids.get(t) {
        return i;
    }
    let i = stem_ids.len() as u32;
    stem_ids.insert(t.to_owned(), i);
    i
}

impl Selector {
    /// `vocab`: the tokenizer's WordPiece strings by id; `sep`: the separator token's id.
    pub fn new(vocab: Vec<String>, sep: u16) -> Self {
        let cont = vocab.iter().map(|p| p.starts_with("##")).collect();
        let n = vocab.len();
        Self {
            lead: 64,
            span: 127,
            stride: 32,
            margin: 0.05,
            sep,
            analyzer: Analyzer::english(),
            vocab,
            cont,
            stem_ids: HashMap::new(),
            piece: vec![None; n],
            words: HashMap::new(),
            word: String::new(),
            flat: Vec::new(),
            starts: Vec::new(),
            tf: Vec::new(),
            order: Vec::new(),
            seen: Vec::new(),
            sorder: Vec::new(),
        }
    }

    /// Prepares a query; call once per request (the caches are bounded between requests).
    pub fn query(&mut self, terms: &[(String, f64)]) -> Query {
        if self.stem_ids.len() > STEMS_MAX || self.words.len() > WORDS_MAX {
            self.stem_ids.clear();
            self.words.clear();
            self.piece.iter_mut().for_each(|p| *p = None);
        }
        let (mut ids, mut idf, mut total) = (Vec::new(), Vec::new(), 0.0);
        for (t, w) in terms {
            let i = intern(&mut self.stem_ids, t);
            if !ids.contains(&i) {
                ids.push(i);
                idf.push(*w);
                total += *w;
            }
        }
        let k = ids.len();
        self.tf.resize(k, 0);
        self.seen.resize(k, false);
        Query { ids, idf, total }
    }

    /// Per WordPiece position, the query terms its word yields (the word's first piece holds them).
    fn positions(&mut self, q: &Query, ids: &[u16]) {
        self.flat.clear();
        self.starts.clear();
        let mut i = 0;
        while i < ids.len() {
            let mut j = i + 1;
            while j < ids.len() && self.cont[ids[j] as usize] {
                j += 1;
            }
            self.starts.push(self.flat.len() as u32);
            let stems: &[u32] = if j == i + 1 {
                let v = ids[i] as usize;
                if self.piece[v].is_none() {
                    let mut s = Vec::new();
                    let stem_ids = &mut self.stem_ids;
                    self.analyzer
                        .terms(&self.vocab[v], |t| s.push(intern(stem_ids, t)));
                    self.piece[v] = Some(s.into_boxed_slice());
                }
                self.piece[v].as_deref().unwrap()
            } else {
                self.word.clear();
                self.word.push_str(&self.vocab[ids[i] as usize]);
                for &x in &ids[i + 1..j] {
                    self.word.push_str(&self.vocab[x as usize][2..]);
                }
                if !self.words.contains_key(self.word.as_str()) {
                    let mut s = Vec::new();
                    let stem_ids = &mut self.stem_ids;
                    self.analyzer
                        .terms(&self.word, |t| s.push(intern(stem_ids, t)));
                    self.words.insert(self.word.clone(), s.into_boxed_slice());
                }
                &self.words[self.word.as_str()]
            };
            for &s in stems {
                if let Some(k) = q.ids.iter().position(|&x| x == s) {
                    self.flat.push(k as u16);
                }
            }
            for _ in i + 1..j {
                self.starts.push(self.flat.len() as u32);
            }
            i = j;
        }
        self.starts.push(self.flat.len() as u32);
    }

    /// S = 0.60 coverage + 0.25 frequency + 0.15 proximity, each over the query's total IDF (python/e13.window_score).
    fn score(&mut self, q: &Query, a: usize, b: usize) -> f64 {
        self.tf.iter_mut().for_each(|x| *x = 0);
        self.order.clear();
        for i in a..b {
            for j in self.starts[i]..self.starts[i + 1] {
                let k = self.flat[j as usize] as usize;
                if self.tf[k] == 0 {
                    self.order.push(k as u16);
                }
                self.tf[k] += 1;
            }
        }
        // summed in first-appearance order, as the Python dict
        let (mut cov, mut freq) = (0.0, 0.0);
        for &k in &self.order {
            let k = k as usize;
            cov += q.idf[k];
            freq += q.idf[k] * (self.tf[k].min(3) as f64) / 3.0;
        }
        let mut prox = 0.0f64;
        let hi = b.saturating_sub(31).max(a + 1);
        let mut c = a;
        while c < hi {
            self.sorder.clear();
            for i in c..(c + 32).min(b) {
                for j in self.starts[i]..self.starts[i + 1] {
                    let k = self.flat[j as usize] as usize;
                    if !self.seen[k] {
                        self.seen[k] = true;
                        self.sorder.push(k as u16);
                    }
                }
            }
            let mut s = 0.0;
            for &k in &self.sorder {
                s += q.idf[k as usize];
                self.seen[k as usize] = false;
            }
            prox = prox.max(s);
            c += 8;
        }
        (0.60 * cov + 0.25 * freq + 0.15 * prox) / q.total
    }

    fn snap(&self, ids: &[u16], mut a: usize, mut b: usize) -> (usize, usize) {
        while a < b && self.cont[ids[a] as usize] {
            a += 1;
        }
        while b < ids.len() && b > a && self.cont[ids[b] as usize] {
            b -= 1;
        }
        (a, b)
    }

    /// The judge's document tokens for a page (`ids`: its stored first tokens) and whether they differ from the
    /// first 192 tokens.
    pub fn select(&mut self, q: &Query, ids: &[u16]) -> (Vec<u16>, bool) {
        let budget = self.lead + 1 + self.span;
        if q.ids.is_empty() || q.total <= 0.0 || ids.len() <= budget {
            return (ids[..ids.len().min(budget)].to_vec(), false);
        }
        self.positions(q, ids);
        let (lead, span, n) = (self.lead, self.span, ids.len());
        let base = self.score(q, lead, (lead + span).min(n));
        let (mut best, mut best_ab) = (base, None);
        let mut starts = Vec::new();
        if n <= lead + span {
            starts.push(lead);
        } else {
            starts.extend((lead..=n - span).step_by(self.stride));
            if *starts.last().unwrap() != n - span {
                starts.push(n - span);
            }
        }
        for s in starts {
            let (a, b) = self.snap(ids, s, (s + span).min(n));
            if a < lead {
                continue;
            }
            let sc = self.score(q, a, b);
            if sc > best + 1e-12 {
                best = sc;
                best_ab = Some((a, b));
            }
        }
        match best_ab {
            Some((a, b)) if best - base >= self.margin && a > lead => {
                let mut out = ids[..lead].to_vec();
                out.push(self.sep);
                out.extend_from_slice(&ids[a..b]);
                (out, true)
            }
            _ => (ids[..budget].to_vec(), false),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn selects_matching_span_and_keeps_short_pages() {
        // vocabulary: filler words, two query words, a split word "data" + "##base", and "."
        let mut vocab: Vec<String> = (0..50).map(|i| format!("filler{i}")).collect();
        vocab.extend(["tiger", "habitat", "data", "##base", "."].map(String::from));
        let (tiger, habitat, sep) = (50u16, 51u16, 54u16);
        let mut sel = Selector::new(vocab, sep);
        let q = sel.query(&[
            ("tiger".into(), 2.0),
            ("habitat".into(), 1.5),
            ("tiger".into(), 9.0),
        ]);
        // short page: unchanged
        let short: Vec<u16> = (0..150).map(|i| (i % 50) as u16).collect();
        assert_eq!(sel.select(&q, &short), (short.clone(), false));
        // long page with the query words only late: lead + "." + a span holding them
        let mut long: Vec<u16> = (0..240).map(|i| (i % 50) as u16).collect();
        long[52] = 52;
        long[53] = 53; // a split word inside the lead
        for i in [215, 220, 225] {
            long[i] = tiger;
        }
        long[230] = habitat;
        let (out, changed) = sel.select(&q, &long);
        assert!(changed);
        assert_eq!(&out[..64], &long[..64]);
        assert_eq!(out[64], sep);
        assert!(out.len() <= 192 && out[65..].contains(&tiger) && out[65..].contains(&habitat));
        // no query term anywhere: first 192
        let none: Vec<u16> = (0..240).map(|i| (i % 50) as u16).collect();
        assert_eq!(sel.select(&q, &none), (none[..192].to_vec(), false));
    }
}
