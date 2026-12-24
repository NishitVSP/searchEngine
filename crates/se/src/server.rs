//! Web UI and JSON API over one segment and its text store.
//!
//! `GET /?q=...` renders a results page; `GET /api/search?q=...&n=10` returns JSON.

use std::collections::HashSet;
use std::net::SocketAddr;
use std::sync::Arc;
use std::time::Instant;

use anyhow::Result;
use axum::extract::{Query, State};
use axum::response::{Html, Json};
use axum::routing::get;
use axum::Router;
use serde::{Deserialize, Serialize};

use crate::analysis::Analyzer;
use crate::index::{Algo, Index};
use crate::store::Store;

pub struct App {
    pub index: Index,
    pub store: Option<Store>,
    pub algo: Algo,
}

#[derive(Deserialize)]
struct Params {
    q: Option<String>,
    n: Option<usize>,
}

#[derive(Serialize)]
pub struct ApiHit {
    rank: usize,
    id: u64,
    score: f64,
    url: String,
    title: String,
    /// HTML: escaped text with matched terms in <b>.
    snippet: String,
}

#[derive(Serialize)]
pub struct ApiResult {
    query: String,
    took_ms: f64,
    pages: u32,
    postings: u64,
    evaluated: u64,
    hits: Vec<ApiHit>,
}

pub fn escape(s: &str) -> String {
    let mut o = String::with_capacity(s.len());
    for c in s.chars() {
        match c {
            '<' => o.push_str("&lt;"),
            '>' => o.push_str("&gt;"),
            '&' => o.push_str("&amp;"),
            '"' => o.push_str("&quot;"),
            '\'' => o.push_str("&#39;"),
            _ => o.push(c),
        }
    }
    o
}

fn floor_char(s: &str, mut i: usize) -> usize {
    i = i.min(s.len());
    while !s.is_char_boundary(i) {
        i -= 1;
    }
    i
}

/// The raw window of [`snippet`]: UTF-8 byte offsets [start, end) into `text`, and the query-term match spans
/// (AUDIT/E30: the production control's interval, without the HTML rendering).
pub fn snippet_window(
    an: &Analyzer,
    text: &str,
    terms: &HashSet<String>,
) -> (usize, usize, Vec<(usize, usize)>) {
    const WIDTH: usize = 280;
    let mut spans = Vec::new();
    an.terms_with_spans(text, |t, s, e| {
        if terms.contains(t) {
            spans.push((s, e));
        }
    });
    let start = if spans.is_empty() {
        0
    } else {
        let mut best = (0, 0usize);
        for (i, &(s, _)) in spans.iter().enumerate() {
            let n = spans[i..]
                .iter()
                .take_while(|&&(t, _)| t < s + WIDTH - 60)
                .count();
            if n > best.1 {
                best = (i, n);
            }
        }
        floor_char(text, spans[best.0].0.saturating_sub(60))
    };
    let end = floor_char(text, start + WIDTH);
    (start, end, spans)
}

/// A ~280-byte window of `text` around the densest cluster of query-term matches.
pub fn snippet(an: &Analyzer, text: &str, terms: &HashSet<String>) -> String {
    let (start, end, spans) = snippet_window(an, text, terms);
    let mut out = String::new();
    if start > 0 {
        out.push('…');
    }
    let mut at = start;
    for &(s, e) in spans.iter().filter(|&&(s, e)| s >= start && e <= end) {
        out.push_str(&escape(&text[at..s]));
        out.push_str("<b>");
        out.push_str(&escape(&text[s..e]));
        out.push_str("</b>");
        at = e;
    }
    out.push_str(&escape(&text[at..end]));
    if end < text.len() {
        out.push('…');
    }
    out
}

fn title_of(url: &str, text: &str) -> String {
    let line = text
        .lines()
        .map(str::trim)
        .find(|l| !l.is_empty())
        .unwrap_or("");
    let t = if line.is_empty() { url } else { line };
    let cut = floor_char(t, 90);
    if cut < t.len() {
        format!("{}…", &t[..cut])
    } else {
        t.to_string()
    }
}

pub fn run_query(app: &App, q: &str, n: usize) -> Result<ApiResult> {
    let t = Instant::now();
    let (hits, st) = app.index.search(q, n.clamp(1, 100), app.algo);
    let took_ms = t.elapsed().as_secs_f64() * 1e3;
    let terms: HashSet<String> = app
        .index
        .query_terms(q)
        .into_iter()
        .map(|(t, _)| t)
        .collect();
    let mut dec = match &app.store {
        Some(s) => Some(s.decoder()?),
        None => None,
    };
    let mut out = Vec::with_capacity(hits.len());
    for (rank, h) in hits.iter().enumerate() {
        let (url, title, snip) = match (&app.store, dec.as_mut()) {
            (Some(store), Some(d)) => {
                let (url, text) = store.page(d, app.index.origin(h.doc))?;
                let title = title_of(&url, &text);
                let snip = snippet(app.index.analyzer(), &text, &terms);
                (url, title, snip)
            }
            _ => (
                String::new(),
                format!("doc {}", app.index.ext_id(h.doc)),
                String::new(),
            ),
        };
        out.push(ApiHit {
            rank: rank + 1,
            id: app.index.ext_id(h.doc),
            score: app.index.score_value(h.score),
            url,
            title,
            snippet: snip,
        });
    }
    Ok(ApiResult {
        query: q.to_string(),
        took_ms,
        pages: app.index.meta.docs,
        postings: st.postings,
        evaluated: st.evaluated,
        hits: out,
    })
}

const STYLE: &str = r#"
body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;margin:0;color:#1f2328;background:#fff}
header{padding:18px 24px;border-bottom:1px solid #e5e7eb;display:flex;gap:18px;align-items:center}
header a{font-weight:700;font-size:20px;color:#1f2328;text-decoration:none}
form{display:flex;gap:8px;flex:1;max-width:640px}
input[name=q]{flex:1;font-size:16px;padding:9px 14px;border:1px solid #c9ced6;border-radius:22px}
button{font-size:15px;padding:8px 16px;border:0;border-radius:20px;background:#1f6feb;color:#fff;cursor:pointer}
main{padding:8px 24px 40px;max-width:760px}
.stats{color:#59636e;font-size:13px;margin:10px 0 18px}
.hit{margin-bottom:24px}
.hit a.t{font-size:18px;color:#1a0dab;text-decoration:none}
.hit a.t:hover{text-decoration:underline}
.url{color:#1a7f37;font-size:13px;margin:2px 0;word-break:break-all}
.snip{font-size:14px;line-height:1.45;color:#3d444d}
.snip b{color:#1f2328}
.empty{color:#59636e;margin-top:40px}
"#;

fn render(q: &str, res: Option<&ApiResult>, err: Option<String>) -> String {
    let mut h = format!(
        "<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>\
         <title>{}search</title><style>{STYLE}</style></head><body><header><a href='/'>search</a>\
         <form action='/'><input name=q value=\"{}\" autofocus placeholder='Search the index'><button>Search</button></form></header><main>",
        if q.is_empty() { String::new() } else { format!("{} - ", escape(q)) },
        escape(q)
    );
    if let Some(e) = err {
        h.push_str(&format!("<p class=empty>Error: {}</p>", escape(&e)));
    }
    if let Some(r) = res {
        h.push_str(&format!(
            "<div class=stats>{} results in {:.2} ms &middot; {} pages indexed &middot; {} postings in query lists, {} pages scored</div>",
            r.hits.len(),
            r.took_ms,
            r.pages,
            r.postings,
            r.evaluated
        ));
        if r.hits.is_empty() {
            h.push_str("<p class=empty>No pages match.</p>");
        }
        for hit in &r.hits {
            let href = if hit.url.is_empty() {
                "#".to_string()
            } else {
                escape(&hit.url)
            };
            h.push_str(&format!(
                "<div class=hit><a class=t href=\"{href}\" rel=noopener>{}</a><div class=url>{}</div><div class=snip>{}</div></div>",
                escape(&hit.title),
                escape(&hit.url),
                hit.snippet
            ));
        }
    } else if q.is_empty() {
        h.push_str("<p class=empty>Type a query.</p>");
    }
    h.push_str("</main></body></html>");
    h
}

async fn page(State(app): State<Arc<App>>, Query(p): Query<Params>) -> Html<String> {
    let q = p.q.unwrap_or_default();
    if q.trim().is_empty() {
        return Html(render("", None, None));
    }
    match run_query(&app, &q, p.n.unwrap_or(10)) {
        Ok(r) => Html(render(&q, Some(&r), None)),
        Err(e) => Html(render(&q, None, Some(e.to_string()))),
    }
}

async fn api(State(app): State<Arc<App>>, Query(p): Query<Params>) -> Json<serde_json::Value> {
    let q = p.q.unwrap_or_default();
    match run_query(&app, &q, p.n.unwrap_or(10)) {
        Ok(r) => Json(serde_json::to_value(r).unwrap_or_default()),
        Err(e) => Json(serde_json::json!({"error": e.to_string()})),
    }
}

pub fn serve(app: App, addr: SocketAddr) -> Result<()> {
    let rt = tokio::runtime::Builder::new_multi_thread()
        .enable_all()
        .build()?;
    rt.block_on(async move {
        let router = Router::new()
            .route("/", get(page))
            .route("/api/search", get(api))
            .with_state(Arc::new(app));
        let listener = tokio::net::TcpListener::bind(addr).await?;
        eprintln!("serving on http://{addr}");
        axum::serve(listener, router).await?;
        Ok(())
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn snippet_highlights_and_escapes() {
        let an = Analyzer::english();
        let terms: HashSet<String> = an.term_list("running dogs").into_iter().collect();
        let s = snippet(&an, "<p>The dog was running & happy</p>", &terms);
        assert_eq!(
            s,
            "&lt;p&gt;The <b>dog</b> was <b>running</b> &amp; happy&lt;/p&gt;"
        );
    }
}
