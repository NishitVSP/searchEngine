//! E38 (26A): one shared request function for the live servers (`se e17-serve` and the multi-worker `se e38-serve`)
//! and the bench, so the measured U path (router-bound reuse, local proof, at most one no-floor retry) is the path
//! that actually serves. Engines:
//! - `u`: strict U. Requires a manifest that validates against the opened generation (and, when given, a stamp from
//!   `se e38-verify` binding the full streaming content digests); a foreign or stale table is a startup error.
//! - `r`: the R rollback (same proof and retry, bounds built from the postings).
//! - `legacy`: the original `e17_domain` + `e17_shallow` path, kept for reproducing 25A.
//! - `c` (27B E50): strict U plus the E42 champion frame of the omitted ranges (see `crate::e50`); requires
//!   [`Server::with_champions`] before serving.

use std::path::{Path, PathBuf};

use anyhow::{bail, Context, Result};
use serde_json::{json, Value};

use crate::e31::{self, Arm, Manifest, Opts, Phases};
use crate::index::Index;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Engine {
    U,
    R,
    Legacy,
    C,
}

impl std::str::FromStr for Engine {
    type Err = anyhow::Error;
    fn from_str(s: &str) -> Result<Self> {
        Ok(match s {
            "u" => Engine::U,
            "r" => Engine::R,
            "legacy" => Engine::Legacy,
            "c" => Engine::C,
            _ => bail!("engine must be u, r, legacy or c"),
        })
    }
}

/// CLOCK_MONOTONIC nanoseconds (comparable with Python's time.monotonic_ns on Linux).
#[cfg(target_os = "linux")]
pub fn mono_ns() -> u64 {
    e31::cpu_ns(libc::CLOCK_MONOTONIC)
}

#[cfg(not(target_os = "linux"))]
pub fn mono_ns() -> u64 {
    0
}

/// A non-cryptographic 64-bit streaming content digest (8-byte words, multiply-xorshift), for detecting a swapped,
/// truncated or rewritten file. Returns (digest, bytes).
pub fn content_digest(p: &Path) -> Result<(u64, u64)> {
    use std::io::Read;
    let mut f = std::fs::File::open(p).with_context(|| format!("open {}", p.display()))?;
    let mut buf = vec![0u8; 8 << 20];
    let (mut h, mut n) = (0x243f_6a88_85a3_08d3u64, 0u64);
    loop {
        let r = f.read(&mut buf)?;
        if r == 0 {
            break;
        }
        let (words, tail) = buf[..r].as_chunks::<8>();
        for c in words {
            let w = u64::from_le_bytes(*c);
            h = (h ^ w).wrapping_mul(0x9e37_79b9_7f4a_7c15);
            h ^= h >> 29;
        }
        for &b in tail {
            h = (h ^ b as u64).wrapping_mul(0x100_0000_01b3);
        }
        n += r as u64;
    }
    h ^= n;
    h = h.wrapping_mul(0xff51_afd7_ed55_8ccd);
    h ^= h >> 33;
    Ok((h, n))
}

/// The files that make up one immutable generation (postings, terms, docs, origin, kth tables, range table, meta).
pub fn generation_files(dir: &Path) -> Result<Vec<PathBuf>> {
    let mut v = Vec::new();
    for e in std::fs::read_dir(dir)? {
        let p = e?.path();
        let name = p.file_name().unwrap().to_string_lossy().into_owned();
        let keep = name == crate::format::POSTINGS
            || name == crate::format::TERMS
            || name == crate::format::DOCS
            || name == crate::format::ORIGIN
            || name == crate::format::META
            || (name.starts_with("kth") && name.ends_with(".bin"))
            || (name.starts_with("rstats-") && name.ends_with(".bin"));
        if keep {
            v.push(p);
        }
    }
    v.sort();
    Ok(v)
}

/// `se e38-verify`: stream every generation file, compare with the digests in the manifest's `files` (written by
/// `--full` manifests) or, if the manifest has none, record them; write a stamp binding names, sizes, mtimes and
/// digests to the manifest's own digest.
pub fn verify_generation(dir: &Path, manifest: &Path, stamp: &Path) -> Result<Value> {
    let (mdig, _) = content_digest(manifest)?;
    let m: Value = serde_json::from_slice(&std::fs::read(manifest)?)?;
    let want = m.get("files").and_then(|f| f.as_array()).cloned();
    let mut files = Vec::new();
    for p in generation_files(dir)? {
        let (d, n) = content_digest(&p)?;
        let name = p.file_name().unwrap().to_string_lossy().into_owned();
        let mtime = std::fs::metadata(&p)?
            .modified()?
            .duration_since(std::time::UNIX_EPOCH)?
            .as_secs();
        files
            .push(json!({"name": name, "bytes": n, "digest": format!("{d:016x}"), "mtime": mtime}));
    }
    if let Some(w) = &want {
        for f in w {
            let hit = files.iter().find(|x| x["name"] == f["name"]);
            match hit {
                Some(x) if x["digest"] == f["digest"] && x["bytes"] == f["bytes"] => {}
                _ => bail!("generation file {} differs from the manifest", f["name"]),
            }
        }
    }
    let out = json!({"manifest_digest": format!("{mdig:016x}"), "files": files, "checked_against_manifest": want.is_some()});
    std::fs::write(stamp, serde_json::to_vec_pretty(&out)?)?;
    Ok(out)
}

/// Cheap startup check of a stamp: same manifest digest, and every file's size and mtime unchanged since the full
/// streaming verification.
pub fn check_stamp(dir: &Path, manifest: &Path, stamp: &Path) -> Result<()> {
    let (mdig, _) = content_digest(manifest)?;
    let s: Value = serde_json::from_slice(&std::fs::read(stamp)?)?;
    if s["manifest_digest"] != format!("{mdig:016x}") {
        bail!("stamp belongs to another manifest");
    }
    for f in s["files"].as_array().context("stamp files")? {
        let p = dir.join(f["name"].as_str().context("name")?);
        let md = std::fs::metadata(&p)?;
        let mtime = md
            .modified()?
            .duration_since(std::time::UNIX_EPOCH)?
            .as_secs();
        if md.len() != f["bytes"].as_u64().unwrap_or(u64::MAX)
            || mtime != f["mtime"].as_u64().unwrap_or(0)
        {
            bail!("{} changed since its streaming verification", p.display());
        }
    }
    Ok(())
}

/// One serving process's immutable state.
pub struct Server {
    pub ix: Index,
    pub engine: Engine,
    pub nranges: u32,
    pub reuse_ok: bool,
    pub generation: String,
    /// engine C only: the logical shard this process serves, its outstanding-parent table, the startup check time
    pub logical_shard: Option<u32>,
    pub table: Option<crate::e50::Table>,
    pub champion_verify_s: Option<f64>,
}

impl Server {
    pub fn open(
        dir: &Path,
        nranges: u32,
        floor: bool,
        engine: Engine,
        manifest: Option<&Path>,
        stamp: Option<&Path>,
    ) -> Result<Self> {
        let mut ix = Index::open(dir)?;
        ix.opts.floor = floor;
        let mut reuse_ok = false;
        let mut generation = "unbound".to_string();
        if let Some(mp) = manifest {
            let m: Manifest = serde_json::from_slice(&std::fs::read(mp)?)?;
            let why = e31::validate_manifest(&ix, dir, &m)?;
            if let Some(st) = stamp {
                check_stamp(dir, mp, st)?;
            }
            let (d, _) = content_digest(mp)?;
            generation = format!("{d:016x}");
            match why {
                None => reuse_ok = true,
                Some(w) if matches!(engine, Engine::U | Engine::C) => {
                    bail!("strict U refuses this generation: {w}")
                }
                Some(_) => {}
            }
        } else if matches!(engine, Engine::U | Engine::C) {
            bail!("strict U needs --manifest");
        }
        if matches!(engine, Engine::U | Engine::C) && m_stamp_required() && stamp.is_none() {
            bail!("strict U needs --stamp (SE_E38_REQUIRE_STAMP is set)");
        }
        Ok(Self {
            ix,
            engine,
            nranges,
            reuse_ok,
            generation,
            logical_shard: None,
            table: None,
            champion_verify_s: None,
        })
    }

    /// Engine C: verify the champion manifest against this generation (timed as startup), open the sidecar reader
    /// and the outstanding-parent table, and bind the logical shard. Any other engine refuses.
    pub fn with_champions(
        mut self,
        dir: &Path,
        champion_manifest: &Path,
        stamp: Option<&Path>,
        io: crate::e42::ChampionIo,
        logical_shard: u32,
    ) -> Result<Self> {
        if self.engine != Engine::C {
            bail!("champions are served by engine c only");
        }
        let t = std::time::Instant::now();
        match stamp {
            // the sidecar streamed against the manifest; the base files' digests bound to the generation's stamp
            Some(st) => {
                crate::e42::verify_manifest(&self.ix, dir, champion_manifest, self.nranges, false)?;
                champions_bound_to_stamp(champion_manifest, st)?;
            }
            // no stamp: stream every file of the champion manifest
            None => {
                crate::e42::verify_manifest(&self.ix, dir, champion_manifest, self.nranges, true)?
            }
        }
        self.champion_verify_s = Some(t.elapsed().as_secs_f64());
        self.ix.e40 = Some(crate::e40::Sidecar::open(dir, self.nranges)?);
        self.ix.e42 = crate::e42::Nomination::Stream;
        self.ix.e42_reader = Some(crate::e42::ListReader::open(dir, self.nranges, io)?);
        self.ix.e50_frame = true;
        self.logical_shard = Some(logical_shard);
        self.table = Some(crate::e50::Table::new(
            crate::e50::CAPACITY,
            crate::e50::TTL,
            crate::e50::MAX_BYTES,
        ));
        Ok(self)
    }

    /// Handle one JSON request; every malformed or stale request gets an explicit error reply.
    pub fn handle(&self, v: &Value) -> Value {
        match self.try_handle(v) {
            Ok(r) => r,
            Err(e) => {
                json!({"id": v.get("id").cloned().unwrap_or(Value::Null), "error": e.to_string(), "gen": self.generation})
            }
        }
    }

    fn try_handle(&self, v: &Value) -> Result<Value> {
        let id = v.get("id").cloned().context("missing id")?;
        let q = v["q"].as_str().context("q must be a string")?;
        if self.engine == Engine::C {
            return self.handle_c(v, q);
        }
        let k = uint(v, "k", 160)? as usize;
        let m = uint(v, "m", 4)? as usize;
        if !(1..=4096).contains(&k) || !(1..=256).contains(&m) {
            bail!("unsupported m or k");
        }
        if let Some(g) = v.get("gen").and_then(|g| g.as_str()) {
            if g != self.generation {
                bail!("stale generation {g}");
            }
        }
        let nr = self.nranges;
        let t0 = mono_ns();
        let c0 = e31::thread_ns();
        let hits =
            |h: &[(u64, u32, u32)]| h.iter().map(|x| json!([x.0, x.1, x.2])).collect::<Vec<_>>();
        let reply = match v["op"].as_str() {
            Some("shallow") => {
                let route = ints(v, "route")?;
                if route.iter().any(|&r| r >= nr as u64) {
                    bail!("route names a range outside 0..{nr}");
                }
                let route: Vec<u32> = route.into_iter().map(|r| r as u32).collect();
                let budget = uint(v, "budget", 4)? as u32;
                match self.engine {
                    Engine::Legacy => {
                        let dom = self.ix.e17_domain(q, nr, budget, &route);
                        let (rh, certs, _) = self.ix.e17_shallow(q, m, k, nr, &dom);
                        let h: Vec<(u64, u32, u32)> = rh
                            .iter()
                            .map(|x| (self.ix.ext_id(x.doc), x.score, x.doc))
                            .collect();
                        json!({"id": id, "engine": "legacy", "retained": hits(&h), "certs": certs, "domain": dom})
                    }
                    Engine::C => bail!("engine c is handled by handle_c"),
                    e => {
                        let arm = if e == Engine::U { Arm::U } else { Arm::R };
                        let mut ph = Phases::default();
                        let r = self.ix.e31_request(
                            q,
                            arm,
                            &route,
                            budget,
                            Opts { m, k, nranges: nr },
                            self.reuse_ok,
                            None,
                            false,
                            &mut ph,
                        )?;
                        if e == Engine::U && r.bypass {
                            bail!("strict U bypassed the stored bounds");
                        }
                        if !r.proof_ok {
                            bail!("unresolved local proof after the retry");
                        }
                        json!({"id": id, "engine": if e == Engine::U {"u"} else {"r"}, "retained": hits(&r.hits), "certs": r.certs,
                               "domain": r.domain, "retried": r.retried, "proof_first": r.proof_first,
                               "proof_ok": r.proof_ok, "bypass": r.bypass, "fallback": r.e48_fallback,
                               "digest": format!("{:016x}", r.digest)})
                    }
                }
            }
            Some("repair") => {
                let rs = ints(v, "ranges")?;
                if rs.iter().any(|&r| r >= nr as u64) {
                    bail!("repair names a range outside 0..{nr}");
                }
                let rs: Vec<usize> = rs.into_iter().map(|r| r as usize).collect();
                let fl = uint(v, "floor", 0)? as u32;
                let (h, _) = self.ix.e17_repair(q, k, nr, &rs, fl);
                let h: Vec<(u64, u32, u32)> = h
                    .iter()
                    .map(|x| (self.ix.ext_id(x.doc), x.score, x.doc))
                    .collect();
                json!({"id": id, "hits": hits(&h)})
            }
            Some("b0") => {
                let route: Vec<u32> = ints(v, "route")?.into_iter().map(|r| r as u32).collect();
                let budget = uint(v, "budget", 4)? as u32;
                let dom = self.ix.e17_domain(q, nr, budget, &route);
                let (h, _) = self.ix.e17_exact(q, k, nr, &dom);
                let h: Vec<(u64, u32, u32)> = h
                    .iter()
                    .map(|x| (self.ix.ext_id(x.doc), x.score, x.doc))
                    .collect();
                json!({"id": id, "hits": hits(&h)})
            }
            _ => bail!("unknown op"),
        };
        let mut reply = reply;
        reply["gen"] = json!(self.generation);
        reply["us"] = json!((mono_ns() - t0) as f64 / 1e3);
        reply["cpu_ns"] = json!(e31::thread_ns().saturating_sub(c0));
        Ok(reply)
    }
}

impl Server {
    /// Engine C: every request bound to (request ID, logical shard, generation); ops shallow / complete / release.
    fn handle_c(&self, v: &Value, q: &str) -> Result<Value> {
        let shard = self
            .logical_shard
            .context("engine c was not bound to champions")?;
        let table = self
            .table
            .as_ref()
            .context("engine c has no completion table")?;
        let nr = self.nranges;
        let (id, route) = crate::e50::check_request(v, shard, &self.generation, nr)?;
        let t0 = mono_ns();
        let c0 = e31::thread_ns();
        let k = uint(v, "k", 160)? as usize;
        let m = uint(v, "m", 4)? as usize;
        if k != 160 || m != 4 {
            bail!("engine c serves m = 4, k = 160 only");
        }
        let mut reply = match v["op"].as_str() {
            Some("shallow") => {
                let budget = uint(v, "budget", 4)?;
                if budget > nr as u64 {
                    bail!("budget above the range count");
                }
                let mut ph = Phases::default();
                let r = self.ix.e31_request(
                    q,
                    Arm::E,
                    &route,
                    budget as u32,
                    Opts { m, k, nranges: nr },
                    self.reuse_ok,
                    None,
                    false,
                    &mut ph,
                )?;
                if r.bypass {
                    bail!("strict U bypassed the stored bounds");
                }
                if !r.proof_ok {
                    bail!("unresolved local proof after the retry");
                }
                let frame = r.frame.as_ref().context("no champion frame")?;
                let stored = !r.nominees.is_empty()
                    && table.insert((self.generation.clone(), shard, id), q, &r.nominees);
                let hits = r
                    .hits
                    .iter()
                    .map(|x| json!([x.0, x.1, x.2]))
                    .collect::<Vec<_>>();
                json!({"id": id, "engine": "c", "shard": shard, "retained": hits, "certs": r.certs, "domain": r.domain,
                       "retried": r.retried, "proof_first": r.proof_first, "digest": format!("{:016x}", r.digest),
                       "frame": crate::e50::hex(frame), "frame_bytes": frame.len(),
                       "omitted_coverage": if r.nom_fallback { "unknown (fallback)" } else { "bounded" },
                       "completion_stored": stored})
            }
            Some("complete") => {
                let parent = uint(v, "parent", u64::MAX)?;
                let docs = ints(v, "docs")?;
                let key = (self.generation.clone(), shard, parent);
                let permitted = match table.take(&key, q) {
                    Ok(p) => p,
                    Err(miss) => {
                        return Ok(
                            json!({"id": id, "shard": shard, "gen": self.generation, "parent": parent,
                            "error": format!("no outstanding parent: {miss:?}"), "retryable": true}),
                        );
                    }
                };
                let want = crate::e50::check_targets(&docs, &permitted)?;
                let ids: Vec<u32> = want.iter().map(|x| x.0).collect();
                let sums = self.ix.e44_complete(q, &ids)?;
                let mut out = Vec::with_capacity(ids.len());
                for (i, (&(d, lo, hi), &s)) in want.iter().zip(&sums).enumerate() {
                    if s < lo as u64 || s > hi as u64 {
                        bail!("exact score of {d} outside its nominated bounds");
                    }
                    out.push(json!([i, d, self.ix.ext_id(d), s]));
                }
                json!({"id": id, "shard": shard, "parent": parent, "completions": out})
            }
            Some("release") => {
                let parent = uint(v, "parent", u64::MAX)?;
                let gone = table.release(&(self.generation.clone(), shard, parent));
                json!({"id": id, "shard": shard, "parent": parent, "released": gone})
            }
            _ => bail!("engine c ops: shallow, complete, release"),
        };
        let (entries, bytes) = table.stats();
        reply["outstanding"] = json!([entries, bytes]);
        reply["gen"] = json!(self.generation);
        reply["us"] = json!((mono_ns() - t0) as f64 / 1e3);
        reply["cpu_ns"] = json!(e31::thread_ns().saturating_sub(c0));
        Ok(reply)
    }
}

/// 27B E50: every base file the champion manifest names (all but the sidecar itself) must carry the digest and size
/// that the generation's streaming verification recorded in the stamp.
pub fn champions_bound_to_stamp(champion_manifest: &Path, stamp: &Path) -> Result<()> {
    let m: Value = serde_json::from_slice(&std::fs::read(champion_manifest)?)?;
    let st: Value = serde_json::from_slice(&std::fs::read(stamp)?)?;
    let files = st["files"].as_array().context("stamp files")?;
    for (name, want) in m["files"].as_object().context("champion manifest files")? {
        if name.starts_with("rc40-") {
            continue;
        }
        let hit = files
            .iter()
            .find(|f| f["name"] == name.as_str())
            .with_context(|| format!("{name} is not bound by the generation stamp"))?;
        if hit["digest"] != want["digest"] || hit["bytes"] != want["bytes"] {
            bail!("{name}: the champion manifest belongs to another generation");
        }
    }
    Ok(())
}

fn m_stamp_required() -> bool {
    std::env::var("SE_E38_REQUIRE_STAMP").is_ok()
}

fn uint(v: &Value, key: &str, default: u64) -> Result<u64> {
    match v.get(key) {
        None | Some(Value::Null) => Ok(default),
        Some(x) => x
            .as_u64()
            .with_context(|| format!("{key} must be a non-negative integer")),
    }
}

fn ints(v: &Value, key: &str) -> Result<Vec<u64>> {
    match v.get(key) {
        None | Some(Value::Null) => Ok(Vec::new()),
        Some(Value::Array(a)) => a
            .iter()
            .map(|x| {
                x.as_u64()
                    .with_context(|| format!("{key} entries must be integers"))
            })
            .collect(),
        _ => bail!("{key} must be an array"),
    }
}

/// `se e38-serve`: a bounded queue and `workers` threads over one immutable index; one reply line per request (in
/// completion order, each carrying its id). At end of input it drains, then writes per-request server timestamps
/// (CLOCK_MONOTONIC: read, start, done, written) and process counters to `summary`.
pub fn serve(server: &Server, workers: usize, queue: usize, summary: Option<&Path>) -> Result<()> {
    use std::io::{BufRead, Write};
    use std::sync::mpsc;
    let (tx, rx) = mpsc::sync_channel::<(u64, u64, Value)>(queue.max(1));
    let rx = std::sync::Mutex::new(rx);
    let (otx, orx) = mpsc::channel::<(u64, u64, u64, u64, u64, String)>();
    let mut rows: Vec<[u64; 6]> = Vec::new();
    let mut c0 = None;
    let mut marks = Vec::new();
    std::thread::scope(|s| -> Result<()> {
        for _ in 0..workers.max(1) {
            let (rx, otx) = (&rx, otx.clone());
            s.spawn(move || loop {
                let job = { rx.lock().unwrap().recv() };
                let Ok((seq, t_read, v)) = job else { break };
                let t_start = mono_ns();
                let c = e31::thread_ns();
                let r = server.handle(&v);
                let cpu = e31::thread_ns().saturating_sub(c);
                let t_done = mono_ns();
                if otx
                    .send((seq, t_read, t_start, t_done, cpu, r.to_string()))
                    .is_err()
                {
                    break;
                }
            });
        }
        drop(otx);
        let writer = s.spawn(move || -> Result<Vec<[u64; 6]>> {
            let mut out = std::io::stdout().lock();
            let mut rows = Vec::new();
            for (seq, a, b, c, cpu, line) in orx {
                writeln!(out, "{line}")?;
                out.flush()?;
                rows.push([seq, a, b, c, mono_ns(), cpu]);
            }
            Ok(rows)
        });
        let stdin = std::io::stdin();
        for (n, line) in stdin.lock().lines().enumerate() {
            let line = line?;
            let t_read = mono_ns();
            if c0.is_none() {
                c0 = Some(e31::counters());
            }
            let v: Value = serde_json::from_str(&line).unwrap_or_else(
                |e| json!({"id": Value::Null, "op": "invalid", "parse_error": e.to_string()}),
            );
            // a "mark" line (sent by the client after the warm-up replies) snapshots the counters; it gets no reply
            if v["op"] == "mark" {
                marks.push(json!({"at_ns": t_read, "counters": e31::counters()}));
                continue;
            }
            // rows are keyed by the request's own integer id when it has one, else by its line number
            let seq = v["id"].as_u64().unwrap_or(n as u64);
            tx.send((seq, t_read, v)).context("queue closed")?;
        }
        drop(tx);
        rows = writer
            .join()
            .map_err(|_| anyhow::anyhow!("writer panicked"))??;
        Ok(())
    })?;
    let c1 = e31::counters();
    if let Some(p) = summary {
        rows.sort_by_key(|r| r[0]);
        std::fs::write(
            p,
            serde_json::to_vec(
                &json!({"workers": workers, "queue": queue, "engine": format!("{:?}", server.engine),
            "generation": server.generation, "rows": rows, "before": c0, "marks": marks, "after": c1,
            "e65": crate::e65::plan_json()}),
            )?,
        )?;
    }
    Ok(())
}
