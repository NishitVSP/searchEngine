use std::fs::File;
use std::io::{BufRead, BufReader};
use std::path::Path;

use anyhow::{Context, Result};

/// Lines of a text file, transparently zstd-decompressed when the name ends in `.zst`.
pub fn open_lines(path: &Path) -> Result<Box<dyn BufRead + Send>> {
    let f = File::open(path).with_context(|| format!("open {}", path.display()))?;
    let is_zst = path.extension().is_some_and(|e| e == "zst");
    Ok(if is_zst {
        Box::new(BufReader::with_capacity(1 << 20, zstd::Decoder::new(f)?))
    } else {
        Box::new(BufReader::with_capacity(1 << 20, f))
    })
}

/// Nearest-rank percentile of an ascending slice.
pub fn percentile(sorted: &[f64], p: f64) -> f64 {
    if sorted.is_empty() {
        return f64::NAN;
    }
    let i = ((p / 100.0) * (sorted.len() - 1) as f64).round() as usize;
    sorted[i]
}

/// Queries from a TSV file of `qid<TAB>text`.
pub fn read_queries(path: &Path) -> Result<Vec<(String, String)>> {
    let mut out = Vec::new();
    for line in open_lines(path)?.lines() {
        let line = line?;
        if let Some((qid, text)) = line.split_once('\t') {
            out.push((qid.to_string(), text.to_string()));
        }
    }
    Ok(out)
}

/// Major page faults (reads from disk) of this process so far: field 12 of /proc/self/stat.
/// 0 where that file does not exist.
pub fn major_faults() -> u64 {
    std::fs::read_to_string("/proc/self/stat")
        .ok()
        .and_then(|s| {
            let rest = &s[s.rfind(')')? + 1..];
            rest.split_whitespace().nth(9)?.parse().ok()
        })
        .unwrap_or(0)
}
