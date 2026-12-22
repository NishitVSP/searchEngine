//! Page sketches: one sign bit per dimension of a page's embedding (bge-small: 384 bits, 48 bytes),
//! stored per internal doc id in `sketch.bin`, and the fused re-rank that uses them (REPRESENTATIONS.md
//! E7, CONCEPTS.md E8c): the top candidates of the word search are re-scored by
//! `z(sketch score) + lambda * z(first-stage score)`, each standardized over the query's candidates.
//!
//! The sketch score is the dot product of the query's float vector with the page's signs (+1 / -1),
//! computed from a per-query table of 256 sums per byte: one lookup per byte of the code.
//!
//! `sketch.bin`: magic `SESK`, u32 bits per page, u32 pages, then pages x (bits / 8) bytes, bits in
//! numpy `packbits` order (the first dimension of each byte is its most significant bit).

use std::fs::File;
use std::io::{BufWriter, Read, Write};
use std::path::Path;

use anyhow::{bail, ensure, Context, Result};
use memmap2::Mmap;

use crate::index::Index;

const MAGIC: &[u8; 4] = b"SESK";
const HEADER: usize = 12;

pub struct Sketch {
    map: Mmap,
    bytes: usize,
    docs: u32,
}

impl Sketch {
    /// Opens `dir/sketch.bin`, if present.
    pub fn open(dir: &Path) -> Result<Option<Self>> {
        let path = dir.join("sketch.bin");
        if !path.exists() {
            return Ok(None);
        }
        let f = File::open(&path).with_context(|| format!("open {}", path.display()))?;
        let map = unsafe { Mmap::map(&f)? };
        ensure!(
            map.len() >= HEADER && &map[..4] == MAGIC,
            "{} is not a sketch file",
            path.display()
        );
        let bits = u32::from_le_bytes(map[4..8].try_into()?) as usize;
        let docs = u32::from_le_bytes(map[8..12].try_into()?);
        ensure!(
            bits.is_multiple_of(8),
            "sketch bits {bits} not a multiple of 8"
        );
        ensure!(
            map.len() == HEADER + docs as usize * bits / 8,
            "sketch file size does not match its header"
        );
        Ok(Some(Self {
            map,
            bytes: bits / 8,
            docs,
        }))
    }

    pub fn dims(&self) -> usize {
        self.bytes * 8
    }

    /// Pages covered (the index's doc count when built for it).
    pub fn docs(&self) -> u32 {
        self.docs
    }

    pub fn code(&self, doc: u32) -> &[u8] {
        let s = HEADER + doc as usize * self.bytes;
        &self.map[s..s + self.bytes]
    }
}

/// Per-query lookup table: for byte position j and byte value b, the sum of the query's values over
/// the dimensions whose bit is set in b.
pub struct QueryTable {
    lut: Vec<f32>,
    total: f32,
}

impl QueryTable {
    pub fn new(q: &[f32]) -> Self {
        let bytes = q.len() / 8;
        let mut lut = vec![0f32; bytes * 256];
        for j in 0..bytes {
            let dims = &q[8 * j..8 * j + 8];
            for b in 0..256usize {
                let mut s = 0f32;
                for (t, &v) in dims.iter().enumerate() {
                    if b >> (7 - t) & 1 == 1 {
                        s += v;
                    }
                }
                lut[j * 256 + b] = s;
            }
        }
        Self {
            lut,
            total: q.iter().sum(),
        }
    }

    /// The query's dot product with the page's signs: 2 x (sum over set bits) - (sum over all).
    pub fn score(&self, code: &[u8]) -> f32 {
        let mut s = 0f32;
        for (j, &b) in code.iter().enumerate() {
            s += self.lut[j * 256 + b as usize];
        }
        2.0 * s - self.total
    }
}

fn standardize(v: &mut [f64]) {
    let n = v.len().max(1) as f64;
    let mean = v.iter().sum::<f64>() / n;
    let sd = (v.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / n).sqrt() + 1e-9;
    for x in v.iter_mut() {
        *x = (*x - mean) / sd;
    }
}

/// Re-orders `cands` (doc, first-stage score), best first, by the fused score; returns (doc, fused).
pub fn rerank(
    sketch: &Sketch,
    table: &QueryTable,
    cands: &[(u32, f64)],
    lambda: f64,
) -> Vec<(u32, f64)> {
    let mut sk: Vec<f64> = cands
        .iter()
        .map(|&(d, _)| table.score(sketch.code(d)) as f64)
        .collect();
    let mut first: Vec<f64> = cands.iter().map(|&(_, s)| s).collect();
    standardize(&mut sk);
    standardize(&mut first);
    let mut out: Vec<(u32, f64)> = cands
        .iter()
        .zip(sk.iter().zip(&first))
        .map(|(&(d, _), (a, b))| (d, a + lambda * b))
        .collect();
    // stable on ties: earlier first-stage rank first
    out.sort_by(|a, b| b.1.total_cmp(&a.1));
    out
}

/// Minimal reader for a 2-D C-order `.npy` array: (dtype descr, shape, raw data).
pub fn read_npy(path: &Path) -> Result<(String, Vec<usize>, Vec<u8>)> {
    let mut f = File::open(path).with_context(|| format!("open {}", path.display()))?;
    let mut buf = Vec::new();
    f.read_to_end(&mut buf)?;
    ensure!(
        buf.len() > 10 && &buf[..6] == b"\x93NUMPY",
        "{} is not a .npy file",
        path.display()
    );
    let (hlen, start) = if buf[6] == 1 {
        (u16::from_le_bytes([buf[8], buf[9]]) as usize, 10)
    } else {
        (u32::from_le_bytes(buf[8..12].try_into()?) as usize, 12)
    };
    let header = std::str::from_utf8(&buf[start..start + hlen])?;
    ensure!(
        !header.contains("'fortran_order': True"),
        "{}: Fortran order not supported",
        path.display()
    );
    let descr = header
        .split("'descr': '")
        .nth(1)
        .and_then(|s| s.split('\'').next())
        .context("npy descr")?
        .to_string();
    let shape_s = header
        .split("'shape': (")
        .nth(1)
        .and_then(|s| s.split(')').next())
        .context("npy shape")?;
    let shape: Vec<usize> = shape_s
        .split(',')
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| s.parse())
        .collect::<std::result::Result<_, _>>()?;
    Ok((descr, shape, buf[start + hlen..].to_vec()))
}

/// Query vectors from a `.npy` of float32 or float16, one row per query.
pub fn read_query_vectors(path: &Path) -> Result<Vec<Vec<f32>>> {
    let (descr, shape, data) = read_npy(path)?;
    ensure!(shape.len() == 2, "query vectors must be 2-D, got {shape:?}");
    let (n, d) = (shape[0], shape[1]);
    let vals: Vec<f32> = match descr.as_str() {
        "<f4" => data
            .as_chunks::<4>()
            .0
            .iter()
            .map(|c| f32::from_le_bytes(*c))
            .collect(),
        "<f2" => data
            .as_chunks::<2>()
            .0
            .iter()
            .map(|c| f16_to_f32(u16::from_le_bytes(*c)))
            .collect(),
        x => bail!("query vectors: unsupported dtype {x}"),
    };
    ensure!(
        vals.len() == n * d,
        "query vectors: size does not match shape"
    );
    Ok(vals.chunks_exact(d).map(|c| c.to_vec()).collect())
}

fn f16_to_f32(h: u16) -> f32 {
    let s = ((h >> 15) & 1) as u32;
    let e = ((h >> 10) & 0x1f) as u32;
    let m = (h & 0x3ff) as u32;
    let bits = if e == 0 {
        if m == 0 {
            s << 31
        } else {
            // subnormal: normalize
            let mut e2 = 127 - 15 + 1;
            let mut m2 = m;
            while m2 & 0x400 == 0 {
                m2 <<= 1;
                e2 -= 1;
            }
            (s << 31) | ((e2 as u32) << 23) | ((m2 & 0x3ff) << 13)
        }
    } else if e == 31 {
        (s << 31) | (0xff << 23) | (m << 13)
    } else {
        (s << 31) | ((e + 127 - 15) << 23) | (m << 13)
    };
    f32::from_bits(bits)
}

/// Writes `dir/sketch.bin` for `index` from packed codes (`.npy`, uint8, rows x bytes). Row r belongs to
/// external id r, or to `ids[r]` when an id list (`.npy` of int64 or uint64) is given.
pub fn write(index: &Index, dir: &Path, codes: &Path, ids: Option<&Path>) -> Result<u32> {
    let (descr, shape, data) = read_npy(codes)?;
    ensure!(
        descr == "|u1" && shape.len() == 2,
        "codes must be a 2-D uint8 array, got {descr} {shape:?}"
    );
    let (rows, bytes) = (shape[0], shape[1]);
    let row_of: Option<std::collections::HashMap<u64, usize>> = match ids {
        None => None,
        Some(p) => {
            let (d, s, raw) = read_npy(p)?;
            ensure!(
                matches!(d.as_str(), "<i8" | "<u8") && s.len() == 1 && s[0] == rows,
                "ids must be {rows} int64/uint64 values"
            );
            Some(
                raw.as_chunks::<8>()
                    .0
                    .iter()
                    .enumerate()
                    .map(|(r, c)| (u64::from_le_bytes(*c), r))
                    .collect(),
            )
        }
    };
    let docs = index.meta.docs;
    let mut w = BufWriter::new(File::create(dir.join("sketch.bin"))?);
    w.write_all(MAGIC)?;
    w.write_all(&((bytes * 8) as u32).to_le_bytes())?;
    w.write_all(&docs.to_le_bytes())?;
    let zero = vec![0u8; bytes];
    let mut missing = 0u32;
    for d in 0..docs {
        let ext = index.ext_id(d);
        let r = match &row_of {
            Some(m) => m.get(&ext).copied(),
            None => Some(ext as usize).filter(|&r| r < rows),
        };
        match r {
            Some(r) => w.write_all(&data[r * bytes..(r + 1) * bytes])?,
            None => {
                missing += 1;
                w.write_all(&zero)?;
            }
        }
    }
    w.flush()?;
    Ok(missing)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn table_score_equals_the_signed_dot_product() {
        let q: Vec<f32> = (0..16).map(|i| (i as f32 - 7.5) / 3.0).collect();
        let code = [0b1010_0110u8, 0b0000_1111];
        let mut want = 0f32;
        for (i, &v) in q.iter().enumerate() {
            let bit = code[i / 8] >> (7 - i % 8) & 1;
            want += if bit == 1 { v } else { -v };
        }
        let got = QueryTable::new(&q).score(&code);
        assert!((got - want).abs() < 1e-5, "{got} vs {want}");
    }

    #[test]
    fn half_floats_decode() {
        assert_eq!(f16_to_f32(0x3c00), 1.0);
        assert_eq!(f16_to_f32(0xc000), -2.0);
        assert!((f16_to_f32(0x3555) - 0.333_25).abs() < 1e-4);
        assert_eq!(f16_to_f32(0), 0.0);
    }
}
