//! E20 (E20.md): the coordinator process. Per request it gathers and decodes the candidates' stored 240-token
//! representations, runs E13g's evidence selection, frames the selected token sequences (crate::frame) and sends
//! them to a separate judge-worker process over TCP; the worker returns 160 scores.
//!
//! Two modes:
//! - sequential: one request at a time to the first worker; per-request timings (decode, selection, framing, round
//!   trip) and the selected sequences, for exactness against `se e13-select`.
//! - load: arrivals on a schedule (Poisson or the frozen rule's bursty H2, c^2 = 4) at a given rate; `threads`
//!   coordinator threads prepare requests; each goes to the worker with the fewest outstanding requests; per-request
//!   arrival, queueing, preparation, send and completion times.

use std::collections::{HashMap, VecDeque};
use std::io::{BufWriter, Read, Write};
use std::net::TcpStream;
use std::path::PathBuf;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{mpsc, Arc, Mutex};
use std::time::{Duration, Instant};

use anyhow::{ensure, Context, Result};

use crate::evidence::Selector;
use crate::frame;
use crate::prefix::PrefixStore;

/// One request: its query id, the candidates' global page ids, the query's judge token ids and E13g terms.
pub struct Job {
    pub qid: String,
    pub pages: Vec<usize>,
    pub qtok: Vec<u16>,
    pub terms: Vec<(String, f64)>,
}

/// The coordinator's data: the stores (one per partition, global page ids in store order) and the vocabulary.
pub struct Coord {
    pub stores: Vec<PrefixStore>,
    firsts: Vec<usize>,
    vocab: Vec<String>,
    sep: u16,
}

/// Per-request timings in milliseconds.
#[derive(Default, Clone, Debug)]
pub struct Prep {
    pub decode_ms: f64,
    pub select_ms: f64,
    pub encode_ms: f64,
    pub frame_bytes: usize,
    pub crc: u32,
}

impl Coord {
    pub fn open(paths: &[PathBuf], vocab: Vec<String>) -> Result<Self> {
        let stores: Vec<PrefixStore> = paths
            .iter()
            .map(|p| PrefixStore::open(p))
            .collect::<Result<_>>()?;
        for s in &stores {
            s.advise_random()?;
        }
        let mut firsts = vec![0usize];
        for s in &stores {
            firsts.push(firsts.last().unwrap() + s.pages);
        }
        let sep = vocab
            .iter()
            .position(|t| t == ".")
            .context("vocabulary has no \".\"")? as u16;
        Ok(Self {
            stores,
            firsts,
            vocab,
            sep,
        })
    }

    pub fn selector(&self) -> Selector {
        Selector::new(self.vocab.clone(), self.sep)
    }

    fn at(&self, d: usize) -> Result<(&PrefixStore, usize)> {
        ensure!(d < *self.firsts.last().unwrap(), "page {d} out of range");
        let i = self.firsts.partition_point(|&f| f <= d) - 1;
        Ok((&self.stores[i], d - self.firsts[i]))
    }

    /// Gathers, decodes and selects one request's candidates, then frames them into `out`.
    pub fn prepare(
        &self,
        sel: &mut Selector,
        job: &Job,
        request_id: u64,
        seq: u32,
        out: &mut Vec<u8>,
        picked: &mut Vec<(Vec<u16>, bool)>,
    ) -> Result<Prep> {
        let t0 = Instant::now();
        for &d in &job.pages {
            let (s, i) = self.at(d)?;
            s.prefetch(i)?;
        }
        let mut buf = Vec::new();
        let mut decoded = Vec::with_capacity(job.pages.len());
        for &d in &job.pages {
            let (s, i) = self.at(d)?;
            s.get(i, &mut buf)?;
            decoded.push(buf.clone());
        }
        let t1 = Instant::now();
        let q = sel.query(&job.terms);
        picked.clear();
        for ids in &decoded {
            picked.push(sel.select(&q, ids));
        }
        let t2 = Instant::now();
        let ids: Vec<u64> = job.pages.iter().map(|&d| d as u64).collect();
        let docs: Vec<&[u16]> = picked.iter().map(|(v, _)| v.as_slice()).collect();
        let crc = frame::encode_request(out, request_id, seq, &ids, &job.qtok, &docs)?;
        let t3 = Instant::now();
        Ok(Prep {
            decode_ms: (t1 - t0).as_secs_f64() * 1e3,
            select_ms: (t2 - t1).as_secs_f64() * 1e3,
            encode_ms: (t3 - t2).as_secs_f64() * 1e3,
            frame_bytes: out.len(),
            crc,
        })
    }
}

fn read_reply(s: &mut TcpStream, buf: &mut Vec<u8>) -> Result<frame::Reply> {
    buf.resize(frame::HEADER, 0);
    s.read_exact(&mut buf[..frame::HEADER])?;
    let (n, ..) = frame::parse_reply_header(buf)?;
    buf.resize(frame::HEADER + 4 * n, 0);
    s.read_exact(&mut buf[frame::HEADER..])?;
    frame::decode_reply(buf)
}

fn connect(addr: &str) -> Result<TcpStream> {
    for _ in 0..200 {
        if let Ok(s) = TcpStream::connect(addr) {
            s.set_nodelay(true)?;
            return Ok(s);
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    anyhow::bail!("cannot connect to worker {addr}")
}

/// Sequential mode: returns one JSON record per request and writes the selected sequences (`se e13-select`'s format).
pub fn sequential(
    c: &Coord,
    jobs: &[Job],
    worker: &str,
    selected: Option<&PathBuf>,
) -> Result<Vec<serde_json::Value>> {
    let mut s = connect(worker)?;
    let mut sel = c.selector();
    let mut w = match selected {
        Some(p) => Some(BufWriter::new(std::fs::File::create(p)?)),
        None => None,
    };
    let (mut out, mut rb, mut picked) = (Vec::new(), Vec::new(), Vec::new());
    let mut recs = Vec::with_capacity(jobs.len());
    for (i, job) in jobs.iter().enumerate() {
        let p = c.prepare(&mut sel, job, i as u64, i as u32, &mut out, &mut picked)?;
        let t = Instant::now();
        s.write_all(&out)?;
        let r = read_reply(&mut s, &mut rb)?;
        let rtt = t.elapsed().as_secs_f64() * 1e3;
        ensure!(
            r.request_id == i as u64 && r.crc == p.crc && r.scores.len() == job.pages.len(),
            "bad reply to request {i}"
        );
        if let Some(w) = w.as_mut() {
            for (&d, (ids, ch)) in job.pages.iter().zip(&picked) {
                let txt: Vec<String> = ids.iter().map(|x| x.to_string()).collect();
                writeln!(w, "{} {d} {} {}", job.qid, *ch as u8, txt.join(" "))?;
            }
        }
        recs.push(serde_json::json!({"qid": job.qid, "seq": i, "decode_ms": p.decode_ms, "select_ms": p.select_ms,
            "encode_ms": p.encode_ms, "rtt_ms": rtt, "worker_parse_us": r.parse_us, "worker_assemble_us": r.assemble_us,
            "frame_bytes": p.frame_bytes, "scores": r.scores}));
    }
    if let Some(mut w) = w {
        w.flush()?;
    }
    Ok(recs)
}

/// A small deterministic generator (SplitMix64) for the arrival schedule.
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E3779B97F4A7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
    fn exp(&mut self, rate: f64) -> f64 {
        -(1.0 - self.next()).ln() / rate
    }
}

/// Arrival times (seconds) over `seconds`: Poisson at `rate`, or the balanced-means H2 with c^2 = 4 (e16_queue.py).
pub fn schedule(rate: f64, seconds: f64, bursty: bool, seed: u64) -> Vec<f64> {
    let mut r = Rng(seed);
    let p = 0.5 * (1.0 + ((4.0f64 - 1.0) / (4.0 + 1.0)).sqrt());
    let (mut t, mut out) = (0.0, Vec::new());
    loop {
        t += if !bursty {
            r.exp(rate)
        } else if r.next() < p {
            r.exp(2.0 * p * rate)
        } else {
            r.exp(2.0 * (1.0 - p) * rate)
        };
        if t >= seconds {
            return out;
        }
        out.push(t);
    }
}

struct Pending {
    i: usize,
    arrival: f64,
    picked_up: f64,
    prep: Prep,
    sent: f64,
    worker: usize,
}

/// Load mode: returns one JSON record per request (times in seconds from the start, durations in ms).
pub fn load(
    c: Arc<Coord>,
    jobs: Arc<Vec<Job>>,
    workers: &[String],
    arrivals: &[f64],
    threads: usize,
) -> Result<Vec<serde_json::Value>> {
    let conns: Vec<TcpStream> = workers.iter().map(|a| connect(a)).collect::<Result<_>>()?;
    let writers: Vec<Arc<Mutex<TcpStream>>> = conns
        .iter()
        .map(|s| Ok(Arc::new(Mutex::new(s.try_clone()?))))
        .collect::<Result<_>>()?;
    let pend: Vec<Arc<Mutex<VecDeque<Pending>>>> = (0..workers.len())
        .map(|_| Arc::new(Mutex::new(VecDeque::new())))
        .collect();
    let outstanding: Arc<Vec<AtomicUsize>> =
        Arc::new((0..workers.len()).map(|_| AtomicUsize::new(0)).collect());
    let recs = Arc::new(Mutex::new(Vec::with_capacity(arrivals.len())));
    let start = Instant::now();
    let now = move || start.elapsed().as_secs_f64();
    // receivers: one per worker connection, replies in send order
    let mut rx_threads = Vec::new();
    for (w, s) in conns.into_iter().enumerate() {
        let (pend, outstanding, recs, n_total) = (
            pend[w].clone(),
            outstanding.clone(),
            recs.clone(),
            arrivals.len(),
        );
        let jobs = jobs.clone();
        rx_threads.push(std::thread::spawn(move || -> Result<()> {
            let mut s = s;
            let mut rb = Vec::new();
            loop {
                if recs.lock().unwrap().len() >= n_total {
                    return Ok(());
                }
                s.set_read_timeout(Some(Duration::from_millis(200)))?;
                let r = match read_reply(&mut s, &mut rb) {
                    Ok(r) => r,
                    Err(e) => {
                        let timed_out = e.downcast_ref::<std::io::Error>().map(|x| matches!(x.kind(), std::io::ErrorKind::WouldBlock | std::io::ErrorKind::TimedOut)).unwrap_or(false);
                        if timed_out && pend.lock().unwrap().is_empty() {
                            continue;
                        }
                        if timed_out {
                            continue;
                        }
                        return Err(e);
                    }
                };
                let done = now();
                let p = pend.lock().unwrap().pop_front().context("reply without a pending request")?;
                ensure!(r.request_id == p.i as u64 && r.crc == p.prep.crc, "reply mismatch for request {}", p.i);
                outstanding[p.worker].fetch_sub(1, Ordering::SeqCst);
                let job = &jobs[p.i % jobs.len()];
                recs.lock().unwrap().push(serde_json::json!({"i": p.i, "qid": job.qid, "seq": p.i % jobs.len(),
                    "worker": p.worker, "arrival": p.arrival, "picked_up": p.picked_up, "sent": p.sent, "done": done,
                    "latency_ms": (done - p.arrival) * 1e3, "coord_wait_ms": (p.picked_up - p.arrival) * 1e3,
                    "decode_ms": p.prep.decode_ms, "select_ms": p.prep.select_ms, "encode_ms": p.prep.encode_ms,
                    "worker_parse_us": r.parse_us, "worker_assemble_us": r.assemble_us}));
            }
        }));
    }
    // coordinator threads
    let (tx, rx) = mpsc::channel::<(usize, f64)>();
    let rx = Arc::new(Mutex::new(rx));
    let mut co_threads = Vec::new();
    for _ in 0..threads {
        let (rx, c, jobs, writers, pend, outstanding) = (
            rx.clone(),
            c.clone(),
            jobs.clone(),
            writers.clone(),
            pend.clone(),
            outstanding.clone(),
        );
        co_threads.push(std::thread::spawn(move || -> Result<()> {
            let mut sel = c.selector();
            let (mut out, mut picked) = (Vec::new(), Vec::new());
            loop {
                let msg = rx.lock().unwrap().recv();
                let Ok((i, arrival)) = msg else { return Ok(()) };
                let picked_up = now();
                let job = &jobs[i % jobs.len()];
                let prep = c.prepare(
                    &mut sel,
                    job,
                    i as u64,
                    (i % jobs.len()) as u32,
                    &mut out,
                    &mut picked,
                )?;
                let w = (0..writers.len())
                    .min_by_key(|&w| outstanding[w].load(Ordering::SeqCst))
                    .unwrap();
                let mut s = writers[w].lock().unwrap();
                outstanding[w].fetch_add(1, Ordering::SeqCst);
                pend[w].lock().unwrap().push_back(Pending {
                    i,
                    arrival,
                    picked_up,
                    prep,
                    sent: now(),
                    worker: w,
                });
                s.write_all(&out)?;
            }
        }));
    }
    for (i, &a) in arrivals.iter().enumerate() {
        let wait = a - now();
        if wait > 0.0 {
            std::thread::sleep(Duration::from_secs_f64(wait));
        }
        tx.send((i, a))?;
    }
    drop(tx);
    for t in co_threads {
        t.join()
            .map_err(|_| anyhow::anyhow!("coordinator thread panicked"))??;
    }
    for t in rx_threads {
        t.join()
            .map_err(|_| anyhow::anyhow!("receiver thread panicked"))??;
    }
    let mut v = Arc::try_unwrap(recs)
        .map_err(|_| anyhow::anyhow!("records still shared"))?
        .into_inner()
        .unwrap();
    v.sort_by_key(|r| r["i"].as_u64().unwrap());
    Ok(v)
}

/// Reads the jobs: E13h's requests (qid \t pages), its query terms (JSONL {qid, terms: [[stem, idf]]}) and the judge's
/// query token ids (qid \t ids).
pub fn read_jobs(requests: &PathBuf, qterms: &PathBuf, qtok: &PathBuf) -> Result<Vec<Job>> {
    let mut terms: HashMap<String, Vec<(String, f64)>> = HashMap::new();
    for line in std::fs::read_to_string(qterms)?.lines() {
        let v: serde_json::Value = serde_json::from_str(line)?;
        let t = v["terms"]
            .as_array()
            .context("terms")?
            .iter()
            .map(|x| {
                Ok((
                    x[0].as_str().context("term")?.to_owned(),
                    x[1].as_f64().context("idf")?,
                ))
            })
            .collect::<Result<Vec<_>>>()?;
        terms.insert(v["qid"].as_str().context("qid")?.to_owned(), t);
    }
    let mut toks: HashMap<String, Vec<u16>> = HashMap::new();
    for line in std::fs::read_to_string(qtok)?.lines() {
        let (q, ids) = line.split_once('\t').context("qtok line")?;
        toks.insert(
            q.to_owned(),
            ids.split_whitespace()
                .map(|x| x.parse())
                .collect::<Result<_, _>>()?,
        );
    }
    let mut jobs = Vec::new();
    for line in std::fs::read_to_string(requests)?.lines() {
        let (qid, pages) = line.split_once('\t').context("request line")?;
        jobs.push(Job {
            qid: qid.to_owned(),
            pages: pages
                .split_whitespace()
                .map(|x| x.parse())
                .collect::<Result<_, _>>()?,
            qtok: toks
                .get(qid)
                .with_context(|| format!("no query tokens for {qid}"))?
                .clone(),
            terms: terms
                .get(qid)
                .with_context(|| format!("no terms for {qid}"))?
                .clone(),
        });
    }
    Ok(jobs)
}
