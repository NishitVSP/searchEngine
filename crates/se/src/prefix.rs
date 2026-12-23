//! Stored judge prefixes (E12, E12.md): each page's first WordPiece ids (at most `max_tokens`, 192 for W192),
//! coded with one static canonical Huffman code and readable one page at a time.
//!
//! The code is trained once on sample pages (`code_lengths`): +1 smoothing over the whole vocabulary, so any id is
//! encodable, and code lengths capped at [`MAX_CODE_BITS`]. Codes are canonical (sorted by length, then symbol) and
//! written most significant bit first; each page starts on a byte boundary.
//!
//! `prefix.sepx`, little-endian, version 1:
//! - header, 64 bytes: magic `SEPX`, u32 version, u32 pages, u32 group size (128), u32 vocabulary, u32 max tokens,
//!   u32 longest code, u64 tokenizer id (FNV-1a of "name@revision"), u64 codebook id (FNV-1a of the code lengths),
//!   u64 payload bytes, zero padding;
//! - codebook: one u8 code length per vocabulary id (0 = id never coded);
//! - group table: per group of `group` pages, 12 bytes: u64 payload offset of its first page, u32 byte position of
//!   its relative offsets in the offsets area, with the top bit set when they are u32 (the group's payload exceeds
//!   65,535 bytes) rather than u16;
//! - offsets area: per page, its payload offset relative to its group's;
//! - token counts: one u8 per page;
//! - payload.
//!
//! Reading page d: its group record, its relative offset, its count, then at most `max_tokens` codes from a payload
//! slice that ends where the next page starts. Nothing else is decoded.
use std::fs::File;
use std::io::{BufWriter, Write};
use std::path::Path;

use anyhow::{bail, ensure, Context, Result};
use memmap2::Mmap;

const MAGIC: &[u8; 4] = b"SEPX";
const VERSION: u32 = 1;
const HEADER: usize = 64;
const GROUP_REC: usize = 12;
const WIDE: u32 = 1 << 31;
/// Longest code allowed (a code fits a u32 and a 64-bit reader can always peek it).
pub const MAX_CODE_BITS: u8 = 28;
/// Bits resolved by one table lookup.
const TABLE_BITS: u32 = 12;

/// FNV-1a, 64-bit: identities for the tokenizer and the codebook.
pub fn fnv1a(bytes: &[u8]) -> u64 {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    for &b in bytes {
        h ^= b as u64;
        h = h.wrapping_mul(0x0100_0000_01b3);
    }
    h
}

/// Huffman code lengths for counts `freq` (one per symbol; each +1 so every symbol gets a code), deterministic
/// (ties broken by symbol order), capped at [`MAX_CODE_BITS`] by halving the counts until the code fits.
pub fn code_lengths(freq: &[u64]) -> Vec<u8> {
    let mut f: Vec<u64> = freq.iter().map(|&c| c + 1).collect();
    loop {
        let lens = huffman(&f);
        if lens.iter().all(|&l| l <= MAX_CODE_BITS) {
            return lens;
        }
        for c in &mut f {
            *c = (*c / 2).max(1);
        }
    }
}

fn huffman(f: &[u64]) -> Vec<u8> {
    use std::cmp::Reverse;
    use std::collections::BinaryHeap;
    let n = f.len();
    if n == 1 {
        return vec![1];
    }
    // nodes 0..n are leaves; parents follow
    let mut parent = vec![usize::MAX; 2 * n - 1];
    let mut heap: BinaryHeap<Reverse<(u64, usize)>> = f
        .iter()
        .enumerate()
        .map(|(i, &c)| Reverse((c, i)))
        .collect();
    let mut next = n;
    while heap.len() > 1 {
        let Reverse((a, i)) = heap.pop().unwrap();
        let Reverse((b, j)) = heap.pop().unwrap();
        parent[i] = next;
        parent[j] = next;
        heap.push(Reverse((a + b, next)));
        next += 1;
    }
    let mut depth = vec![0u8; 2 * n - 1];
    for v in (0..next - 1).rev() {
        depth[v] = depth[parent[v]].saturating_add(1);
    }
    depth[..n].to_vec()
}

/// A canonical code built from code lengths: encoder table and a lookup-table decoder.
pub struct Code {
    lens: Vec<u8>,
    codes: Vec<u32>,
    max_len: u8,
    // canonical decoding by length
    first: Vec<u32>,  // first code of each length
    count: Vec<u32>,  // codes of each length
    offset: Vec<u32>, // index in `sorted` of each length's first symbol
    sorted: Vec<u16>,
    // TABLE_BITS lookup: (symbol << 8) | length for codes up to TABLE_BITS long, 0 for longer prefixes
    table: Vec<u32>,
}

impl Code {
    pub fn new(lens: &[u8]) -> Result<Self> {
        ensure!(
            !lens.is_empty() && lens.len() <= 1 << 16,
            "codebook has {} symbols",
            lens.len()
        );
        let max_len = *lens.iter().max().unwrap();
        ensure!(
            (1..=MAX_CODE_BITS).contains(&max_len),
            "longest code {max_len} bits is out of range"
        );
        // Kraft: a complete or incomplete prefix code, never an over-full one
        let kraft: u64 = lens
            .iter()
            .filter(|&&l| l > 0)
            .map(|&l| 1u64 << (MAX_CODE_BITS - l))
            .sum();
        ensure!(
            kraft <= 1u64 << MAX_CODE_BITS,
            "code lengths are not a prefix code (Kraft sum > 1)"
        );
        let mut sorted: Vec<u16> = (0..lens.len())
            .filter(|&s| lens[s] > 0)
            .map(|s| s as u16)
            .collect();
        sorted.sort_by_key(|&s| (lens[s as usize], s));
        let ml = max_len as usize;
        let mut count = vec![0u32; ml + 2];
        for &s in &sorted {
            count[lens[s as usize] as usize] += 1;
        }
        let (mut first, mut offset) = (vec![0u32; ml + 2], vec![0u32; ml + 2]);
        let (mut c, mut o) = (0u32, 0u32);
        for l in 1..=ml {
            first[l] = c;
            offset[l] = o;
            c = (c + count[l]) << 1;
            o += count[l];
        }
        let mut codes = vec![0u32; lens.len()];
        let mut next = first.clone();
        for &s in &sorted {
            let l = lens[s as usize] as usize;
            codes[s as usize] = next[l];
            next[l] += 1;
        }
        let mut table = vec![0u32; 1 << TABLE_BITS];
        for &s in &sorted {
            let l = lens[s as usize] as u32;
            if l <= TABLE_BITS {
                let base = (codes[s as usize] << (TABLE_BITS - l)) as usize;
                for e in &mut table[base..base + (1 << (TABLE_BITS - l))] {
                    *e = ((s as u32) << 8) | l;
                }
            }
        }
        Ok(Self {
            lens: lens.to_vec(),
            codes,
            max_len,
            first,
            count,
            offset,
            sorted,
            table,
        })
    }

    pub fn lengths(&self) -> &[u8] {
        &self.lens
    }

    /// Appends the codes of `tokens` to `out`, padded to a byte.
    pub fn encode(&self, tokens: &[u16], out: &mut Vec<u8>) -> Result<()> {
        let (mut acc, mut nbits) = (0u64, 0u32);
        for &t in tokens {
            let l = *self
                .lens
                .get(t as usize)
                .with_context(|| format!("token {t} is outside the vocabulary"))?
                as u32;
            ensure!(l > 0, "token {t} has no code");
            acc = (acc << l) | self.codes[t as usize] as u64;
            nbits += l;
            while nbits >= 8 {
                nbits -= 8;
                out.push((acc >> nbits) as u8);
            }
            acc &= (1u64 << nbits) - 1;
        }
        if nbits > 0 {
            out.push((acc << (8 - nbits)) as u8);
        }
        Ok(())
    }

    /// One symbol from a bit buffer whose next code starts at bit 63: (symbol, code length).
    #[inline]
    fn step(&self, buf: u64) -> Option<(u16, u32)> {
        let e = self.table[(buf >> (64 - TABLE_BITS)) as usize];
        if e != 0 {
            return Some(((e >> 8) as u16, e & 0xff));
        }
        for l in (TABLE_BITS + 1)..=self.max_len as u32 {
            let code = (buf >> (64 - l)) as u32;
            let d = code.wrapping_sub(self.first[l as usize]);
            if d < self.count[l as usize] {
                return Some((self.sorted[(self.offset[l as usize] + d) as usize], l));
            }
        }
        None
    }

    /// Decodes exactly `n` symbols from `bytes` into `out` (cleared first). Fails if the bytes run out.
    pub fn decode(&self, bytes: &[u8], n: usize, out: &mut Vec<u16>) -> Result<()> {
        decode_with(bytes, n, out, |_| self)
    }
}

/// The bit loop shared by both models: `pick(previous symbol)` gives the code for the next one.
fn decode_with<'a>(
    bytes: &[u8],
    n: usize,
    out: &mut Vec<u16>,
    pick: impl Fn(Option<u16>) -> &'a Code,
) -> Result<()> {
    out.clear();
    let total = bytes.len() * 8;
    let (mut pos, mut buf, mut have, mut next) = (0usize, 0u64, 0u32, 0usize);
    let mut prev = None;
    for _ in 0..n {
        // keep at least 32 bits buffered (zeros past the end; the bit count catches a short payload)
        while have <= 56 {
            let b = if next < bytes.len() { bytes[next] } else { 0 };
            next += 1;
            buf |= (b as u64) << (56 - have);
            have += 8;
        }
        let (sym, len) = pick(prev)
            .step(buf)
            .context("invalid code in prefix payload")?;
        pos += len as usize;
        ensure!(pos <= total, "prefix payload ends inside a code");
        out.push(sym);
        prev = Some(sym);
        buf <<= len;
        have -= len;
    }
    Ok(())
}

/// E14b's order-1 context model: one canonical code per context; the context of a token is its predecessor if that
/// is one of the model's listed tokens, OTHER if not, START for a page's first token. Stored as written by
/// python/e14.py (`SECM`, u32 contexts, u32 vocabulary, contexts-2 u16 tokens, contexts x vocabulary u8 lengths).
pub struct ContextModel {
    codes: Vec<Code>,
    ctx_of: Vec<u16>,
    raw: Vec<u8>,
}

impl ContextModel {
    pub fn from_bytes(raw: &[u8]) -> Result<Self> {
        ensure!(
            raw.len() >= 12 && &raw[..4] == b"SECM",
            "not a context model"
        );
        let n = u32::from_le_bytes(raw[4..8].try_into()?) as usize;
        let v = u32::from_le_bytes(raw[8..12].try_into()?) as usize;
        ensure!(n >= 2 && v > 0 && v <= 1 << 16, "bad context model header");
        let toks_at = 12;
        let lens_at = toks_at + 2 * (n - 2);
        ensure!(
            raw.len() == lens_at + n * v,
            "context model size does not match its header"
        );
        let mut ctx_of = vec![1u16; v];
        for i in 0..n - 2 {
            let t = u16::from_le_bytes([raw[toks_at + 2 * i], raw[toks_at + 2 * i + 1]]) as usize;
            ensure!(t < v, "context token {t} outside the vocabulary");
            ctx_of[t] = (i + 2) as u16;
        }
        let codes = (0..n)
            .map(|c| Code::new(&raw[lens_at + c * v..lens_at + (c + 1) * v]))
            .collect::<Result<Vec<_>>>()?;
        Ok(Self {
            codes,
            ctx_of,
            raw: raw.to_vec(),
        })
    }

    #[inline]
    fn code_for(&self, prev: Option<u16>) -> &Code {
        &self.codes[match prev {
            None => 0,
            Some(p) => self.ctx_of.get(p as usize).copied().unwrap_or(1) as usize,
        }]
    }

    fn encode(&self, tokens: &[u16], out: &mut Vec<u8>) -> Result<()> {
        // codes change with the context, so encode symbol by symbol into one bit stream
        let (mut acc, mut nbits) = (0u64, 0u32);
        let mut prev = None;
        for &t in tokens {
            let c = self.code_for(prev);
            let l = *c
                .lens
                .get(t as usize)
                .with_context(|| format!("token {t} is outside the vocabulary"))?
                as u32;
            ensure!(l > 0, "token {t} has no code in its context");
            acc = (acc << l) | c.codes[t as usize] as u64;
            nbits += l;
            while nbits >= 8 {
                nbits -= 8;
                out.push((acc >> nbits) as u8);
            }
            acc &= (1u64 << nbits) - 1;
            prev = Some(t);
        }
        if nbits > 0 {
            out.push((acc << (8 - nbits)) as u8);
        }
        Ok(())
    }
}

/// How a store's tokens are coded: E12a's single static code (format version 1) or E14b's context model (version 2).
pub enum Model {
    Static(Code),
    Context(ContextModel),
}

impl Model {
    pub fn encode(&self, tokens: &[u16], out: &mut Vec<u8>) -> Result<()> {
        match self {
            Model::Static(c) => c.encode(tokens, out),
            Model::Context(m) => m.encode(tokens, out),
        }
    }

    pub fn decode(&self, bytes: &[u8], n: usize, out: &mut Vec<u16>) -> Result<()> {
        match self {
            Model::Static(c) => c.decode(bytes, n, out),
            Model::Context(m) => decode_with(bytes, n, out, |prev| m.code_for(prev)),
        }
    }

    /// The bytes stored in the file's codebook area.
    pub fn stored(&self) -> &[u8] {
        match self {
            Model::Static(c) => &c.lens,
            Model::Context(m) => &m.raw,
        }
    }

    fn version(&self) -> u32 {
        match self {
            Model::Static(_) => 1,
            Model::Context(_) => 2,
        }
    }

    fn max_len(&self) -> u8 {
        match self {
            Model::Static(c) => c.max_len,
            Model::Context(m) => m.codes.iter().map(|c| c.max_len).max().unwrap_or(0),
        }
    }

    fn from_stored(version: u32, bytes: &[u8]) -> Result<Self> {
        match version {
            1 => Ok(Model::Static(Code::new(bytes)?)),
            2 => Ok(Model::Context(ContextModel::from_bytes(bytes)?)),
            v => bail!("prefix store version {v} is not supported"),
        }
    }
}

/// Writes a `prefix.sepx` page by page.
pub struct PrefixWriter {
    model: Model,
    tokenizer: u64,
    max_tokens: usize,
    group: usize,
    payload: Vec<u8>,
    starts: Vec<u64>,
    counts: Vec<u8>,
}

impl PrefixWriter {
    pub fn new(lens: &[u8], tokenizer_id: u64, max_tokens: usize) -> Result<Self> {
        ensure!(
            (1..=255).contains(&max_tokens),
            "max tokens {max_tokens} must fit a u8"
        );
        Self::with_model(Model::Static(Code::new(lens)?), tokenizer_id, max_tokens)
    }

    /// A writer for any model (E14b: `Model::Context`).
    pub fn with_model(model: Model, tokenizer_id: u64, max_tokens: usize) -> Result<Self> {
        ensure!(
            (1..=255).contains(&max_tokens),
            "max tokens {max_tokens} must fit a u8"
        );
        Ok(Self {
            model,
            tokenizer: tokenizer_id,
            max_tokens,
            group: 128,
            payload: Vec::new(),
            starts: Vec::new(),
            counts: Vec::new(),
        })
    }

    /// Adds the next page; tokens beyond `max_tokens` are an error (truncate before calling).
    pub fn push(&mut self, tokens: &[u16]) -> Result<()> {
        ensure!(
            tokens.len() <= self.max_tokens,
            "page has {} tokens, more than {}",
            tokens.len(),
            self.max_tokens
        );
        ensure!(self.starts.len() < u32::MAX as usize, "too many pages");
        self.starts.push(self.payload.len() as u64);
        self.counts.push(tokens.len() as u8);
        self.model.encode(tokens, &mut self.payload)
    }

    pub fn finish(self, path: &Path) -> Result<FileStats> {
        let n = self.starts.len();
        let groups = n.div_ceil(self.group);
        let mut table = Vec::with_capacity(groups * GROUP_REC);
        let mut offs: Vec<u8> = Vec::new();
        let mut wide_groups = 0;
        for g in 0..groups {
            let (a, b) = (g * self.group, ((g + 1) * self.group).min(n));
            let base = self.starts[a];
            let end = if b < n {
                self.starts[b]
            } else {
                self.payload.len() as u64
            };
            let wide = end - base > u16::MAX as u64;
            ensure!(offs.len() < WIDE as usize, "offsets area too large");
            let mut pos = offs.len() as u32;
            if wide {
                pos |= WIDE;
                wide_groups += 1;
            }
            table.extend_from_slice(&base.to_le_bytes());
            table.extend_from_slice(&pos.to_le_bytes());
            for &s in &self.starts[a..b] {
                let rel = s - base;
                if wide {
                    offs.extend_from_slice(
                        &u32::try_from(rel)
                            .context("page offset exceeds u32")?
                            .to_le_bytes(),
                    );
                } else {
                    offs.extend_from_slice(&(rel as u16).to_le_bytes());
                }
            }
        }
        let lens = self.model.stored();
        let mut h = Vec::with_capacity(HEADER);
        h.extend_from_slice(MAGIC);
        for x in [
            self.model.version(),
            n as u32,
            self.group as u32,
            lens.len() as u32,
            self.max_tokens as u32,
            self.model.max_len() as u32,
        ] {
            h.extend_from_slice(&x.to_le_bytes());
        }
        for x in [self.tokenizer, fnv1a(lens), self.payload.len() as u64] {
            h.extend_from_slice(&x.to_le_bytes());
        }
        h.extend_from_slice(&(offs.len() as u32).to_le_bytes());
        h.resize(HEADER, 0);
        let mut w = BufWriter::new(
            File::create(path).with_context(|| format!("create {}", path.display()))?,
        );
        for part in [&h[..], lens, &table, &offs, &self.counts, &self.payload] {
            w.write_all(part)?;
        }
        w.flush()?;
        let bytes =
            (HEADER + lens.len() + table.len() + offs.len() + n + self.payload.len()) as u64;
        Ok(FileStats {
            pages: n as u64,
            bytes,
            codebook: lens.len() as u64,
            table: table.len() as u64,
            offsets: offs.len() as u64,
            counts: n as u64,
            payload: self.payload.len() as u64,
            wide_groups,
        })
    }
}

#[derive(Debug, serde::Serialize)]
pub struct FileStats {
    pub pages: u64,
    pub bytes: u64,
    pub codebook: u64,
    pub table: u64,
    pub offsets: u64,
    pub counts: u64,
    pub payload: u64,
    pub wide_groups: usize,
}

/// A memory-mapped `prefix.sepx`, read one page at a time.
pub struct PrefixStore {
    map: Mmap,
    model: Model,
    pub pages: usize,
    pub tokenizer: u64,
    pub max_tokens: usize,
    group: usize,
    table_at: usize,
    offs_at: usize,
    counts_at: usize,
    payload_at: usize,
    payload_len: usize,
}

impl PrefixStore {
    pub fn open(path: &Path) -> Result<Self> {
        let f = File::open(path).with_context(|| format!("open {}", path.display()))?;
        let map = unsafe { Mmap::map(&f)? };
        ensure!(
            map.len() >= HEADER && &map[..4] == MAGIC,
            "{} is not a prefix store",
            path.display()
        );
        let u32_at = |i: usize| u32::from_le_bytes(map[i..i + 4].try_into().unwrap()) as usize;
        let u64_at = |i: usize| u64::from_le_bytes(map[i..i + 8].try_into().unwrap());
        let version = u32_at(4) as u32;
        ensure!(
            version == VERSION || version == 2,
            "prefix store version {version} is not supported"
        );
        let (pages, group, vocab, max_tokens, max_len) =
            (u32_at(8), u32_at(12), u32_at(16), u32_at(20), u32_at(24));
        let (tokenizer, codebook_id, payload_len, offs_len) =
            (u64_at(28), u64_at(36), u64_at(44) as usize, u32_at(52));
        ensure!(
            group > 0 && (1..=255).contains(&max_tokens),
            "bad group size or max tokens"
        );
        let groups = pages.div_ceil(group);
        let table_at = HEADER + vocab;
        let offs_at = table_at + groups * GROUP_REC;
        let counts_at = offs_at + offs_len;
        let payload_at = counts_at + pages;
        ensure!(
            map.len() == payload_at + payload_len,
            "prefix store size {} does not match its header ({})",
            map.len(),
            payload_at + payload_len
        );
        let lens = &map[HEADER..table_at];
        ensure!(
            fnv1a(lens) == codebook_id,
            "codebook does not match its identity"
        );
        let model = Model::from_stored(version, lens)?;
        ensure!(
            model.max_len() as usize == max_len,
            "longest code does not match the header"
        );
        let s = Self {
            map,
            model,
            pages,
            tokenizer,
            max_tokens,
            group,
            table_at,
            offs_at,
            counts_at,
            payload_at,
            payload_len,
        };
        // the directory is monotonic and inside the payload
        let mut last = 0usize;
        for d in 0..pages {
            let (a, b) = s.span(d)?;
            ensure!(
                a >= last && a <= b && b <= payload_len,
                "page {d}: offsets out of order or out of range"
            );
            ensure!(
                s.map[counts_at + d] as usize <= max_tokens,
                "page {d}: token count over the maximum"
            );
            last = a;
        }
        Ok(s)
    }

    fn start(&self, d: usize) -> Result<usize> {
        let g = d / self.group;
        let r = self.table_at + g * GROUP_REC;
        let base = u64::from_le_bytes(self.map[r..r + 8].try_into().unwrap()) as usize;
        let pos = u32::from_le_bytes(self.map[r + 8..r + 12].try_into().unwrap());
        let (wide, pos) = (pos & WIDE != 0, (pos & !WIDE) as usize);
        let i = self.offs_at + pos + (d % self.group) * if wide { 4 } else { 2 };
        ensure!(
            i + if wide { 4 } else { 2 } <= self.counts_at,
            "page {d}: offset outside the offsets area"
        );
        let rel = if wide {
            u32::from_le_bytes(self.map[i..i + 4].try_into().unwrap()) as usize
        } else {
            u16::from_le_bytes(self.map[i..i + 2].try_into().unwrap()) as usize
        };
        Ok(base + rel)
    }

    /// Payload byte range of page `d`.
    fn span(&self, d: usize) -> Result<(usize, usize)> {
        ensure!(
            d < self.pages,
            "page {d} out of range ({} pages)",
            self.pages
        );
        let a = self.start(d)?;
        let b = if d + 1 < self.pages {
            self.start(d + 1)?
        } else {
            self.payload_len
        };
        Ok((a, b))
    }

    /// Asks the kernel to start reading page `d`'s payload (MADV_WILLNEED) without waiting, so the reads of many
    /// pages overlap. A no-op where the advice is not available.
    pub fn prefetch(&self, d: usize) -> Result<()> {
        let (a, b) = self.span(d)?;
        #[cfg(unix)]
        {
            let off = self.payload_at + a;
            self.map
                .advise_range(memmap2::Advice::WillNeed, off, (b - a).max(1))?;
        }
        #[cfg(not(unix))]
        let _ = (a, b);
        Ok(())
    }

    /// Tells the kernel that pages are read at random (MADV_RANDOM): a fault reads only its own memory page, without
    /// read-around, as a server reading single records would. A no-op where the advice is not available.
    pub fn advise_random(&self) -> Result<()> {
        #[cfg(unix)]
        self.map.advise(memmap2::Advice::Random)?;
        Ok(())
    }

    /// Sections of the file in bytes: (header + model, group table, offsets, counts, payload).
    pub fn sections(&self) -> (usize, usize, usize, usize, usize) {
        (
            self.table_at,
            self.offs_at - self.table_at,
            self.counts_at - self.offs_at,
            self.payload_at - self.counts_at,
            self.payload_len,
        )
    }

    /// Payload bytes of page `d` (its coded tokens, whole bytes).
    pub fn payload_bytes(&self, d: usize) -> Result<usize> {
        let (a, b) = self.span(d)?;
        Ok(b - a)
    }

    /// Token count of page `d`.
    pub fn count(&self, d: usize) -> usize {
        self.map[self.counts_at + d] as usize
    }

    /// Decodes page `d` into `out` (cleared first): exactly its stored token ids.
    pub fn get(&self, d: usize, out: &mut Vec<u16>) -> Result<()> {
        let (a, b) = self.span(d)?;
        let n = self.count(d);
        self.model
            .decode(&self.map[self.payload_at + a..self.payload_at + b], n, out)
            .with_context(|| format!("page {d}"))
    }

    /// Page `d`'s payload slice and token count, for timing the lookup apart from the decode.
    pub fn locate(&self, d: usize) -> Result<(&[u8], usize)> {
        let (a, b) = self.span(d)?;
        Ok((
            &self.map[self.payload_at + a..self.payload_at + b],
            self.count(d),
        ))
    }

    pub fn model(&self) -> &Model {
        &self.model
    }
}

/// Token sequences file (`SETK`): u32 pages, then per page a u8 count and that many u16 ids.
pub fn read_tokens(path: &Path) -> Result<Vec<Vec<u16>>> {
    let b = std::fs::read(path).with_context(|| format!("read {}", path.display()))?;
    ensure!(
        b.len() >= 8 && &b[..4] == b"SETK",
        "{} is not a token file",
        path.display()
    );
    let n = u32::from_le_bytes(b[4..8].try_into()?) as usize;
    let (mut i, mut out) = (8usize, Vec::with_capacity(n));
    for _ in 0..n {
        ensure!(i < b.len(), "token file truncated");
        let c = b[i] as usize;
        i += 1;
        ensure!(i + 2 * c <= b.len(), "token file truncated");
        out.push(
            b[i..i + 2 * c]
                .as_chunks::<2>()
                .0
                .iter()
                .map(|x| u16::from_le_bytes(*x))
                .collect(),
        );
        i += 2 * c;
    }
    if i != b.len() {
        bail!("token file has {} trailing bytes", b.len() - i);
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn lcg(seed: &mut u64) -> u64 {
        *seed = seed
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        *seed >> 33
    }

    fn zipf_pages(n: usize, vocab: usize, seed: u64) -> Vec<Vec<u16>> {
        let mut s = seed;
        (0..n)
            .map(|i| {
                let len = match i % 7 {
                    0 => 0,
                    1 => 1,
                    2 => 95,
                    3 => 192,
                    _ => (lcg(&mut s) % 193) as usize,
                };
                (0..len)
                    .map(|_| {
                        let u = (lcg(&mut s) % 1_000_000) as f64 / 1e6;
                        ((vocab as f64).powf(u) as usize).min(vocab - 1) as u16
                    })
                    .collect()
            })
            .collect()
    }

    #[test]
    fn round_trip_is_exact_through_a_file() {
        let vocab = 30522;
        let train = zipf_pages(3000, vocab, 1);
        let mut freq = vec![0u64; vocab];
        for p in &train {
            for &t in p {
                freq[t as usize] += 1;
            }
        }
        let lens = code_lengths(&freq);
        let mut test = zipf_pages(1000, vocab, 2);
        test.push(vec![(vocab - 1) as u16; 192]); // rarest ids, longest codes
        test.push(vec![]);
        let dir = std::env::temp_dir().join(format!("se-prefix-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("p.sepx");
        let mut w = PrefixWriter::new(&lens, fnv1a(b"tok@rev"), 192).unwrap();
        for p in &test {
            w.push(p).unwrap();
        }
        let st = w.finish(&path).unwrap();
        assert_eq!(st.pages as usize, test.len());
        let s = PrefixStore::open(&path).unwrap();
        let mut out = Vec::new();
        for (d, p) in test.iter().enumerate() {
            s.get(d, &mut out).unwrap();
            assert_eq!(&out, p, "page {d}");
        }
        assert!(s.get(test.len(), &mut out).is_err());
        // a truncated file is refused
        let bytes = std::fs::read(&path).unwrap();
        std::fs::write(dir.join("t.sepx"), &bytes[..bytes.len() - 1]).unwrap();
        assert!(PrefixStore::open(&dir.join("t.sepx")).is_err());
        // a corrupted codebook is refused
        let mut bad = bytes.clone();
        bad[HEADER] ^= 0x01;
        std::fs::write(dir.join("c.sepx"), &bad).unwrap();
        assert!(PrefixStore::open(&dir.join("c.sepx")).is_err());
        std::fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn wide_groups_and_partial_last_group() {
        // one very common id and 65,535 rare ones (about 16-bit codes): 128 pages of 255 rare ids overflow u16 offsets
        let vocab = 1 << 16;
        let mut freq = vec![0u64; vocab];
        freq[0] = 1 << 40;
        let lens = code_lengths(&freq);
        assert!(lens.iter().all(|&l| l <= MAX_CODE_BITS));
        let pages: Vec<Vec<u16>> = (0..300)
            .map(|i| {
                (0..255)
                    .map(|j| ((i * 7 + j * 13) % (vocab - 1) + 1) as u16)
                    .collect()
            })
            .collect();
        let dir = std::env::temp_dir().join(format!("se-prefix-w-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("w.sepx");
        let mut w = PrefixWriter::new(&lens, 0, 255).unwrap();
        for p in &pages {
            w.push(p).unwrap();
        }
        let st = w.finish(&path).unwrap();
        assert!(st.wide_groups > 0, "test needs a wide group");
        let s = PrefixStore::open(&path).unwrap();
        let mut out = Vec::new();
        for (d, p) in pages.iter().enumerate() {
            s.get(d, &mut out).unwrap();
            assert_eq!(&out, p);
        }
        std::fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn short_payload_is_an_error() {
        let lens = code_lengths(&[5, 3, 1, 1]);
        let c = Code::new(&lens).unwrap();
        let mut bytes = Vec::new();
        c.encode(&[0, 1, 2, 3, 0, 1, 2, 3], &mut bytes).unwrap();
        let mut out = Vec::new();
        c.decode(&bytes, 8, &mut out).unwrap();
        assert_eq!(out, vec![0, 1, 2, 3, 0, 1, 2, 3]);
        assert!(c.decode(&bytes[..1], 8, &mut out).is_err());
        assert!(Code::new(&[1, 1, 1]).is_err()); // over-full: Kraft sum > 1
    }
}

#[cfg(test)]
mod context_tests {
    use super::*;

    #[test]
    fn context_model_round_trip_and_validation() {
        // a 3-context model over a 300-symbol vocabulary: START, OTHER, and context "token 5"
        let v = 300usize;
        let flat = code_lengths(&vec![1u64; v]);
        let skewed = code_lengths(
            &(0..v as u64)
                .map(|i| if i == 7 { 1 << 30 } else { 1 })
                .collect::<Vec<_>>(),
        );
        let mut raw = b"SECM".to_vec();
        raw.extend_from_slice(&3u32.to_le_bytes());
        raw.extend_from_slice(&(v as u32).to_le_bytes());
        raw.extend_from_slice(&5u16.to_le_bytes());
        for l in [&flat, &flat, &skewed] {
            raw.extend_from_slice(l);
        }
        let m = ContextModel::from_bytes(&raw).unwrap();
        let pages: Vec<Vec<u16>> = vec![
            vec![],
            vec![5, 7, 5, 7, 7, 299, 0],
            (0..255).map(|i| (i * 7 % v) as u16).collect(),
            vec![5; 200],
        ];
        let dir = std::env::temp_dir().join(format!("se-prefix-ctx-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("c.sepx");
        let mut w = PrefixWriter::with_model(Model::Context(m), 9, 255).unwrap();
        for p in &pages {
            w.push(p).unwrap();
        }
        w.finish(&path).unwrap();
        let s = PrefixStore::open(&path).unwrap();
        let mut out = Vec::new();
        for (d, p) in pages.iter().enumerate() {
            s.get(d, &mut out).unwrap();
            assert_eq!(&out, p, "page {d}");
        }
        // malformed models are refused
        assert!(ContextModel::from_bytes(&raw[..raw.len() - 1]).is_err());
        let mut bad = raw.clone();
        bad[12] = 0xff;
        bad[13] = 0xff; // context token outside the vocabulary
        assert!(ContextModel::from_bytes(&bad).is_err());
        std::fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn boundary_lengths_round_trip() {
        let vocab = 30522;
        let lens = code_lengths(&vec![1u64; vocab]);
        let dir = std::env::temp_dir().join(format!("se-prefix-b-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("b.sepx");
        let mut w = PrefixWriter::new(&lens, 0, 255).unwrap();
        let ls = [0usize, 1, 95, 96, 191, 192, 193, 208, 216, 224, 240, 255];
        let mut seed = 3u64;
        let pages: Vec<Vec<u16>> = ls
            .iter()
            .map(|&n| {
                (0..n)
                    .map(|_| {
                        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
                        ((seed >> 33) % vocab as u64) as u16
                    })
                    .collect()
            })
            .collect();
        for p in &pages {
            w.push(p).unwrap();
        }
        assert!(
            w.push(&vec![1u16; 256]).is_err(),
            "over the maximum is refused"
        );
        w.finish(&path).unwrap();
        let s = PrefixStore::open(&path).unwrap();
        let mut out = Vec::new();
        for (d, p) in pages.iter().enumerate() {
            s.get(d, &mut out).unwrap();
            assert_eq!(&out, p, "length {}", ls[d]);
        }
        // a corrupted offset is refused at open
        let mut bytes = std::fs::read(&path).unwrap();
        let table_at = HEADER + vocab;
        bytes[table_at] = 0xff;
        bytes[table_at + 1] = 0xff;
        std::fs::write(dir.join("o.sepx"), &bytes).unwrap();
        assert!(PrefixStore::open(&dir.join("o.sepx")).is_err());
        std::fs::remove_dir_all(dir).unwrap();
    }
}
