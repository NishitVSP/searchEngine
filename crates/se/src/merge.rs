//! Joins segments into one, as if their pages had been indexed together in order: doc ids of the
//! i-th source are shifted by the pages before it, and each term's lists are concatenated.
//!
//! Every source keeps its own statistics (idf, average lengths): impacts are moved to one score
//! unit (the largest of the sources) and re-quantized, so a page's scores are the ones its own
//! segment gave it. That is how a distributed index without global statistics scores, and it is
//! enough to measure how query time grows with segment size (CRAWL.md, ROUTING.md, law S3).

use std::fs::{self, File};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::Instant;

use anyhow::{bail, Context, Result};
use fst::{IntoStreamer, Streamer};
use serde::Serialize;

use crate::build::Encoder;
use crate::format::{self, Bytes, DocCodec, Meta};
use crate::index::Index;

#[derive(Serialize)]
struct MergeInfo {
    sources: Vec<String>,
    seconds: f64,
}

pub fn merge(srcs: &[PathBuf], out: &Path, codec: DocCodec) -> Result<Meta> {
    if srcs.is_empty() {
        bail!("nothing to merge");
    }
    if out.exists() && fs::read_dir(out)?.next().is_some() {
        bail!("{} exists and is not empty", out.display());
    }
    fs::create_dir_all(out)?;
    let t = Instant::now();
    let idx = srcs
        .iter()
        .map(|p| Index::open(p))
        .collect::<Result<Vec<_>>>()?;
    let m0 = &idx[0].meta;
    for (p, i) in srcs.iter().zip(&idx) {
        let m = &i.meta;
        if m.fields.len() != m0.fields.len()
            || m.impact_bits != m0.impact_bits
            || m.vectors != m0.vectors
        {
            bail!(
                "{} has other fields or impact bits than {}",
                p.display(),
                srcs[0].display()
            );
        }
    }
    let mut base = Vec::with_capacity(idx.len());
    let mut n = 0u64;
    for i in &idx {
        base.push(n as u32);
        n += i.meta.docs as u64;
    }
    if n > u32::MAX as u64 {
        bail!("{n} pages do not fit 32-bit doc ids");
    }
    let levels = (1u32 << m0.impact_bits) - 1;
    let unit = idx.iter().map(|i| i.meta.score_unit).fold(0.0, f64::max);
    let scale: Vec<f64> = idx.iter().map(|i| i.meta.score_unit / unit).collect();

    let mut fstb = fst::MapBuilder::new(BufWriter::with_capacity(
        1 << 20,
        File::create(out.join(format::TERMS))?,
    ))?;
    let mut pw = BufWriter::with_capacity(1 << 22, File::create(out.join(format::POSTINGS))?);
    let mut enc = Encoder::new(codec);
    let mut bytes = Bytes::default();
    let (mut list, mut nd, mut ni) = (Vec::new(), Vec::new(), Vec::new());
    let (mut offset, mut terms, mut postings) = (0u64, 0u64, 0u64);
    let mut op = fst::map::OpBuilder::new();
    for i in &idx {
        op = op.add(i.terms().into_stream());
    }
    let mut union = op.union();
    while let Some((term, ivs)) = union.next() {
        let mut ivs = ivs.to_vec();
        ivs.sort_unstable_by_key(|iv| iv.index);
        nd.clear();
        ni.clear();
        for iv in &ivs {
            let s = iv.index;
            let (docs, imps) = idx[s].list_at(iv.value).decode_all();
            nd.extend(docs.iter().map(|&d| base[s] + d));
            ni.extend(
                imps.iter()
                    .map(|&q| ((q as f64 * scale[s]).round() as u32).clamp(1, levels)),
            );
        }
        list.clear();
        enc.encode(&nd, &ni, &mut list, &mut bytes);
        fstb.insert(term, offset)?;
        pw.write_all(&list)?;
        offset += list.len() as u64;
        terms += 1;
        postings += nd.len() as u64;
    }
    fstb.finish()?;
    pw.flush()?;
    let mut dw = BufWriter::new(File::create(out.join(format::DOCS))?);
    for i in &idx {
        for d in 0..i.meta.docs {
            dw.write_all(&i.ext_id(d).to_le_bytes())?;
        }
    }
    dw.flush()?;

    bytes.dictionary = fs::metadata(out.join(format::TERMS))?.len();
    bytes.doc_table = fs::metadata(out.join(format::DOCS))?.len();
    let nf = m0.avg_field_len.len();
    let avg_field_len = (0..nf)
        .map(|f| {
            idx.iter()
                .map(|i| i.meta.avg_field_len[f] * i.meta.docs as f64)
                .sum::<f64>()
                / n as f64
        })
        .collect();
    let info = MergeInfo {
        sources: srcs.iter().map(|p| p.display().to_string()).collect(),
        seconds: t.elapsed().as_secs_f64(),
    };
    let meta = Meta {
        version: format::VERSION,
        docs: n as u32,
        terms,
        postings,
        fields: m0.fields.clone(),
        avg_field_len,
        k1: m0.k1,
        impact_bits: m0.impact_bits,
        score_unit: unit,
        bytes_per_doc: bytes.total() as f64 / n as f64,
        bytes,
        build: m0.build.clone(),
        doc_codec: codec,
        origin: false,
        rewrite: Some(serde_json::json!({ "merge": info })),
        vectors: m0.vectors,
    };
    fs::write(out.join(format::META), serde_json::to_vec_pretty(&meta)?).context("write meta")?;
    Ok(meta)
}
