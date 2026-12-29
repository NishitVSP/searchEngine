//! E60: deterministic acceleration of e31_replay.waves + e29_fleet.e2e_join.
//! Only the registered two-turn placement, 40 repairs and one 160-pair GPU task.
//! The Python driver owns the random draws, inputs, clocks, trimming and gates.
//! Input: N, workers, SMT (f64 LE), 2x46 first counts, 40 owner bytes/parent,
//! then six f64 vectors (arrival seconds, first and repair ms, coord, hop, GPU seconds).
//! Output: busy seconds, first completion and both judge completion vectors.
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::io::{self, Read, Write};

const H: usize = 46;
fn fifo(ready: &[f64], work: &[f64], workers: usize) -> Vec<f64> {
    let mut free = vec![0.0_f64; workers];
    let mut out = vec![0.; ready.len()];
    let mut order: Vec<_> = (0..ready.len()).collect();
    order.sort_unstable_by(|&a, &b| ready[a].total_cmp(&ready[b]).then(a.cmp(&b)));
    for i in order {
        let mut w = 0;
        for j in 1..workers {
            if free[j] < free[w] {
                w = j;
            }
        }
        free[w] = ready[i].max(free[w]) + work[i];
        out[i] = free[w];
    }
    out
}

fn waves(
    v: &[Vec<f64>],
    rows: &[Vec<(usize, f64)>],
    ids: &[u8],
    step: f64,
) -> ([f64; H], Vec<f64>) {
    let n = v[0].len();
    let mut free = [0.0_f64; H];
    let mut busy = [0.0; H];
    let mut done = vec![0.0; n];
    // All times are nonnegative, so their unsigned bit patterns preserve order.
    let mut pending = BinaryHeap::<Reverse<(u64, usize)>>::new();
    for j in 0..=n {
        let t = v[0].get(j).copied().unwrap_or(f64::INFINITY);
        while let Some(&Reverse((bits, i))) = pending.peek() {
            let r = f64::from_bits(bits);
            if r > t {
                break;
            }
            pending.pop();
            let mut count = [0u8; H];
            for &h in &ids[40 * i..40 * i + 40] {
                count[h as usize] += 1;
            }
            let mut end = r;
            for (h, z) in count.iter().enumerate() {
                if *z == 0 {
                    continue;
                }
                let cost = v[2][i] * f64::from(*z) * step;
                free[h] = free[h].max(r) + cost;
                busy[h] += cost;
                end = end.max(free[h]);
            }
            done[i] = end;
        }
        if j == n {
            break;
        }
        let mut end = t;
        let unit = v[1][j] * step;
        for &(h, c) in &rows[j % 2] {
            let cost = unit * c;
            free[h] = free[h].max(t) + cost;
            busy[h] += cost;
            end = end.max(free[h]);
        }
        pending.push(Reverse((end.to_bits(), j)));
    }
    (busy, done)
}

fn read_floats(input: &mut impl Read, n: usize) -> io::Result<Vec<f64>> {
    let mut buf = vec![0u8; 8 * n];
    input.read_exact(&mut buf)?;
    Ok(buf
        .chunks_exact(8)
        .map(|b| f64::from_le_bytes(b.try_into().unwrap()))
        .collect())
}

fn main() -> io::Result<()> {
    let mut input = io::stdin().lock();
    let mut output = io::BufWriter::new(io::stdout().lock());
    loop {
        let header = read_floats(&mut input, 3)?;
        let n = header[0] as usize;
        if n == 0 {
            return Ok(());
        }
        let workers = header[1] as usize;
        assert!(n < 1_000_000 && workers > 0 && workers < 256 && header[2] > 0.);
        let mut counts = [0u8; 2 * H];
        input.read_exact(&mut counts)?;
        let rows: Vec<Vec<_>> = counts
            .chunks_exact(H)
            .map(|row| {
                row.iter()
                    .enumerate()
                    .filter_map(|(h, &c)| (c != 0).then_some((h, f64::from(c))))
                    .collect()
            })
            .collect();
        let mut ids = vec![0; 40 * n];
        input.read_exact(&mut ids)?;
        let v: Vec<_> = (0..6)
            .map(|_| read_floats(&mut input, n))
            .collect::<io::Result<_>>()?;
        let (busy, first) = waves(&v, &rows, &ids, 1.0 / (16000.0 * header[2]));
        let mut ready = fifo(&first, &v[3], workers);
        for (x, hop) in ready.iter_mut().zip(&v[4]) {
            *x += hop;
        }
        for &x in busy.iter().chain(&first) {
            output.write_all(&x.to_le_bytes())?;
        }
        for active in [7, 8] {
            let last = fifo(&ready, &v[5], active);
            for (x, hop) in last.iter().zip(&v[4]) {
                output.write_all(&(x + hop).to_le_bytes())?;
            }
        }
        output.flush()?;
    }
}
