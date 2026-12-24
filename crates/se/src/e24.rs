//! E24 (E24.md, directive 24 Dec §7.2): independent placement of the evidence copy, the data path on one runner.
//!
//! Owners (`se e24-owner`) are separate processes that each hold some logical evidence stores (E13h prefix stores)
//! and return their pages' compressed bytes; they never decode. The coordinator (`se e24-fetch`) maps each candidate
//! page to (store, local page), sends one request per owner per query, restores order, decodes with the store's model
//! and, untimed afterwards, checks every sequence against the monolithic reference. An owner that fails (refused,
//! closed, timeout, wrong generation or request id, bad frame) is marked down and its stores are fetched from their
//! secondary owner; nothing is silently substituted, and a page that no copy can serve is a counted drop.
//!
//! Frames (little endian). Request: magic u32 0xE24A0001, generation u32, request id u64, store id u32, n u32,
//! n x local page u32. Reply: magic u32 0xE24B0001, generation u32, request id u64, status u32 (0 ok, 1 wrong
//! generation, 2 unknown store, 3 page out of range), n u32, n x (tokens u32, bytes u32, payload).

use crate::prefix::PrefixStore;
use anyhow::{bail, ensure, Context, Result};
use std::collections::HashMap;
use std::io::{BufReader, BufWriter, Read, Write};
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

const REQ_MAGIC: u32 = 0xE24A_0001;
const REP_MAGIC: u32 = 0xE24B_0001;

fn rd_u32(r: &mut impl Read) -> Result<u32> {
    let mut b = [0u8; 4];
    r.read_exact(&mut b)?;
    Ok(u32::from_le_bytes(b))
}

fn rd_u64(r: &mut impl Read) -> Result<u64> {
    let mut b = [0u8; 8];
    r.read_exact(&mut b)?;
    Ok(u64::from_le_bytes(b))
}

/// Owner: serve the given (store id, path) pairs on a Unix socket until the process is killed.
pub fn serve(stores: &[(u32, PathBuf)], generation: u32, sock: &Path) -> Result<()> {
    let mut held: HashMap<u32, PrefixStore> = HashMap::new();
    for (id, p) in stores {
        let s = PrefixStore::open(p)?;
        s.advise_random()?;
        held.insert(*id, s);
    }
    let _ = std::fs::remove_file(sock);
    let l = UnixListener::bind(sock).with_context(|| format!("bind {}", sock.display()))?;
    for conn in l.incoming() {
        let conn = conn?;
        let held = &held;
        // one connection per coordinator; requests on it are served in order
        std::thread::scope(|sc| {
            sc.spawn(move || {
                let _ = handle(conn, held, generation);
            });
        });
    }
    Ok(())
}

fn handle(conn: UnixStream, held: &HashMap<u32, PrefixStore>, generation: u32) -> Result<()> {
    let mut r = BufReader::new(conn.try_clone()?);
    let mut w = BufWriter::new(conn);
    loop {
        let magic = match rd_u32(&mut r) {
            Ok(m) => m,
            Err(_) => return Ok(()),
        };
        ensure!(magic == REQ_MAGIC, "bad request magic");
        let (g, rid, sid, n) = (
            rd_u32(&mut r)?,
            rd_u64(&mut r)?,
            rd_u32(&mut r)?,
            rd_u32(&mut r)? as usize,
        );
        let mut pages = Vec::with_capacity(n);
        for _ in 0..n {
            pages.push(rd_u32(&mut r)? as usize);
        }
        let status = if g != generation {
            1
        } else if let Some(s) = held.get(&sid) {
            if pages.iter().any(|&d| d >= s.pages) {
                3
            } else {
                0
            }
        } else {
            2
        };
        w.write_all(&REP_MAGIC.to_le_bytes())?;
        w.write_all(&generation.to_le_bytes())?;
        w.write_all(&rid.to_le_bytes())?;
        w.write_all(&(status as u32).to_le_bytes())?;
        if status != 0 {
            w.write_all(&0u32.to_le_bytes())?;
            w.flush()?;
            continue;
        }
        let s = &held[&sid];
        for &d in &pages {
            s.prefetch(d)?; // batched read-ahead for the whole request before the payloads are touched
        }
        w.write_all(&(n as u32).to_le_bytes())?;
        for &d in &pages {
            let (b, toks) = s.locate(d)?;
            w.write_all(&(toks as u32).to_le_bytes())?;
            w.write_all(&(b.len() as u32).to_le_bytes())?;
            w.write_all(b)?;
        }
        w.flush()?;
    }
}

pub struct StoreSpec {
    pub id: u32,
    pub path: PathBuf,
    pub owners: Vec<usize>,
}

struct Conn {
    r: BufReader<UnixStream>,
    w: BufWriter<UnixStream>,
}

fn connect(sock: &Path, timeout: Duration) -> Result<Conn> {
    let s = UnixStream::connect(sock).with_context(|| format!("connect {}", sock.display()))?;
    s.set_read_timeout(Some(timeout))?;
    s.set_write_timeout(Some(timeout))?;
    Ok(Conn {
        r: BufReader::new(s.try_clone()?),
        w: BufWriter::new(s),
    })
}

/// One owner round trip: (tokens, compressed bytes) per requested page, in request order.
fn call(
    c: &mut Conn,
    generation: u32,
    rid: u64,
    sid: u32,
    pages: &[u32],
) -> Result<Vec<(usize, Vec<u8>)>> {
    c.w.write_all(&REQ_MAGIC.to_le_bytes())?;
    c.w.write_all(&generation.to_le_bytes())?;
    c.w.write_all(&rid.to_le_bytes())?;
    c.w.write_all(&sid.to_le_bytes())?;
    c.w.write_all(&(pages.len() as u32).to_le_bytes())?;
    for p in pages {
        c.w.write_all(&p.to_le_bytes())?;
    }
    c.w.flush()?;
    ensure!(rd_u32(&mut c.r)? == REP_MAGIC, "bad reply magic");
    ensure!(rd_u32(&mut c.r)? == generation, "wrong generation in reply");
    ensure!(rd_u64(&mut c.r)? == rid, "reply for another request");
    let status = rd_u32(&mut c.r)?;
    if status != 0 {
        bail!("owner status {status}");
    }
    let n = rd_u32(&mut c.r)? as usize;
    ensure!(
        n == pages.len(),
        "reply count {n} for {} pages",
        pages.len()
    );
    let mut out = Vec::with_capacity(n);
    for _ in 0..n {
        let (t, b) = (rd_u32(&mut c.r)? as usize, rd_u32(&mut c.r)? as usize);
        let mut buf = vec![0u8; b];
        c.r.read_exact(&mut buf)?;
        out.push((t, buf));
    }
    Ok(out)
}

pub struct FetchReport {
    pub latencies_ms: Vec<f64>,
    pub requests: usize,
    pub pages: usize,
    pub bytes: usize,
    pub owner_calls: usize,
    pub failovers: usize,
    pub drops: usize,
    pub owners_marked_down: Vec<usize>,
    pub mismatches: usize,
    pub checked: usize,
}

/// Coordinator. `requests`: lists of global page ids (merged order); `stores` in merged order with their owners
/// (primary first); `socks[o]` is owner o's socket. With `control`, pages are read in-process from the stores
/// (the matched process-separated reference is the owner path; this is the monolithic one) instead of from owners.
pub fn fetch(
    stores: &[StoreSpec],
    socks: &[PathBuf],
    requests: &[Vec<usize>],
    generation: u32,
    timeout: Duration,
    control: bool,
    verify: bool,
) -> Result<FetchReport> {
    let open: Vec<PrefixStore> = stores
        .iter()
        .map(|s| PrefixStore::open(&s.path))
        .collect::<Result<_>>()?;
    for s in &open {
        s.advise_random()?;
    }
    let mut firsts = vec![0usize];
    for s in &open {
        firsts.push(firsts.last().unwrap() + s.pages);
    }
    let total = *firsts.last().unwrap();
    let mut conns: Vec<Option<Conn>> = socks.iter().map(|_| None).collect();
    let mut down = vec![false; socks.len()];
    let mut rep = FetchReport {
        latencies_ms: Vec::with_capacity(requests.len()),
        requests: requests.len(),
        pages: 0,
        bytes: 0,
        owner_calls: 0,
        failovers: 0,
        drops: 0,
        owners_marked_down: vec![],
        mismatches: 0,
        checked: 0,
    };
    let mut decoded: Vec<Vec<Vec<u16>>> =
        Vec::with_capacity(if verify { requests.len() } else { 0 });
    let mut out = Vec::new();
    for (qi, req) in requests.iter().enumerate() {
        let t0 = Instant::now();
        // group by store, keeping each page's slot in the request
        let mut by: HashMap<usize, (Vec<u32>, Vec<usize>)> = HashMap::new();
        for (slot, &d) in req.iter().enumerate() {
            ensure!(d < total, "page {d} out of range ({total} pages)");
            let i = firsts.partition_point(|&f| f <= d) - 1;
            let e = by.entry(i).or_default();
            e.0.push((d - firsts[i]) as u32);
            e.1.push(slot);
        }
        let mut slots: Vec<Option<(usize, Vec<u8>)>> = vec![None; req.len()];
        let mut keys: Vec<usize> = by.keys().copied().collect();
        keys.sort_unstable();
        for i in keys {
            let (pages, where_) = &by[&i];
            if control {
                // matched to the owners: batched read-ahead for the request's pages before they are touched
                for &p in pages.iter() {
                    open[i].prefetch(p as usize)?;
                }
                for (k, &p) in pages.iter().enumerate() {
                    let (b, t) = open[i].locate(p as usize)?;
                    slots[where_[k]] = Some((t, b.to_vec()));
                }
                continue;
            }
            let mut got = None;
            for (attempt, &o) in stores[i].owners.iter().enumerate() {
                if down[o] {
                    continue;
                }
                let r = (|| -> Result<Vec<(usize, Vec<u8>)>> {
                    if conns[o].is_none() {
                        conns[o] = Some(connect(&socks[o], timeout)?);
                    }
                    rep.owner_calls += 1;
                    call(
                        conns[o].as_mut().unwrap(),
                        generation,
                        ((qi as u64) << 16) | i as u64,
                        stores[i].id,
                        pages,
                    )
                })();
                match r {
                    Ok(v) => {
                        if attempt > 0 {
                            rep.failovers += 1; // served by a secondary copy
                        }
                        got = Some(v);
                        break;
                    }
                    Err(_) => {
                        down[o] = true; // health: a failed owner is not retried within the run
                        conns[o] = None;
                        rep.owners_marked_down.push(o);
                    }
                }
            }
            match got {
                Some(v) => {
                    for (k, x) in v.into_iter().enumerate() {
                        slots[where_[k]] = Some(x);
                    }
                }
                None => rep.drops += pages.len(),
            }
        }
        // restore order and decode (the coordinator's work, timed)
        let mut dec = Vec::with_capacity(req.len());
        for (slot, &d) in req.iter().enumerate() {
            if let Some((t, b)) = &slots[slot] {
                let i = firsts.partition_point(|&f| f <= d) - 1;
                open[i].model().decode(b, *t, &mut out)?;
                rep.pages += 1;
                rep.bytes += b.len();
                if verify {
                    dec.push(out.clone());
                }
            } else if verify {
                dec.push(Vec::new());
            }
        }
        rep.latencies_ms.push(t0.elapsed().as_secs_f64() * 1e3);
        if verify {
            decoded.push(dec);
        }
    }
    if verify {
        // untimed: every selected sequence against the monolithic reference (duplicates and last records included)
        let mut refv = Vec::new();
        for (req, dec) in requests.iter().zip(&decoded) {
            for (&d, got) in req.iter().zip(dec) {
                let i = firsts.partition_point(|&f| f <= d) - 1;
                open[i].get(d - firsts[i], &mut refv)?;
                rep.checked += 1;
                if *got != refv {
                    rep.mismatches += 1;
                }
            }
        }
    }
    rep.owners_marked_down.sort_unstable();
    rep.owners_marked_down.dedup();
    Ok(rep)
}
