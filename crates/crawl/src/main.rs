//! Phase 6, E6a (CRAWL.md): replay a Common Crawl WARC file through the crawler's per-page work
//! (HTML tokenizing, link extraction and resolution, visible text, SimHash) on one core, and
//! measure the cost model's crawl inputs: bytes per fetch, duplicates, links and link text per page.

use anyhow::{bail, Context, Result};
use clap::{Parser, Subcommand};
use flate2::read::MultiGzDecoder;
use flate2::write::GzEncoder;
use flate2::Compression;
use lol_html::{doc_text, element, text, HtmlRewriter, Settings};
use rayon::prelude::*;
use serde_json::json;
use std::cell::RefCell;
use std::collections::{BTreeMap, HashSet};
use std::fs::File;
use std::io::{BufRead, BufReader, Write};
use std::path::PathBuf;
use std::rc::Rc;
use std::time::{Duration, Instant};
use url::Url;

#[derive(Parser)]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}

#[derive(Subcommand)]
enum Cmd {
    /// Measure one WARC file (one thread); JSON to stdout.
    Replay {
        warc: PathBuf,
        /// Stop after this many HTML pages (0 = all).
        #[arg(long, default_value_t = 0)]
        limit: usize,
        /// Also dedup link text per (target, text) over each host's pages (E6b).
        #[arg(long)]
        by_host: bool,
    },
    /// Parse local HTML with the crawler's own HTML step (no network): JSONL in {id, url, html, fetched_at?}, JSONL
    /// out {id, url, title, text, fetched_at} for `se index` and `se store-build`.
    Parse {
        #[arg(long)]
        input: PathBuf,
        #[arg(long)]
        out: PathBuf,
    },
    /// Sort 16-byte link records (target hash, source, text offset) in memory; JSON to stdout.
    Sortbench {
        #[arg(long, default_value_t = 100_000_000)]
        records: usize,
    },
}

fn main() -> Result<()> {
    match Cli::parse().cmd {
        Cmd::Replay {
            warc,
            limit,
            by_host,
        } => replay(&warc, limit, by_host),
        Cmd::Parse { input, out } => parse_local(&input, &out),
        Cmd::Sortbench { records } => sortbench(records),
    }
}

/// `crawl parse`: each line's HTML through `html_step`; the page text with whitespace runs collapsed.
fn parse_local(input: &PathBuf, out: &PathBuf) -> Result<()> {
    use std::io::{BufRead, BufWriter, Write};
    let mut w = BufWriter::new(std::fs::File::create(out)?);
    let mut n = 0usize;
    for line in std::io::BufReader::new(std::fs::File::open(input)?).lines() {
        let v: serde_json::Value = serde_json::from_str(&line?)?;
        let url = v["url"].as_str().unwrap_or("");
        let page = html_step(
            &Url::parse(url)?,
            v["html"].as_str().unwrap_or("").as_bytes(),
        )?;
        writeln!(
            w,
            "{}",
            serde_json::json!({"id": v["id"], "url": url, "title": page.title, "text": page.text,
                               "fetched_at": v["fetched_at"]})
        )?;
        n += 1;
    }
    w.flush()?;
    println!("{}", serde_json::json!({"pages": n}));
    Ok(())
}

/// FNV-1a, 64 bits: stable and cheap for URLs and shingles.
fn h64(bytes: &[u8]) -> u64 {
    let mut h = 0xcbf2_9ce4_8422_2325u64;
    for &b in bytes {
        h ^= b as u64;
        h = h.wrapping_mul(0x0100_0000_01b3);
    }
    h
}

/// Mix a 64-bit value (splitmix64 finalizer), so word hashes combine into well-spread shingles.
fn mix(mut z: u64) -> u64 {
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^ (z >> 31)
}

/// 64-bit SimHash over 3-word shingles of lower-cased alphanumeric words; (hash, word count).
fn simhash(text: &str) -> (u64, usize) {
    let words: Vec<u64> = text
        .split(|c: char| !c.is_alphanumeric())
        .filter(|w| !w.is_empty())
        .map(|w| h64(w.to_lowercase().as_bytes()))
        .collect();
    let mut acc = [0i32; 64];
    for s in words.windows(3) {
        let h = mix(s[0] ^ s[1].rotate_left(21) ^ s[2].rotate_left(42));
        for (i, a) in acc.iter_mut().enumerate() {
            *a += if h >> i & 1 == 1 { 1 } else { -1 };
        }
    }
    let mut out = 0u64;
    for (i, a) in acc.iter().enumerate() {
        if *a > 0 {
            out |= 1 << i;
        }
    }
    (out, words.len())
}

struct Record {
    headers: Vec<(String, String)>,
    block: Vec<u8>,
}

impl Record {
    fn header(&self, name: &str) -> Option<&str> {
        self.headers
            .iter()
            .find(|(k, _)| k.eq_ignore_ascii_case(name))
            .map(|(_, v)| v.as_str())
    }
}

struct Warc<R: BufRead> {
    r: R,
    line: String,
}

impl<R: BufRead> Warc<R> {
    fn next(&mut self) -> Result<Option<Record>> {
        // skip the blank lines that end the previous record
        loop {
            self.line.clear();
            if self.r.read_line(&mut self.line)? == 0 {
                return Ok(None);
            }
            if !self.line.trim().is_empty() {
                break;
            }
        }
        if !self.line.starts_with("WARC/") {
            bail!("expected a WARC record, got {:?}", self.line.trim());
        }
        let mut headers = Vec::new();
        loop {
            self.line.clear();
            if self.r.read_line(&mut self.line)? == 0 {
                bail!("truncated WARC headers");
            }
            let l = self.line.trim_end();
            if l.is_empty() {
                break;
            }
            if let Some((k, v)) = l.split_once(':') {
                headers.push((k.trim().to_string(), v.trim().to_string()));
            }
        }
        let len: usize = headers
            .iter()
            .find(|(k, _)| k.eq_ignore_ascii_case("Content-Length"))
            .context("record without Content-Length")?
            .1
            .parse()?;
        let mut block = vec![0u8; len];
        self.r.read_exact(&mut block)?;
        Ok(Some(Record { headers, block }))
    }
}

/// Per-page output of the HTML step.
#[derive(Default)]
struct Page {
    text: String,  // the visible text, whitespace runs collapsed (`crawl parse`)
    title: String, // the <title> text (`crawl parse`)
    links: usize,
    targets: Vec<(u64, bool)>, // unique targets: (hash, on another host)
    anchors: Vec<(u64, String, bool)>, // unique (target, text) pairs with text: (target hash, text, external)
    simhash: u64,
    words: usize,
}

#[derive(Default)]
struct State {
    links: Vec<(String, bool)>, // resolved target, on another host
    anchor_text: Vec<String>,   // text of each link, parallel to `links`
    in_anchor: Option<usize>,
    skip: usize, // depth inside script, style, noscript, template
    text: String,
    title: String,
}

fn normalize(s: &str) -> String {
    let mut out = String::new();
    for w in s.split_whitespace() {
        if !out.is_empty() {
            out.push(' ');
        }
        out.push_str(w);
        if out.len() >= 200 {
            let mut cut = 200;
            while !out.is_char_boundary(cut) {
                cut -= 1;
            }
            out.truncate(cut);
            break;
        }
    }
    out
}

type EndTagFn = Box<dyn FnOnce(&mut lol_html::html_content::EndTag<'_>) -> lol_html::HandlerResult>;

fn html_step(page_url: &Url, payload: &[u8]) -> Result<Page> {
    let st = Rc::new(RefCell::new(State::default()));
    let host = page_url.host_str().unwrap_or("").to_string();
    let (s1, s2, s3, s4, s5) = (st.clone(), st.clone(), st.clone(), st.clone(), st.clone());
    let base = page_url.clone();
    let resolve = move |href: &str| -> Option<(String, bool)> {
        let mut u = base.join(href.trim()).ok()?;
        if u.scheme() != "http" && u.scheme() != "https" {
            return None;
        }
        u.set_fragment(None);
        if u.as_str() == base.as_str() {
            return None;
        }
        let ext = u.host_str().unwrap_or("") != host;
        Some((u.into(), ext))
    };
    let resolve2 = resolve.clone();
    let mut rw = HtmlRewriter::new(
        Settings {
            element_content_handlers: vec![
                element!("a[href]", move |el| {
                    let mut s = s1.borrow_mut();
                    s.in_anchor = None;
                    if let Some(t) = el.get_attribute("href").and_then(|h| resolve(&h)) {
                        s.links.push(t);
                        s.anchor_text.push(String::new());
                        let i = s.links.len() - 1;
                        s.in_anchor = Some(i);
                        let s1e = s1.clone();
                        if let Some(h) = el.end_tag_handlers() {
                            let f: EndTagFn = Box::new(move |_| {
                                s1e.borrow_mut().in_anchor = None;
                                Ok(())
                            });
                            h.push(f);
                        }
                    }
                    Ok(())
                }),
                element!("area[href]", move |el| {
                    if let Some(t) = el.get_attribute("href").and_then(|h| resolve2(&h)) {
                        let mut s = s2.borrow_mut();
                        s.links.push(t);
                        s.anchor_text
                            .push(el.get_attribute("alt").unwrap_or_default());
                    }
                    Ok(())
                }),
                text!("a", move |t| {
                    let mut s = s3.borrow_mut();
                    if let Some(i) = s.in_anchor {
                        if s.anchor_text[i].len() < 400 {
                            s.anchor_text[i].push_str(t.as_str());
                        }
                    }
                    Ok(())
                }),
                text!("title", move |t| {
                    let mut s = s5.borrow_mut();
                    if s.title.len() < 400 {
                        s.title.push_str(t.as_str());
                    }
                    Ok(())
                }),
                element!("script, style, noscript, template", move |el| {
                    s4.borrow_mut().skip += 1;
                    let s4e = s4.clone();
                    if let Some(h) = el.end_tag_handlers() {
                        let f: EndTagFn = Box::new(move |_| {
                            let mut s = s4e.borrow_mut();
                            s.skip = s.skip.saturating_sub(1);
                            Ok(())
                        });
                        h.push(f);
                    }
                    Ok(())
                }),
            ],
            document_content_handlers: vec![doc_text!({
                let st = st.clone();
                move |t| {
                    let mut s = st.borrow_mut();
                    if s.skip == 0 && s.text.len() < 1 << 20 {
                        s.text.push_str(t.as_str());
                        if t.last_in_text_node() {
                            s.text.push(' ');
                        }
                    }
                    Ok(())
                }
            })],
            ..Settings::new()
        },
        |_: &[u8]| {},
    );
    rw.write(payload)?;
    rw.end()?;
    let s = st.borrow();
    let mut page = Page {
        links: s.links.len(),
        text: s.text.split_whitespace().collect::<Vec<_>>().join(" "),
        title: s.title.split_whitespace().collect::<Vec<_>>().join(" "),
        ..Default::default()
    };
    let mut seen_t = HashSet::new();
    let mut seen_a = HashSet::new();
    for ((target, ext), text) in s.links.iter().zip(&s.anchor_text) {
        let th = h64(target.as_bytes());
        if seen_t.insert(th) {
            page.targets.push((th, *ext));
        }
        let t = normalize(text);
        if !t.is_empty() && seen_a.insert((th, h64(t.as_bytes()))) {
            page.anchors.push((th, t, *ext));
        }
    }
    (page.simhash, page.words) = simhash(&s.text);
    Ok(page)
}

fn mean(sum: f64, n: usize) -> f64 {
    if n == 0 {
        0.0
    } else {
        sum / n as f64
    }
}

fn median(v: &mut [u32]) -> u32 {
    if v.is_empty() {
        return 0;
    }
    let m = v.len() / 2;
    *v.select_nth_unstable(m).1
}

#[derive(Default)]
struct HostAcc {
    pages: usize,
    raw: usize,       // link text bytes with within-page dedup (E6a)
    raw_dedup: usize, // ... with (target, text) deduped over the host's pages
    seen: HashSet<(u64, u64)>,
}

fn replay(path: &PathBuf, limit: usize, by_host: bool) -> Result<()> {
    let f = File::open(path)?;
    let mut warc = Warc {
        r: BufReader::with_capacity(1 << 20, MultiGzDecoder::new(BufReader::new(f))),
        line: String::new(),
    };
    let mut types: BTreeMap<String, usize> = BTreeMap::new();
    let mut encodings: BTreeMap<String, usize> = BTreeMap::new();
    let (mut t_read, mut t_html, mut t_gzip) = (Duration::ZERO, Duration::ZERO, Duration::ZERO);
    let (mut responses, mut html, mut truncated, mut html_errors) =
        (0usize, 0usize, 0usize, 0usize);
    let (mut header_bytes, mut payload_bytes, mut wire_bytes, mut wire_html, mut payload_html) =
        (0f64, 0f64, 0f64, 0f64, 0f64);
    let mut wire_sizes_html: Vec<u32> = Vec::new();
    let mut digests = HashSet::new();
    let mut dup_exact = 0usize;
    let (mut links, mut uniq, mut uniq_ext) = (0f64, 0f64, 0f64);
    let (mut anchor_raw, mut anchor_raw_ext, mut anchor_pairs) = (0f64, 0f64, 0f64);
    let mut anchors: Vec<(u64, String)> = Vec::new();
    let mut targets_file: HashSet<u64> = HashSet::new();
    let mut sims: Vec<u64> = Vec::new();
    let mut hosts: BTreeMap<String, HostAcc> = BTreeMap::new();
    let mut deduped: Vec<(u64, String)> = Vec::new();
    loop {
        let t0 = Instant::now();
        let Some(rec) = warc.next()? else { break };
        let ty = rec.header("WARC-Type").unwrap_or("").to_string();
        *types.entry(ty.clone()).or_default() += 1;
        if ty != "response" {
            t_read += t0.elapsed();
            continue;
        }
        responses += 1;
        let Some(split) = rec.block.windows(4).position(|w| w == b"\r\n\r\n") else {
            t_read += t0.elapsed();
            continue;
        };
        let head = std::str::from_utf8(&rec.block[..split]).unwrap_or("");
        let payload = &rec.block[split + 4..];
        let mut ctype = String::new();
        let mut enc = String::from("identity");
        for l in head.lines().skip(1) {
            if let Some((k, v)) = l.split_once(':') {
                let k = k.trim();
                if k.eq_ignore_ascii_case("content-type") {
                    ctype = v.trim().to_ascii_lowercase();
                } else if k.eq_ignore_ascii_case("x-crawler-content-encoding") {
                    enc = v.trim().to_ascii_lowercase();
                }
            }
        }
        let ident = rec
            .header("WARC-Identified-Payload-Type")
            .unwrap_or("")
            .to_ascii_lowercase();
        let is_html = ident.contains("html") || (ident.is_empty() && ctype.contains("html"));
        let url = rec
            .header("WARC-Target-URI")
            .unwrap_or("")
            .trim_matches(['<', '>'])
            .to_string();
        let digest = rec.header("WARC-Payload-Digest").unwrap_or("").to_string();
        if rec.header("WARC-Truncated").is_some() {
            truncated += 1;
        }
        t_read += t0.elapsed();

        // bytes on the wire: raw if the server sent it uncompressed, else gzip -6 of the raw payload
        let t1 = Instant::now();
        let body = if enc == "identity" {
            payload.len()
        } else {
            let mut gz = GzEncoder::new(Vec::with_capacity(payload.len() / 3), Compression::new(6));
            gz.write_all(payload)?;
            gz.finish()?.len()
        };
        t_gzip += t1.elapsed();
        *encodings.entry(enc).or_default() += 1;
        let wire = (split + 4 + body) as f64;
        header_bytes += (split + 4) as f64;
        payload_bytes += payload.len() as f64;
        wire_bytes += wire;
        if !is_html {
            continue;
        }
        html += 1;
        wire_html += wire;
        payload_html += payload.len() as f64;
        wire_sizes_html.push(wire as u32);
        if !digests.insert(digest) {
            dup_exact += 1;
        }
        let Ok(page_url) = Url::parse(&url) else {
            html_errors += 1;
            continue;
        };
        let t2 = Instant::now();
        let page = match html_step(&page_url, payload) {
            Ok(p) => p,
            Err(_) => {
                html_errors += 1;
                t_html += t2.elapsed();
                continue;
            }
        };
        t_html += t2.elapsed();
        links += page.links as f64;
        uniq += page.targets.len() as f64;
        uniq_ext += page.targets.iter().filter(|t| t.1).count() as f64;
        targets_file.extend(page.targets.iter().map(|t| t.0));
        if by_host {
            let acc = hosts
                .entry(page_url.host_str().unwrap_or("").to_string())
                .or_default();
            acc.pages += 1;
            for (th, text, _) in &page.anchors {
                acc.raw += text.len();
                if acc.seen.insert((*th, h64(text.as_bytes()))) {
                    acc.raw_dedup += text.len();
                    deduped.push((*th, text.clone()));
                }
            }
        }
        for (th, text, ext) in page.anchors {
            anchor_raw += text.len() as f64;
            anchor_pairs += 1.0;
            if ext {
                anchor_raw_ext += text.len() as f64;
            }
            anchors.push((th, text));
        }
        if page.words >= 50 {
            sims.push(page.simhash);
        }
        if limit > 0 && html >= limit {
            break;
        }
    }

    // near-duplicates within the file: SimHash within 3 bits of an earlier page
    let near_dup = (0..sims.len())
        .into_par_iter()
        .filter(|&i| sims[..i].iter().any(|&s| (s ^ sims[i]).count_ones() <= 3))
        .count();
    // link text as the builder stores it: sorted by target, zstd -3
    anchors.sort_unstable();
    let text_only: Vec<u8> = anchors
        .iter()
        .flat_map(|(_, t)| t.bytes().chain(std::iter::once(b'\n')))
        .collect();
    let z = zstd::encode_all(&text_only[..], 3)?.len();
    let parsed = html - html_errors;
    let by_host_out = if by_host {
        deduped.sort_unstable();
        let raw: Vec<u8> = deduped
            .iter()
            .flat_map(|(_, t)| t.bytes().chain(std::iter::once(b'\n')))
            .collect();
        let ratio = zstd::encode_all(&raw[..], 3)?.len() as f64 / raw.len().max(1) as f64;
        let n = hosts.len().max(1) as f64;
        let per = |f: &dyn Fn(&HostAcc) -> usize| {
            hosts
                .values()
                .map(|h| f(h) as f64 / h.pages as f64)
                .sum::<f64>()
                / n
        };
        let (raw_mean, dedup_mean) = (per(&|h| h.raw), per(&|h| h.raw_dedup));
        let pages: usize = hosts.values().map(|h| h.pages).sum();
        json!({
            "hosts": hosts.len(),
            "pages": pages,
            "raw_per_page_mean_over_hosts": raw_mean,
            "dedup_raw_per_page_mean_over_hosts": dedup_mean,
            "dedup_zstd_ratio": ratio,
            "dedup_zstd_per_page_mean_over_hosts": dedup_mean * ratio,
            "kept_share_mean_over_hosts": dedup_mean / raw_mean.max(1e-9),
            "raw_per_page_page_weighted": hosts.values().map(|h| h.raw).sum::<usize>() as f64 / pages.max(1) as f64,
            "dedup_raw_per_page_page_weighted": hosts.values().map(|h| h.raw_dedup).sum::<usize>() as f64 / pages.max(1) as f64,
            "pages_per_host": hosts.values().map(|h| h.pages).collect::<Vec<_>>(),
        })
    } else {
        serde_json::Value::Null
    };
    let out = json!({
        "by_host": by_host_out,
        "file": path.file_name().map(|s| s.to_string_lossy().to_string()),
        "records": types,
        "responses": responses,
        "html_pages": html,
        "html_parse_errors": html_errors,
        "truncated": truncated,
        "wire_encodings": encodings,
        "bytes": {
            "headers_mean": mean(header_bytes, responses),
            "payload_mean": mean(payload_bytes, responses),
            "wire_mean": mean(wire_bytes, responses),
            "wire_sum": wire_bytes,
            "html_payload_mean": mean(payload_html, html),
            "html_wire_mean": mean(wire_html, html),
            "html_wire_median": median(&mut wire_sizes_html),
        },
        "dup_exact_html": dup_exact,
        "near_dup_html": near_dup,
        "simhash_pages": sims.len(),
        "links": {
            "per_page": mean(links, parsed),
            "unique_per_page": mean(uniq, parsed),
            "unique_external_per_page": mean(uniq_ext, parsed),
        },
        "anchors": {
            "pairs_per_page": mean(anchor_pairs, parsed),
            "raw_bytes_per_page": mean(anchor_raw, parsed),
            "raw_external_bytes_per_page": mean(anchor_raw_ext, parsed),
            "zstd_text_bytes_per_page": mean(z as f64, parsed),
        },
        "urls_discovered_per_page": mean(targets_file.len() as f64, parsed),
        "time": {
            "read_s": t_read.as_secs_f64(),
            "html_s": t_html.as_secs_f64(),
            "gzip_estimate_s": t_gzip.as_secs_f64(),
            "html_pages_per_s": parsed as f64 / t_html.as_secs_f64().max(1e-9),
            "read_and_html_pages_per_s": parsed as f64 / (t_read + t_html).as_secs_f64().max(1e-9),
            "html_mb_per_s": payload_html / 1e6 / t_html.as_secs_f64().max(1e-9),
        },
    });
    println!("{}", serde_json::to_string_pretty(&out)?);
    Ok(())
}

fn sortbench(n: usize) -> Result<()> {
    let mut x = 0x9e37_79b9_7f4a_7c15u64;
    let mut gen = |n: usize| -> Vec<(u64, u32, u32)> {
        (0..n)
            .map(|i| {
                x ^= x << 13;
                x ^= x >> 7;
                x ^= x << 17;
                (x, i as u32, (i as u32).wrapping_mul(2_654_435_761))
            })
            .collect()
    };
    let mut v = gen(n);
    let t = Instant::now();
    v.par_sort_unstable_by_key(|r| r.0);
    let par = t.elapsed().as_secs_f64();
    let mut w = gen(n / 4);
    let t = Instant::now();
    w.sort_unstable_by_key(|r| r.0);
    let one = t.elapsed().as_secs_f64();
    let threads = rayon::current_num_threads();
    println!(
        "{}",
        serde_json::to_string_pretty(&json!({
            "records": n,
            "record_bytes": std::mem::size_of::<(u64, u32, u32)>(),
            "threads": threads,
            "parallel_records_per_s": n as f64 / par,
            "one_core_records_per_s": (n / 4) as f64 / one,
        }))?
    );
    Ok(())
}
