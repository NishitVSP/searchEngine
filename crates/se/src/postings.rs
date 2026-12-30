//! Reading posting lists: block decoding, skipping and block-max lookups.

use crate::codec::{ef_decode, get_varint, packed_len, unpack_scalar, Simd, BLOCK, EF_FLAG};
use crate::format::{DocCodec, TABLE_ENTRY};

/// Doc id of an exhausted cursor.
pub const END: u32 = u32::MAX;

/// E17 I/O pilot option C (E17.md section 10): with SE_POSTINGS_ADVICE=lookahead the postings map is read without
/// kernel readahead, and each cursor asks for its own list's next SE_LOOKAHEAD_KB (default 32) when decoding passes
/// what it asked for before (MADV_WILLNEED: asynchronous). 0 = off (every earlier measurement).
pub fn lookahead_bytes() -> usize {
    static L: std::sync::OnceLock<usize> = std::sync::OnceLock::new();
    *L.get_or_init(|| {
        if matches!(
            std::env::var("SE_POSTINGS_ADVICE").as_deref(),
            Ok("lookahead") | Ok("lookahead-heads")
        ) {
            std::env::var("SE_LOOKAHEAD_KB")
                .ok()
                .and_then(|v| v.parse().ok())
                .unwrap_or(32usize)
                * 1024
        } else {
            0
        }
    })
}

/// Asks the kernel to start reading `b` (page-aligned outward; advisory). Returns false when madvise reports an error
/// (the result is never used for correctness).
fn will_need(b: &[u8]) -> bool {
    if b.is_empty() {
        return true;
    }
    let page = 4096usize;
    let start = b.as_ptr() as usize & !(page - 1);
    let end = b.as_ptr() as usize + b.len();
    // SAFETY: the range lies inside a live read-only mapping (the slice's own pages); MADV_WILLNEED only schedules reads.
    unsafe { libc::madvise(start as *mut libc::c_void, end - start, libc::MADV_WILLNEED) == 0 }
}

#[derive(Clone, Copy)]
pub struct PostingList<'a> {
    pub df: u32,
    /// Largest impact in the list.
    pub max: u32,
    table: &'a [u8],
    data: &'a [u8],
    single_bits: (u8, u8),
}

impl<'a> PostingList<'a> {
    /// Each block says how its doc ids are coded (see [`EF_FLAG`]), so any [`DocCodec`] reads
    /// the same way.
    pub fn parse(buf: &'a [u8], offset: usize, _codec: DocCodec) -> Self {
        let mut p = offset;
        let df = get_varint(buf, &mut p) as u32;
        let max = u16::from_le_bytes([buf[p], buf[p + 1]]) as u32;
        p += 2;
        if df as usize <= BLOCK {
            Self {
                df,
                max,
                table: &[],
                data: &buf[p + 2..],
                single_bits: (buf[p], buf[p + 1]),
            }
        } else {
            let t = (df as usize).div_ceil(BLOCK) * TABLE_ENTRY;
            Self {
                df,
                max,
                table: &buf[p..p + t],
                data: &buf[p + t..],
                single_bits: (0, 0),
            }
        }
    }

    /// Every posting: (doc ids, impacts).
    pub fn decode_all(&self) -> (Vec<u32>, Vec<u32>) {
        let mut docs = Vec::with_capacity(self.df as usize);
        let mut imps = Vec::with_capacity(self.df as usize);
        let mut c = Cursor::new(*self, 1);
        while c.doc != END {
            docs.push(c.doc);
            imps.push(c.score());
            c.next();
        }
        (docs, imps)
    }

    /// Largest impact of this list in each of `ranges` equal ranges of `range_len` doc ids,
    /// from block metadata where it exists (no decoding of multi-block lists).
    pub fn range_max(&self, range_len: u32, out: &mut [u32]) {
        if self.single() {
            let c = Cursor::new(*self, 1);
            for &d in &c.docs[..c.len] {
                let r = (d / range_len) as usize;
                out[r] = out[r].max(self.max);
            }
            return;
        }
        let mut first = 0u32;
        for b in 0..self.blocks() {
            let last = self.block_last(b);
            let m = self.block_max(b);
            for slot in &mut out[(first / range_len) as usize..=(last / range_len) as usize] {
                *slot = (*slot).max(m);
            }
            first = last + 1;
        }
    }

    /// E23 trace: the blocks whose conservative doc interval [previous last + 1, last] meets [lo, hi): their
    /// count, their payload byte span (offsets into this list's data) and the first such block. A single-block list
    /// is one block covering everything. None when no block meets the interval.
    pub fn span(&self, lo: u32, hi: u32) -> Option<(u32, usize, usize, u32)> {
        if self.df == 0 || lo >= hi {
            return None;
        }
        if self.single() {
            return Some((1, 0, self.data.len(), 0));
        }
        let nb = self.blocks();
        let (mut a, mut z) = (0u32, nb);
        while a < z {
            let mid = (a + z) / 2;
            if self.block_last(mid) < lo {
                a = mid + 1;
            } else {
                z = mid;
            }
        }
        if a >= nb {
            return None;
        }
        let first_doc = |b: u32| {
            if b == 0 {
                0
            } else {
                self.block_last(b - 1) + 1
            }
        };
        let mut b = a;
        while b + 1 < nb && first_doc(b + 1) < hi {
            b += 1;
        }
        if first_doc(a) >= hi {
            return None;
        }
        let off = |b: u32| {
            let e = self.entry(b);
            u32::from_le_bytes([e[4], e[5], e[6], e[7]]) as usize
        };
        let end = if b + 1 < nb {
            off(b + 1)
        } else {
            self.data.len()
        };
        Some((b - a + 1, off(a), end, a))
    }

    /// The byte offset of this list's data (and of its block table) inside the mapped postings file.
    pub fn abs_offsets(&self, base: &[u8]) -> (usize, usize) {
        let b = base.as_ptr() as usize;
        (
            self.data.as_ptr() as usize - b,
            self.table.as_ptr() as usize - b,
        )
    }

    /// E65: the byte offset of this list's data inside the mapped postings file (valid for single-block lists too,
    /// whose block table is empty).
    pub fn data_offset(&self, base: &[u8]) -> usize {
        self.data.as_ptr() as usize - base.as_ptr() as usize
    }

    /// The size of a block-table entry, for page accounting.
    pub fn table_bytes(&self, blocks: u32) -> usize {
        if self.single() {
            0
        } else {
            blocks as usize * TABLE_ENTRY
        }
    }

    /// Option C2: asks the kernel to start reading `bytes` of this list's data from the first block that can hold
    /// `doc` (the block table is resident metadata; a binary search on the blocks' last doc ids). E65: in every mode
    /// but B the request stops at the list's own logical end.
    pub fn prefetch_from(&self, doc: u32, bytes: usize) {
        let lim = self.hint_lim();
        if self.single() {
            self.hint(0, lim);
            return;
        }
        let lo = self.first_block_geq(doc);
        if lo >= self.blocks() {
            return;
        }
        let off = self.block_off(lo);
        let end = (off + bytes).min(lim);
        self.hint(off, end);
    }

    /// E65 D/F: the head hint of one routed range [lo, hi): `bytes` from the first block whose last doc is >= lo, never
    /// past the end of the last block that can hold a doc < hi. A single-block list asks for its whole payload.
    pub fn prefetch_range(&self, lo: u32, hi: u32, bytes: usize) {
        if self.df == 0 || lo >= hi {
            return;
        }
        if self.single() {
            self.hint(0, self.payload());
            return;
        }
        let a = self.first_block_geq(lo);
        if a >= self.blocks() {
            return;
        }
        let off = self.block_off(a);
        let end = (off + bytes).min(self.range_end(hi));
        if end > off {
            self.hint(off, end);
        }
    }

    /// E65: bytes of this list's data actually written (block metadata only; no payload is read). None on
    /// inconsistent metadata.
    pub fn payload_len(&self) -> Option<usize> {
        let ok = |b: u8| b <= 32;
        if self.single() {
            let n = self.df as usize;
            let (bd, bi) = self.single_bits;
            if !ok(bd) || !ok(bi) {
                return None;
            }
            let l = packed_len(n, bd).checked_add(packed_len(n, bi))?;
            return (l <= self.data.len()).then_some(l);
        }
        let b = self.blocks().checked_sub(1)?;
        let n = (self.df as usize).checked_sub(b as usize * BLOCK)?;
        let e = self.entry(b);
        let (bd, bi) = (e[10], e[11]);
        let docs_len = if bd & EF_FLAG != 0 {
            let l = bd & !EF_FLAG;
            if !ok(l) {
                return None;
            }
            let prev = if b == 0 { 0 } else { self.block_last(b - 1) };
            let u = self.block_last(b).checked_sub(prev)? as u64;
            packed_len(n, l).checked_add((((u >> l) as usize).checked_add(n)?).div_ceil(8))?
        } else {
            if !ok(bd) {
                return None;
            }
            packed_len(n, bd)
        };
        if !ok(bi) {
            return None;
        }
        let total = self
            .block_off(b)
            .checked_add(docs_len)?
            .checked_add(packed_len(n, bi))?;
        (total <= self.data.len()).then_some(total)
    }

    /// [`payload_len`](Self::payload_len), refusing corrupt metadata.
    pub fn payload(&self) -> usize {
        self.payload_len().expect("corrupt posting-list metadata")
    }

    /// Hint limit of this mode: B keeps the c757aea limit (the end of the mapped suffix), every other mode the list end.
    fn hint_lim(&self) -> usize {
        if crate::e65::mode().list_end() {
            self.payload()
        } else {
            self.data.len()
        }
    }

    /// First block whose last doc id is >= `doc` (`blocks()` if none). Multi-block lists only.
    pub fn first_block_geq(&self, doc: u32) -> u32 {
        let (mut lo, mut hi) = (0u32, self.blocks());
        while lo < hi {
            let mid = (lo + hi) / 2;
            if self.block_last(mid) < doc {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        lo
    }

    /// Payload offset of block `b`.
    pub fn block_off(&self, b: u32) -> usize {
        let e = self.entry(b);
        u32::from_le_bytes([e[4], e[5], e[6], e[7]]) as usize
    }

    /// End offset of the last block that can hold a doc < `hi` (the first block whose last doc is >= hi - 1, clamped
    /// to the last block): a conservative bound for a range ending at `hi` (hi >= 1).
    pub fn range_end(&self, hi: u32) -> usize {
        let nb = self.blocks();
        let z = self.first_block_geq(hi.saturating_sub(1)).min(nb - 1);
        if z + 1 < nb {
            self.block_off(z + 1)
        } else {
            self.payload()
        }
    }

    /// One advisory read of data[from..to] (offsets into this list's data), traced on untimed passes.
    fn hint(&self, from: usize, to: usize) {
        let b = &self.data[from..to];
        let ok = will_need(b);
        if crate::e65::tracing() {
            let page = 4096usize;
            let s = b.as_ptr() as usize;
            let rounded = if b.is_empty() {
                0
            } else {
                ((s + b.len() + page - 1) & !(page - 1)) - (s & !(page - 1))
            };
            let over = to.saturating_sub(self.payload_len().unwrap_or(self.data.len()));
            crate::e65::note_hint(b.len(), rounded, over, self.single(), ok);
        }
    }

    pub fn is_single(&self) -> bool {
        self.single()
    }

    pub fn blocks(&self) -> u32 {
        (self.df as usize).div_ceil(BLOCK) as u32
    }

    fn single(&self) -> bool {
        self.table.is_empty()
    }

    #[inline]
    fn entry(&self, b: u32) -> &'a [u8] {
        let t: &'a [u8] = self.table;
        let e = b as usize * TABLE_ENTRY;
        &t[e..e + TABLE_ENTRY]
    }

    #[inline]
    fn block_last(&self, b: u32) -> u32 {
        let e = self.entry(b);
        u32::from_le_bytes([e[0], e[1], e[2], e[3]])
    }

    #[inline]
    fn block_max(&self, b: u32) -> u32 {
        let e = self.entry(b);
        u16::from_le_bytes([e[8], e[9]]) as u32
    }
}

/// A position in a posting list. Scores are `impact * weight` (weight = query term frequency).
pub struct Cursor<'a> {
    list: PostingList<'a>,
    simd: Simd,
    nblocks: u32,
    block: u32,
    /// Block used for block-max lookups; never behind `block`.
    shallow: u32,
    len: usize,
    pos: usize,
    pub doc: u32,
    pub weight: u32,
    docs: [u32; BLOCK],
    imps: [u32; BLOCK],
    /// Option C: offset in the list's data up to which reads were requested.
    ahead: usize,
    /// E65: refill hints stop here (B: the mapped suffix's end; C, R: the list end; D, F: the routed range's end).
    lim: usize,
    /// E65: refill window in bytes (SE_LOOKAHEAD_KB; F: 8 KiB).
    win: usize,
    /// E68 trace: a block was already decoded (later hints are refills).
    decoded: bool,
    /// E68 Ld: metadata-only until the first completion `next_geq` (block = shallow = first block whose last doc >= plo).
    pending: bool,
    plo: u32,
}

impl<'a> Cursor<'a> {
    pub fn new(list: PostingList<'a>, weight: u32) -> Self {
        let mut c = Self {
            list,
            simd: Simd::default(),
            nblocks: list.blocks(),
            block: 0,
            shallow: 0,
            len: 0,
            pos: 0,
            doc: END,
            weight,
            docs: [0; BLOCK],
            imps: [0; BLOCK],
            ahead: 0,
            lim: list.hint_lim(),
            win: crate::e65::mode().window(lookahead_bytes()),
            decoded: false,
            pending: false,
            plo: 0,
        };
        c.decode(0);
        c.doc = c.docs[0];
        if crate::e65::tracing() {
            crate::e65::note_start(false, 0);
        }
        c
    }

    /// E65 D/F: the cursor of a routed range [lo, hi), built at the first block whose last doc is >= lo (one decode)
    /// instead of block 0 followed by `next_geq(lo)`. The state equals the original constructor's after
    /// `next_geq(lo)`; a single-block list, or a range past the list's last doc, takes the original path. The head hint
    /// already requested for this range (`prefetch_range`) counts as requested, so the first decode asks for nothing.
    pub fn new_at(list: PostingList<'a>, weight: u32, lo: u32, hi: u32, heads: bool) -> Self {
        let nblocks = list.blocks();
        let a = if list.single() || list.df == 0 {
            nblocks
        } else {
            list.first_block_geq(lo)
        };
        if a >= nblocks {
            let mut c = Self::new(list, weight);
            c.next_geq(lo);
            return c;
        }
        let win = crate::e65::mode().window(lookahead_bytes());
        let lim = list.range_end(hi.max(lo + 1));
        let off = list.block_off(a);
        let ahead = if heads && win > 0 {
            (off + win).min(lim).max(off)
        } else {
            0
        };
        let mut c = Self {
            list,
            simd: Simd::default(),
            nblocks,
            block: 0,
            shallow: 0,
            len: 0,
            pos: 0,
            doc: END,
            weight,
            docs: [0; BLOCK],
            imps: [0; BLOCK],
            ahead,
            lim,
            win,
            decoded: false,
            pending: false,
            plo: 0,
        };
        c.decode(a);
        while c.docs[c.pos] < lo {
            c.pos += 1;
        }
        c.doc = c.docs[c.pos];
        if crate::e65::tracing() {
            crate::e65::note_start(true, a);
        }
        c
    }

    pub fn df(&self) -> u32 {
        self.list.df
    }

    /// E68 trace: a multi-block list (single-block lists keep their eager decoder).
    pub fn is_multi(&self) -> bool {
        !self.list.single()
    }

    /// E68 Ld: a metadata-only cursor for range [lo, hi) of a multi-block list with a block whose last doc is >= lo
    /// (None otherwise: the caller builds the eager cursor). Its maximum score and block-max answers equal the eager
    /// cursor's; the first `next_geq` decodes the first block that can hold the target, exactly as the eager cursor
    /// would reach it. No payload byte is read or hinted before that.
    pub fn deferred(list: PostingList<'a>, weight: u32, lo: u32, hi: u32) -> Option<Self> {
        if list.single() || list.df == 0 {
            return None;
        }
        let nblocks = list.blocks();
        let a = list.first_block_geq(lo);
        if a >= nblocks {
            return None;
        }
        if crate::e65::tracing() {
            crate::e65::e68_lazy(0);
        }
        Some(Self {
            list,
            simd: Simd::default(),
            nblocks,
            block: a,
            shallow: a,
            len: 0,
            pos: 0,
            doc: END,
            weight,
            docs: [0; BLOCK],
            imps: [0; BLOCK],
            ahead: 0,
            lim: list.range_end(hi.max(lo + 1)),
            win: crate::e65::mode().window(lookahead_bytes()),
            decoded: false,
            pending: true,
            plo: lo,
        })
    }

    /// E68 Ld: first completion probe of a deferred cursor (target is a candidate in [lo, hi)).
    fn materialize(&mut self, target: u32) {
        self.pending = false;
        if crate::e65::tracing() {
            crate::e65::e68_lazy(1);
        }
        let mut t = target.max(self.plo);
        if crate::e65::mutant() == 2 {
            t = t.saturating_add(1); // mutant: off by one
        }
        let a = self.block;
        let b = self.list.first_block_geq(t).max(a);
        if b >= self.nblocks {
            // the eager cursor had decoded block `a` at range entry and then ran off the end
            self.decode(a);
            self.pos = self.len - 1;
            self.doc = END;
            return;
        }
        self.decode(if crate::e65::mutant() == 1 { a } else { b }); // mutant 1: skip the seek
        while self.pos < self.len && self.docs[self.pos] < t {
            self.pos += 1;
        }
        if self.pos == self.len {
            self.pos = self.len - 1;
            self.doc = END;
            return;
        }
        self.doc = self.docs[self.pos];
    }

    #[inline]
    pub fn max_score(&self) -> u32 {
        self.list.max * self.weight
    }

    #[inline]
    pub fn score(&self) -> u32 {
        self.imps[self.pos] * self.weight
    }

    fn decode(&mut self, b: u32) {
        let (n, initial, data, bd, bi);
        if self.list.single() {
            n = self.list.df as usize;
            initial = 0;
            data = self.list.data;
            bd = self.list.single_bits.0;
            bi = self.list.single_bits.1;
        } else {
            let e = self.list.entry(b);
            let off = u32::from_le_bytes([e[4], e[5], e[6], e[7]]) as usize;
            n = if b + 1 == self.nblocks {
                self.list.df as usize - b as usize * BLOCK
            } else {
                BLOCK
            };
            initial = if b == 0 {
                0
            } else {
                self.list.block_last(b - 1)
            };
            data = &self.list.data[off..];
            let la = self.win;
            if let Some(low) = crate::e65::mode().low_water() {
                // 28E E68 W: refill when the requested span ahead of this decode has <= `low` bytes left (or none);
                // target `off + la`, never re-requesting covered bytes and never past the routed range's last block
                let remaining = self.ahead.saturating_sub(off);
                if la > 0 && off < self.lim && (off >= self.ahead || remaining <= low) {
                    let from = off.max(self.ahead);
                    let end = off.saturating_add(la).min(self.lim);
                    if from < end {
                        if self.decoded && crate::e65::tracing() {
                            crate::e65::e68_refill(off, self.ahead);
                        }
                        self.list.hint(from, end);
                        self.ahead = end;
                    }
                }
            } else if la > 0 && off + 256 > self.ahead {
                let end = (off + la).min(self.lim);
                if crate::e65::mode().ranged() {
                    // D/F: never re-request covered bytes, nothing past the routed range's last block
                    let from = off.max(self.ahead);
                    if end > from {
                        if self.decoded && crate::e65::tracing() {
                            crate::e65::e68_refill(off, self.ahead);
                        }
                        self.list.hint(from, end);
                    }
                    self.ahead = self.ahead.max(end);
                } else {
                    self.list.hint(off, end);
                    self.ahead = end;
                }
            }
            bd = e[10];
            bi = e[11];
        }
        if bd & EF_FLAG != 0 && !self.list.single() {
            let used = ef_decode(
                &self.simd,
                initial,
                data,
                bd & !EF_FLAG,
                &mut self.docs[..n],
            );
            if n == BLOCK {
                self.simd.unpack(&data[used..], bi, &mut self.imps);
            } else {
                unpack_scalar(&data[used..], bi, &mut self.imps[..n]);
            }
        } else if n == BLOCK && !self.list.single() {
            let used = self.simd.unpack_sorted(initial, data, bd, &mut self.docs);
            self.simd.unpack(&data[used..], bi, &mut self.imps);
        } else {
            let used = unpack_scalar(data, bd, &mut self.docs[..n]);
            let mut prev = initial;
            for d in &mut self.docs[..n] {
                prev += *d;
                *d = prev;
            }
            unpack_scalar(&data[used..], bi, &mut self.imps[..n]);
        }
        for x in &mut self.imps[..n] {
            *x += 1;
        }
        self.len = n;
        self.block = b;
        self.pos = 0;
        self.decoded = true;
        if self.shallow < b {
            self.shallow = b;
        }
    }

    #[inline]
    fn last_of(&self, b: u32) -> u32 {
        if self.list.single() {
            self.docs[self.len - 1]
        } else {
            self.list.block_last(b)
        }
    }

    #[inline]
    pub fn next(&mut self) {
        self.pos += 1;
        if self.pos < self.len {
            self.doc = self.docs[self.pos];
        } else if self.block + 1 < self.nblocks {
            self.decode(self.block + 1);
            self.doc = self.docs[0];
        } else {
            self.pos = self.len - 1;
            self.doc = END;
        }
    }

    /// Moves to the first posting with doc id >= `target`.
    pub fn next_geq(&mut self, target: u32) {
        if self.pending {
            self.materialize(target);
            return;
        }
        if target <= self.doc {
            return;
        }
        if target > self.last_of(self.block) {
            let mut b = self.block + 1;
            if self.shallow > b && self.list.block_last(self.shallow - 1) < target {
                b = self.shallow;
            }
            while b < self.nblocks && self.list.block_last(b) < target {
                b += 1;
            }
            if b >= self.nblocks {
                self.pos = self.len - 1;
                self.doc = END;
                return;
            }
            self.decode(b);
        }
        while self.docs[self.pos] < target {
            self.pos += 1;
        }
        self.doc = self.docs[self.pos];
    }

    /// Largest impact in the block that would hold `target`, without decoding it
    /// (0 if the list ends before `target`).
    pub fn block_max_geq(&mut self, target: u32) -> u32 {
        if self.list.single() {
            return if target <= self.docs[self.len - 1] {
                self.list.max
            } else {
                0
            };
        }
        let mut b = self.shallow.max(self.block);
        while b < self.nblocks && self.list.block_last(b) < target {
            b += 1;
        }
        self.shallow = b;
        if b < self.nblocks {
            self.list.block_max(b)
        } else {
            0
        }
    }
}
