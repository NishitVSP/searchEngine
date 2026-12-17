//! Text analysis shared by the indexer and the query path.
//!
//! Tokens are maximal runs of alphanumeric characters, lowercased. An apostrophe inside a word
//! is dropped ("don't" -> "dont") and a trailing possessive "'s" is removed ("google's" ->
//! "google"). Tokens longer than [`MAX_TOKEN_BYTES`] are skipped. Terms are tokens minus
//! Lucene's English stopwords (Anserini's default), stemmed with Snowball English (Porter2,
//! PISA's default).

use rust_stemmers::{Algorithm, Stemmer};

pub const MAX_TOKEN_BYTES: usize = 64;

/// Lucene's English stopword set.
pub fn is_stopword(t: &str) -> bool {
    matches!(
        t,
        "a" | "an"
            | "and"
            | "are"
            | "as"
            | "at"
            | "be"
            | "but"
            | "by"
            | "for"
            | "if"
            | "in"
            | "into"
            | "is"
            | "it"
            | "no"
            | "not"
            | "of"
            | "on"
            | "or"
            | "such"
            | "that"
            | "the"
            | "their"
            | "then"
            | "there"
            | "these"
            | "they"
            | "this"
            | "to"
            | "was"
            | "will"
            | "with"
    )
}

/// Calls `f(token, start, end)` for each token, with byte offsets into `text`.
pub fn tokens(text: &str, mut f: impl FnMut(&str, usize, usize)) {
    let mut buf = String::with_capacity(32);
    let mut start = 0usize;
    let mut in_tok = false;
    let mut it = text.char_indices().peekable();
    while let Some((i, c)) = it.next() {
        if c.is_alphanumeric() {
            if !in_tok {
                in_tok = true;
                start = i;
                buf.clear();
            }
            if c.is_ascii() {
                buf.push(c.to_ascii_lowercase());
            } else {
                buf.extend(c.to_lowercase());
            }
            continue;
        }
        if !in_tok {
            continue;
        }
        if c == '\'' || c == '\u{2019}' {
            if let Some(&(_, n)) = it.peek() {
                if n.is_alphanumeric() {
                    if n == 's' || n == 'S' {
                        let mut look = it.clone();
                        look.next();
                        if look.peek().is_none_or(|&(_, c2)| !c2.is_alphanumeric()) {
                            // possessive: emit the word, skip the "s"
                            if buf.len() <= MAX_TOKEN_BYTES {
                                f(&buf, start, i);
                            }
                            in_tok = false;
                            it.next();
                            continue;
                        }
                    }
                    // apostrophe inside a word: drop it and keep going
                    continue;
                }
            }
        }
        if buf.len() <= MAX_TOKEN_BYTES {
            f(&buf, start, i);
        }
        in_tok = false;
    }
    if in_tok && buf.len() <= MAX_TOKEN_BYTES {
        f(&buf, start, text.len());
    }
}

pub struct Analyzer {
    stemmer: Stemmer,
    stem: bool,
    stop: bool,
}

impl Default for Analyzer {
    fn default() -> Self {
        Self::english()
    }
}

impl Analyzer {
    pub fn english() -> Self {
        Self::new(true, true)
    }

    pub fn new(stem: bool, stop: bool) -> Self {
        Self {
            stemmer: Stemmer::create(Algorithm::English),
            stem,
            stop,
        }
    }

    /// Calls `f(term, start, end)` for each indexable term.
    pub fn terms_with_spans(&self, text: &str, mut f: impl FnMut(&str, usize, usize)) {
        tokens(text, |t, s, e| {
            if self.stop && is_stopword(t) {
                return;
            }
            if self.stem {
                f(&self.stemmer.stem(t), s, e)
            } else {
                f(t, s, e)
            }
        });
    }

    pub fn terms(&self, text: &str, mut f: impl FnMut(&str)) {
        self.terms_with_spans(text, |t, _, _| f(t));
    }

    pub fn term_list(&self, text: &str) -> Vec<String> {
        let mut v = Vec::new();
        self.terms(text, |t| v.push(t.to_owned()));
        v
    }

    /// Like [`Analyzer::terms`], with a token -> stem cache (stemming dominates indexing time;
    /// most tokens repeat). The cache is cleared when it passes `CACHE_MAX` entries.
    pub fn terms_cached(&self, text: &str, cache: &mut StemCache, mut f: impl FnMut(&str)) {
        tokens(text, |t, _, _| {
            if self.stop && is_stopword(t) {
                return;
            }
            if !self.stem {
                return f(t);
            }
            if let Some(s) = cache.get(t) {
                return f(s);
            }
            if cache.len() >= CACHE_MAX {
                cache.clear();
            }
            let s = self.stemmer.stem(t).into_owned();
            f(&s);
            cache.insert(t.to_owned(), s);
        });
    }
}

pub type StemCache = hashbrown::HashMap<String, String>;
const CACHE_MAX: usize = 1 << 20;

/// URL text worth indexing: drop the scheme and a leading "www.".
pub fn url_text(url: &str) -> &str {
    let s = url.split_once("://").map_or(url, |(_, rest)| rest);
    s.strip_prefix("www.").unwrap_or(s)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn toks(s: &str) -> Vec<String> {
        let mut v = Vec::new();
        tokens(s, |t, _, _| v.push(t.to_owned()));
        v
    }

    #[test]
    fn tokenizes_words_numbers_and_apostrophes() {
        assert_eq!(
            toks("Don't stop: Google's 2019 café-ÉTÉ"),
            ["dont", "stop", "google", "2019", "café", "été"]
        );
        assert_eq!(toks("it's"), ["it"]);
        assert_eq!(toks("rock 'n' roll"), ["rock", "n", "roll"]);
        assert_eq!(toks(""), Vec::<String>::new());
    }

    #[test]
    fn spans_point_into_text() {
        let text = "Hello, wörld!";
        let mut spans = Vec::new();
        tokens(text, |_, s, e| spans.push(&text[s..e]));
        assert_eq!(spans, ["Hello", "wörld"]);
    }

    #[test]
    fn drops_stopwords_and_stems() {
        let a = Analyzer::english();
        assert_eq!(
            a.term_list("The running of the bulls is in Pamplona"),
            ["run", "bull", "pamplona"]
        );
    }

    #[test]
    fn skips_overlong_tokens() {
        let long = "x".repeat(MAX_TOKEN_BYTES + 1);
        assert_eq!(toks(&format!("a {long} b")), ["a", "b"]);
    }

    #[test]
    fn strips_url_scheme() {
        assert_eq!(url_text("https://www.example.com/a"), "example.com/a");
        assert_eq!(url_text("example.org"), "example.org");
    }
}
