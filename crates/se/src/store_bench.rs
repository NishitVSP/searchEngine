//! Text store bake-off: size, compression speed and random-access decode time per codec.

use std::io::BufRead;
use std::path::Path;
use std::time::Instant;

use anyhow::{bail, Result};
use serde::Serialize;

use crate::store::{encode_parallel, page_bytes, ChunkSampler, Kind, Model};
use crate::util::open_lines;

pub struct BenchConfig {
    /// Pages of the corpus to read (dictionaries are sampled from all of them).
    pub limit: usize,
    /// Every n-th page is compressed and measured.
    pub test_every: usize,
    /// Sampled dictionary sizes for zstd-raw and RLZ, in MB.
    pub dict_mb: Vec<usize>,
    /// Trained zstd dictionary sizes, in KB.
    pub zstd_dict_kb: Vec<usize>,
    /// Compression levels tried with each trained dictionary.
    pub zstd_dict_levels: Vec<i32>,
    /// Only these codecs (all when empty).
    pub codecs: Vec<String>,
    pub decode_samples: usize,
}

#[derive(Serialize)]
pub struct Row {
    pub codec: String,
    pub level: i32,
    pub dict_bytes: usize,
    pub test_pages: usize,
    pub raw_bytes_per_page: f64,
    pub bytes_per_page: f64,
    pub ratio: f64,
    pub dict_seconds: f64,
    pub compress_mb_s_per_core: f64,
    pub decode_us_per_page: f64,
    pub decode_mb_s: f64,
}

#[derive(Serialize)]
pub struct Report {
    pub corpus_pages: usize,
    pub corpus_raw_bytes: u64,
    pub rows: Vec<Row>,
}

pub fn bench(corpus: &Path, cfg: &BenchConfig) -> Result<Report> {
    let max_dict = cfg.dict_mb.iter().copied().max().unwrap_or(0) << 20;
    let mut sampler = ChunkSampler::new(max_dict.max(1), 0x5eed);
    let mut test = Vec::new();
    let mut train = Vec::new();
    let (mut pages, mut raw) = (0usize, 0u64);
    for line in open_lines(corpus)?.lines().take(cfg.limit) {
        let line = line?;
        if line.is_empty() {
            continue;
        }
        let p = page_bytes(&line)?;
        raw += p.len() as u64;
        sampler.add(&p);
        if pages % cfg.test_every == cfg.test_every / 2 {
            test.push(p);
        } else if pages % 53 == 0 && train.len() < 40_000 {
            train.push(p);
        }
        pages += 1;
        if pages % 200_000 == 0 {
            eprintln!("  read {pages} pages");
        }
    }
    if test.is_empty() {
        bail!("no test pages");
    }
    let test_raw: usize = test.iter().map(|p| p.len()).sum();
    eprintln!(
        "  {pages} pages, {} test pages, training zstd dictionary",
        test.len()
    );

    let want = |k: Kind| cfg.codecs.is_empty() || cfg.codecs.iter().any(|c| c == k.name());
    let mut variants: Vec<(Kind, i32, Vec<u8>, f64)> = Vec::new();
    if want(Kind::Gzip) {
        variants.push((Kind::Gzip, 6, vec![], 0.0));
    }
    if want(Kind::Zstd) {
        variants.push((Kind::Zstd, 3, vec![], 0.0));
        variants.push((Kind::Zstd, 19, vec![], 0.0));
    }
    if want(Kind::ZstdDict) {
        let samples: Vec<&[u8]> = train.iter().map(|p| &p[..]).collect();
        for &kb in &cfg.zstd_dict_kb {
            let t = Instant::now();
            let trained = zstd::dict::from_samples(&samples, kb << 10)?;
            let secs = t.elapsed().as_secs_f64();
            for &level in &cfg.zstd_dict_levels {
                variants.push((Kind::ZstdDict, level, trained.clone(), secs));
            }
        }
    }
    let mut sizes = cfg.dict_mb.clone();
    sizes.sort_unstable();
    for &mb in &sizes {
        let step = (max_dict / (mb << 20)).max(1);
        let dict = sampler.dictionary(step);
        if want(Kind::ZstdRaw) {
            variants.push((Kind::ZstdRaw, 9, dict.clone(), 0.0));
        }
        if want(Kind::Rlz) {
            variants.push((Kind::Rlz, 0, dict, 0.0));
        }
    }

    let mut rows = Vec::new();
    for (kind, level, dict, train_s) in variants {
        let dict_bytes = dict.len();
        let t = Instant::now();
        let model = Model::new(kind, level, dict);
        let dict_seconds = train_s + t.elapsed().as_secs_f64();
        let (recs, lens, cpu) = encode_parallel(&model, &test)?;

        // Random-access decode, one thread, every record checked.
        let mut starts = Vec::with_capacity(lens.len());
        let mut s = 0;
        for l in &lens {
            starts.push(s);
            s += l;
        }
        let mut dec = model.decoder()?;
        let mut out = Vec::new();
        let n = cfg.decode_samples.min(test.len());
        let mut rng = 0x9e3779b97f4a7c15u64;
        let (mut secs, mut bytes) = (0f64, 0usize);
        for _ in 0..n {
            rng ^= rng << 13;
            rng ^= rng >> 7;
            rng ^= rng << 17;
            let i = (rng % test.len() as u64) as usize;
            let rec = &recs[starts[i]..starts[i] + lens[i]];
            let t = Instant::now();
            dec.decode(rec, &mut out)?;
            secs += t.elapsed().as_secs_f64();
            bytes += out.len();
            if out != test[i] {
                bail!("{} round trip failed on page {i}", kind.name());
            }
        }
        let row = Row {
            codec: kind.name().to_string(),
            level,
            dict_bytes,
            test_pages: test.len(),
            raw_bytes_per_page: test_raw as f64 / test.len() as f64,
            bytes_per_page: recs.len() as f64 / test.len() as f64,
            ratio: test_raw as f64 / recs.len() as f64,
            dict_seconds,
            compress_mb_s_per_core: test_raw as f64 / 1e6 / cpu,
            decode_us_per_page: secs * 1e6 / n as f64,
            decode_mb_s: bytes as f64 / 1e6 / secs,
        };
        eprintln!(
            "  {:<9} L{:<2} dict {:>4} MB: {:>6.0} B/page (x{:.2}), {:>5.1} MB/s/core, decode {:>6.1} us/page",
            row.codec,
            level,
            dict_bytes >> 20,
            row.bytes_per_page,
            row.ratio,
            row.compress_mb_s_per_core,
            row.decode_us_per_page
        );
        rows.push(row);
    }
    Ok(Report {
        corpus_pages: pages,
        corpus_raw_bytes: raw,
        rows,
    })
}
