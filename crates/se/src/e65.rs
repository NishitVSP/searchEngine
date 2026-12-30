//! 28D E65 (REGISTRY-28D.md): opt-in posting-read modes for R3 with identical replies.
//!
//! The mode is read once per process from `SE_E65_MODE` (unset = B, the c757aea behavior) and never changes. It only
//! limits the byte ranges passed to `MADV_WILLNEED`, optionally applies `MADV_RANDOM` to the postings map, and (D, F)
//! builds ranged cursors at their first possible block. Scores, heaps, proofs, retries, ties and hit order are untouched.
//! `SE_E65_TRACE=1` (untimed passes only) counts hints and their byte extents.

use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::sync::OnceLock;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Mode {
    /// c757aea: list hints clipped to the end of the postings map, block-0 cursors.
    B,
    /// B with every hint clipped to the list's own payload.
    C,
    /// C plus MADV_RANDOM on the postings map.
    R,
    /// C plus range clipping, direct-start cursors and head coverage reused by the first refill.
    D,
    /// D with 8 KiB windows.
    F,
    /// 28E E68: F with an early low-water refill (refill when <= 4 KiB of requested bytes remain; target off + 8 KiB).
    W,
    /// 28E E68 Ld: D with lazy opening: multi-block streams nonessential at range entry stay metadata-only until their
    /// first completion probe, and streams nonessential from the pass's floor get no speculative head hint.
    Ld,
}

impl Mode {
    pub fn parse(v: Option<&str>) -> Result<Mode, String> {
        match v {
            None | Some("") => Ok(Mode::B),
            Some("B") => Ok(Mode::B),
            Some("C") => Ok(Mode::C),
            Some("R") => Ok(Mode::R),
            Some("D") => Ok(Mode::D),
            Some("F") => Ok(Mode::F),
            Some("W") => Ok(Mode::W),
            Some("Ld") => Ok(Mode::Ld),
            Some(x) => Err(format!("unknown SE_E65_MODE {x:?}")),
        }
    }
    /// Hints stop at the list's logical end.
    pub fn list_end(self) -> bool {
        self != Mode::B
    }
    /// Hints stop at the routed range's last possible block; ranged cursors start at their first block.
    pub fn ranged(self) -> bool {
        matches!(self, Mode::D | Mode::F | Mode::W | Mode::Ld)
    }
    /// E68 Ld: deferred opening of initially nonessential multi-block streams.
    pub fn lazy(self) -> bool {
        self == Mode::Ld
    }
    /// E68 W: refill early, when at most this many requested bytes remain ahead of the decode offset.
    pub fn low_water(self) -> Option<usize> {
        (self == Mode::W).then_some(4096)
    }
    pub fn random(self) -> bool {
        self == Mode::R
    }
    /// Hint window in bytes given the configured lookahead (`SE_LOOKAHEAD_KB`).
    pub fn window(self, configured: usize) -> usize {
        if matches!(self, Mode::F | Mode::W) && configured > 0 {
            8192
        } else {
            configured
        }
    }
}

pub fn mode() -> Mode {
    static M: OnceLock<Mode> = OnceLock::new();
    *M.get_or_init(|| {
        Mode::parse(std::env::var("SE_E65_MODE").ok().as_deref()).unwrap_or_else(|e| panic!("{e}"))
    })
}

static RANDOM_APPLIED: AtomicBool = AtomicBool::new(false);

pub fn set_random_applied() {
    RANDOM_APPLIED.store(true, Relaxed);
}

pub fn tracing() -> bool {
    static T: OnceLock<bool> = OnceLock::new();
    *T.get_or_init(|| std::env::var("SE_E65_TRACE").as_deref() == Ok("1"))
}

/// Untimed trace counters: hints, logical bytes asked, page-rounded bytes, hints whose end passed the list's logical end
/// and by how much, madvise errors, and how cursors started.
pub struct Trace {
    pub hints: AtomicU64,
    pub logical: AtomicU64,
    pub rounded: AtomicU64,
    pub overrun_hints: AtomicU64,
    pub overrun_bytes: AtomicU64,
    pub errors: AtomicU64,
    pub single_hints: AtomicU64,
    pub direct_starts: AtomicU64,
    pub block0_starts: AtomicU64,
    pub start_block_sum: AtomicU64,
}

pub static TRACE: Trace = Trace {
    hints: AtomicU64::new(0),
    logical: AtomicU64::new(0),
    rounded: AtomicU64::new(0),
    overrun_hints: AtomicU64::new(0),
    overrun_bytes: AtomicU64::new(0),
    errors: AtomicU64::new(0),
    single_hints: AtomicU64::new(0),
    direct_starts: AtomicU64::new(0),
    block0_starts: AtomicU64::new(0),
    start_block_sum: AtomicU64::new(0),
};

/// Records one hint: `len` logical bytes, `rounded` page-rounded bytes, `over` bytes past the list's logical end.
pub fn note_hint(len: usize, rounded: usize, over: usize, single: bool, ok: bool) {
    let t = &TRACE;
    t.hints.fetch_add(1, Relaxed);
    t.logical.fetch_add(len as u64, Relaxed);
    t.rounded.fetch_add(rounded as u64, Relaxed);
    if over > 0 {
        t.overrun_hints.fetch_add(1, Relaxed);
        t.overrun_bytes.fetch_add(over as u64, Relaxed);
    }
    if single {
        t.single_hints.fetch_add(1, Relaxed);
    }
    if !ok {
        t.errors.fetch_add(1, Relaxed);
    }
}

pub fn note_start(direct: bool, block: u32) {
    if direct {
        TRACE.direct_starts.fetch_add(1, Relaxed);
    } else {
        TRACE.block0_starts.fetch_add(1, Relaxed);
    }
    TRACE.start_block_sum.fetch_add(block as u64, Relaxed);
}

/// 28E E68 pilot counters (untimed trace only): per pass (0 = first, 1 = retry) the multi-block range-cursor
/// initializations, those initially nonessential, and of those the ones never probed by a completion `next_geq`
/// (avoidable) or probed later (demanded); F's non-initial refills and the near-boundary ones; requests with one.
pub struct E68 {
    pub inits_multi: [AtomicU64; 2],
    pub noness_multi: [AtomicU64; 2],
    pub avoidable: [AtomicU64; 2],
    pub demanded: [AtomicU64; 2],
    pub refills: AtomicU64,
    pub near: AtomicU64,
    pub requests: AtomicU64,
    pub requests_near: AtomicU64,
}

#[allow(clippy::declare_interior_mutable_const)]
const Z: AtomicU64 = AtomicU64::new(0);
pub static E68T: E68 = E68 {
    inits_multi: [Z, Z],
    noness_multi: [Z, Z],
    avoidable: [Z, Z],
    demanded: [Z, Z],
    refills: Z,
    near: Z,
    requests: Z,
    requests_near: Z,
};
static PASS: AtomicU64 = AtomicU64::new(0);
thread_local! {
    static NEAR: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

pub fn e68_pass(p: u64) {
    PASS.store(p.min(1), Relaxed);
}

pub fn e68_request_begin() {
    NEAR.with(|n| n.set(false));
}

pub fn e68_request_end() {
    E68T.requests.fetch_add(1, Relaxed);
    if NEAR.with(|n| n.get()) {
        E68T.requests_near.fetch_add(1, Relaxed);
    }
}

/// One visited range: per sorted cursor whether it is multi-block and whether a completion probe reached it;
/// `ne0` = the initial nonessential prefix at range entry.
pub fn e68_range(multi: &[bool], ne0: usize, probed: &[bool]) {
    let p = PASS.load(Relaxed) as usize;
    for (i, &m) in multi.iter().enumerate() {
        if !m {
            continue;
        }
        E68T.inits_multi[p].fetch_add(1, Relaxed);
        if i < ne0 {
            E68T.noness_multi[p].fetch_add(1, Relaxed);
            if probed[i] {
                E68T.demanded[p].fetch_add(1, Relaxed);
            } else {
                E68T.avoidable[p].fetch_add(1, Relaxed);
            }
        }
    }
}

/// A non-initial positive-length refill hint: near-boundary when the decode offset lies in [old_ahead - 255, old_ahead]
/// after a nonempty earlier span.
/// E68 Ld trace: deferred cursors created, later materialized by a completion probe, and head hints skipped.
pub static LAZY: [AtomicU64; 3] = [AtomicU64::new(0), AtomicU64::new(0), AtomicU64::new(0)];

pub fn e68_lazy(kind: usize) {
    LAZY[kind].fetch_add(1, Relaxed);
}

/// Test-only mutants for the Ld exactness checks (SE_E68_MUTANT=skip | offbyone); never set in a timed or audited run.
pub fn mutant() -> u8 {
    static M: OnceLock<u8> = OnceLock::new();
    *M.get_or_init(|| match std::env::var("SE_E68_MUTANT").as_deref() {
        Ok("skip") => 1,
        Ok("offbyone") => 2,
        _ => 0,
    })
}

pub fn e68_refill(off: usize, old_ahead: usize) {
    E68T.refills.fetch_add(1, Relaxed);
    if old_ahead > 0 && off <= old_ahead && off + 255 >= old_ahead {
        E68T.near.fetch_add(1, Relaxed);
        NEAR.with(|n| n.set(true));
    }
}

fn e68_json() -> serde_json::Value {
    let t = &E68T;
    let a = |x: &[AtomicU64; 2]| [x[0].load(Relaxed), x[1].load(Relaxed)];
    serde_json::json!({"inits_multi": a(&t.inits_multi), "noness_multi": a(&t.noness_multi), "avoidable": a(&t.avoidable),
        "demanded": a(&t.demanded), "refills": t.refills.load(Relaxed), "near": t.near.load(Relaxed),
        "requests": t.requests.load(Relaxed), "requests_near": t.requests_near.load(Relaxed),
        "lazy_deferred": LAZY[0].load(Relaxed), "lazy_materialized": LAZY[1].load(Relaxed), "lazy_heads_skipped": LAZY[2].load(Relaxed)})
}

/// The resolved plan, logged in the server summary (checked against the requested mode by the accounting).
pub fn plan_json() -> serde_json::Value {
    let la = crate::postings::lookahead_bytes();
    let t = &TRACE;
    serde_json::json!({
        "mode": format!("{:?}", mode()),
        "advice": std::env::var("SE_POSTINGS_ADVICE").ok(),
        "lookahead_bytes": la,
        "window_bytes": mode().window(la),
        "random_applied": RANDOM_APPLIED.load(Relaxed),
        "trace": if tracing() { serde_json::json!({
            "hints": t.hints.load(Relaxed), "logical_bytes": t.logical.load(Relaxed), "rounded_bytes": t.rounded.load(Relaxed),
            "overrun_hints": t.overrun_hints.load(Relaxed), "overrun_bytes": t.overrun_bytes.load(Relaxed),
            "errors": t.errors.load(Relaxed), "single_hints": t.single_hints.load(Relaxed),
            "direct_starts": t.direct_starts.load(Relaxed), "block0_starts": t.block0_starts.load(Relaxed),
            "start_block_sum": t.start_block_sum.load(Relaxed), "e68": e68_json()}) } else { serde_json::Value::Null },
    })
}

#[cfg(test)]
mod tests {
    use crate::build::Encoder;
    use crate::format::{Bytes, DocCodec};
    use crate::postings::{Cursor, PostingList, END};

    struct Rng(u64);
    impl Rng {
        fn next(&mut self) -> u64 {
            self.0 ^= self.0 << 13;
            self.0 ^= self.0 >> 7;
            self.0 ^= self.0 << 17;
            self.0
        }
        fn below(&mut self, n: u64) -> u64 {
            self.next() % n.max(1)
        }
    }

    /// Deterministic lists: the registered lengths plus random ones, gaps mixing dense runs, block gaps and long jumps
    /// (so Elias-Fano and bit-packed blocks both occur), impacts including 1 (0 after the encoder's subtraction).
    fn lists(r: &mut Rng) -> Vec<(Vec<u32>, Vec<u32>)> {
        let mut lens = vec![1usize, 2, 127, 128, 129, 255, 256, 257, 383, 384, 385, 640];
        for _ in 0..28 {
            lens.push(1 + r.below(1500) as usize);
        }
        lens.iter()
            .map(|&n| {
                let mut d = r.below(50) as u32;
                let mut docs = Vec::with_capacity(n);
                let mut imps = Vec::with_capacity(n);
                for _ in 0..n {
                    docs.push(d);
                    let cap = if r.below(3) == 0 { 1 } else { 255 };
                    imps.push(1 + r.below(cap) as u32);
                    d += 1 + match r.below(10) {
                        0..=5 => r.below(3),
                        6..=8 => r.below(300),
                        _ => r.below(40_000),
                    } as u32;
                }
                (docs, imps)
            })
            .collect()
    }

    fn concat(codec: DocCodec, ls: &[(Vec<u32>, Vec<u32>)]) -> (Vec<u8>, Vec<usize>) {
        let mut enc = Encoder::new(codec);
        let mut buf = Vec::new();
        let mut offs = Vec::new();
        for (d, i) in ls {
            let mut out = Vec::new();
            let mut b = Bytes::default();
            enc.encode(d, i, &mut out, &mut b);
            offs.push(buf.len());
            buf.extend_from_slice(&out);
        }
        offs.push(buf.len());
        buf.extend(std::iter::repeat_n(0xA5u8, 8192)); // unrelated trailing bytes (suffix sentinel)
        (buf, offs)
    }

    #[test]
    fn payload_len_matches_serialized_offsets() {
        let mut r = Rng(65017);
        let mut checked = 0;
        for codec in [DocCodec::Bp128, DocCodec::EliasFano, DocCodec::Hybrid] {
            let ls = lists(&mut r);
            let (buf, offs) = concat(codec, &ls);
            for i in 0..ls.len() {
                let l = PostingList::parse(&buf, offs[i], codec);
                let data_at = l.data_offset(&buf);
                let pl = l.payload_len().expect("payload");
                assert_eq!(data_at + pl, offs[i + 1], "list {i} codec {codec:?}");
                // the c757aea single-list hint covered the whole suffix (sentinel included); the E65 limit stops here
                if l.is_single() {
                    assert!(pl < buf.len() - data_at);
                }
                checked += 1;
            }
        }
        assert!(checked >= 120);
    }

    #[test]
    fn range_end_covers_every_doc_below_hi() {
        let mut r = Rng(65019);
        let ls = lists(&mut r);
        let (buf, offs) = concat(DocCodec::Hybrid, &ls);
        for (i, (docs, _)) in ls.iter().enumerate() {
            let l = PostingList::parse(&buf, offs[i], DocCodec::Hybrid);
            if l.is_single() {
                continue;
            }
            for _ in 0..40 {
                let lo = r.below(*docs.last().unwrap() as u64 + 2) as u32;
                let hi = lo + 1 + r.below(60_000) as u32;
                let end = l.range_end(hi);
                let a = l.first_block_geq(lo);
                // every block holding a doc in [lo, hi) starts before `end`
                for (k, &d) in docs.iter().enumerate() {
                    if d >= lo && d < hi {
                        let b = (k / 128) as u32;
                        assert!(
                            b >= a && l.block_off(b) < end,
                            "doc {d} block {b} outside [{a}, end {end})"
                        );
                    }
                }
                assert!(end <= l.payload_len().unwrap());
            }
        }
    }

    #[test]
    fn direct_start_equals_original_cursor() {
        let mut r = Rng(65017);
        let mut fixtures = 0;
        for codec in [DocCodec::Bp128, DocCodec::EliasFano, DocCodec::Hybrid] {
            let ls = lists(&mut r);
            let (buf, offs) = concat(codec, &ls);
            for (i, (docs, _)) in ls.iter().enumerate() {
                let l = PostingList::parse(&buf, offs[i], codec);
                let last = *docs.last().unwrap();
                let mut los = vec![0u32, docs[0], last, last + 1, last + 1000];
                for k in [127usize, 128, 129, 255, 256, 257] {
                    if k < docs.len() {
                        los.push(docs[k]);
                        los.push(docs[k] + 1);
                        los.push(docs[k].saturating_sub(1));
                    }
                }
                for _ in 0..14 {
                    los.push(r.below(last as u64 + 3000) as u32);
                }
                for &lo in &los {
                    let hi = lo.saturating_add(1 + r.below(70_000) as u32);
                    let mut a = Cursor::new(l, 3);
                    a.next_geq(lo);
                    let mut b = Cursor::new_at(l, 3, lo, hi, true);
                    let mut steps = 0;
                    loop {
                        assert_eq!(a.doc, b.doc, "doc list {i} lo {lo} step {steps}");
                        if a.doc != END {
                            assert_eq!(a.score(), b.score());
                        }
                        if steps == 60 {
                            break;
                        }
                        steps += 1;
                        match r.below(4) {
                            0 if a.doc != END => {
                                a.next();
                                b.next();
                            }
                            1 => {
                                let t = a.doc.saturating_add(r.below(5000) as u32);
                                a.next_geq(t);
                                b.next_geq(t);
                            }
                            _ => {
                                let t = lo + r.below(80_000) as u32;
                                assert_eq!(a.block_max_geq(t), b.block_max_geq(t));
                            }
                        }
                    }
                    fixtures += 1;
                }
            }
        }
        assert!(fixtures >= 2000, "{fixtures} fixtures");
    }

    #[test]
    fn mode_parse_refuses_unknown() {
        assert_eq!(super::Mode::parse(None).unwrap(), super::Mode::B);
        assert_eq!(super::Mode::parse(Some("D")).unwrap(), super::Mode::D);
        assert!(super::Mode::parse(Some("P")).is_err());
        assert_eq!(super::Mode::parse(Some("W")).unwrap(), super::Mode::W);
        assert_eq!(super::Mode::W.window(32768), 8192);
        assert_eq!(super::Mode::W.low_water(), Some(4096));
        assert_eq!(super::Mode::F.low_water(), None);
        assert_eq!(super::Mode::parse(Some("Ld")).unwrap(), super::Mode::Ld);
        assert!(super::Mode::Ld.lazy() && super::Mode::Ld.ranged() && !super::Mode::D.lazy());
        assert_eq!(super::Mode::Ld.window(32768), 32768);
        assert!(super::Mode::parse(Some("lookahead")).is_err());
        assert_eq!(super::Mode::F.window(32768), 8192);
        assert_eq!(super::Mode::D.window(32768), 32768);
    }
}

#[cfg(test)]
mod lazy_tests {
    use crate::build::Encoder;
    use crate::format::{Bytes, DocCodec};
    use crate::postings::{Cursor, PostingList, END};

    /// E68 Ld: a deferred cursor equals the eager range cursor under every probe sequence the scoring loop issues
    /// (block-max lookups before the first completion seek, then seeks, nexts and lookups), on lists of every length.
    #[test]
    fn deferred_equals_eager_cursor() {
        let mut x = 68017u64;
        let mut rnd = |n: u64| {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            x % n.max(1)
        };
        let mut checked = 0;
        for codec in [DocCodec::Bp128, DocCodec::EliasFano, DocCodec::Hybrid] {
            for &n in &[129usize, 255, 256, 257, 400, 900, 1500] {
                let mut d = rnd(30) as u32;
                let (mut docs, mut imps) = (Vec::new(), Vec::new());
                for _ in 0..n {
                    docs.push(d);
                    imps.push(1 + rnd(200) as u32);
                    d += 1 + if rnd(5) == 0 { rnd(5000) } else { rnd(4) } as u32;
                }
                let mut out = Vec::new();
                Encoder::new(codec).encode(&docs, &imps, &mut out, &mut Bytes::default());
                out.extend(std::iter::repeat_n(0u8, 64));
                let l = PostingList::parse(&out, 0, codec);
                let last = *docs.last().unwrap();
                for _ in 0..60 {
                    let lo = rnd(last as u64 + 2) as u32;
                    let hi = lo + 1 + rnd(20_000) as u32;
                    let Some(mut b) = Cursor::deferred(l, 2, lo, hi) else {
                        continue;
                    };
                    let mut a = Cursor::new_at(l, 2, lo, hi, true);
                    assert_eq!(a.max_score(), b.max_score());
                    for _ in 0..rnd(4) {
                        let t = lo + rnd(30_000) as u32;
                        assert_eq!(a.block_max_geq(t), b.block_max_geq(t));
                    }
                    let first = lo + rnd(25_000) as u32;
                    a.next_geq(first);
                    b.next_geq(first);
                    for step in 0..50 {
                        assert_eq!(a.doc, b.doc, "lo {lo} step {step}");
                        if a.doc != END {
                            assert_eq!(a.score(), b.score());
                        }
                        match rnd(3) {
                            0 if a.doc != END => {
                                a.next();
                                b.next();
                            }
                            1 => {
                                let t = a.doc.saturating_add(rnd(3000) as u32);
                                a.next_geq(t);
                                b.next_geq(t);
                            }
                            _ => {
                                let t = lo + rnd(40_000) as u32;
                                assert_eq!(a.block_max_geq(t), b.block_max_geq(t));
                            }
                        }
                    }
                    checked += 1;
                }
            }
        }
        assert!(checked >= 600, "{checked}");
    }
}
