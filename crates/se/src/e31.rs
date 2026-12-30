//! E31 (25B, E31.md): what one routed first-wave shard search costs, and whether the per-range bounds it needs can
//! be computed once.
//!
//! One request is: the router's inputs (`range_features`, charged in R, S and U), the frozen routed domain, E17's
//! certified shallow pass (m, K, C2 prefetch, k-th floor), the E23 hybrid proof (`proven_local`) with one no-floor
//! rerun of the same domain when it fails, and the reply (hit tuples with external ids, certificates, a digest).
//!
//! Arms (directive 25B §2):
//! - V: the literal live path (`e17_domain` then `e17_shallow`), no router inputs and no retry; proof failures counted.
//! - R: router inputs once, then the current domain and shallow functions separately (range bounds built twice),
//!   hybrid retry.
//! - S: router inputs, one direct `range_bounds` shared by the domain and the shallow pass, hybrid retry.
//! - U: router inputs, the router's stored-maximum bound vector reused for the domain and the shallow pass when the
//!   generation manifest validates (otherwise the direct bounds, counted as a bypass), hybrid retry.
//! - B0 / REPAIR: proxies over a precomputed domain (E17 exact top K; `e17_repair` over the whole domain, floor 0).
//! - NOOP: clocks only (the instrumentation bound).

use std::path::Path;
use std::str::FromStr;

use anyhow::{bail, Context, Result};

use crate::index::Index;
use crate::query::{self, Certificate, Hit, QueryStats};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Arm {
    V,
    R,
    S,
    U,
    /// 26A E40: U plus range-champion nomination from the sidecar (`Index::e40`).
    E,
    B0,
    Repair,
    Noop,
}

impl FromStr for Arm {
    type Err = anyhow::Error;
    fn from_str(s: &str) -> Result<Self> {
        Ok(match s {
            "V" => Arm::V,
            "R" => Arm::R,
            "S" => Arm::S,
            "U" => Arm::U,
            "E" => Arm::E,
            "B0" => Arm::B0,
            "REPAIR" => Arm::Repair,
            "NOOP" => Arm::Noop,
            _ => bail!("unknown arm {s:?} (V R S U B0 REPAIR NOOP)"),
        })
    }
}

/// CPU nanoseconds of a Linux clock (0 elsewhere: timing is a Linux-only measurement).
#[cfg(target_os = "linux")]
pub fn cpu_ns(clock: libc::clockid_t) -> u64 {
    let mut ts = std::mem::MaybeUninit::<libc::timespec>::uninit();
    // SAFETY: clock_gettime initializes the timespec on successful return.
    if unsafe { libc::clock_gettime(clock, ts.as_mut_ptr()) } != 0 {
        panic!("clock_gettime: {}", std::io::Error::last_os_error());
    }
    let x = unsafe { ts.assume_init() };
    x.tv_sec as u64 * 1_000_000_000 + x.tv_nsec as u64
}

#[cfg(target_os = "linux")]
pub fn thread_ns() -> u64 {
    cpu_ns(libc::CLOCK_THREAD_CPUTIME_ID)
}

#[cfg(target_os = "linux")]
pub fn process_ns() -> u64 {
    cpu_ns(libc::CLOCK_PROCESS_CPUTIME_ID)
}

#[cfg(not(target_os = "linux"))]
pub fn thread_ns() -> u64 {
    0
}

#[cfg(not(target_os = "linux"))]
pub fn process_ns() -> u64 {
    0
}

/// Per-request CPU spans (thread clock, disjoint).
#[derive(Clone, Copy, Debug, Default)]
pub struct Phases {
    pub router: u64,
    pub domain: u64,
    pub score: u64,
    pub retry: u64,
    pub reply: u64,
    /// 27A: arm E's nomination, timed apart from the retry and the reply.
    pub nominate: u64,
}

struct Clock {
    on: bool,
    t: u64,
}

impl Clock {
    fn new(on: bool) -> Self {
        Self {
            on,
            t: if on { thread_ns() } else { 0 },
        }
    }
    fn lap(&mut self, slot: &mut u64) {
        if self.on {
            let n = thread_ns();
            *slot += n.saturating_sub(self.t);
            self.t = n;
        }
    }
}

/// One accepted first-wave reply.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Reply {
    pub domain: Vec<usize>,
    /// The first pass's hits (score, doc), before any retry.
    pub first: Vec<(u32, u32)>,
    pub first_certs: Vec<(usize, Certificate)>,
    /// Accepted hits: (external id, score, doc), score-sorted.
    pub hits: Vec<(u64, u32, u32)>,
    pub certs: Vec<(usize, Certificate)>,
    pub retried: bool,
    pub proof_first: bool,
    pub proof_ok: bool,
    pub evaluated: u64,
    /// Router feature checksum (0 when no router inputs are computed).
    pub feat: u64,
    /// U only: the stored bounds were not used (manifest invalid or shape mismatch).
    pub bypass: bool,
    pub digest: u64,
    /// E arm: proposals sent and their message bytes (13 + 4 per cap each), and whether nomination fell back.
    pub nominated: usize,
    /// 27B E48: 0 = learned order used, 1/2 = fallback to the original route (lists / triples)
    pub e48_fallback: u8,
    /// 27B E50: the encoded E42 frame of a served C reply
    pub frame: Option<Vec<u8>>,
    pub nom_bytes: usize,
    pub nom_fallback: bool,
    /// 27A E44: the emitted nominees (internal doc, lo, hi) of a framed E arm, for a later completion.
    pub nominees: Vec<(u32, u32, u32)>,
}

/// E23's `proven_local`: no non-null certificate, or at least m fully scored hits with the m-th at least the largest.
pub fn proven_local(hits: &[Hit], certs: &[(usize, Certificate)], m: usize) -> bool {
    match certs.iter().filter_map(|(_, c)| *c).max() {
        None => true,
        Some(c) => {
            let mut s: Vec<u32> = hits.iter().map(|h| h.score).collect();
            s.sort_unstable_by(|a, b| b.cmp(a));
            s.len() >= m.max(1) && s[m.max(1) - 1] >= c
        }
    }
}

/// FNV-1a over 64-bit words.
#[derive(Clone, Copy)]
pub struct Fnv(pub u64);

impl Default for Fnv {
    fn default() -> Self {
        Fnv(0xcbf29ce484222325)
    }
}

impl Fnv {
    pub fn word(&mut self, x: u64) {
        for b in x.to_le_bytes() {
            self.0 ^= b as u64;
            self.0 = self.0.wrapping_mul(0x100000001b3);
        }
    }
    pub fn bytes(&mut self, b: &[u8]) {
        for &x in b {
            self.0 ^= x as u64;
            self.0 = self.0.wrapping_mul(0x100000001b3);
        }
    }
}

pub fn file_digest(p: &Path) -> Result<(u64, u64)> {
    let b = std::fs::read(p).with_context(|| format!("reading {}", p.display()))?;
    let mut h = Fnv::default();
    h.bytes(&b);
    Ok((h.0, b.len() as u64))
}

fn reply_digest(domain: &[usize], hits: &[(u64, u32, u32)], certs: &[(usize, Certificate)]) -> u64 {
    let mut h = Fnv::default();
    h.word(domain.len() as u64);
    for &r in domain {
        h.word(r as u64);
    }
    h.word(hits.len() as u64);
    for &(e, s, _) in hits {
        h.word(e);
        h.word(s as u64);
    }
    h.word(certs.len() as u64);
    for &(r, c) in certs {
        h.word(r as u64);
        h.word(c.map_or(u64::MAX, |x| x as u64));
    }
    h.0
}

/// Request settings shared by all arms.
#[derive(Clone, Copy, Debug)]
pub struct Opts {
    pub m: usize,
    pub k: usize,
    pub nranges: u32,
}

/// The generation binding of a range-stats table (written once after `range-stats`; E31.md §2).
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize, PartialEq)]
pub struct Manifest {
    pub docs: u32,
    pub nranges: u32,
    pub stored: usize,
    pub lists: usize,
    pub rstats_digest: u64,
    pub rstats_bytes: u64,
    pub meta_digest: u64,
    pub postings_bytes: u64,
    pub terms_bytes: u64,
    pub docs_bytes: u64,
    pub verified_entries: usize,
    pub mismatches: usize,
}

pub fn build_manifest(ix: &Index, dir: &Path, nranges: u32) -> Result<Manifest> {
    let (checked, bad, stored) = ix.e31_verify_rstats(nranges)?;
    let (rd, rb) = file_digest(&dir.join(format!("rstats-{nranges}.bin")))?;
    let (md, _) = file_digest(&dir.join(crate::format::META))?;
    let (pb, tb, db) = ix.e31_sizes();
    let (_, lists) = ix.e31_rstats_dims(nranges).context("no table")?;
    Ok(Manifest {
        docs: ix.meta.docs,
        nranges,
        stored,
        lists,
        rstats_digest: rd,
        rstats_bytes: rb,
        meta_digest: md,
        postings_bytes: pb as u64,
        terms_bytes: tb as u64,
        docs_bytes: db as u64,
        verified_entries: checked,
        mismatches: bad,
    })
}

/// Whether the opened generation is the one the manifest verified (outside per-request timing). Returns the reason
/// for a rejection, or None when the stored bounds may be reused.
pub fn validate_manifest(ix: &Index, dir: &Path, m: &Manifest) -> Result<Option<String>> {
    if m.mismatches != 0 || m.verified_entries != m.lists {
        return Ok(Some(
            "manifest records unverified or mismatched entries".into(),
        ));
    }
    let nr = m.nranges;
    if !(1..=64).contains(&nr) {
        return Ok(Some(format!("ranges {nr} outside 1..=64")));
    }
    let docs = ix.meta.docs;
    if docs != m.docs {
        return Ok(Some("document count differs".into()));
    }
    let expect = if docs == 0 {
        0
    } else {
        docs.div_ceil(docs.div_ceil(nr)) as usize
    };
    match ix.e31_rstats_dims(nr) {
        None => return Ok(Some("no range-stats table".into())),
        Some((stored, lists)) => {
            if stored != m.stored || stored != expect || lists != m.lists {
                return Ok(Some("table dimensions differ".into()));
            }
        }
    }
    let (rd, rb) = file_digest(&dir.join(format!("rstats-{nr}.bin")))?;
    if rd != m.rstats_digest || rb != m.rstats_bytes {
        return Ok(Some(
            "range-stats table digest differs (foreign or stale table)".into(),
        ));
    }
    let (md, _) = file_digest(&dir.join(crate::format::META))?;
    let (pb, tb, db) = ix.e31_sizes();
    if md != m.meta_digest
        || pb as u64 != m.postings_bytes
        || tb as u64 != m.terms_bytes
        || db as u64 != m.docs_bytes
    {
        return Ok(Some("index generation differs".into()));
    }
    Ok(None)
}

fn feat_sum(ub: &[u32], mass: &[u64]) -> u64 {
    let mut h = Fnv::default();
    for &u in ub {
        h.word(u as u64);
    }
    for &x in mass {
        h.word(x);
    }
    h.0
}

impl Index {
    /// E31: one first-wave request under `arm` (V R S U). `reuse_ok`: the manifest validated (U only). `dom`: a
    /// precomputed domain for the B0 / REPAIR proxies.
    #[allow(clippy::too_many_arguments)]
    pub fn e31_request(
        &self,
        q: &str,
        arm: Arm,
        route: &[u32],
        budget: u32,
        o: Opts,
        reuse_ok: bool,
        dom: Option<&[usize]>,
        clocks: bool,
        ph: &mut Phases,
    ) -> Result<Reply> {
        let mut ck = Clock::new(clocks);
        let (m, k, nr) = (o.m.max(1), o.k.max(1), o.nranges);
        let ndocs = self.meta.docs;
        let mut rep = Reply::default();
        match arm {
            Arm::Noop => {
                ck.lap(&mut ph.score);
                return Ok(rep);
            }
            Arm::B0 | Arm::Repair => {
                let d = dom.context("B0 / REPAIR need a precomputed domain")?;
                let hits = if arm == Arm::B0 {
                    let (h, st) = self.e17_exact(q, k, nr, d);
                    rep.evaluated = st.evaluated;
                    rep.retried = st.floor_fallback;
                    h
                } else {
                    let (h, st) = self.e17_repair(q, k, nr, d, 0);
                    rep.evaluated = st.evaluated;
                    h
                };
                ck.lap(&mut ph.score);
                rep.hits = hits
                    .iter()
                    .map(|h| (self.ext_id(h.doc), h.score, h.doc))
                    .collect();
                rep.domain = d.to_vec();
                rep.proof_first = true;
                rep.proof_ok = true;
                rep.digest = reply_digest(&rep.domain, &rep.hits, &rep.certs);
                ck.lap(&mut ph.reply);
                return Ok(rep);
            }
            _ => {}
        }
        // router inputs (R, S, U): the same work in every priced arm
        let mut router_ub = Vec::new();
        let mut router_mass: Vec<u64> = Vec::new();
        let mut e40_terms = Vec::new();
        if arm == Arm::E {
            let (ub, mass, terms) = self.e40_features(q, nr);
            rep.feat = std::hint::black_box(feat_sum(&ub, &mass));
            router_ub = ub;
            e40_terms = terms;
            ck.lap(&mut ph.router);
        } else if arm == Arm::U && self.e48.is_some() {
            // 27B E48: the same router inputs, kept with the serving terms for the all-range features
            let (ub, mass, terms) = self.e40_features(q, nr);
            rep.feat = std::hint::black_box(feat_sum(&ub, &mass));
            router_ub = ub;
            router_mass = mass;
            e40_terms = terms;
            ck.lap(&mut ph.router);
        } else if arm != Arm::V {
            let (ub, mass) = self.range_features(q, nr);
            rep.feat = std::hint::black_box(feat_sum(&ub, &mass));
            router_ub = ub;
            ck.lap(&mut ph.router);
        }
        let mut st = QueryStats::default();
        let (lists, offs, domain, ub): (_, _, Vec<usize>, Option<Vec<u32>>) = match arm {
            Arm::V | Arm::R => {
                // the current functions, separately: e17_domain builds the bounds, the shallow pass builds them again
                let d = self.e17_domain(q, nr, budget, route);
                ck.lap(&mut ph.domain);
                let (l, f) = self.e17_lists(q);
                (l, f, d, None)
            }
            _ => {
                let (l, f) = self.e17_lists(q);
                let wsum: u64 = l.iter().map(|(_, w)| *w as u64).sum();
                if wsum * 255 > u32::MAX as u64 {
                    bail!("query weight profile can overflow u32 bounds");
                }
                let expect = if l.is_empty() || ndocs == 0 {
                    0
                } else {
                    ndocs.div_ceil(ndocs.div_ceil(nr.max(1))) as usize
                };
                let ub = if matches!(arm, Arm::U | Arm::E) && reuse_ok && router_ub.len() == expect
                {
                    std::mem::take(&mut router_ub)
                } else {
                    if matches!(arm, Arm::U | Arm::E) {
                        rep.bypass = true;
                    }
                    query::range_bounds(&l, ndocs, nr)
                };
                let d = match (&self.e48, arm) {
                    (Some(rt), Arm::U) if !rep.bypass => {
                        let dd = crate::e48::route_detail(
                            ndocs,
                            &e40_terms,
                            nr,
                            &ub,
                            &router_mass,
                            route,
                            budget,
                            rt,
                            rt.imp,
                            false,
                        )?;
                        rep.e48_fallback = dd.routed.fallback;
                        query::frozen_domain(&ub, &dd.routed.route, budget)
                    }
                    _ => query::frozen_domain(&ub, route, budget),
                };
                ck.lap(&mut ph.domain);
                (l, f, d, Some(ub))
            }
        };
        let tr = crate::e65::tracing();
        if tr {
            crate::e65::e68_request_begin();
            crate::e65::e68_pass(0);
        }
        // 28E E68 Ld plans its heads from the pass's floor, so the floor comes first in that mode only
        let lazy = crate::e65::mode().lazy();
        if !lazy {
            self.prefetch_heads(&lists, nr, &domain);
        }
        let floor = self.floor_of(m, offs.into_iter());
        if lazy {
            self.prefetch_heads_at(&lists, nr, &domain, Some(floor));
        }
        let pass = |fl: u32, st: &mut QueryStats| match &ub {
            None => query::certified_shallow(&lists, ndocs, nr, &domain, m, k, fl, st),
            Some(u) => {
                query::certified_shallow_with_bounds(&lists, ndocs, nr, &domain, m, k, fl, st, u)
            }
        };
        let (top, mut certs) = pass(floor, &mut st);
        let mut hits = top.into_sorted();
        rep.proof_first = proven_local(&hits, &certs, m);
        ck.lap(&mut ph.score);
        rep.first = hits.iter().map(|h| (h.score, h.doc)).collect();
        rep.first_certs = certs.clone();
        rep.proof_ok = rep.proof_first;
        if !rep.proof_first && arm != Arm::V {
            // E23 hybrid: rerun the same domain with no starting floor; the full reply is replaced, both passes charged
            if tr {
                crate::e65::e68_pass(1);
            }
            let (top, c) = pass(0, &mut st);
            hits = top.into_sorted();
            certs = c;
            rep.retried = true;
            rep.proof_ok = proven_local(&hits, &certs, m);
            ck.lap(&mut ph.retry);
        }
        rep.evaluated = st.evaluated;
        rep.hits = hits
            .iter()
            .map(|h| (self.ext_id(h.doc), h.score, h.doc))
            .collect();
        rep.certs = certs;
        rep.domain = domain;
        rep.digest = reply_digest(&rep.domain, &rep.hits, &rep.certs);
        if tr {
            crate::e65::e68_request_end();
        }
        if arm == Arm::E {
            use crate::e42::Nomination as Nm;
            ck.lap(&mut ph.reply);
            match self.e42 {
                Nm::Original => {
                    let sc = self
                        .e40
                        .as_ref()
                        .context("arm E needs the sidecar (Index::e40)")?;
                    let ch = self.e40_nominate(&e40_terms, nr, &rep.domain, sc, 8, true);
                    rep.nominated = ch.proposals.len();
                    rep.nom_bytes = ch
                        .proposals
                        .iter()
                        .map(|p| 13 + 4 * p.caps.len())
                        .sum::<usize>()
                        + 8;
                    rep.nom_fallback = ch.fallback;
                    std::hint::black_box(&ch);
                }
                Nm::Legacy | Nm::Defer => {
                    let sc = self
                        .e40
                        .as_ref()
                        .context("arm E needs the sidecar (Index::e40)")?;
                    let ch = self.e40_nominate(
                        &e40_terms,
                        nr,
                        &rep.domain,
                        sc,
                        8,
                        self.e42 == Nm::Legacy,
                    );
                    std::hint::black_box(&ch);
                    let nm = crate::e42::Nominees::from_champions(&ch);
                    let (len, _) = crate::e42::emit(&nm);
                    rep.nominated = nm.top.len();
                    rep.nom_bytes = len;
                    rep.nom_fallback = nm.fallback;
                }
                Nm::Stream => {
                    let rd = self
                        .e42_reader
                        .as_ref()
                        .context("stream nomination needs the sidecar reader")?;
                    let nm = crate::e42::stream(self, &e40_terms, nr, &rep.domain, rd, 8)?;
                    let (len, _) = crate::e42::emit(&nm);
                    if self.e50_frame {
                        // 27B E50: the served reply carries the frame itself (one extra copy, charged)
                        let mut f = Vec::with_capacity(len);
                        crate::e42::encode(&nm, &mut f);
                        rep.frame = Some(f);
                    }
                    rep.nominated = nm.top.len();
                    rep.nom_bytes = len;
                    rep.nom_fallback = nm.fallback;
                    rep.nominees = nm.top;
                }
            }
            ck.lap(&mut ph.nominate);
        }
        ck.lap(&mut ph.reply);
        Ok(rep)
    }

    /// E31 exactness for one shard: the coordinator's keyed plan on this shard alone (T = the K-th accepted score,
    /// repair every range whose certificate can reach T under the (score, doc) order, floor T - 2), then the merged
    /// top K against the tie-complete exact retrieval over the same domain under the same order.
    pub fn e31_single_shard_ok(&self, q: &str, rep: &Reply, o: Opts) -> (bool, usize) {
        let (k, nr) = (o.k.max(1), o.nranges);
        let rl = self.meta.docs.div_ceil(nr.max(1));
        let kth = if rep.hits.len() >= k {
            Some((rep.hits[k - 1].1, rep.hits[k - 1].2))
        } else {
            None
        };
        let need: Vec<usize> = rep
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
        let floor = kth.map_or(0, |(t, _)| t.saturating_sub(2));
        let mut cand: Vec<(u32, u32)> = rep.hits.iter().map(|h| (h.1, h.2)).collect();
        if !need.is_empty() {
            let (extra, _) = self.e17_repair(q, k, nr, &need, floor);
            cand.extend(extra.iter().map(|h| (h.score, h.doc)));
        }
        cand.sort_unstable_by(|a, b| b.0.cmp(&a.0).then(a.1.cmp(&b.1)));
        cand.dedup();
        cand.truncate(k);
        let (refh, _) = self.e17_repair(q, k, nr, &rep.domain, 0);
        let mut r: Vec<(u32, u32)> = refh.iter().map(|h| (h.score, h.doc)).collect();
        r.sort_unstable_by(|a, b| b.0.cmp(&a.0).then(a.1.cmp(&b.1)));
        r.truncate(k);
        (cand == r, need.len())
    }

    /// The router's stored-maximum bounds and the direct bounds of the same lists (E31 equality check, untimed).
    pub fn e31_bounds_pair(&self, q: &str, nr: u32) -> (Vec<u32>, Vec<u32>) {
        let (ub, _) = self.range_features(q, nr);
        let (l, _) = self.e17_lists(q);
        let direct = if l.is_empty() {
            Vec::new()
        } else {
            query::range_bounds(&l, self.meta.docs, nr)
        };
        (ub, direct)
    }
}

// ----------------------------------------------------------------------------------------------- the bench driver

/// One measured request.
#[derive(Clone, Debug)]
pub struct Req {
    pub q: String,
    pub route: Vec<u32>,
    pub budget: u32,
    pub dom: Option<Vec<usize>>,
}

/// One request's timing row (ordinal order after the pass; no query text).
#[derive(Clone, Debug, Default)]
pub struct Row {
    pub ord: usize,
    pub worker: usize,
    pub sched_ns: i64,
    pub start_ns: u64,
    pub finish_ns: u64,
    pub thread_ns: u64,
    pub ph: Phases,
    pub retried: bool,
    pub proof_first: bool,
    pub proof_ok: bool,
    pub bypass: bool,
    pub budget: u32,
    pub ndomain: usize,
    pub evaluated: u64,
    pub nhits: usize,
    pub ncerts: usize,
    pub digest: u64,
    pub nominated: usize,
    pub nom_bytes: usize,
}

pub const ROW_HEADER: &str = "ord\tworker\tsched_ns\tstart_ns\tfinish_ns\tthread_ns\trouter_ns\tdomain_ns\tscore_ns\tretry_ns\treply_ns\tretried\tproof_first\tproof_ok\tbypass\tbudget\tndomain\tevaluated\tnhits\tncerts\tdigest\tnominated\tnom_bytes\tnominate_ns";

impl Row {
    pub fn tsv(&self) -> String {
        format!(
            "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{:016x}\t{}\t{}\t{}",
            self.ord,
            self.worker,
            self.sched_ns,
            self.start_ns,
            self.finish_ns,
            self.thread_ns,
            self.ph.router,
            self.ph.domain,
            self.ph.score,
            self.ph.retry,
            self.ph.reply,
            self.retried as u8,
            self.proof_first as u8,
            self.proof_ok as u8,
            self.bypass as u8,
            self.budget,
            self.ndomain,
            self.evaluated,
            self.nhits,
            self.ncerts,
            self.digest,
            self.nominated,
            self.nom_bytes,
            self.ph.nominate
        )
    }
}

/// Process-level counters around the measured interval.
#[derive(Clone, Debug, Default, serde::Serialize)]
pub struct Counters {
    pub process_cpu_ns: u64,
    pub user_us: i64,
    pub sys_us: i64,
    pub majflt: i64,
    pub minflt: i64,
    pub inblock: i64,
    pub nvcsw: i64,
    pub nivcsw: i64,
    pub proc_io: String,
    pub cgroup: std::collections::BTreeMap<String, String>,
}

#[cfg(target_os = "linux")]
fn rusage() -> libc::rusage {
    let mut r = std::mem::MaybeUninit::<libc::rusage>::uninit();
    // SAFETY: getrusage fills the struct on success.
    unsafe {
        if libc::getrusage(libc::RUSAGE_SELF, r.as_mut_ptr()) != 0 {
            panic!("getrusage");
        }
        r.assume_init()
    }
}

fn cgroup_dir() -> Option<std::path::PathBuf> {
    let s = std::fs::read_to_string("/proc/self/cgroup").ok()?;
    let line = s.lines().find(|l| l.starts_with("0::"))?;
    Some(std::path::PathBuf::from(format!(
        "/sys/fs/cgroup{}",
        &line[3..]
    )))
}

/// Pin the calling thread to one CPU (Linux); returns the CPU the thread reports afterwards.
#[cfg(target_os = "linux")]
pub fn pin_to(cpu: usize) -> Option<usize> {
    // SAFETY: a zeroed cpu_set_t is a valid empty set; sched_setaffinity reads it.
    unsafe {
        let mut set: libc::cpu_set_t = std::mem::zeroed();
        libc::CPU_SET(cpu, &mut set);
        if libc::sched_setaffinity(0, std::mem::size_of::<libc::cpu_set_t>(), &set) != 0 {
            return None;
        }
        let c = libc::sched_getcpu();
        (c >= 0).then_some(c as usize)
    }
}

#[cfg(not(target_os = "linux"))]
pub fn pin_to(_cpu: usize) -> Option<usize> {
    None
}

/// Counters after the pass has drained: re-read the cgroup io.stat until two samples 250 ms apart agree or 5 s pass.
pub fn settled_counters() -> (Counters, u32) {
    let mut a = counters();
    for i in 0..20u32 {
        std::thread::sleep(std::time::Duration::from_millis(250));
        let b = counters();
        if b.cgroup.get("io.stat") == a.cgroup.get("io.stat") {
            return (b, i + 1);
        }
        a = b;
    }
    (a, 20)
}

pub fn counters() -> Counters {
    let mut c = Counters {
        process_cpu_ns: process_ns(),
        ..Default::default()
    };
    #[cfg(target_os = "linux")]
    {
        let r = rusage();
        c.user_us = r.ru_utime.tv_sec * 1_000_000 + r.ru_utime.tv_usec;
        c.sys_us = r.ru_stime.tv_sec * 1_000_000 + r.ru_stime.tv_usec;
        c.majflt = r.ru_majflt;
        c.minflt = r.ru_minflt;
        c.inblock = r.ru_inblock;
        c.nvcsw = r.ru_nvcsw;
        c.nivcsw = r.ru_nivcsw;
    }
    c.proc_io = std::fs::read_to_string("/proc/self/io").unwrap_or_default();
    if let Some(d) = cgroup_dir() {
        for f in [
            "cpu.stat",
            "io.stat",
            "memory.current",
            "memory.peak",
            "memory.max",
            "memory.swap.max",
            "memory.stat",
            "memory.events",
            "memory.pressure",
            "io.pressure",
            "cpu.pressure",
            "cpu.max",
        ] {
            if let Ok(s) = std::fs::read_to_string(d.join(f)) {
                c.cgroup.insert(f.to_string(), s);
            }
        }
    }
    c
}

/// A measured pass: `workers` threads share an atomic ticket over `reqs` in ordinal order (open loop: a ticket is
/// not served before its scheduled offset). Returns rows in ordinal order, counters before/after, wall time, and
/// each worker's own thread CPU over its loop.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
pub fn run_pass(
    ix: &Index,
    reqs: &[Req],
    arm: Arm,
    o: Opts,
    reuse_ok: bool,
    workers: usize,
    sched: Option<&[f64]>,
    clocks: bool,
) -> Result<(Vec<Row>, Counters, Counters, u64, Vec<u64>)> {
    run_pass_pinned(ix, reqs, arm, o, reuse_ok, workers, sched, clocks, &[])
}

/// [`run_pass`] with worker `w` pinned to `cpus[w % len]` (no pinning when `cpus` is empty).
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
pub fn run_pass_pinned(
    ix: &Index,
    reqs: &[Req],
    arm: Arm,
    o: Opts,
    reuse_ok: bool,
    workers: usize,
    sched: Option<&[f64]>,
    clocks: bool,
    cpus: &[usize],
) -> Result<(Vec<Row>, Counters, Counters, u64, Vec<u64>)> {
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
    use std::sync::{Barrier, OnceLock};
    use std::time::{Duration, Instant};
    let n = reqs.len();
    let workers = workers.max(1);
    if let Some(s) = sched {
        anyhow::ensure!(s.len() == n, "schedule length {} != requests {n}", s.len());
        anyhow::ensure!(
            s.windows(2).all(|w| w[0] <= w[1]) && s.iter().all(|x| x.is_finite() && *x >= 0.0),
            "schedule must be finite, nonnegative and sorted"
        );
    }
    let next = AtomicUsize::new(0);
    let failed = AtomicBool::new(false);
    let barrier = Barrier::new(workers + 1);
    let go: OnceLock<Instant> = OnceLock::new();
    let mut c0 = Counters::default();
    let mut c1 = Counters::default();
    let mut wall = 0u64;
    let mut per_worker = vec![Vec::new(); workers];
    let mut wcpu = vec![0u64; workers];
    let mut err: Option<anyhow::Error> = None;
    std::thread::scope(|s| {
        let hs: Vec<_> = (0..workers)
            .map(|w| {
                let (next, failed, barrier, go) = (&next, &failed, &barrier, &go);
                s.spawn(move || -> Result<(Vec<Row>, u64)> {
                    if !cpus.is_empty() {
                        pin_to(cpus[w % cpus.len()]);
                    }
                    let mut out = Vec::with_capacity(n / workers + 8);
                    barrier.wait();
                    let t_go = *go.get().expect("start time");
                    let tc0 = thread_ns();
                    loop {
                        let j = next.fetch_add(1, Ordering::Relaxed);
                        if j >= n || failed.load(Ordering::Relaxed) {
                            break;
                        }
                        let mut sched_ns = -1i64;
                        if let Some(sc) = sched {
                            let target = t_go + Duration::from_secs_f64(sc[j]);
                            sched_ns = (sc[j] * 1e9) as i64;
                            loop {
                                let now = Instant::now();
                                if now >= target {
                                    break;
                                }
                                let left = target - now;
                                if left > Duration::from_micros(300) {
                                    std::thread::sleep(left - Duration::from_micros(200));
                                } else {
                                    std::hint::spin_loop();
                                }
                            }
                        }
                        let r = &reqs[j];
                        let start = t_go.elapsed().as_nanos() as u64;
                        let t0 = thread_ns();
                        let mut ph = Phases::default();
                        let rep = match ix.e31_request(
                            &r.q,
                            arm,
                            &r.route,
                            r.budget,
                            o,
                            reuse_ok,
                            r.dom.as_deref(),
                            clocks,
                            &mut ph,
                        ) {
                            Ok(x) => x,
                            Err(e) => {
                                failed.store(true, Ordering::Relaxed);
                                return Err(e.context(format!("request {j}")));
                            }
                        };
                        let t1 = thread_ns();
                        let finish = t_go.elapsed().as_nanos() as u64;
                        out.push(Row {
                            ord: j,
                            worker: w,
                            sched_ns,
                            start_ns: start,
                            finish_ns: finish,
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
                    }
                    Ok((out, thread_ns().saturating_sub(tc0)))
                })
            })
            .collect();
        c0 = counters();
        go.set(Instant::now()).expect("set once");
        barrier.wait();
        for (w, h) in hs.into_iter().enumerate() {
            match h.join() {
                Ok(Ok((rows, tc))) => {
                    per_worker[w] = rows;
                    wcpu[w] = tc;
                }
                Ok(Err(e)) => err = Some(e),
                Err(_) => err = Some(anyhow::anyhow!("worker {w} panicked")),
            }
        }
        wall = go.get().unwrap().elapsed().as_nanos() as u64;
        c1 = counters();
    });
    if let Some(e) = err {
        return Err(e);
    }
    let mut rows: Vec<Row> = per_worker.into_iter().flatten().collect();
    rows.sort_by_key(|r| r.ord);
    anyhow::ensure!(
        rows.len() == n && rows.iter().enumerate().all(|(i, r)| r.ord == i),
        "missing or duplicate ordinals"
    );
    Ok((rows, c0, c1, wall, wcpu))
}
