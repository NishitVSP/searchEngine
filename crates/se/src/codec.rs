//! Integer codecs. Full blocks of 128 use SIMD-BP128 (`bitpacking::BitPacker4x`); shorter
//! blocks use a scalar bit packer. Variable-byte integers for headers and run files.

use std::io::{BufRead, Write};

use anyhow::{bail, Result};
use bitpacking::{BitPacker, BitPacker4x};

pub const BLOCK: usize = 128;

pub fn bits_for(max: u32) -> u8 {
    (32 - max.leading_zeros()) as u8
}

pub fn packed_len(n: usize, bits: u8) -> usize {
    (n * bits as usize).div_ceil(8)
}

/// Appends `values` at `bits` bits each, least significant bit first.
pub fn pack_scalar(values: &[u32], bits: u8, out: &mut Vec<u8>) {
    if bits == 0 {
        return;
    }
    let mut acc: u64 = 0;
    let mut n: u32 = 0;
    for &v in values {
        debug_assert!(bits == 32 || v < (1u32 << bits));
        acc |= (v as u64) << n;
        n += bits as u32;
        while n >= 8 {
            out.push(acc as u8);
            acc >>= 8;
            n -= 8;
        }
    }
    if n > 0 {
        out.push(acc as u8);
    }
}

/// Fills `out` from data packed by [`pack_scalar`]; returns bytes consumed.
pub fn unpack_scalar(data: &[u8], bits: u8, out: &mut [u32]) -> usize {
    if bits == 0 {
        out.fill(0);
        return 0;
    }
    let mask = if bits == 32 {
        u32::MAX as u64
    } else {
        (1u64 << bits) - 1
    };
    let mut acc: u64 = 0;
    let mut n: u32 = 0;
    let mut i = 0usize;
    for o in out.iter_mut() {
        while n < bits as u32 {
            acc |= (data[i] as u64) << n;
            i += 1;
            n += 8;
        }
        *o = (acc & mask) as u32;
        acc >>= bits;
        n -= bits as u32;
    }
    packed_len(out.len(), bits)
}

/// SIMD-BP128 for full blocks.
#[derive(Clone, Copy)]
pub struct Simd(BitPacker4x);

impl Default for Simd {
    fn default() -> Self {
        Self(BitPacker4x::new())
    }
}

impl Simd {
    /// Packs a strictly increasing block as deltas from `initial`; returns the bit width.
    pub fn pack_sorted(&self, initial: u32, block: &[u32], out: &mut Vec<u8>) -> u8 {
        let bits = self.0.num_bits_sorted(initial, block);
        let at = out.len();
        out.resize(at + 16 * bits as usize, 0);
        self.0.compress_sorted(initial, block, &mut out[at..], bits);
        bits
    }

    pub fn pack(&self, block: &[u32], out: &mut Vec<u8>) -> u8 {
        let bits = self.0.num_bits(block);
        let at = out.len();
        out.resize(at + 16 * bits as usize, 0);
        self.0.compress(block, &mut out[at..], bits);
        bits
    }

    /// Packs a block at a given bit width (values must fit).
    pub fn pack_bits(&self, block: &[u32], bits: u8, out: &mut Vec<u8>) {
        let at = out.len();
        out.resize(at + 16 * bits as usize, 0);
        self.0.compress(block, &mut out[at..], bits);
    }

    pub fn bits_sorted(&self, initial: u32, block: &[u32]) -> u8 {
        self.0.num_bits_sorted(initial, block)
    }

    pub fn unpack_sorted(&self, initial: u32, data: &[u8], bits: u8, out: &mut [u32]) -> usize {
        self.0.decompress_sorted(initial, data, out, bits)
    }

    pub fn unpack(&self, data: &[u8], bits: u8, out: &mut [u32]) -> usize {
        self.0.decompress(data, out, bits)
    }
}

/// Elias-Fano code of a strictly increasing block, as offsets from `initial` (the previous
/// block's last doc id). With universe `u = last - initial` and `n` values, each value keeps
/// `l = floor(log2(u / n))` low bits (bit-packed), and its high part is written in unary in a
/// bit vector of `(u >> l) + n` bits. About `n * (2 + l)` bits in total. Returns `l`.
pub fn ef_encode(initial: u32, docs: &[u32], out: &mut Vec<u8>) -> u8 {
    let n = docs.len();
    let u = (*docs.last().unwrap() - initial) as u64;
    let l = if u > n as u64 {
        (63 - (u / n as u64).leading_zeros()) as u8
    } else {
        0
    };
    let mask = if l == 0 { 0 } else { (1u64 << l) - 1 };
    let lows: Vec<u32> = docs
        .iter()
        .map(|&d| ((d - initial) as u64 & mask) as u32)
        .collect();
    if n == BLOCK {
        // full blocks: SIMD layout for the low bits (same size, faster to decode)
        Simd::default().pack_bits(&lows, l, out);
    } else {
        pack_scalar(&lows, l, out);
    }
    let nbits = (u >> l) as usize + n;
    let at = out.len();
    out.resize(at + nbits.div_ceil(8), 0);
    for (i, &d) in docs.iter().enumerate() {
        let pos = (((d - initial) as u64) >> l) as usize + i;
        out[at + pos / 8] |= 1 << (pos % 8);
    }
    l
}

/// Decodes `out.len()` values written by [`ef_encode`]; returns bytes consumed. Reads the
/// high-bit vector 64 bits at a time; bits past the last value (the next block's data) are never
/// consumed because decoding stops at the n-th set bit.
pub fn ef_decode(simd: &Simd, initial: u32, data: &[u8], l: u8, out: &mut [u32]) -> usize {
    let n = out.len();
    let used = if n == BLOCK {
        simd.unpack(data, l, out)
    } else {
        unpack_scalar(data, l, out)
    };
    let hi = &data[used..];
    let (mut i, mut base, mut last) = (0usize, 0usize, 0usize);
    while i < n {
        let byte = base / 8;
        let mut w = if byte + 8 <= hi.len() {
            u64::from_le_bytes(hi[byte..byte + 8].try_into().unwrap())
        } else {
            let mut b = [0u8; 8];
            let k = hi.len() - byte;
            b[..k].copy_from_slice(&hi[byte..]);
            u64::from_le_bytes(b)
        };
        while w != 0 && i < n {
            let pos = base + w.trailing_zeros() as usize;
            out[i] = initial + ((((pos - i) as u32) << l) | out[i]);
            last = pos;
            i += 1;
            w &= w - 1;
        }
        base += 64;
    }
    used + last / 8 + 1
}

/// Bytes [`ef_encode`] would write for this block.
pub fn ef_len(initial: u32, docs: &[u32]) -> usize {
    let n = docs.len();
    let u = (*docs.last().unwrap() - initial) as u64;
    let l = if u > n as u64 {
        (63 - (u / n as u64).leading_zeros()) as u8
    } else {
        0
    };
    packed_len(n, l) + ((u >> l) as usize + n).div_ceil(8)
}

/// Flag in a block's `bits_doc` byte: the doc ids are Elias-Fano coded (low 7 bits: `l`).
pub const EF_FLAG: u8 = 0x80;

/// Bits that binary interpolative coding (Moffat and Stuiver) needs for a strictly increasing
/// list in `[lo, hi]`: a size estimate for the codec bake-off (no decoder).
pub fn interpolative_bits(docs: &[u32], lo: u32, hi: u32) -> u64 {
    if docs.is_empty() {
        return 0;
    }
    let m = docs.len() / 2;
    let v = docs[m];
    // v lies in [lo + m, hi - (n - 1 - m)]
    let a = lo as u64 + m as u64;
    let b = hi as u64 - (docs.len() - 1 - m) as u64;
    let range = b - a + 1;
    let bits = if range <= 1 {
        0
    } else {
        64 - (range - 1).leading_zeros() as u64
    };
    let left = if m > 0 {
        interpolative_bits(&docs[..m], lo, v - 1)
    } else {
        0
    };
    let right = if m + 1 < docs.len() {
        interpolative_bits(&docs[m + 1..], v + 1, hi)
    } else {
        0
    };
    bits + left + right
}

pub fn put_varint(out: &mut Vec<u8>, mut v: u64) {
    while v >= 0x80 {
        out.push(v as u8 | 0x80);
        v >>= 7;
    }
    out.push(v as u8);
}

pub fn get_varint(data: &[u8], pos: &mut usize) -> u64 {
    let mut v = 0u64;
    let mut shift = 0;
    loop {
        let b = data[*pos];
        *pos += 1;
        v |= ((b & 0x7f) as u64) << shift;
        if b < 0x80 {
            return v;
        }
        shift += 7;
    }
}

pub fn write_varint(w: &mut impl Write, v: u64) -> std::io::Result<()> {
    let mut buf = [0u8; 10];
    let mut n = 0;
    let mut v = v;
    while v >= 0x80 {
        buf[n] = v as u8 | 0x80;
        v >>= 7;
        n += 1;
    }
    buf[n] = v as u8;
    w.write_all(&buf[..=n])
}

pub fn read_varint(r: &mut impl BufRead) -> Result<u64> {
    let mut v = 0u64;
    let mut shift = 0;
    loop {
        let buf = r.fill_buf()?;
        if buf.is_empty() {
            bail!("unexpected end of file in varint");
        }
        let mut used = 0;
        let mut done = false;
        for &b in buf {
            used += 1;
            v |= ((b & 0x7f) as u64) << shift;
            if b < 0x80 {
                done = true;
                break;
            }
            shift += 7;
        }
        r.consume(used);
        if done {
            return Ok(v);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn xorshift(state: &mut u64) -> u64 {
        *state ^= *state << 13;
        *state ^= *state >> 7;
        *state ^= *state << 17;
        *state
    }

    #[test]
    fn scalar_roundtrip_all_widths() {
        let mut s = 7u64;
        for bits in 0..=32u8 {
            for n in [0usize, 1, 5, 127] {
                let vals: Vec<u32> = (0..n)
                    .map(|_| {
                        if bits == 0 {
                            0
                        } else {
                            (xorshift(&mut s) as u32) >> (32 - bits)
                        }
                    })
                    .collect();
                let mut out = Vec::new();
                pack_scalar(&vals, bits, &mut out);
                assert_eq!(out.len(), packed_len(n, bits));
                let mut back = vec![0u32; n];
                assert_eq!(unpack_scalar(&out, bits, &mut back), out.len());
                assert_eq!(back, vals, "bits {bits} n {n}");
            }
        }
    }

    #[test]
    fn simd_roundtrip() {
        let simd = Simd::default();
        let mut s = 11u64;
        let mut doc = 1000u32;
        let block: Vec<u32> = (0..BLOCK)
            .map(|_| {
                doc += 1 + (xorshift(&mut s) % 50) as u32;
                doc
            })
            .collect();
        let mut out = Vec::new();
        let bits = simd.pack_sorted(1000, &block, &mut out);
        let mut back = [0u32; BLOCK];
        simd.unpack_sorted(1000, &out, bits, &mut back);
        assert_eq!(&back[..], &block[..]);

        let vals: Vec<u32> = (0..BLOCK)
            .map(|_| (xorshift(&mut s) % 255) as u32)
            .collect();
        let mut out = Vec::new();
        let bits = simd.pack(&vals, &mut out);
        simd.unpack(&out, bits, &mut back);
        assert_eq!(&back[..], &vals[..]);
    }

    #[test]
    fn elias_fano_roundtrip() {
        let mut s = 5u64;
        for &(n, max_gap) in &[
            (1usize, 1u64),
            (1, 1000),
            (7, 3),
            (128, 1),
            (128, 2),
            (128, 50),
            (128, 100_000),
            (100, 7),
        ] {
            for initial in [0u32, 17, 1_000_000] {
                let mut d = initial;
                let docs: Vec<u32> = (0..n)
                    .map(|_| {
                        d += 1 + (xorshift(&mut s) % max_gap) as u32;
                        d
                    })
                    .collect();
                let mut out = Vec::new();
                let l = ef_encode(initial, &docs, &mut out);
                out.extend_from_slice(&[0xAB, 0xCD]); // trailing data must not be consumed
                let mut back = vec![0u32; n];
                let used = ef_decode(&Simd::default(), initial, &out, l, &mut back);
                assert_eq!(back, docs, "n {n} gap {max_gap} initial {initial}");
                assert_eq!(used, out.len() - 2);
            }
        }
    }

    #[test]
    fn interpolative_dense_list_is_free() {
        let docs: Vec<u32> = (10..20).collect();
        assert_eq!(interpolative_bits(&docs, 10, 19), 0);
        assert!(interpolative_bits(&[5, 900], 0, 1000) > 0);
    }

    #[test]
    fn varint_roundtrip() {
        let vals = [0u64, 1, 127, 128, 300, u32::MAX as u64, u64::MAX];
        let mut buf = Vec::new();
        for &v in &vals {
            put_varint(&mut buf, v);
        }
        let mut pos = 0;
        for &v in &vals {
            assert_eq!(get_varint(&buf, &mut pos), v);
        }
        let mut w = Vec::new();
        for &v in &vals {
            write_varint(&mut w, v).unwrap();
        }
        assert_eq!(w, buf);
        let mut r = std::io::BufReader::with_capacity(3, &buf[..]);
        for &v in &vals {
            assert_eq!(read_varint(&mut r).unwrap(), v);
        }
    }
}
