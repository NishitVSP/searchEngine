//! Page text store: one compressed record per page, addressed by internal doc id.
//!
//! Codecs (the Phase 1 bake-off):
//! - `gzip`: each page gzip'd on its own (the baseline).
//! - `zstd`: each page zstd'd on its own.
//! - `zstd-dict`: zstd with a dictionary trained on sample pages (ZDICT).
//! - `zstd-raw`: zstd with a raw-content dictionary of sampled 1 KiB chunks of the collection.
//! - `rlz`: relative Lempel-Ziv (Hoobin, Puglisi and Zobel, VLDB 2011): each page is a sequence
//!   of (position, length) copies from the same sampled dictionary, found with a suffix array.
//!   Positions are bit-packed, lengths are varints, unmatched bytes are literals.
//!
//! Files: `store.json` ([`StoreMeta`]), `store.dict`, `store.bin` (records), `store.off`
//! (`docs + 1` u64 offsets). A record is `varint raw_len` + payload. zstd payloads omit the
//! 4-byte frame magic, content size, dictionary id and checksum.

use std::fs::{self, File};
use std::io::{BufWriter, Read, Write};
use std::path::Path;
use std::str::FromStr;

use anyhow::{bail, Context, Result};
use flate2::read::GzDecoder;
use flate2::write::GzEncoder;
use memmap2::Mmap;
use serde::{Deserialize, Serialize};
use zstd::dict::{DecoderDictionary, EncoderDictionary};
use zstd::zstd_safe::CParameter;

use crate::codec::{bits_for, get_varint, pack_scalar, put_varint, unpack_scalar};

const ZSTD_MAGIC: [u8; 4] = [0x28, 0xB5, 0x2F, 0xFD];
pub const CHUNK: usize = 1024;

/// The stored form of a corpus line: `url \n text`.
pub fn page_bytes(line: &str) -> Result<Vec<u8>> {
    #[derive(Deserialize)]
    struct P<'a> {
        #[serde(default, borrow)]
        url: std::borrow::Cow<'a, str>,
        #[serde(default, borrow)]
        text: std::borrow::Cow<'a, str>,
    }
    let p: P = serde_json::from_str(line)?;
    let mut v = Vec::with_capacity(p.url.len() + 1 + p.text.len());
    v.extend_from_slice(p.url.as_bytes());
    v.push(b'\n');
    v.extend_from_slice(p.text.as_bytes());
    Ok(v)
}

/// Encodes pages in parallel; returns concatenated records, each record's length, and the
/// CPU seconds spent encoding.
pub fn encode_parallel(model: &Model, pages: &[Vec<u8>]) -> Result<(Vec<u8>, Vec<usize>, f64)> {
    use rayon::prelude::*;
    let parts = pages
        .par_chunks(256)
        .map(|ch| -> Result<(Vec<u8>, Vec<usize>, f64)> {
            let t = std::time::Instant::now();
            let mut enc = model.encoder()?;
            let mut buf = Vec::new();
            let mut lens = Vec::with_capacity(ch.len());
            for p in ch {
                let s = buf.len();
                enc.encode(p, &mut buf)?;
                lens.push(buf.len() - s);
            }
            Ok((buf, lens, t.elapsed().as_secs_f64()))
        })
        .collect::<Result<Vec<_>>>()?;
    let mut recs = Vec::new();
    let mut lens = Vec::new();
    let mut cpu = 0.0;
    for (b, l, s) in parts {
        recs.extend_from_slice(&b);
        lens.extend_from_slice(&l);
        cpu += s;
    }
    Ok((recs, lens, cpu))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum Kind {
    Gzip,
    Zstd,
    ZstdDict,
    ZstdRaw,
    Rlz,
}

impl Kind {
    pub fn name(self) -> &'static str {
        match self {
            Self::Gzip => "gzip",
            Self::Zstd => "zstd",
            Self::ZstdDict => "zstd-dict",
            Self::ZstdRaw => "zstd-raw",
            Self::Rlz => "rlz",
        }
    }

    /// Whether the dictionary is sampled chunks of the collection (vs trained or none).
    pub fn sampled_dict(self) -> bool {
        matches!(self, Self::ZstdRaw | Self::Rlz)
    }
}

impl FromStr for Kind {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        Ok(match s {
            "gzip" => Self::Gzip,
            "zstd" => Self::Zstd,
            "zstd-dict" => Self::ZstdDict,
            "zstd-raw" => Self::ZstdRaw,
            "rlz" => Self::Rlz,
            _ => return Err(format!("unknown codec {s:?}")),
        })
    }
}

/// Relative Lempel-Ziv factorization against a fixed dictionary.
pub struct Rlz {
    dict: Vec<u8>,
    sa: Vec<i32>,
    pos_bits: u8,
}

impl Rlz {
    pub fn new(dict: Vec<u8>) -> Self {
        let sa = if dict.is_empty() {
            Vec::new()
        } else {
            divsufsort::sort(&dict).into_parts().1
        };
        let pos_bits = bits_for(dict.len().saturating_sub(1) as u32).max(1);
        Self { dict, sa, pos_bits }
    }

    /// Longest prefix of `pat` occurring in the dictionary: (position, length).
    fn longest_match(&self, pat: &[u8]) -> (u32, u32) {
        let (d, sa) = (&self.dict, &self.sa);
        if sa.is_empty() {
            return (0, 0);
        }
        let (mut lo, mut hi) = (0usize, sa.len());
        let mut len = 0usize;
        while len < pat.len() && hi - lo > 1 {
            let c = pat[len] as i32;
            let at = |j: usize| -> i32 {
                let p = sa[j] as usize + len;
                if p < d.len() {
                    d[p] as i32
                } else {
                    -1
                }
            };
            let (mut a, mut b) = (lo, hi);
            while a < b {
                let m = (a + b) / 2;
                if at(m) < c {
                    a = m + 1
                } else {
                    b = m
                }
            }
            let nlo = a;
            let mut b = hi;
            while a < b {
                let m = (a + b) / 2;
                if at(m) <= c {
                    a = m + 1
                } else {
                    b = m
                }
            }
            if nlo == a {
                break;
            }
            lo = nlo;
            hi = a;
            len += 1;
        }
        if hi - lo == 1 {
            let p = sa[lo] as usize;
            while len < pat.len() && p + len < d.len() && d[p + len] == pat[len] {
                len += 1;
            }
        }
        (sa[lo] as u32, len as u32)
    }

    fn encode(&self, page: &[u8], factors: &mut Vec<(u32, u32)>, out: &mut Vec<u8>) {
        factors.clear();
        let mut i = 0;
        while i < page.len() {
            let (p, l) = self.longest_match(&page[i..]);
            if l == 0 {
                factors.push((page[i] as u32, 0));
                i += 1;
            } else {
                factors.push((p, l));
                i += l as usize;
            }
        }
        put_varint(out, factors.len() as u64);
        for &(_, l) in factors.iter() {
            put_varint(out, l as u64);
        }
        for &(p, l) in factors.iter() {
            if l == 0 {
                out.push(p as u8);
            }
        }
        let pos: Vec<u32> = factors.iter().filter(|f| f.1 > 0).map(|f| f.0).collect();
        pack_scalar(&pos, self.pos_bits, out);
    }

    fn decode(&self, rec: &[u8], out: &mut Vec<u8>) {
        let mut p = 0;
        let n = get_varint(rec, &mut p) as usize;
        let mut lens = Vec::with_capacity(n);
        for _ in 0..n {
            lens.push(get_varint(rec, &mut p) as u32);
        }
        let lits = lens.iter().filter(|&&l| l == 0).count();
        let lit = &rec[p..p + lits];
        let mut pos = vec![0u32; n - lits];
        unpack_scalar(&rec[p + lits..], self.pos_bits, &mut pos);
        let (mut li, mut pi) = (0, 0);
        for l in lens {
            if l == 0 {
                out.push(lit[li]);
                li += 1;
            } else {
                let s = pos[pi] as usize;
                out.extend_from_slice(&self.dict[s..s + l as usize]);
                pi += 1;
            }
        }
    }
}

/// A codec with its dictionary, shared by all threads.
pub struct Model {
    pub kind: Kind,
    pub level: i32,
    pub dict: Vec<u8>,
    cdict: Option<EncoderDictionary<'static>>,
    ddict: Option<DecoderDictionary<'static>>,
    rlz: Option<Rlz>,
}

impl Model {
    pub fn new(kind: Kind, level: i32, dict: Vec<u8>) -> Self {
        let (mut cdict, mut ddict, mut rlz) = (None, None, None);
        match kind {
            Kind::ZstdDict | Kind::ZstdRaw => {
                cdict = Some(EncoderDictionary::copy(&dict, level));
                ddict = Some(DecoderDictionary::copy(&dict));
            }
            Kind::Rlz => rlz = Some(Rlz::new(dict.clone())),
            Kind::Gzip | Kind::Zstd => {}
        }
        Self {
            kind,
            level,
            dict,
            cdict,
            ddict,
            rlz,
        }
    }

    pub fn encoder(&self) -> Result<Encoder<'_>> {
        Ok(match self.kind {
            Kind::Gzip => Encoder::Gzip(self.level as u32),
            Kind::Zstd | Kind::ZstdDict | Kind::ZstdRaw => {
                let mut c = match &self.cdict {
                    Some(d) => zstd::bulk::Compressor::with_prepared_dictionary(d)?,
                    None => zstd::bulk::Compressor::new(self.level)?,
                };
                c.set_parameter(CParameter::ContentSizeFlag(false))?;
                c.set_parameter(CParameter::ChecksumFlag(false))?;
                c.set_parameter(CParameter::DictIdFlag(false))?;
                Encoder::Zstd(c, Vec::new())
            }
            Kind::Rlz => Encoder::Rlz(self.rlz.as_ref().unwrap(), Vec::new()),
        })
    }

    pub fn decoder(&self) -> Result<Decoder<'_>> {
        Ok(match self.kind {
            Kind::Gzip => Decoder::Gzip,
            Kind::Zstd | Kind::ZstdDict | Kind::ZstdRaw => {
                let d = match &self.ddict {
                    Some(d) => zstd::bulk::Decompressor::with_prepared_dictionary(d)?,
                    None => zstd::bulk::Decompressor::new()?,
                };
                Decoder::Zstd(d, Vec::new())
            }
            Kind::Rlz => Decoder::Rlz(self.rlz.as_ref().unwrap()),
        })
    }
}

pub enum Encoder<'a> {
    Gzip(u32),
    Zstd(zstd::bulk::Compressor<'a>, Vec<u8>),
    Rlz(&'a Rlz, Vec<(u32, u32)>),
}

impl Encoder<'_> {
    /// Appends one record for `page` to `out`.
    pub fn encode(&mut self, page: &[u8], out: &mut Vec<u8>) -> Result<()> {
        put_varint(out, page.len() as u64);
        match self {
            Self::Gzip(level) => {
                let mut e = GzEncoder::new(Vec::new(), flate2::Compression::new(*level));
                e.write_all(page)?;
                out.extend_from_slice(&e.finish()?);
            }
            Self::Zstd(c, buf) => {
                buf.clear();
                buf.reserve(zstd::zstd_safe::compress_bound(page.len()));
                c.compress_to_buffer(page, buf)?;
                if buf[..4] != ZSTD_MAGIC {
                    bail!("unexpected zstd frame");
                }
                out.extend_from_slice(&buf[4..]);
            }
            Self::Rlz(r, factors) => r.encode(page, factors, out),
        }
        Ok(())
    }
}

pub enum Decoder<'a> {
    Gzip,
    Zstd(zstd::bulk::Decompressor<'a>, Vec<u8>),
    Rlz(&'a Rlz),
}

impl Decoder<'_> {
    /// Replaces `out` with the page in record `rec`.
    pub fn decode(&mut self, rec: &[u8], out: &mut Vec<u8>) -> Result<()> {
        let mut p = 0;
        let len = get_varint(rec, &mut p) as usize;
        let payload = &rec[p..];
        out.clear();
        out.reserve(len);
        match self {
            Self::Gzip => {
                GzDecoder::new(payload).read_to_end(out)?;
            }
            Self::Zstd(d, buf) => {
                buf.clear();
                buf.extend_from_slice(&ZSTD_MAGIC);
                buf.extend_from_slice(payload);
                d.decompress_to_buffer(&buf[..], out)?;
            }
            Self::Rlz(r) => r.decode(payload, out),
        }
        if out.len() != len {
            bail!("record decoded to {} bytes, expected {len}", out.len());
        }
        Ok(())
    }
}

/// Uniform sample of `CHUNK`-byte pieces of a stream (reservoir sampling), kept in stream order.
pub struct ChunkSampler {
    slots: usize,
    seen: u64,
    rng: u64,
    picked: Vec<(u64, Vec<u8>)>,
}

impl ChunkSampler {
    pub fn new(dict_bytes: usize, seed: u64) -> Self {
        Self {
            slots: (dict_bytes / CHUNK).max(1),
            seen: 0,
            rng: seed | 1,
            picked: Vec::new(),
        }
    }

    pub fn add(&mut self, page: &[u8]) {
        for chunk in page.chunks(CHUNK) {
            if chunk.len() < 32 {
                continue;
            }
            self.seen += 1;
            if self.picked.len() < self.slots {
                self.picked.push((self.seen, chunk.to_vec()));
            } else {
                self.rng ^= self.rng << 13;
                self.rng ^= self.rng >> 7;
                self.rng ^= self.rng << 17;
                let j = self.rng % self.seen;
                if (j as usize) < self.slots {
                    self.picked[j as usize] = (self.seen, chunk.to_vec());
                }
            }
        }
    }

    /// The dictionary: sampled chunks in stream order, optionally only every `step`-th.
    pub fn dictionary(&self, step: usize) -> Vec<u8> {
        let mut v: Vec<&(u64, Vec<u8>)> = self.picked.iter().collect();
        v.sort_by_key(|p| p.0);
        v.iter()
            .step_by(step.max(1))
            .flat_map(|p| p.1.iter().copied())
            .collect()
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct StoreMeta {
    pub codec: Kind,
    pub level: i32,
    pub docs: u64,
    pub raw_bytes: u64,
    pub record_bytes: u64,
    pub dict_bytes: u64,
    pub offset_bytes: u64,
}

/// Writes records in doc-id order.
pub struct StoreWriter<'a> {
    enc: Encoder<'a>,
    data: BufWriter<File>,
    offsets: Vec<u64>,
    buf: Vec<u8>,
    raw: u64,
}

impl<'a> StoreWriter<'a> {
    pub fn create(dir: &Path, model: &'a Model) -> Result<Self> {
        fs::create_dir_all(dir)?;
        fs::write(dir.join("store.dict"), &model.dict)?;
        Ok(Self {
            enc: model.encoder()?,
            data: BufWriter::with_capacity(1 << 22, File::create(dir.join("store.bin"))?),
            offsets: vec![0],
            buf: Vec::new(),
            raw: 0,
        })
    }

    pub fn add(&mut self, page: &[u8]) -> Result<()> {
        self.buf.clear();
        self.enc.encode(page, &mut self.buf)?;
        self.data.write_all(&self.buf)?;
        self.offsets
            .push(self.offsets.last().unwrap() + self.buf.len() as u64);
        self.raw += page.len() as u64;
        Ok(())
    }

    /// Appends already-encoded records (from a parallel encoder), with their raw sizes.
    pub fn add_encoded(&mut self, records: &[u8], lens: &[usize], raw: u64) -> Result<()> {
        self.data.write_all(records)?;
        for l in lens {
            self.offsets.push(self.offsets.last().unwrap() + *l as u64);
        }
        self.raw += raw;
        Ok(())
    }

    pub fn finish(mut self, dir: &Path, model: &Model) -> Result<StoreMeta> {
        self.data.flush()?;
        let mut w = BufWriter::new(File::create(dir.join("store.off"))?);
        for o in &self.offsets {
            w.write_all(&o.to_le_bytes())?;
        }
        w.flush()?;
        let meta = StoreMeta {
            codec: model.kind,
            level: model.level,
            docs: self.offsets.len() as u64 - 1,
            raw_bytes: self.raw,
            record_bytes: *self.offsets.last().unwrap(),
            dict_bytes: model.dict.len() as u64,
            offset_bytes: self.offsets.len() as u64 * 8,
        };
        fs::write(dir.join("store.json"), serde_json::to_vec_pretty(&meta)?)?;
        Ok(meta)
    }
}

pub struct Store {
    pub meta: StoreMeta,
    model: Model,
    data: Mmap,
    off: Mmap,
}

impl Store {
    pub fn open(dir: &Path) -> Result<Self> {
        let meta: StoreMeta = serde_json::from_slice(
            &fs::read(dir.join("store.json"))
                .with_context(|| format!("{} is not a store", dir.display()))?,
        )?;
        let dict = fs::read(dir.join("store.dict"))?;
        let map = |name: &str| -> Result<Mmap> {
            let f = File::open(dir.join(name))?;
            // SAFETY: store files are immutable once written.
            Ok(unsafe { Mmap::map(&f)? })
        };
        Ok(Self {
            model: Model::new(meta.codec, meta.level, dict),
            data: map("store.bin")?,
            off: map("store.off")?,
            meta,
        })
    }

    pub fn decoder(&self) -> Result<Decoder<'_>> {
        self.model.decoder()
    }

    pub fn record(&self, doc: u32) -> &[u8] {
        let i = doc as usize * 8;
        let a = u64::from_le_bytes(self.off[i..i + 8].try_into().unwrap()) as usize;
        let b = u64::from_le_bytes(self.off[i + 8..i + 16].try_into().unwrap()) as usize;
        &self.data[a..b]
    }

    /// Page `doc` as (url, text).
    pub fn page(&self, dec: &mut Decoder, doc: u32) -> Result<(String, String)> {
        if doc as u64 >= self.meta.docs {
            bail!("doc {doc} out of range");
        }
        let mut buf = Vec::new();
        dec.decode(self.record(doc), &mut buf)?;
        let s = String::from_utf8(buf)?;
        Ok(match s.split_once('\n') {
            Some((u, t)) => (u.to_string(), t.to_string()),
            None => (String::new(), s),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pages() -> Vec<Vec<u8>> {
        (0..200)
            .map(|i| {
                format!(
                    "https://example.com/{i}\nWelcome to page {i}. The quick brown fox jumps over the lazy dog {}. Ünïcödé ✓",
                    i * 7
                )
                .into_bytes()
            })
            .collect()
    }

    #[test]
    fn all_codecs_roundtrip() {
        let ps = pages();
        let mut sampler = ChunkSampler::new(4096, 1);
        for p in &ps {
            sampler.add(p);
        }
        let sampled = sampler.dictionary(1);
        assert!(!sampled.is_empty());
        let samples: Vec<&[u8]> = ps.iter().map(|p| &p[..]).collect();
        let trained = zstd::dict::from_samples(&samples, 2048).unwrap_or_default();
        for (kind, level, dict) in [
            (Kind::Gzip, 6, vec![]),
            (Kind::Zstd, 3, vec![]),
            (Kind::ZstdDict, 19, trained),
            (Kind::ZstdRaw, 9, sampled.clone()),
            (Kind::Rlz, 0, sampled.clone()),
            (Kind::Rlz, 0, vec![]),
        ] {
            let m = Model::new(kind, level, dict);
            let mut enc = m.encoder().unwrap();
            let mut dec = m.decoder().unwrap();
            for p in &ps {
                let mut rec = Vec::new();
                enc.encode(p, &mut rec).unwrap();
                let mut back = Vec::new();
                dec.decode(&rec, &mut back).unwrap();
                assert_eq!(&back, p, "{kind:?}");
            }
        }
    }

    #[test]
    fn rlz_finds_long_matches() {
        let r = Rlz::new(b"abracadabra the quick brown fox".to_vec());
        assert_eq!(r.longest_match(b"quick brown cat"), (16, 12));
        assert_eq!(r.longest_match(b"zzz").1, 0);
        assert_eq!(r.longest_match(b"abra").1, 4);
    }
}
