// Round 29 E84 (REGISTRY-29.md): a copy of scripts/e73_kernel.rs for ONE stress sensitivity only (mutant code 3):
// 25% of the smaller of a stage's CPU and disk service is lost overlap. It is added to both of that host's
// resource free times (so later work waits too) and to the stage completion; busy counters (work) are unchanged.
// The authoritative kernel is untouched; every primary row uses scripts/e73_kernel.rs.
// 28H E73 (REGISTRY-28H.md): one parent stream through index hosts that each own a CPU FIFO and a fluid disk FIFO.
// Stages per parent: first wave (all copies of its C0 turn) -> keyed repairs (same turn) -> evidence (disk only).
// A host's completion of one stage is the later of its CPU and disk completions (optimistic overlap); a disk with
// zero work never waits, and the evidence stage never touches a CPU queue. Events are processed chronologically; ties: released repair, evidence, then the arrival,
// ordinal within a kind. With zero disk work this is e31_replay.waves (checked in python/e73_replay.py).
// Standalone: rustc -O scripts/e73_kernel.rs -o e73_kernel. Usage: e73_kernel IN.bin OUT.bin (prints one JSON line).
use std::cmp::Ordering;
use std::collections::BinaryHeap;
use std::env;
use std::fs;

struct Rd<'a> { b: &'a [u8], o: usize }
impl<'a> Rd<'a> {
    fn u32(&mut self) -> u32 { let v = u32::from_le_bytes(self.b[self.o..self.o + 4].try_into().unwrap()); self.o += 4; v }
    fn u64(&mut self) -> u64 { let v = u64::from_le_bytes(self.b[self.o..self.o + 8].try_into().unwrap()); self.o += 8; v }
    fn f64(&mut self) -> f64 { f64::from_bits(self.u64()) }
    fn u16(&mut self) -> u16 { let v = u16::from_le_bytes(self.b[self.o..self.o + 2].try_into().unwrap()); self.o += 2; v }
    fn f64s(&mut self, n: usize) -> Vec<f64> { (0..n).map(|_| self.f64()).collect() }
    fn u16s(&mut self, n: usize) -> Vec<u16> { (0..n).map(|_| self.u16()).collect() }
}

#[derive(PartialEq)]
struct Ev { t: f64, kind: u8, i: usize }
impl Eq for Ev {}
impl Ord for Ev {
    fn cmp(&self, o: &Self) -> Ordering {   // min-heap on (t, kind, i)
        o.t.total_cmp(&self.t).then_with(|| o.kind.cmp(&self.kind)).then_with(|| o.i.cmp(&self.i))
    }
}
impl PartialOrd for Ev { fn partial_cmp(&self, o: &Self) -> Option<Ordering> { Some(self.cmp(o)) } }

fn splitmix(x: &mut u64) -> u64 {
    *x = x.wrapping_add(0x9e3779b97f4a7c15);
    let mut z = *x;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}

fn below(x: &mut u64, n: u64) -> usize {   // Lemire's unbiased bounded draw
    let thr = (0u64.wrapping_sub(n)) % n;
    loop {
        let m = (splitmix(x) as u128) * (n as u128);
        if (m as u64) >= thr { return (m >> 64) as usize; }
    }
}

struct Host { cpu: f64, io: f64, cpu_busy: f64, io_busy: f64 }

fn main() {
    let a: Vec<String> = env::args().collect();
    let buf = fs::read(&a[1]).expect("read");
    let mut r = Rd { b: &buf, o: 0 };
    assert!(&buf[0..4] == b"E73K"); r.o = 4;
    assert!(r.u32() == 1, "version");
    let n = r.u64() as usize;
    let h = r.u32() as usize;
    let l = r.u32() as usize;
    let s = r.u32() as usize;          // logical shards
    let rr = r.u32() as usize;         // repairs per parent
    let ne = r.u32() as usize;         // sampled evidence documents per parent
    let mode = r.u32();                // evidence: 0 none, 1 fractional, 2 sampled
    let mutant = r.u32();              // 0 none (tests only: 1 serialized CPU + disk, 2 repairs issued at arrival)
    let key = r.u64();
    let smt = r.f64();
    let bw = r.f64();                  // MB/s per host (inf => no disk time)
    let r_mb = r.f64();
    let z_mb = r.f64();
    let dt = r.f64();
    let at = r.f64s(n);
    let first_ms = r.f64s(n);
    let rep_ms = r.f64s(n);
    let f_mb = r.f64s(n);
    let plan = r.u16s(l * s);
    let rids = r.u16s(n * rr);
    let ev_mb = r.f64s(h);
    let ev_owner = r.u16s(s);
    assert!(r.o == buf.len(), "length");
    for j in 1..n { assert!(at[j] >= at[j - 1], "arrivals sorted"); }
    // sparse per-turn host counts, in order of first appearance (as e31_replay.waves via Counter)
    let mut sparse: Vec<Vec<(usize, f64)>> = Vec::new();
    for t in 0..l {
        let mut cnt = vec![0usize; h];
        let mut ord: Vec<usize> = Vec::new();
        for x in 0..s { let o = plan[t * s + x] as usize; if cnt[o] == 0 { ord.push(o); } cnt[o] += 1; }
        ord.sort();
        sparse.push(ord.iter().map(|&o| (o, cnt[o] as f64)).collect());
    }
    let step = 1.0 / (16000.0 * smt);
    let mut hs: Vec<Host> = (0..h).map(|_| Host { cpu: 0.0, io: 0.0, cpu_busy: 0.0, io_busy: 0.0 }).collect();
    let mut done = vec![0.0f64; n];
    let mut first_end = vec![0.0f64; n];
    let mut rep_end = vec![0.0f64; n];
    // queue diagnostics: total and max waits per (stage, resource)
    let mut wait = [[0.0f64; 2]; 3];
    let mut wmax = [[0.0f64; 2]; 3];
    let mut heap: BinaryHeap<Ev> = BinaryHeap::new();
    let mut scratch = vec![0usize; h];
    let mut touched: Vec<usize> = Vec::with_capacity(h);
    let mut ev_cnt = vec![0usize; h];
    let issue = |hs: &mut Vec<Host>, wait: &mut [[f64; 2]; 3], wmax: &mut [[f64; 2]; 3], st: usize, t: f64, hh: usize, cpu: f64, mb: f64| -> f64 {
        let hst = &mut hs[hh];
        let disk = if mb > 0.0 { mb / bw } else { 0.0 };
        if mutant == 1 {   // serialized on one timeline (wrong: no overlap)
            let c = if hst.cpu > hst.io { hst.cpu } else { hst.io };
            let s0 = if c > t { c } else { t };
            let e = s0 + cpu + disk;
            hst.cpu = e; hst.io = e; hst.cpu_busy += cpu; hst.io_busy += disk;
            return e;
        }
        let mut c_done = t;
        let mut i_done = t;
        if st < 2 {   // first wave and repairs always queue on the CPU (as e31_replay.waves); evidence is disk only
            let s0 = if hst.cpu > t { hst.cpu } else { t };
            wait[st][0] += s0 - t; if s0 - t > wmax[st][0] { wmax[st][0] = s0 - t; }
            hst.cpu = s0 + cpu; hst.cpu_busy += cpu; c_done = hst.cpu;
        }
        if disk > 0.0 {
            let s0 = if hst.io > t { hst.io } else { t };
            wait[st][1] += s0 - t; if s0 - t > wmax[st][1] { wmax[st][1] = s0 - t; }
            hst.io = s0 + disk; hst.io_busy += disk; i_done = hst.io;
        }
        let fin = if c_done > i_done { c_done } else { i_done };
        if mutant == 3 && st < 2 && cpu > 0.0 && disk > 0.0 {
            let extra = 0.25 * if cpu < disk { cpu } else { disk };
            hst.cpu += extra;
            hst.io += extra;
            return fin + extra;
        }
        fin
    };
    let repair_stage = |hs: &mut Vec<Host>, wait: &mut [[f64; 2]; 3], wmax: &mut [[f64; 2]; 3], i: usize, t0: f64,
                            scratch: &mut Vec<usize>, touched: &mut Vec<usize>| -> (f64, bool) {
        let row = (i % l) * s;
        touched.clear();
        for x in 0..rr {
            let hh = plan[row + rids[i * rr + x] as usize] as usize;
            if scratch[hh] == 0 { touched.push(hh); }
            scratch[hh] += 1;
        }
        let mut end = t0;
        let any = !touched.is_empty();
        for &hh in touched.iter() {
            let k = scratch[hh];
            scratch[hh] = 0;
            let cost = rep_ms[i] * k as f64 * step * 1.0;
            let e = issue(hs, wait, wmax, 1, t0, hh, cost, k as f64 * r_mb);
            if e > end { end = e; }
        }
        (end, any)
    };
    for j in 0..=n {
        let t = if j < n { at[j] } else { f64::INFINITY };
        while let Some(top) = heap.peek() {
            if top.t > t { break; }
            let ev = heap.pop().unwrap();
            let i = ev.i;
            if ev.kind == 0 {
                let (end, any) = repair_stage(&mut hs, &mut wait, &mut wmax, i, ev.t, &mut scratch, &mut touched);
                rep_end[i] = end;
                heap.push(Ev { t: end + if any { dt } else { 0.0 }, kind: 1, i });
            } else {
                let mut end = ev.t;
                if mode == 1 {
                    for hh in 0..h {
                        if ev_mb[hh] > 0.0 { let e = issue(&mut hs, &mut wait, &mut wmax, 2, ev.t, hh, 0.0, ev_mb[hh]); if e > end { end = e; } }
                    }
                } else if mode == 2 {
                    let mut x = key ^ (i as u64).wrapping_mul(0xd1342543de82ef95);
                    let _ = splitmix(&mut x);
                    let mut tl: Vec<usize> = Vec::new();
                    for _ in 0..ne {
                        let o = ev_owner[below(&mut x, s as u64)] as usize;
                        if ev_cnt[o] == 0 { tl.push(o); }
                        ev_cnt[o] += 1;
                    }
                    for &o in tl.iter() {
                        let e = issue(&mut hs, &mut wait, &mut wmax, 2, ev.t, o, 0.0, ev_cnt[o] as f64 * z_mb);
                        ev_cnt[o] = 0;
                        if e > end { end = e; }
                    }
                }
                done[i] = end;
            }
        }
        if j == n { break; }
        let c = first_ms[j] * step;
        let mut end = t;
        for &(hh, z) in sparse[j % l].iter() {
            let e = issue(&mut hs, &mut wait, &mut wmax, 0, t, hh, c * z * 1.0, z * f_mb[j]);
            if e > end { end = e; }
        }
        first_end[j] = end;
        if mutant == 2 {   // wrong: repairs reserved at arrival, before the first wave has finished
            let (e2, any) = repair_stage(&mut hs, &mut wait, &mut wmax, j, t, &mut scratch, &mut touched);
            let e3 = if e2 > end { e2 } else { end };
            rep_end[j] = e3;
            heap.push(Ev { t: e3 + if any { dt } else { 0.0 }, kind: 1, i: j });
        } else {
            heap.push(Ev { t: end + dt, kind: 0, i: j });
        }
    }
    let mut out: Vec<u8> = Vec::with_capacity(24 * n);
    for v in done.iter().chain(first_end.iter()).chain(rep_end.iter()) { out.extend_from_slice(&v.to_le_bytes()); }
    fs::write(&a[2], &out).expect("write");
    let cb: Vec<String> = hs.iter().map(|x| format!("{:.17e}", x.cpu_busy)).collect();
    let ib: Vec<String> = hs.iter().map(|x| format!("{:.17e}", x.io_busy)).collect();
    let fin: Vec<String> = hs.iter().map(|x| format!("{:.17e}", if x.io > x.cpu { x.io } else { x.cpu })).collect();
    let w: Vec<String> = (0..3).map(|q| format!("[{:.9e},{:.9e},{:.9e},{:.9e}]", wait[q][0], wait[q][1], wmax[q][0], wmax[q][1])).collect();
    println!("{{\"n\":{},\"cpu_busy\":[{}],\"io_busy\":[{}],\"free_at\":[{}],\"waits\":[{}]}}", n, cb.join(","), ib.join(","), fin.join(","), w.join(","));
}
