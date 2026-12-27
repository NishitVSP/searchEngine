//! E50 (27B, REGISTRY-27B.md): the E42 champion frame served from the E38 handler (opt-in engine `c`), with exact
//! selected completions held in a bounded per-process table and an explicit release.
//!
//! - Engine C passes the same strict checks as U (validated manifest, verified bounds, no bypass, local proof) plus a
//!   champion manifest bound to the generation (verified once at startup; its time is reported as startup latency).
//! - Every C request names its request ID, logical shard and generation; a shallow C reply carries the full
//!   12 + 12n E42 frame as lowercase hex with its true size.
//! - `complete` returns the exact lexical scores of permitted nominees of an earlier parent (same generation, shard,
//!   request ID and query), each checked against its [lo, hi]; `release` discards a parent. A missing, expired or
//!   overloaded entry is a typed retryable error, never a guessed score.

use std::collections::HashMap;
use std::sync::Mutex;
use std::time::{Duration, Instant};

use anyhow::{bail, ensure, Result};

/// Default capacity per shard process and lifetime of an outstanding parent.
pub const CAPACITY: usize = 512;
pub const TTL: Duration = Duration::from_secs(5);
/// Byte bound of the table (query text + 12 bytes per nominee + fixed overhead per entry).
pub const MAX_BYTES: usize = 512 * 1024;

pub type Key = (String, u32, u64);

#[derive(Clone, Debug)]
struct Entry {
    q: String,
    nominees: Vec<(u32, u32, u32)>,
    at: Instant,
    bytes: usize,
}

/// The bounded outstanding-parent table.
#[derive(Debug)]
pub struct Table {
    inner: Mutex<(HashMap<Key, Entry>, usize)>,
    pub capacity: usize,
    pub ttl: Duration,
    pub max_bytes: usize,
}

/// Why a completion could not be served (all retryable from a fresh parent).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Miss {
    Unknown,
    Expired,
    QueryChanged,
}

impl Table {
    pub fn new(capacity: usize, ttl: Duration, max_bytes: usize) -> Self {
        Self {
            inner: Mutex::new((HashMap::new(), 0)),
            capacity,
            ttl,
            max_bytes,
        }
    }

    fn purge(&self, g: &mut (HashMap<Key, Entry>, usize), now: Instant) {
        let ttl = self.ttl;
        let mut freed = 0;
        g.0.retain(|_, e| {
            let keep = now.duration_since(e.at) < ttl;
            if !keep {
                freed += e.bytes;
            }
            keep
        });
        g.1 -= freed;
    }

    /// Stores a parent's permitted nominees; false when the table is full (the parent can still be used, but a
    /// later completion gets a retryable miss).
    pub fn insert(&self, key: Key, q: &str, nominees: &[(u32, u32, u32)]) -> bool {
        let now = Instant::now();
        let mut g = self.inner.lock().unwrap();
        self.purge(&mut g, now);
        let bytes = 64 + q.len() + 12 * nominees.len();
        if g.0.contains_key(&key) || g.0.len() >= self.capacity || g.1 + bytes > self.max_bytes {
            return false;
        }
        g.1 += bytes;
        g.0.insert(
            key,
            Entry {
                q: q.to_string(),
                nominees: nominees.to_vec(),
                at: now,
                bytes,
            },
        );
        true
    }

    /// Removes and returns a parent's nominees when the query matches (a completion consumes the parent).
    pub fn take(&self, key: &Key, q: &str) -> std::result::Result<Vec<(u32, u32, u32)>, Miss> {
        let now = Instant::now();
        let mut g = self.inner.lock().unwrap();
        let Some(e) = g.0.get(key) else {
            return Err(Miss::Unknown);
        };
        if now.duration_since(e.at) >= self.ttl {
            let b = e.bytes;
            g.0.remove(key);
            g.1 -= b;
            return Err(Miss::Expired);
        }
        if e.q != q {
            return Err(Miss::QueryChanged);
        }
        let e = g.0.remove(key).unwrap();
        g.1 -= e.bytes;
        Ok(e.nominees)
    }

    pub fn release(&self, key: &Key) -> bool {
        let mut g = self.inner.lock().unwrap();
        match g.0.remove(key) {
            Some(e) => {
                g.1 -= e.bytes;
                true
            }
            None => false,
        }
    }

    /// (entries, bytes) after purging expired parents.
    pub fn stats(&self) -> (usize, usize) {
        let mut g = self.inner.lock().unwrap();
        self.purge(&mut g, Instant::now());
        (g.0.len(), g.1)
    }
}

pub fn hex(b: &[u8]) -> String {
    let mut s = String::with_capacity(2 * b.len());
    for x in b {
        s.push_str(&format!("{x:02x}"));
    }
    s
}

pub fn unhex(s: &str) -> Result<Vec<u8>> {
    ensure!(s.len().is_multiple_of(2), "odd hex length");
    (0..s.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&s[i..i + 2], 16).map_err(|e| anyhow::anyhow!("hex: {e}")))
        .collect()
}

/// The checks every C request passes before any work: logical shard and generation present and current, route a
/// set of distinct ranges below nr.
pub fn check_request(
    v: &serde_json::Value,
    shard: u32,
    generation: &str,
    nr: u32,
) -> Result<(u64, Vec<u32>)> {
    let id = v
        .get("id")
        .and_then(|x| x.as_u64())
        .ok_or_else(|| anyhow::anyhow!("C requests need an integer id"))?;
    let s = v
        .get("shard")
        .and_then(|x| x.as_u64())
        .ok_or_else(|| anyhow::anyhow!("C requests need the logical shard"))?;
    ensure!(
        s <= u32::MAX as u64 && s as u32 == shard,
        "request for logical shard {s}, this is {shard}"
    );
    let g = v
        .get("gen")
        .and_then(|x| x.as_str())
        .ok_or_else(|| anyhow::anyhow!("C requests need the generation"))?;
    ensure!(g == generation, "stale generation {g}");
    let mut route = Vec::new();
    if let Some(r) = v.get("route") {
        let a = r
            .as_array()
            .ok_or_else(|| anyhow::anyhow!("route must be an array"))?;
        let mut seen = 0u64;
        for x in a {
            let r = x
                .as_u64()
                .ok_or_else(|| anyhow::anyhow!("route entries must be integers"))?;
            ensure!(
                r < nr as u64 && r < 64,
                "route names a range outside 0..{nr}"
            );
            ensure!(seen & (1 << r) == 0, "duplicate range {r} in the route");
            seen |= 1 << r;
            route.push(r as u32);
        }
    }
    Ok((id, route))
}

/// Completion targets: distinct, each one of the parent's permitted nominees (returned with their bounds).
pub fn check_targets(docs: &[u64], permitted: &[(u32, u32, u32)]) -> Result<Vec<(u32, u32, u32)>> {
    ensure!(
        !docs.is_empty() && docs.len() <= permitted.len(),
        "completion size"
    );
    let mut out = Vec::with_capacity(docs.len());
    for &d in docs {
        ensure!(d <= u32::MAX as u64, "doc out of range");
        let d = d as u32;
        ensure!(
            !out.iter().any(|x: &(u32, u32, u32)| x.0 == d),
            "duplicate completion target {d}"
        );
        match permitted.iter().find(|x| x.0 == d) {
            Some(&x) => out.push(x),
            None => bail!("doc {d} was not nominated by this parent"),
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn table_bounds_expiry_release_and_query_binding() {
        let t = Table::new(2, Duration::from_millis(50), 10_000);
        let k = |p: u64| ("g".to_string(), 3u32, p);
        assert!(t.insert(k(1), "a b", &[(5, 1, 2)]));
        assert!(t.insert(k(2), "c", &[(6, 1, 3)]));
        assert!(!t.insert(k(3), "d", &[]), "capacity");
        assert!(!t.insert(k(1), "a b", &[]), "duplicate parent");
        assert_eq!(t.take(&k(2), "other"), Err(Miss::QueryChanged));
        assert_eq!(t.take(&k(2), "c"), Ok(vec![(6, 1, 3)]));
        assert_eq!(t.take(&k(2), "c"), Err(Miss::Unknown), "consumed");
        assert!(t.release(&k(1)) && !t.release(&k(1)));
        assert_eq!(t.stats(), (0, 0));
        assert!(t.insert(k(4), "x", &[(1, 1, 1)]));
        std::thread::sleep(Duration::from_millis(60));
        assert_eq!(t.take(&k(4), "x"), Err(Miss::Expired));
        assert_eq!(t.stats(), (0, 0));
        let small = Table::new(10, TTL, 100);
        assert!(small.insert(k(1), "q", &[(1, 1, 1)]));
        assert!(
            !small.insert(k(2), &"y".repeat(64), &[(1, 1, 1)]),
            "byte bound"
        );
    }

    #[test]
    fn requests_and_targets_are_checked() {
        let ok = json!({"id": 7, "shard": 2, "gen": "abc", "route": [3, 1]});
        assert_eq!(check_request(&ok, 2, "abc", 64).unwrap(), (7, vec![3, 1]));
        for bad in [
            json!({"id": 7, "gen": "abc"}),
            json!({"id": 7, "shard": 1, "gen": "abc"}),
            json!({"id": 7, "shard": 2, "gen": "old"}),
            json!({"id": 7, "shard": 2}),
            json!({"shard": 2, "gen": "abc"}),
            json!({"id": -1, "shard": 2, "gen": "abc"}),
            json!({"id": 7, "shard": 2, "gen": "abc", "route": [64]}),
            json!({"id": 7, "shard": 2, "gen": "abc", "route": [3, 3]}),
            json!({"id": 7, "shard": 4294967298u64, "gen": "abc"}),
        ] {
            assert!(check_request(&bad, 2, "abc", 64).is_err(), "{bad}");
        }
        let p = [(10, 5, 9), (11, 4, 8)];
        assert_eq!(
            check_targets(&[11, 10], &p).unwrap(),
            vec![(11, 4, 8), (10, 5, 9)]
        );
        assert!(check_targets(&[10, 10], &p).is_err());
        assert!(check_targets(&[12], &p).is_err());
        assert!(check_targets(&[], &p).is_err());
        assert!(check_targets(&[1u64 << 33], &p).is_err());
        assert_eq!(unhex(&hex(&[0, 255, 16])).unwrap(), vec![0, 255, 16]);
        assert!(unhex("abc").is_err() && unhex("zz").is_err());
    }
}
