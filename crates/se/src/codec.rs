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

    pub fn unpack_sorted(&self, initial: u32, data: &[u8], bits: u8, out: &mut [u32]) -> usize {
        self.0.decompress_sorted(initial, data, out, bits)
    }

    pub fn unpack(&self, data: &[u8], bits: u8, out: &mut [u32]) -> usize {
        self.0.decompress(data, out, bits)
    }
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
