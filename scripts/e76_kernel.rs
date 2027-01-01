// 28J E76 (REGISTRY-28J.md): the E73 kernel's event semantics (copied verbatim below, same arithmetic order) plus
// (1) per-parent stage instrumentation on the critical (last-finishing) owner of the repair and evidence stages and
// (2) the downstream coordinator FIFO and judge GPU FIFO join of e29_fleet.e2e_join, for each requested active count.
// Input: E76K = "E76K" + the E73K body (after its 4-byte magic) + join section. Output: f64 LE arrays, JSON line.
// Standalone: rustc --edition 2021 -O scripts/e76_kernel.rs -o e76_kernel. Usage: e76_kernel IN.bin OUT.bin
use std::cmp::Ordering;
use std::collections::BinaryHeap;
use std::env;
use std::fs;

struct Rd<'a> {
    b: &'a [u8],
    o: usize,
}
impl<'a> Rd<'a> {
    fn u32(&mut self) -> u32 {
        let v = u32::from_le_bytes(self.b[self.o..self.o + 4].try_into().unwrap());
        self.o += 4;
        v
    }
    fn u64(&mut self) -> u64 {
        let v = u64::from_le_bytes(self.b[self.o..self.o + 8].try_into().unwrap());
        self.o += 8;
        v
    }
    fn f64(&mut self) -> f64 {
        f64::from_bits(self.u64())
    }
    fn u16(&mut self) -> u16 {
        let v = u16::from_le_bytes(self.b[self.o..self.o + 2].try_into().unwrap());
        self.o += 2;
        v
    }
    fn f64s(&mut self, n: usize) -> Vec<f64> {
        (0..n).map(|_| self.f64()).collect()
    }
    fn u16s(&mut self, n: usize) -> Vec<u16> {
        (0..n).map(|_| self.u16()).collect()
    }
    fn u32s(&mut self, n: usize) -> Vec<u32> {
        (0..n).map(|_| self.u32()).collect()
    }
}

#[derive(PartialEq)]
struct Ev {
    t: f64,
    kind: u8,
    i: usize,
}
impl Eq for Ev {}
impl Ord for Ev {
    fn cmp(&self, o: &Self) -> Ordering {
        o.t.total_cmp(&self.t).then_with(|| o.kind.cmp(&self.kind)).then_with(|| o.i.cmp(&self.i))
    }
}
impl PartialOrd for Ev {
    fn partial_cmp(&self, o: &Self) -> Option<Ordering> {
        Some(self.cmp(o))
    }
}

// (time, index) min-heap entry for the coordinator workers and the GPUs (Python heapq on tuples)
#[derive(PartialEq)]
struct Slot {
    t: f64,
    k: usize,
}
impl Eq for Slot {}
impl Ord for Slot {
    fn cmp(&self, o: &Self) -> Ordering {
        o.t.total_cmp(&self.t).then_with(|| o.k.cmp(&self.k))
    }
}
impl PartialOrd for Slot {
    fn partial_cmp(&self, o: &Self) -> Option<Ordering> {
        Some(self.cmp(o))
    }
}

fn splitmix(x: &mut u64) -> u64 {
    *x = x.wrapping_add(0x9e3779b97f4a7c15);
    let mut z = *x;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}

fn below(x: &mut u64, n: u64) -> usize {
    let thr = (0u64.wrapping_sub(n)) % n;
    loop {
        let m = (splitmix(x) as u128) * (n as u128);
        if (m as u64) >= thr {
            return (m >> 64) as usize;
        }
    }
}

struct Host {
    cpu: f64,
    io: f64,
    cpu_busy: f64,
    io_busy: f64,
    // instrumentation: most recent first-wave grant on this host and its completion on this host
    last_first: usize,
    last_first_end: f64,
    has_first: bool,
}

// per-stage instrumentation of one issue on one host: (end, cpu wait, disk wait, disk service)
struct Iss {
    end: f64,
    cw: f64,
    dw: f64,
    ds: f64,
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let buf = fs::read(&a[1]).expect("read");
    let mut r = Rd { b: &buf, o: 0 };
    assert!(&buf[0..4] == b"E76K");
    r.o = 4;
    assert!(r.u32() == 1, "version");
    let n = r.u64() as usize;
    let h = r.u32() as usize;
    let l = r.u32() as usize;
    let s = r.u32() as usize;
    let rr = r.u32() as usize;
    let ne = r.u32() as usize;
    let mode = r.u32();
    let _mutant = r.u32();
    let key = r.u64();
    let smt = r.f64();
    let bw = r.f64();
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
    // join section
    let coord = r.f64s(n);
    let oneway = r.f64s(n);
    let off = r.u32s(n + 1);
    let parts = r.f64s(off[n] as usize);
    let workers = r.u32() as usize;
    let na = r.u32() as usize;
    let actives = r.u32s(na);
    assert!(r.o == buf.len(), "length");
    for j in 1..n {
        assert!(at[j] >= at[j - 1], "arrivals sorted");
    }
    let mut sparse: Vec<Vec<(usize, f64)>> = Vec::new();
    for t in 0..l {
        let mut cnt = vec![0usize; h];
        let mut ord: Vec<usize> = Vec::new();
        for x in 0..s {
            let o = plan[t * s + x] as usize;
            if cnt[o] == 0 {
                ord.push(o);
            }
            cnt[o] += 1;
        }
        ord.sort();
        sparse.push(ord.iter().map(|&o| (o, cnt[o] as f64)).collect());
    }
    let step = 1.0 / (16000.0 * smt);
    let mut hs: Vec<Host> = (0..h)
        .map(|_| Host { cpu: 0.0, io: 0.0, cpu_busy: 0.0, io_busy: 0.0, last_first: 0, last_first_end: 0.0, has_first: false })
        .collect();
    let mut done = vec![0.0f64; n];
    let mut first_end = vec![0.0f64; n];
    let mut rep_end = vec![0.0f64; n];
    // instrumentation per parent: [stage 0 repair, 1 evidence] critical host, overtaken flag, cpu wait, disk wait, disk service
    let mut crit = vec![[u32::MAX; 2]; n];
    let mut over = vec![[0u8; 2]; n];
    let mut cwait = vec![[0.0f64; 2]; n];
    let mut dwait = vec![[0.0f64; 2]; n];
    let mut dserv = vec![[0.0f64; 2]; n];
    let mut n_first: u64 = 0;
    let mut n_rep: u64 = 0;
    let mut n_ev: u64 = 0;
    let mut heap: BinaryHeap<Ev> = BinaryHeap::new();
    let mut scratch = vec![0usize; h];
    let mut touched: Vec<usize> = Vec::with_capacity(h);
    let mut ev_cnt = vec![0usize; h];
    let issue = |hs: &mut Vec<Host>, st: usize, t: f64, hh: usize, cpu: f64, mb: f64| -> Iss {
        let hst = &mut hs[hh];
        let disk = if mb > 0.0 { mb / bw } else { 0.0 };
        let mut c_done = t;
        let mut i_done = t;
        let mut cw = 0.0;
        let mut dw = 0.0;
        if st < 2 {
            let s0 = if hst.cpu > t { hst.cpu } else { t };
            cw = s0 - t;
            hst.cpu = s0 + cpu;
            hst.cpu_busy += cpu;
            c_done = hst.cpu;
        }
        if disk > 0.0 {
            let s0 = if hst.io > t { hst.io } else { t };
            dw = s0 - t;
            hst.io = s0 + disk;
            hst.io_busy += disk;
            i_done = hst.io;
        }
        Iss { end: if c_done > i_done { c_done } else { i_done }, cw, dw, ds: disk }
    };
    // a later first wave is unfinished on this host at the release t0 of parent i's returning stage
    let overtaken = |hs: &Vec<Host>, hh: usize, i: usize, t0: f64| -> u8 {
        let x = &hs[hh];
        (x.has_first && x.last_first > i && x.last_first_end > t0) as u8
    };
    for j in 0..=n {
        let t = if j < n { at[j] } else { f64::INFINITY };
        while let Some(top) = heap.peek() {
            if top.t > t {
                break;
            }
            let ev = heap.pop().unwrap();
            let i = ev.i;
            if ev.kind == 0 {
                let row = (i % l) * s;
                touched.clear();
                for x in 0..rr {
                    let hh = plan[row + rids[i * rr + x] as usize] as usize;
                    if scratch[hh] == 0 {
                        touched.push(hh);
                    }
                    scratch[hh] += 1;
                }
                let mut end = ev.t;
                let any = !touched.is_empty();
                for &hh in touched.iter() {
                    let k = scratch[hh];
                    scratch[hh] = 0;
                    let cost = rep_ms[i] * k as f64 * step * 1.0;
                    let ov = overtaken(&hs, hh, i, ev.t);
                    let e = issue(&mut hs, 1, ev.t, hh, cost, k as f64 * r_mb);
                    n_rep += k as u64;
                    if e.end > end || crit[i][0] == u32::MAX {
                        if e.end > end {
                            end = e.end;
                        }
                        crit[i][0] = hh as u32;
                        over[i][0] = ov;
                        cwait[i][0] = e.cw;
                        dwait[i][0] = e.dw;
                        dserv[i][0] = e.ds;
                    }
                }
                rep_end[i] = end;
                heap.push(Ev { t: end + if any { dt } else { 0.0 }, kind: 1, i });
            } else {
                let mut end = ev.t;
                let mut note = |hh: usize, e: &Iss, ov: u8, end: &mut f64| {
                    if e.end > *end || crit[i][1] == u32::MAX {
                        if e.end > *end {
                            *end = e.end;
                        }
                        crit[i][1] = hh as u32;
                        over[i][1] = ov;
                        dwait[i][1] = e.dw;
                        dserv[i][1] = e.ds;
                    }
                };
                if mode == 1 {
                    for hh in 0..h {
                        if ev_mb[hh] > 0.0 {
                            let ov = overtaken(&hs, hh, i, ev.t);
                            let e = issue(&mut hs, 2, ev.t, hh, 0.0, ev_mb[hh]);
                            note(hh, &e, ov, &mut end);
                        }
                    }
                    n_ev += 1;
                } else if mode == 2 {
                    let mut x = key ^ (i as u64).wrapping_mul(0xd1342543de82ef95);
                    let _ = splitmix(&mut x);
                    let mut tl: Vec<usize> = Vec::new();
                    for _ in 0..ne {
                        let o = ev_owner[below(&mut x, s as u64)] as usize;
                        if ev_cnt[o] == 0 {
                            tl.push(o);
                        }
                        ev_cnt[o] += 1;
                    }
                    for &o in tl.iter() {
                        let ov = overtaken(&hs, o, i, ev.t);
                        let e = issue(&mut hs, 2, ev.t, o, 0.0, ev_cnt[o] as f64 * z_mb);
                        ev_cnt[o] = 0;
                        note(o, &e, ov, &mut end);
                    }
                    n_ev += 1;
                }
                done[i] = end;
            }
        }
        if j == n {
            break;
        }
        let c = first_ms[j] * step;
        let mut end = t;
        for &(hh, z) in sparse[j % l].iter() {
            let e = issue(&mut hs, 0, t, hh, c * z * 1.0, z * f_mb[j]);
            n_first += z as u64;
            hs[hh].last_first = j;
            hs[hh].last_first_end = e.end;
            hs[hh].has_first = true;
            if e.end > end {
                end = e.end;
            }
        }
        first_end[j] = end;
        heap.push(Ev { t: end + dt, kind: 0, i: j });
    }
    // downstream join (e29_fleet.e2e_join): coordinator FIFO in (done, ordinal) order, one-way, GPU FIFO, one-way
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by(|&x, &y| done[x].total_cmp(&done[y]).then(x.cmp(&y)));
    let mut ready = vec![0.0f64; n];
    let mut free: BinaryHeap<Slot> = (0..workers).map(|k| Slot { t: 0.0, k }).collect();
    for &j in order.iter() {
        let f = free.pop().unwrap();
        let s0 = if done[j] > f.t { done[j] } else { f.t };
        let d = s0 + coord[j];
        ready[j] = d + oneway[j];
        free.push(Slot { t: d, k: f.k });
    }
    let mut rorder: Vec<usize> = (0..n).collect();
    rorder.sort_by(|&x, &y| ready[x].total_cmp(&ready[y]).then(x.cmp(&y)));
    let mut out: Vec<u8> = Vec::with_capacity(8 * n * (4 + na) + 48 * n);
    for v in done.iter().chain(first_end.iter()).chain(rep_end.iter()).chain(ready.iter()) {
        out.extend_from_slice(&v.to_le_bytes());
    }
    for &act in actives.iter() {
        let mut g: BinaryHeap<Slot> = (0..act as usize).map(|k| Slot { t: 0.0, k }).collect();
        let mut fin = vec![0.0f64; n];
        for &i in rorder.iter() {
            for p in off[i] as usize..off[i + 1] as usize {
                let sl = g.pop().unwrap();
                let st = if sl.t > ready[i] { sl.t } else { ready[i] };
                let finish = st + parts[p];
                g.push(Slot { t: finish, k: sl.k });
                if finish > fin[i] {
                    fin[i] = finish;
                }
            }
        }
        for i in 0..n {
            out.extend_from_slice(&(fin[i] + oneway[i]).to_le_bytes());
        }
    }
    for i in 0..n {
        for st in 0..2 {
            out.extend_from_slice(&(crit[i][st] as f64).to_le_bytes());
            out.extend_from_slice(&(over[i][st] as f64).to_le_bytes());
            out.extend_from_slice(&cwait[i][st].to_le_bytes());
        }
        for st in 0..2 {
            out.extend_from_slice(&dwait[i][st].to_le_bytes());
            out.extend_from_slice(&dserv[i][st].to_le_bytes());
        }
    }
    fs::write(&a[2], &out).expect("write");
    let cb: Vec<String> = hs.iter().map(|x| format!("{:.17e}", x.cpu_busy)).collect();
    let ib: Vec<String> = hs.iter().map(|x| format!("{:.17e}", x.io_busy)).collect();
    println!(
        "{{\"n\":{},\"actives\":{},\"cpu_busy\":[{}],\"io_busy\":[{}],\"first_contacts\":{},\"repair_contacts\":{},\"evidence_stages\":{}}}",
        n,
        na,
        cb.join(","),
        ib.join(","),
        n_first,
        n_rep,
        n_ev
    );
}
