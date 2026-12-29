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
            Some(x) => Err(format!("unknown SE_E65_MODE {x:?}")),
        }
    }
    /// Hints stop at the list's logical end.
    pub fn list_end(self) -> bool {
        self != Mode::B
    }
    /// Hints stop at the routed range's last possible block; ranged cursors start at their first block.
    pub fn ranged(self) -> bool {
        matches!(self, Mode::D | Mode::F)
    }
    pub fn random(self) -> bool {
        self == Mode::R
    }
    /// Hint window in bytes given the configured lookahead (`SE_LOOKAHEAD_KB`).
    pub fn window(self, configured: usize) -> usize {
        if self == Mode::F && configured > 0 {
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
            "start_block_sum": t.start_block_sum.load(Relaxed)}) } else { serde_json::Value::Null },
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
                let (data_at, _) = l.abs_offsets(&buf);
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
        assert!(super::Mode::parse(Some("lookahead")).is_err());
        assert_eq!(super::Mode::F.window(32768), 8192);
        assert_eq!(super::Mode::D.window(32768), 32768);
    }
}
