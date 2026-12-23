//! Reading posting lists: block decoding, skipping and block-max lookups.

use crate::codec::{ef_decode, get_varint, unpack_scalar, Simd, BLOCK, EF_FLAG};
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

/// Asks the kernel to start reading `b` (page-aligned outward; advisory, errors ignored).
fn will_need(b: &[u8]) {
    if b.is_empty() {
        return;
    }
    let page = 4096usize;
    let start = b.as_ptr() as usize & !(page - 1);
    let end = b.as_ptr() as usize + b.len();
    // SAFETY: the range lies inside a live read-only mapping (the slice's own pages); MADV_WILLNEED only schedules reads.
    unsafe {
        libc::madvise(start as *mut libc::c_void, end - start, libc::MADV_WILLNEED);
    }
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

    /// The size of a block-table entry, for page accounting.
    pub fn table_bytes(&self, blocks: u32) -> usize {
        if self.single() {
            0
        } else {
            blocks as usize * TABLE_ENTRY
        }
    }

    /// Option C2: asks the kernel to start reading `bytes` of this list's data from the first block that can hold
    /// `doc` (the block table is resident metadata; a binary search on the blocks' last doc ids).
    pub fn prefetch_from(&self, doc: u32, bytes: usize) {
        if self.single() {
            will_need(self.data);
            return;
        }
        let (mut lo, mut hi) = (0u32, self.blocks());
        while lo < hi {
            let mid = (lo + hi) / 2;
            if self.block_last(mid) < doc {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        if lo >= self.blocks() {
            return;
        }
        let e = self.entry(lo);
        let off = u32::from_le_bytes([e[4], e[5], e[6], e[7]]) as usize;
        let end = (off + bytes).min(self.data.len());
        will_need(&self.data[off..end]);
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
        };
        c.decode(0);
        c.doc = c.docs[0];
        c
    }

    pub fn df(&self) -> u32 {
        self.list.df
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
            let la = lookahead_bytes();
            if la > 0 && off + 256 > self.ahead {
                let end = (off + la).min(self.list.data.len());
                will_need(&self.list.data[off..end]);
                self.ahead = end;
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
