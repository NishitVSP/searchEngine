// 28H E72 (REGISTRY-28H.md): the all-interval late-parent lower bound, prefix recurrence in checked 128-bit integers.
// Standalone: rustc -O scripts/e72_bound.rs -o e72_bound (no crates). Input: python/e72_bound.write_bin's little-endian
// file. Output: one JSON line with D, the witness chain [[i, j, host, level, gain], ...] (1-based parent indices), the
// level counts, the kernel time and a position-weighted byte checksum of the input file.
use std::env;
use std::fs;
use std::time::Instant;

fn rd_u32(b: &[u8], o: &mut usize) -> u32 { let v = u32::from_le_bytes(b[*o..*o + 4].try_into().unwrap()); *o += 4; v }
fn rd_u64(b: &[u8], o: &mut usize) -> u64 { let v = u64::from_le_bytes(b[*o..*o + 8].try_into().unwrap()); *o += 8; v }

fn main() {
    let path = env::args().nth(1).expect("usage: e72_bound FILE");
    let buf = fs::read(&path).expect("read");
    let mut fnv: u64 = 0;                                             // position-weighted byte sum (cheap to check in numpy)
    for (i, &x) in buf.iter().enumerate() { fnv = fnv.wrapping_add(x as u64 * ((i % 251) as u64 + 1)); }
    assert!(&buf[0..4] == b"E72B", "magic");
    let mut o = 4usize;
    assert!(rd_u32(&buf, &mut o) == 1, "version");
    let n = rd_u64(&buf, &mut o) as usize;
    let h = rd_u32(&buf, &mut o) as usize;
    let t = rd_u32(&buf, &mut o) as usize;
    let kn = rd_u32(&buf, &mut o) as usize;
    let need = o + 8 * h * t * kn + 16 * n + 2 * n + n * h;
    assert!(buf.len() == need, "length {} != {}", buf.len(), need);
    let mut lut = vec![0i128; h * t * kn];
    for x in lut.iter_mut() { *x = rd_u64(&buf, &mut o) as i128; }
    let mut begin = vec![0i128; n];
    for x in begin.iter_mut() { *x = rd_u64(&buf, &mut o) as i64 as i128; }
    let mut finish = vec![0i128; n];
    for x in finish.iter_mut() { *x = rd_u64(&buf, &mut o) as i64 as i128; }
    let mut turn = vec![0usize; n];
    for x in turn.iter_mut() { *x = u16::from_le_bytes(buf[o..o + 2].try_into().unwrap()) as usize; o += 2; }
    let kk = &buf[o..o + n * h];
    for j in 0..n { assert!(turn[j] < t, "turn"); }
    for &k in kk { assert!((k as usize) < kn, "repair count"); }
    for j in 0..n { assert!(finish[j] > begin[j], "capacity"); if j > 0 { assert!(begin[j] >= begin[j - 1], "order"); } }
    let w = |j: usize, hh: usize| -> i128 { lut[(hh * t + turn[j]) * kn + kk[j * h + hh] as usize] };
    for x in lut.iter() { assert!(*x >= 0, "negative work"); }
    // distinct positive work levels per host (from the observed (turn, count) combinations)
    let mut seen = vec![false; h * t * kn];
    for j in 0..n { for hh in 0..h { seen[(hh * t + turn[j]) * kn + kk[j * h + hh] as usize] = true; } }
    let mut hs: Vec<usize> = Vec::new();
    let mut aa: Vec<i128> = Vec::new();
    let (mut maxlv, mut sumlv) = (0usize, 0usize);
    for hh in 0..h {
        let mut v: Vec<i128> = (0..t * kn).filter(|&c| seen[hh * t * kn + c]).map(|c| lut[hh * t * kn + c]).filter(|&x| x > 0).collect();
        v.sort(); v.dedup();
        maxlv = maxlv.max(v.len()); sumlv += v.len();
        for a in v { hs.push(hh); aa.push(a); }
    }
    let np_ = aa.len();
    let t0 = Instant::now();
    let mut p = vec![0i128; np_];
    let mut s = vec![i128::MIN / 4; np_];
    let mut arg = vec![0usize; np_];
    let mut d = vec![0i128; n + 1];
    let mut par: Vec<Option<(usize, usize, i128)>> = vec![None; n + 1];
    let mut row = vec![0i128; h];
    for j in 1..=n {
        let dprev = d[j - 1];
        let (b, f) = (begin[j - 1], finish[j - 1]);
        for hh in 0..h { row[hh] = w(j - 1, hh); }
        let mut best = dprev;
        let mut chosen: Option<usize> = None;
        for q in 0..np_ {
            let a = aa[q];
            let st = a.checked_mul(dprev).unwrap() - p[q] + b;        // start i = j: old P and D[j-1], before adding w_jh
            if st > s[q] { s[q] = st; arg[q] = j; }
            let wv = row[hs[q]];
            p[q] += if wv < a { wv } else { a };
            let x = p[q] - f + s[q];
            if x > 0 {
                let k = 1 + (x - 1) / a;                               // ceil for a positive numerator
                if k > best { best = k; chosen = Some(q); }            // strict: carry, smaller host, smaller level win ties
            }
        }
        d[j] = best;
        par[j] = chosen.map(|q| (arg[q], hs[q], aa[q]));
    }
    let ms = t0.elapsed().as_secs_f64() * 1e3;
    let mut chain: Vec<(usize, usize, usize, i128, i128)> = Vec::new();
    let mut j = n;
    while j > 0 {
        match par[j] {
            None => j -= 1,
            Some((i, hh, a)) => { chain.push((i, j, hh, a, d[j] - d[i - 1])); j = i - 1; }
        }
    }
    chain.reverse();
    let body: Vec<String> = chain.iter().map(|c| format!("[{},{},{},{},{}]", c.0, c.1, c.2, c.3, c.4)).collect();
    println!("{{\"D\":{},\"N\":{},\"H\":{},\"pairs\":{},\"max_levels\":{},\"sum_levels\":{},\"kernel_ms\":{:.3},\"fnv\":{},\"chain\":[{}]}}",
             d[n], n, h, np_, maxlv, sumlv, ms, fnv, body.join(","));
}
