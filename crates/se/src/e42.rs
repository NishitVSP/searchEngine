//! E42 (27A): first-wave range-champion nomination without changing C.
//!
//! Modes (opt-in; the default stays plain U):
//! - `legacy`: 26A's [`Index::e40_nominate`] with its per-proposal external-ID lookups;
//! - `defer`: the same allocation and sort with internal IDs only;
//! - `stream`: deferred IDs plus an exact fixed-size streaming selection: per omitted range, S = Σ weighted fifth
//!   impacts, a document's upper bound is L + (S − B) (B = the caps of its observed terms), the eight best by
//!   (−L, −U, doc) are kept, and every evicted or losing document and every range with S > 0 folds into the best
//!   unseen key.
//!
//! Every active mode writes the same C wire frame: version u8, flags u8, count u16, unseen bound u32, unseen doc u32,
//! then count × (doc, lo, hi) u32 (little-endian; 108 bytes at eight records). Sidecar access: `normal` (mmap),
//! `random` (mmap with `MADV_RANDOM` on the sidecar mapping only), `pread-random` (a separate descriptor with
//! `POSIX_FADV_RANDOM` and one `read_exact_at` of the 1,088-byte list record).

use std::cell::RefCell;
use std::path::Path;

use anyhow::{bail, ensure, Context, Result};

use crate::e40::{Champions, Proposal, RECORD, SIDECAR_HEADER};
use crate::index::Index;

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub enum Nomination {
    /// 26A's arm E exactly: no frame, estimated message bytes.
    #[default]
    Original,
    Legacy,
    Defer,
    Stream,
}

impl std::str::FromStr for Nomination {
    type Err = anyhow::Error;
    fn from_str(s: &str) -> Result<Self> {
        Ok(match s {
            "original" => Self::Original,
            "legacy" => Self::Legacy,
            "defer" => Self::Defer,
            "stream" => Self::Stream,
            _ => bail!("--nomination: off | original | legacy | defer | stream"),
        })
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub enum ChampionIo {
    #[default]
    Normal,
    Random,
    PreadRandom,
}

impl std::str::FromStr for ChampionIo {
    type Err = anyhow::Error;
    fn from_str(s: &str) -> Result<Self> {
        Ok(match s {
            "normal" => Self::Normal,
            "random" => Self::Random,
            "pread-random" => Self::PreadRandom,
            _ => bail!("--champion-io: normal | random | pread-random"),
        })
    }
}

/// The sidecar read path for one list: the whole 64-range block of a long list.
pub struct ListReader {
    map: Option<memmap2::Mmap>,
    file: Option<std::fs::File>,
    nr: usize,
    lists: usize,
    pub io: ChampionIo,
    pub advice_ok: bool,
}

impl ListReader {
    pub fn open(dir: &Path, nranges: u32, io: ChampionIo) -> Result<Self> {
        let p = dir.join(format!("rc40-{nranges}.bin"));
        let f = std::fs::File::open(&p).with_context(|| format!("open {}", p.display()))?;
        // header via an ordinary read: identical for every mode
        let mut h = [0u8; SIDECAR_HEADER];
        {
            use std::os::unix::fs::FileExt;
            f.read_exact_at(&mut h, 0)?;
        }
        ensure!(&h[..4] == b"RC40", "not an RC40 sidecar");
        let u = |i: usize| u32::from_le_bytes(h[i..i + 4].try_into().unwrap()) as usize;
        let (nr, lists) = (u(12), u(20));
        let len = f.metadata()?.len() as usize;
        ensure!(
            len == SIDECAR_HEADER + lists * nr * RECORD,
            "sidecar size does not match its header"
        );
        let mut advice_ok = true;
        let (map, file) = match io {
            ChampionIo::Normal | ChampionIo::Random => {
                // SAFETY: the file is immutable once written and verified by its manifest.
                let m = unsafe { memmap2::Mmap::map(&f)? };
                if io == ChampionIo::Random {
                    advice_ok = m.advise(memmap2::Advice::Random).is_ok();
                }
                (Some(m), None)
            }
            ChampionIo::PreadRandom => {
                use std::os::fd::AsRawFd;
                // SAFETY: a valid open descriptor; offset 0, length 0 = the whole file.
                let rc =
                    unsafe { libc::posix_fadvise(f.as_raw_fd(), 0, 0, libc::POSIX_FADV_RANDOM) };
                advice_ok = rc == 0;
                (None, Some(f))
            }
        };
        Ok(Self {
            map,
            file,
            nr,
            lists,
            io,
            advice_ok,
        })
    }

    /// Bytes of one list's block (`nr * 17`).
    pub fn block_len(&self) -> usize {
        self.nr * RECORD
    }

    /// The 64 records of list `i` (`nr * 17` bytes).
    pub fn block<'a>(&'a self, i: usize, buf: &'a mut Vec<u8>) -> Result<&'a [u8]> {
        ensure!(i < self.lists, "list ordinal {i} outside the sidecar");
        let len = self.nr * RECORD;
        let off = SIDECAR_HEADER + i * len;
        match (&self.map, &self.file) {
            (Some(m), _) => Ok(&m[off..off + len]),
            (None, Some(f)) => {
                use std::os::unix::fs::FileExt;
                buf.resize(len, 0);
                f.read_exact_at(&mut buf[..len], off as u64)?;
                Ok(&buf[..len])
            }
            _ => bail!("no sidecar handle"),
        }
    }
}

#[inline]
fn rec(b: &[u8], r: usize) -> ([(u32, u32); 4], u32) {
    let p = &b[r * RECORD..(r + 1) * RECORD];
    let mut e = [(0u32, 0u32); 4];
    for (k, slot) in e.iter_mut().enumerate() {
        let w = u32::from_le_bytes(p[4 * k..4 * k + 4].try_into().unwrap());
        *slot = (w >> 8, w & 0xff);
    }
    (e, p[16] as u32)
}

/// A nomination result in internal IDs: the C wire content.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Nominees {
    pub fallback: bool,
    /// (doc, lo, hi) in (−lo, −hi, doc) order.
    pub top: Vec<(u32, u32, u32)>,
    /// best unseen (bound, doc): the largest bound, ties to the smaller doc.
    pub unseen: Option<(u32, u32)>,
    pub triples: usize,
}

impl Nominees {
    pub fn from_champions(c: &Champions) -> Self {
        Self {
            fallback: c.fallback,
            top: c
                .proposals
                .iter()
                .map(|p: &Proposal| (p.doc, p.lo, p.hi))
                .collect(),
            unseen: c.unseen_best,
            triples: c.triples,
        }
    }
}

/// Writes the C frame into `out` (cleared first); returns its length.
pub fn encode(n: &Nominees, out: &mut Vec<u8>) -> usize {
    out.clear();
    out.push(1);
    let flags = (n.fallback as u8) | ((n.unseen.is_some() as u8) << 1);
    out.push(flags);
    out.extend_from_slice(&(n.top.len() as u16).to_le_bytes());
    let (b, d) = n.unseen.unwrap_or((0, 0));
    out.extend_from_slice(&b.to_le_bytes());
    out.extend_from_slice(&d.to_le_bytes());
    for &(d, lo, hi) in &n.top {
        out.extend_from_slice(&d.to_le_bytes());
        out.extend_from_slice(&lo.to_le_bytes());
        out.extend_from_slice(&hi.to_le_bytes());
    }
    out.len()
}

/// Decodes a C frame (rejects bad versions, lengths, lo > hi, duplicates and unknown flags).
pub fn decode(b: &[u8]) -> Result<Nominees> {
    ensure!(b.len() >= 12 && b[0] == 1, "frame version or length");
    ensure!(b[1] & !3 == 0, "unknown flags");
    let n = u16::from_le_bytes([b[2], b[3]]) as usize;
    ensure!(b.len() == 12 + 12 * n, "frame length");
    let u = |i: usize| u32::from_le_bytes(b[i..i + 4].try_into().unwrap());
    let unseen = (b[1] & 2 != 0).then(|| (u(4), u(8)));
    let mut top = Vec::with_capacity(n);
    for k in 0..n {
        let (d, lo, hi) = (u(12 + 12 * k), u(16 + 12 * k), u(20 + 12 * k));
        ensure!(lo <= hi, "lo > hi");
        ensure!(
            !top.iter().any(|x: &(u32, u32, u32)| x.0 == d),
            "duplicate nominee"
        );
        top.push((d, lo, hi));
    }
    Ok(Nominees {
        fallback: b[1] & 1 != 0,
        top,
        unseen,
        triples: 0,
    })
}

#[derive(Default)]
struct Scratch {
    rows: Vec<(u32, u8, u32)>, // (doc, term, weighted impact), one omitted range at a time
    buf: Vec<u8>,
    frame: Vec<u8>,
    cursors: Vec<usize>,
    blocks: Vec<u8>,
}

thread_local! {
    static SCRATCH: RefCell<Scratch> = RefCell::new(Scratch::default());
}

/// Encodes `n` into the worker's reusable frame and returns (frame bytes, a digest of the frame) — the encoding sink
/// inside the timing fence.
pub fn emit(n: &Nominees) -> (usize, u64) {
    SCRATCH.with(|s| {
        let s = &mut *s.borrow_mut();
        let len = encode(n, &mut s.frame);
        let mut h = 0xcbf29ce484222325u64;
        for &x in &s.frame {
            h = (h ^ x as u64).wrapping_mul(0x100000001b3);
        }
        (len, std::hint::black_box(h))
    })
}

/// The exact streaming nomination. `terms` as from [`Index::e40_features`]; `domain` = the routed ranges.
#[allow(clippy::type_complexity)]
pub fn stream(
    ix: &Index,
    terms: &[(u32, Option<usize>, Option<(Vec<u32>, Vec<u32>)>)],
    nranges: u32,
    domain: &[usize],
    rd: &ListReader,
    send: usize,
) -> Result<Nominees> {
    let n = ix.meta.docs;
    let mut out = Nominees::default();
    if terms.is_empty() || n == 0 {
        return Ok(out);
    }
    if terms.len() > 16 {
        out.fallback = true;
        return Ok(out);
    }
    ensure!((1..=64).contains(&nranges), "nranges must be 1..=64");
    let rl = n.div_ceil(nranges);
    let nr = n.div_ceil(rl) as usize;
    let mut omitted: u64 = if nr == 64 { u64::MAX } else { (1u64 << nr) - 1 };
    for &r in domain {
        if r < nr {
            omitted &= !(1u64 << r);
        }
    }
    SCRATCH.with(|sc| -> Result<Nominees> {
        let sc = &mut *sc.borrow_mut();
        let Scratch {
            rows,
            buf,
            cursors,
            blocks,
            ..
        } = sc;
        // the 64-range blocks of the long lists, each read once into one reusable buffer
        let blen = rd.nr * RECORD;
        blocks.clear();
        let mut block_of = [None::<usize>; 16];
        for (t, (_, pos, _)) in terms.iter().enumerate() {
            if let Some(i) = pos {
                let b = rd.block(*i, buf)?;
                block_of[t] = Some(blocks.len());
                blocks.extend_from_slice(b);
            }
        }
        cursors.clear();
        cursors.resize(terms.len(), 0);
        let mut top: Vec<(u32, u32, u32)> = Vec::with_capacity(send + 1); // (lo, hi, doc), best first
        let mut best: Option<(u32, u32)> = None;
        let fold = |u: u32, d: u32, best: &mut Option<(u32, u32)>| {
            if u > 0 {
                *best = Some(match *best {
                    None => (u, d),
                    Some((bu, bd)) => {
                        if u > bu || (u == bu && d < bd) {
                            (u, d)
                        } else {
                            (bu, bd)
                        }
                    }
                });
            }
        };
        // (lo, hi, doc): better = smaller (−lo, −hi, doc)
        use std::cmp::Reverse;
        let better = |a: &(u32, u32, u32), b: &(u32, u32, u32)| {
            (Reverse(a.0), Reverse(a.1), a.2) < (Reverse(b.0), Reverse(b.1), b.2)
        };
        let mut triples = 0usize;
        let mut caps = [0u32; 16];
        let mut m = omitted;
        while m != 0 {
            let r = m.trailing_zeros() as usize;
            m &= m - 1;
            let (lo_doc, hi_doc) = (r as u32 * rl, ((r as u32 + 1) * rl).min(n));
            rows.clear();
            let mut s_sum: u64 = 0;
            for (t, (w, _, dec)) in terms.iter().enumerate() {
                caps[t] = 0;
                match (block_of[t], dec) {
                    (Some(bi), _) => {
                        let (e, fifth) = rec(&blocks[bi..bi + blen], r);
                        for &(o, x) in &e {
                            if x > 0 {
                                let wx = x.checked_mul(*w).context("weighted impact overflow")?;
                                rows.push((lo_doc + o, t as u8, wx));
                            }
                        }
                        caps[t] = fifth.checked_mul(*w).context("cap overflow")?;
                        s_sum += caps[t] as u64;
                    }
                    (None, Some((d, x))) => {
                        // one forward pass over the sorted short list
                        let c = &mut cursors[t];
                        while *c < d.len() && d[*c] < lo_doc {
                            *c += 1;
                        }
                        while *c < d.len() && d[*c] < hi_doc {
                            let wx = x[*c].checked_mul(*w).context("weighted impact overflow")?;
                            rows.push((d[*c], t as u8, wx));
                            *c += 1;
                        }
                    }
                    _ => {}
                }
            }
            triples += rows.len();
            if triples > 32_768 {
                return Ok(Nominees {
                    fallback: true,
                    triples,
                    ..Default::default()
                });
            }
            let s: u32 = u32::try_from(s_sum).context("range cap sum overflow")?;
            fold(s, lo_doc, &mut best);
            rows.sort_unstable();
            let mut i = 0;
            while i < rows.len() {
                let d = rows[i].0;
                let (mut l, mut b, mut seen) = (0u64, 0u64, 0u32);
                while i < rows.len() && rows[i].0 == d {
                    let t = rows[i].1 as usize;
                    ensure!(
                        seen & (1 << t) == 0,
                        "a term observed twice for one document"
                    );
                    seen |= 1 << t;
                    l += rows[i].2 as u64;
                    b += caps[t] as u64;
                    i += 1;
                }
                let lo = u32::try_from(l).context("lower bound overflow")?;
                let hi = u32::try_from(l + s_sum - b).context("upper bound overflow")?;
                let cand = (lo, hi, d);
                if top.len() < send {
                    let at = top
                        .iter()
                        .position(|x| better(&cand, x))
                        .unwrap_or(top.len());
                    top.insert(at, cand);
                } else if better(&cand, top.last().unwrap()) {
                    let at = top.iter().position(|x| better(&cand, x)).unwrap();
                    top.insert(at, cand);
                    let lost = top.pop().unwrap();
                    fold(lost.1, lost.2, &mut best);
                } else {
                    fold(hi, d, &mut best);
                }
            }
        }
        out.triples = triples;
        out.top = top.into_iter().map(|(lo, hi, d)| (d, lo, hi)).collect();
        out.unseen = best;
        Ok(out)
    })
}

// ------------------------------------------------------------------------------------------- the champion manifest

/// Writes `rc40-<R>.manifest.json` binding the sidecar to its generation (format, geometry, list order, cutoff and the
/// content digests of the sidecar, range table, postings, document table, terms and metadata).
pub fn write_manifest(
    ix: &Index,
    dir: &Path,
    nranges: u32,
    cutoff: u32,
) -> Result<serde_json::Value> {
    let n = ix.meta.docs;
    let rl = n.div_ceil(nranges.max(1));
    let mut files = serde_json::Map::new();
    for name in [
        format!("rc40-{nranges}.bin"),
        format!("rstats-{nranges}.bin"),
        "postings.bin".into(),
        "docs.bin".into(),
        "terms.fst".into(),
        "meta.json".into(),
    ] {
        let (d, b) = crate::e38::content_digest(&dir.join(&name))?;
        files.insert(
            name,
            serde_json::json!({"digest": format!("{d:016x}"), "bytes": b}),
        );
    }
    let v = serde_json::json!({"format": "RC40", "version": 1, "endianness": "little", "docs": n, "nranges": nranges,
        "range_len": rl, "lists": ix.e40_table_offsets(nranges).map(|o| o.len()).unwrap_or(0),
        "list_order": "range-table order (ascending posting offset)", "cutoff": cutoff, "record_bytes": RECORD,
        "header_bytes": SIDECAR_HEADER, "files": files});
    std::fs::write(
        dir.join(format!("rc40-{nranges}.manifest.json")),
        serde_json::to_vec_pretty(&v)?,
    )?;
    Ok(v)
}

/// Verifies the champion manifest before serving: geometry, list count and the sidecar's full digest always; the other
/// files' digests too when `full` (startup cost is priced by the caller). Errors on any mismatch (fail closed).
pub fn verify_manifest(
    ix: &Index,
    dir: &Path,
    manifest: &Path,
    nranges: u32,
    full: bool,
) -> Result<()> {
    let m: serde_json::Value = serde_json::from_slice(&std::fs::read(manifest)?)?;
    let n = ix.meta.docs;
    ensure!(
        m["format"] == "RC40" && m["version"] == 1 && m["endianness"] == "little",
        "manifest format"
    );
    ensure!(
        m["docs"] == n && m["nranges"] == nranges && m["range_len"] == n.div_ceil(nranges.max(1)),
        "manifest geometry"
    );
    let lists = ix.e40_table_offsets(nranges).map(|o| o.len()).unwrap_or(0);
    ensure!(
        m["lists"] == lists,
        "manifest list count differs from the range table"
    );
    let files = m["files"].as_object().context("manifest files")?;
    for (name, want) in files {
        let p = dir.join(name);
        let len = std::fs::metadata(&p)
            .with_context(|| format!("stat {}", p.display()))?
            .len();
        ensure!(
            want["bytes"] == len,
            "{name}: size differs from the manifest"
        );
        if full || name.starts_with("rc40-") {
            let (d, _) = crate::e38::content_digest(&p)?;
            ensure!(
                want["digest"] == format!("{d:016x}"),
                "{name}: digest differs from the manifest (stale or swapped)"
            );
        }
    }
    Ok(())
}
