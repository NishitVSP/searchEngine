//! E44 (27A): the cost of returning to a shard. A measured pass interleaves follow-up work with the first waves: the
//! follow-up of parent p is issued after `lag` more first-wave requests (residual ones flushed in ordinal order), on the
//! same index, workers and page cache, and waits (bounded) for p's first-wave reply. Kinds:
//! - `local`: the exact local plan at the local accepted K-th key (else open);
//! - `probe`: a hypothetical global cutoff = the j-th accepted local key, j = [1, 4, 16, open][p mod 4];
//! - `proxy`: the old full routed-domain repair at floor 0;
//! - `complete1` / `complete8`: exact scores of the first one / eight emitted nominees (arm E stream first wave), one
//!   ascending cursor per query list (`next_geq`, impact added only on exact ID equality).
//!
//! `noop` runs the same job order and bookkeeping (the plan) without executing the follow-up (the control).

use std::sync::OnceLock;

use anyhow::{bail, Result};

use crate::e31::{counters, thread_ns, Arm, Counters, Opts, Phases, Reply, Req, Row};
use crate::index::Index;
use crate::postings::{Cursor, END};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Kind {
    Local,
    Probe,
    Proxy,
    Complete(usize),
}

impl std::str::FromStr for Kind {
    type Err = anyhow::Error;
    fn from_str(s: &str) -> Result<Self> {
        Ok(match s {
            "local" => Self::Local,
            "probe" => Self::Probe,
            "proxy" => Self::Proxy,
            "complete1" => Self::Complete(1),
            "complete8" => Self::Complete(8),
            _ => bail!("--followup: local | probe | proxy | complete1 | complete8"),
        })
    }
}

pub const PROBE_J: [usize; 4] = [1, 4, 16, 0]; // 0 = open

/// The keyed plan on one shard for a threshold key (score, doc) (None = open): every range whose certificate can reach
/// it under the (score desc, doc asc) order, and the inclusive floor t - 2 (the E31 rule).
pub fn plan(rep: &Reply, kth: Option<(u32, u32)>, rl: u32) -> (Vec<usize>, u32) {
    let need = rep
        .certs
        .iter()
        .filter_map(|&(r, c)| {
            let c = c?;
            match kth {
                None => Some(r),
                Some((t, tdoc)) => (c > t || (c == t && r as u32 * rl <= tdoc)).then_some(r),
            }
        })
        .collect();
    (need, kth.map_or(0, |(t, _)| t.saturating_sub(2)))
}

/// The threshold of a follow-up: (key, j) with j = the accepted rank used (0 = open).
pub fn threshold(kind: Kind, rep: &Reply, p: usize, k: usize) -> (Option<(u32, u32)>, usize) {
    let at = |j: usize| rep.hits.get(j - 1).map(|h| (h.1, h.2));
    match kind {
        Kind::Local => (at(k), if rep.hits.len() >= k { k } else { 0 }),
        Kind::Probe => {
            let j = PROBE_J[p % 4];
            if j == 0 {
                (None, 0)
            } else {
                let t = at(j);
                (t, if t.is_some() { j } else { 0 })
            }
        }
        _ => (None, 0),
    }
}

/// Keeps the hits that beat or equal the threshold key (inclusive): the filtered response.
pub fn filter(hits: &[crate::query::Hit], kth: Option<(u32, u32)>) -> usize {
    match kth {
        None => hits.len(),
        Some((t, tdoc)) => hits
            .iter()
            .filter(|h| h.score > t || (h.score == t && h.doc <= tdoc))
            .count(),
    }
}

impl Index {
    /// Exact query scores of the given internal documents: one ascending cursor per query list. Returns scores in the
    /// caller's order. Rejects duplicates.
    pub fn e44_complete(&self, q: &str, docs: &[u32]) -> Result<Vec<u64>> {
        let mut order: Vec<usize> = (0..docs.len()).collect();
        order.sort_unstable_by_key(|&i| docs[i]);
        if order.windows(2).any(|w| docs[w[0]] == docs[w[1]]) {
            bail!("duplicate completion target");
        }
        let mut sums = vec![0u64; docs.len()];
        let (lists, _) = self.e17_lists(q);
        for (l, w) in lists {
            let mut c = Cursor::new(l, w);
            for &i in &order {
                let d = docs[i];
                if c.doc == END {
                    break;
                }
                if c.doc < d {
                    c.next_geq(d);
                }
                if c.doc == d {
                    sums[i] += c.score() as u64;
                }
            }
        }
        Ok(sums)
    }
}

/// One follow-up's timing row (ordinals only).
#[derive(Clone, Debug, Default)]
pub struct FRow {
    pub ord: usize,
    pub worker: usize,
    pub j: usize,
    pub nranges: usize,
    pub floor: u32,
    pub targets: usize,
    pub returned: usize,
    pub nonempty: bool,
    pub wait_ns: u64,
    pub thread_ns: u64,
    pub start_ns: u64,
    pub finish_ns: u64,
    pub digest: u64,
}

pub const FROW_HEADER: &str = "ord\tworker\tj\tnranges\tfloor\ttargets\treturned\tnonempty\twait_ns\tthread_ns\tstart_ns\tfinish_ns\tdigest";

impl FRow {
    pub fn tsv(&self) -> String {
        format!(
            "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{:016x}",
            self.ord,
            self.worker,
            self.j,
            self.nranges,
            self.floor,
            self.targets,
            self.returned,
            self.nonempty as u8,
            self.wait_ns,
            self.thread_ns,
            self.start_ns,
            self.finish_ns,
            self.digest
        )
    }
}

#[derive(Clone, Copy)]
enum Job {
    First(usize),
    Follow(usize),
}

pub fn jobs(n: usize, lag: usize, eligible: &dyn Fn(usize) -> bool) -> Vec<(bool, usize)> {
    let mut v = Vec::with_capacity(2 * n);
    for i in 0..n {
        v.push((true, i));
        if i >= lag && eligible(i - lag) {
            v.push((false, i - lag));
        }
    }
    for p in n.saturating_sub(lag)..n {
        if lag > 0 && eligible(p) {
            v.push((false, p));
        }
    }
    v
}

/// The measured pass with interleaved follow-ups (closed loop, `workers` threads, atomic ticket over the job list).
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
pub fn run(
    ix: &Index,
    reqs: &[Req],
    arm: Arm,
    o: Opts,
    reuse_ok: bool,
    workers: usize,
    kind: Kind,
    lag: usize,
    noop: bool,
    eligible: &(dyn Fn(usize) -> bool + Sync),
) -> Result<(Vec<Row>, Vec<FRow>, Counters, Counters, u64)> {
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
    use std::sync::Barrier;
    use std::time::{Duration, Instant};
    let n = reqs.len();
    let list: Vec<Job> = jobs(n, lag, eligible)
        .into_iter()
        .map(|(f, i)| if f { Job::First(i) } else { Job::Follow(i) })
        .collect();
    let slots: Vec<OnceLock<Reply>> = (0..n).map(|_| OnceLock::new()).collect();
    let next = AtomicUsize::new(0);
    let failed = AtomicBool::new(false);
    let workers = workers.max(1);
    let barrier = Barrier::new(workers + 1);
    let go: OnceLock<Instant> = OnceLock::new();
    let rl = ix.meta.docs.div_ceil(o.nranges.max(1));
    let (mut c0, mut c1, mut wall) = (Counters::default(), Counters::default(), 0u64);
    let mut rows = Vec::new();
    let mut frows = Vec::new();
    let mut err = None;
    std::thread::scope(|s| {
        let hs: Vec<_> = (0..workers)
            .map(|w| {
                let (list, slots, next, failed, barrier, go) =
                    (&list, &slots, &next, &failed, &barrier, &go);
                s.spawn(move || -> Result<(Vec<Row>, Vec<FRow>)> {
                    let (mut out, mut fout) = (Vec::new(), Vec::new());
                    barrier.wait();
                    let t_go = *go.get().expect("start time");
                    loop {
                        let t = next.fetch_add(1, Ordering::Relaxed);
                        if t >= list.len() || failed.load(Ordering::Relaxed) {
                            break;
                        }
                        match list[t] {
                            Job::First(j) => {
                                let r = &reqs[j];
                                let start = t_go.elapsed().as_nanos() as u64;
                                let t0 = thread_ns();
                                let mut ph = Phases::default();
                                let rep = match ix.e31_request(
                                    &r.q, arm, &r.route, r.budget, o, reuse_ok, None, true, &mut ph,
                                ) {
                                    Ok(x) => x,
                                    Err(e) => {
                                        failed.store(true, Ordering::Relaxed);
                                        return Err(e.context(format!("request {j}")));
                                    }
                                };
                                let t1 = thread_ns();
                                out.push(Row {
                                    ord: j,
                                    worker: w,
                                    sched_ns: -1,
                                    start_ns: start,
                                    finish_ns: t_go.elapsed().as_nanos() as u64,
                                    thread_ns: t1.saturating_sub(t0),
                                    ph,
                                    retried: rep.retried,
                                    proof_first: rep.proof_first,
                                    proof_ok: rep.proof_ok,
                                    bypass: rep.bypass,
                                    budget: r.budget,
                                    ndomain: rep.domain.len(),
                                    evaluated: rep.evaluated,
                                    nhits: rep.hits.len(),
                                    ncerts: rep.certs.len(),
                                    digest: rep.digest,
                                    nominated: rep.nominated,
                                    nom_bytes: rep.nom_bytes,
                                });
                                let _ = slots[j].set(rep);
                            }
                            Job::Follow(p) => {
                                let wt = Instant::now();
                                let rep = loop {
                                    if let Some(x) = slots[p].get() {
                                        break x;
                                    }
                                    if failed.load(Ordering::Relaxed) {
                                        return Ok((out, fout));
                                    }
                                    if wt.elapsed() > Duration::from_secs(120) {
                                        failed.store(true, Ordering::Relaxed);
                                        bail!("follow-up {p}: first wave not done after 120 s");
                                    }
                                    std::thread::sleep(Duration::from_micros(50));
                                };
                                let wait_ns = wt.elapsed().as_nanos() as u64;
                                let start = t_go.elapsed().as_nanos() as u64;
                                let t0 = thread_ns();
                                let mut fr = FRow {
                                    ord: p,
                                    worker: w,
                                    wait_ns,
                                    start_ns: start,
                                    ..Default::default()
                                };
                                let q = &reqs[p].q;
                                match kind {
                                    Kind::Local | Kind::Probe | Kind::Proxy => {
                                        let (kth, j) = threshold(kind, rep, p, o.k);
                                        let (need, floor) = if kind == Kind::Proxy {
                                            (rep.domain.clone(), 0)
                                        } else {
                                            plan(rep, kth, rl)
                                        };
                                        fr.j = j;
                                        fr.nranges = need.len();
                                        fr.floor = floor;
                                        fr.nonempty = !need.is_empty();
                                        if !noop && !need.is_empty() {
                                            let (hits, _) =
                                                ix.e17_repair(q, o.k, o.nranges, &need, floor);
                                            fr.returned = filter(&hits, kth);
                                            fr.digest =
                                                hits.iter().fold(0xcbf29ce484222325u64, |h, x| {
                                                    (h ^ ((x.score as u64) << 32 | x.doc as u64))
                                                        .wrapping_mul(0x100000001b3)
                                                });
                                        }
                                    }
                                    Kind::Complete(c) => {
                                        let docs: Vec<u32> =
                                            rep.nominees.iter().take(c).map(|x| x.0).collect();
                                        fr.targets = docs.len();
                                        fr.nonempty = !docs.is_empty();
                                        if !noop && !docs.is_empty() {
                                            let sc = match ix.e44_complete(q, &docs) {
                                                Ok(v) => v,
                                                Err(e) => {
                                                    failed.store(true, Ordering::Relaxed);
                                                    return Err(e);
                                                }
                                            };
                                            for (x, &e) in rep.nominees.iter().take(c).zip(&sc) {
                                                if e < x.1 as u64 || e > x.2 as u64 {
                                                    failed.store(true, Ordering::Relaxed);
                                                    bail!(
                                                        "completion of {} outside [{}, {}]: {e}",
                                                        x.0,
                                                        x.1,
                                                        x.2
                                                    );
                                                }
                                            }
                                            // external identities of the completed nominees (charged here)
                                            let ids: u64 = docs
                                                .iter()
                                                .map(|&d| ix.ext_id(d))
                                                .fold(0, |a, b| a ^ b);
                                            fr.returned = docs.len();
                                            fr.digest = std::hint::black_box(
                                                sc.iter().fold(ids, |h, &x| {
                                                    (h ^ x).wrapping_mul(0x100000001b3)
                                                }),
                                            );
                                        }
                                    }
                                }
                                fr.thread_ns = thread_ns().saturating_sub(t0);
                                fr.finish_ns = t_go.elapsed().as_nanos() as u64;
                                fout.push(fr);
                            }
                        }
                    }
                    Ok((out, fout))
                })
            })
            .collect();
        c0 = counters();
        go.set(Instant::now()).expect("set once");
        barrier.wait();
        for h in hs {
            match h.join() {
                Ok(Ok((r, f))) => {
                    rows.extend(r);
                    frows.extend(f);
                }
                Ok(Err(e)) => err = Some(e),
                Err(_) => err = Some(anyhow::anyhow!("worker panicked")),
            }
        }
        wall = go.get().unwrap().elapsed().as_nanos() as u64;
        c1 = counters();
    });
    if let Some(e) = err {
        return Err(e);
    }
    rows.sort_by_key(|r| r.ord);
    frows.sort_by_key(|r| r.ord);
    anyhow::ensure!(
        rows.len() == n && rows.iter().enumerate().all(|(i, r)| r.ord == i),
        "missing or duplicate ordinals"
    );
    Ok((rows, frows, c0, c1, wall))
}
