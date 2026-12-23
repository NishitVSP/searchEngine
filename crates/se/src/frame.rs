//! E20's coordinator-to-judge binary protocol (E20.md section 2), version 1, little-endian.
//!
//! Request: a 32-byte header, then the payload.
//!   magic "E20Q" | version u16 | n u16 (candidates) | request id u64 | seq u32 (trace index) | qlen u16 | reserved u16
//!   | total document tokens u32 | CRC-32 of the payload u32
//!   payload: n external ids (u64) | n document lengths (u16) | qlen query token ids (u16) | the document token ids (u16)
//! Reply: a 32-byte header, then n f32 scores.
//!   magic "E20R" | version u16 | n u16 | request id u64 | CRC-32 echoed u32 | worker parse us u32 | worker assembly us u32
//!   | reserved u32
//! Limits: n <= 160, qlen <= 32, every document <= 192 tokens, every token id < 30,522 (the judge's vocabulary).

use anyhow::{bail, ensure, Result};

pub const REQ_MAGIC: &[u8; 4] = b"E20Q";
pub const REP_MAGIC: &[u8; 4] = b"E20R";
pub const VERSION: u16 = 1;
pub const HEADER: usize = 32;
pub const MAX_CANDIDATES: usize = 160;
pub const MAX_QUERY: usize = 32;
pub const MAX_DOC: usize = 192;
pub const VOCAB: u16 = 30_522;

/// The CRC-32 (IEEE, as zlib's) of a byte slice.
pub fn crc32(b: &[u8]) -> u32 {
    let mut c = flate2::Crc::new();
    c.update(b);
    c.sum()
}

/// Encodes one request into `out` (cleared first). Returns the payload CRC.
pub fn encode_request(
    out: &mut Vec<u8>,
    request_id: u64,
    seq: u32,
    ids: &[u64],
    query: &[u16],
    docs: &[&[u16]],
) -> Result<u32> {
    ensure!(ids.len() == docs.len(), "ids and docs differ in length");
    ensure!(
        ids.len() <= MAX_CANDIDATES,
        "{} candidates > {MAX_CANDIDATES}",
        ids.len()
    );
    ensure!(
        query.len() <= MAX_QUERY,
        "query of {} tokens > {MAX_QUERY}",
        query.len()
    );
    let total: usize = docs.iter().map(|d| d.len()).sum();
    out.clear();
    out.extend_from_slice(REQ_MAGIC);
    out.extend_from_slice(&VERSION.to_le_bytes());
    out.extend_from_slice(&(ids.len() as u16).to_le_bytes());
    out.extend_from_slice(&request_id.to_le_bytes());
    out.extend_from_slice(&seq.to_le_bytes());
    out.extend_from_slice(&(query.len() as u16).to_le_bytes());
    out.extend_from_slice(&0u16.to_le_bytes());
    out.extend_from_slice(&(total as u32).to_le_bytes());
    out.extend_from_slice(&0u32.to_le_bytes()); // CRC, filled below
    for &x in ids {
        out.extend_from_slice(&x.to_le_bytes());
    }
    for d in docs {
        ensure!(
            d.len() <= MAX_DOC,
            "document of {} tokens > {MAX_DOC}",
            d.len()
        );
        out.extend_from_slice(&(d.len() as u16).to_le_bytes());
    }
    for &t in query {
        ensure!(t < VOCAB, "token {t} outside the vocabulary");
        out.extend_from_slice(&t.to_le_bytes());
    }
    for d in docs {
        for &t in *d {
            ensure!(t < VOCAB, "token {t} outside the vocabulary");
            out.extend_from_slice(&t.to_le_bytes());
        }
    }
    let crc = crc32(&out[HEADER..]);
    out[28..32].copy_from_slice(&crc.to_le_bytes());
    Ok(crc)
}

/// A request's header fields.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RequestHeader {
    pub n: usize,
    pub request_id: u64,
    pub seq: u32,
    pub qlen: usize,
    pub total: usize,
    pub crc: u32,
}

impl RequestHeader {
    /// The payload's exact length in bytes.
    pub fn payload_len(&self) -> usize {
        self.n * 8 + self.n * 2 + self.qlen * 2 + self.total * 2
    }
}

fn u16_at(b: &[u8], i: usize) -> u16 {
    u16::from_le_bytes([b[i], b[i + 1]])
}
fn u32_at(b: &[u8], i: usize) -> u32 {
    u32::from_le_bytes(b[i..i + 4].try_into().unwrap())
}
fn u64_at(b: &[u8], i: usize) -> u64 {
    u64::from_le_bytes(b[i..i + 8].try_into().unwrap())
}

/// Parses and bounds-checks a request header (before the payload is read).
pub fn parse_request_header(h: &[u8]) -> Result<RequestHeader> {
    ensure!(h.len() >= HEADER, "truncated header ({} bytes)", h.len());
    ensure!(&h[0..4] == REQ_MAGIC, "bad magic");
    ensure!(
        u16_at(h, 4) == VERSION,
        "unsupported version {}",
        u16_at(h, 4)
    );
    let r = RequestHeader {
        n: u16_at(h, 6) as usize,
        request_id: u64_at(h, 8),
        seq: u32_at(h, 16),
        qlen: u16_at(h, 20) as usize,
        total: u32_at(h, 24) as usize,
        crc: u32_at(h, 28),
    };
    ensure!(
        r.n <= MAX_CANDIDATES,
        "{} candidates > {MAX_CANDIDATES}",
        r.n
    );
    ensure!(
        r.qlen <= MAX_QUERY,
        "query of {} tokens > {MAX_QUERY}",
        r.qlen
    );
    ensure!(
        r.total <= r.n * MAX_DOC,
        "{} document tokens for {} candidates",
        r.total,
        r.n
    );
    Ok(r)
}

/// A decoded request.
#[derive(Debug, PartialEq, Eq)]
pub struct Request {
    pub header: RequestHeader,
    pub ids: Vec<u64>,
    pub query: Vec<u16>,
    pub docs: Vec<Vec<u16>>,
}

/// Decodes and validates a whole request frame (header + payload).
pub fn decode_request(b: &[u8]) -> Result<Request> {
    let h = parse_request_header(b)?;
    let p = &b[HEADER..];
    if p.len() != h.payload_len() {
        bail!(
            "payload of {} bytes, header says {}",
            p.len(),
            h.payload_len()
        );
    }
    ensure!(crc32(p) == h.crc, "CRC mismatch");
    let ids: Vec<u64> = (0..h.n).map(|i| u64_at(p, i * 8)).collect();
    let lo = h.n * 8;
    let lens: Vec<usize> = (0..h.n).map(|i| u16_at(p, lo + i * 2) as usize).collect();
    ensure!(
        lens.iter().all(|&l| l <= MAX_DOC),
        "a document exceeds {MAX_DOC} tokens"
    );
    ensure!(
        lens.iter().sum::<usize>() == h.total,
        "lengths do not sum to the header's total"
    );
    let qo = lo + h.n * 2;
    let query: Vec<u16> = (0..h.qlen).map(|i| u16_at(p, qo + i * 2)).collect();
    let mut o = qo + h.qlen * 2;
    let mut docs = Vec::with_capacity(h.n);
    for &l in &lens {
        docs.push((0..l).map(|i| u16_at(p, o + i * 2)).collect::<Vec<u16>>());
        o += l * 2;
    }
    ensure!(
        query
            .iter()
            .chain(docs.iter().flatten())
            .all(|&t| t < VOCAB),
        "token outside the vocabulary"
    );
    Ok(Request {
        header: h,
        ids,
        query,
        docs,
    })
}

/// A decoded reply.
#[derive(Debug, PartialEq)]
pub struct Reply {
    pub request_id: u64,
    pub crc: u32,
    pub parse_us: u32,
    pub assemble_us: u32,
    pub scores: Vec<f32>,
}

/// Encodes a reply (the worker side, for tests and the Rust reference worker).
pub fn encode_reply(
    out: &mut Vec<u8>,
    request_id: u64,
    crc: u32,
    parse_us: u32,
    assemble_us: u32,
    scores: &[f32],
) {
    out.clear();
    out.extend_from_slice(REP_MAGIC);
    out.extend_from_slice(&VERSION.to_le_bytes());
    out.extend_from_slice(&(scores.len() as u16).to_le_bytes());
    out.extend_from_slice(&request_id.to_le_bytes());
    out.extend_from_slice(&crc.to_le_bytes());
    out.extend_from_slice(&parse_us.to_le_bytes());
    out.extend_from_slice(&assemble_us.to_le_bytes());
    out.extend_from_slice(&0u32.to_le_bytes());
    for s in scores {
        out.extend_from_slice(&s.to_le_bytes());
    }
}

/// Parses a reply header: (n, request id, CRC echoed, parse us, assembly us).
pub fn parse_reply_header(h: &[u8]) -> Result<(usize, u64, u32, u32, u32)> {
    ensure!(h.len() >= HEADER, "truncated reply header");
    ensure!(&h[0..4] == REP_MAGIC, "bad reply magic");
    ensure!(u16_at(h, 4) == VERSION, "unsupported reply version");
    let n = u16_at(h, 6) as usize;
    ensure!(n <= MAX_CANDIDATES, "reply with {n} scores");
    Ok((n, u64_at(h, 8), u32_at(h, 16), u32_at(h, 20), u32_at(h, 24)))
}

/// Decodes a whole reply frame.
pub fn decode_reply(b: &[u8]) -> Result<Reply> {
    let (n, request_id, crc, parse_us, assemble_us) = parse_reply_header(b)?;
    ensure!(
        b.len() == HEADER + 4 * n,
        "reply of {} bytes for {n} scores",
        b.len()
    );
    let scores = (0..n)
        .map(|i| f32::from_le_bytes(b[HEADER + 4 * i..HEADER + 4 * i + 4].try_into().unwrap()))
        .collect();
    Ok(Reply {
        request_id,
        crc,
        parse_us,
        assemble_us,
        scores,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> (Vec<u64>, Vec<u16>, Vec<Vec<u16>>) {
        let docs: Vec<Vec<u16>> = (0..160)
            .map(|i| {
                (0..(i % 193) as u16)
                    .map(|t| (t * 7 + i as u16) % VOCAB)
                    .collect()
            })
            .collect();
        (
            (0..160u64).map(|i| i * 1_000_003).collect(),
            vec![101, 2054, 2003, 102],
            docs,
        )
    }

    #[test]
    fn round_trip() {
        let (ids, q, docs) = sample();
        let refs: Vec<&[u16]> = docs.iter().map(|d| d.as_slice()).collect();
        let mut b = Vec::new();
        let crc = encode_request(&mut b, 42, 7, &ids, &q, &refs).unwrap();
        let r = decode_request(&b).unwrap();
        assert_eq!(r.header.request_id, 42);
        assert_eq!(r.header.seq, 7);
        assert_eq!(r.header.crc, crc);
        assert_eq!(r.ids, ids);
        assert_eq!(r.query, q);
        assert_eq!(r.docs, docs);
        let mut o = Vec::new();
        let sc: Vec<f32> = (0..160).map(|i| i as f32 * 0.5).collect();
        encode_reply(&mut o, 42, crc, 11, 22, &sc);
        let rep = decode_reply(&o).unwrap();
        assert_eq!(
            (rep.request_id, rep.crc, rep.parse_us, rep.assemble_us),
            (42, crc, 11, 22)
        );
        assert_eq!(rep.scores, sc);
    }

    #[test]
    fn rejects_malformed() {
        let (ids, q, docs) = sample();
        let refs: Vec<&[u16]> = docs.iter().map(|d| d.as_slice()).collect();
        let mut b = Vec::new();
        encode_request(&mut b, 1, 0, &ids, &q, &refs).unwrap();
        // truncated payload
        assert!(decode_request(&b[..b.len() - 2]).is_err());
        // truncated header
        assert!(parse_request_header(&b[..10]).is_err());
        // bad magic and version
        let mut x = b.clone();
        x[0] = b'X';
        assert!(decode_request(&x).is_err());
        let mut x = b.clone();
        x[4] = 9;
        assert!(decode_request(&x).is_err());
        // corrupted payload byte: CRC mismatch
        let mut x = b.clone();
        let last = x.len() - 1;
        x[last] ^= 1;
        assert!(decode_request(&x).is_err());
        // oversized candidate count in the header
        let mut x = b.clone();
        x[6..8].copy_from_slice(&161u16.to_le_bytes());
        assert!(decode_request(&x).is_err());
        // encoder-side limits
        let long = vec![1u16; 193];
        assert!(encode_request(&mut Vec::new(), 1, 0, &[1], &q, &[&long]).is_err());
        assert!(encode_request(&mut Vec::new(), 1, 0, &[1], &[1u16; 33], &[&[1u16][..]]).is_err());
        assert!(encode_request(&mut Vec::new(), 1, 0, &[1], &q, &[&[VOCAB][..]]).is_err());
        assert!(encode_request(&mut Vec::new(), 1, 0, &[1, 2], &q, &[&[1u16][..]]).is_err());
        // reply length mismatch
        let mut o = Vec::new();
        encode_reply(&mut o, 1, 0, 0, 0, &[1.0, 2.0]);
        assert!(decode_reply(&o[..o.len() - 1]).is_err());
    }
}
