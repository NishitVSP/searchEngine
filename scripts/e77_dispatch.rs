// 28J E77 (REGISTRY-28J.md): an opt-in first-wave permit issuer around the shared gate core
// crates/se/src/admission.rs. One ordered queue for every ingress source, one unacknowledged grant in flight, the gate
// committed at the ACK receipt (a conservative upper bound on the client's real dispatch instant). The search engine
// itself is unchanged; this process only says when a parent may send its shallow first wave.
//
// Standalone: rustc --edition 2021 -O scripts/e77_dispatch.rs -o e77_dispatch
//   e77_dispatch serve STATS.json       newline protocol on stdin/stdout (frames <= 1,024 bytes):
//     -> HELLO version generation policy pair_ns adjacent_ns max_pending      <- READY version generation
//     -> ENQUEUE generation ordinal                                           <- GRANT generation ordinal queued_ns waited_ns
//     -> ACK generation ordinal                                               (after the client wrote the shallow wave)
//     -> DRAIN generation                                                     <- DRAINED generation accepted granted rejected
//     errors: "ERR code detail" then exit 3 (fail closed); a full queue answers "REJECT generation ordinal backpressure"
//   e77_dispatch virtual OUT.json       deterministic virtual-time checks (100,000 tickets per policy)
#[path = "../crates/se/src/admission.rs"]
#[allow(dead_code)]
mod admission;

use admission::{Gate, Policy};
use std::collections::VecDeque;
use std::env;
use std::fs;
use std::io::{self, BufRead, Write};
use std::sync::mpsc;
use std::time::{Duration, Instant};

const VERSION: u32 = 1;
const MAX_FRAME: usize = 1024;
const MAX_PENDING: usize = 4096;

enum Msg {
    Line(String, u64),
    TooLong,
    Eof,
}

fn ns(epoch: Instant) -> u64 {
    epoch.elapsed().as_nanos() as u64
}

fn fail(out: &mut impl Write, code: &str, detail: &str, stats: &Stats, path: &str) -> ! {
    let _ = writeln!(out, "ERR {code} {detail}");
    let _ = out.flush();
    stats.write(path, Some(code));
    std::process::exit(3);
}

#[derive(Default)]
struct Stats {
    accepted: u64,
    granted: u64,
    rejected: u64,
    // per grant: ordinal, queued (receipt), earliest, grant write, ack receipt (issuer ns)
    rows: Vec<[u64; 5]>,
    policy: String,
    pair_ns: u64,
    adjacent_ns: u64,
}

impl Stats {
    fn write(&self, path: &str, error: Option<&str>) {
        let cpu = fs::read_to_string("/proc/self/stat")
            .ok()
            .and_then(|s| {
                let f: Vec<&str> = s.rsplit(')').next()?.split_whitespace().collect();
                Some(f.get(11)?.parse::<u64>().ok()? + f.get(12)?.parse::<u64>().ok()?)
            })
            .unwrap_or(0);
        let rows: Vec<String> = self.rows.iter().map(|r| format!("[{},{},{},{},{}]", r[0], r[1], r[2], r[3], r[4])).collect();
        let body = format!(
            "{{\"policy\":\"{}\",\"pair_ns\":{},\"adjacent_ns\":{},\"accepted\":{},\"granted\":{},\"rejected\":{},\"error\":{},\"cpu_ticks\":{},\"rows\":[{}]}}\n",
            self.policy,
            self.pair_ns,
            self.adjacent_ns,
            self.accepted,
            self.granted,
            self.rejected,
            error.map_or("null".to_string(), |e| format!("\"{e}\"")),
            cpu,
            rows.join(",")
        );
        let _ = fs::write(path, body);
    }
}

fn serve(stats_path: &str) {
    let epoch = Instant::now();
    let (tx, rx) = mpsc::channel::<Msg>();
    std::thread::spawn(move || {
        let stdin = io::stdin();
        let mut lock = stdin.lock();
        let mut buf: Vec<u8> = Vec::with_capacity(MAX_FRAME + 1);
        loop {
            buf.clear();
            match lock.read_until(b'\n', &mut buf) {
                Ok(0) | Err(_) => {
                    let _ = tx.send(Msg::Eof);
                    return;
                }
                Ok(_) => {
                    let t = ns(epoch);
                    if buf.len() > MAX_FRAME {
                        let _ = tx.send(Msg::TooLong);
                        return;
                    }
                    let s = String::from_utf8_lossy(&buf).trim_end().to_string();
                    if tx.send(Msg::Line(s, t)).is_err() {
                        return;
                    }
                }
            }
        }
    });
    let stdout = io::stdout();
    let mut out = stdout.lock();
    let mut st = Stats::default();
    // HELLO
    let (gen, mut gate, max_pending) = match rx.recv() {
        Ok(Msg::Line(l, _)) => {
            let v: Vec<&str> = l.split_whitespace().collect();
            if v.len() != 7 || v[0] != "HELLO" {
                fail(&mut out, "bad_hello", "expected HELLO version generation policy pair_ns adjacent_ns max_pending", &st, stats_path);
            }
            let ver: u32 = v[1].parse().unwrap_or(0);
            if ver != VERSION {
                fail(&mut out, "version", v[1], &st, stats_path);
            }
            let gen: u64 = match v[2].parse() {
                Ok(g) => g,
                Err(_) => fail(&mut out, "bad_generation", v[2], &st, stats_path),
            };
            let pol = match Policy::parse(v[3]) {
                Some(p) => p,
                None => fail(&mut out, "unknown_policy", v[3], &st, stats_path),
            };
            let (g, d): (u64, u64) = match (v[4].parse(), v[5].parse()) {
                (Ok(g), Ok(d)) => (g, d),
                _ => fail(&mut out, "bad_gaps", &l, &st, stats_path),
            };
            let mp: usize = v[6].parse().unwrap_or(0);
            if mp == 0 || mp > MAX_PENDING {
                fail(&mut out, "bad_max_pending", v[6], &st, stats_path);
            }
            let gate = match Gate::new(pol, g, d) {
                Ok(x) => x,
                Err(e) => fail(&mut out, "impossible_gaps", &e.to_string(), &st, stats_path),
            };
            st.policy = pol.letter().to_string();
            st.pair_ns = g;
            st.adjacent_ns = d;
            (gen, gate, mp)
        }
        _ => fail(&mut out, "bad_hello", "no HELLO", &st, stats_path),
    };
    writeln!(out, "READY {VERSION} {gen}").unwrap();
    out.flush().unwrap();
    let mut queue: VecDeque<(u64, u64)> = VecDeque::new();
    let mut next_ord: u64 = 0;
    let mut inflight: Option<(u64, u64, u64, u64)> = None; // ordinal, queued, earliest, write
    let mut draining = false;
    loop {
        // the next grant, if one is due
        let due = if inflight.is_none() {
            match queue.front() {
                Some(&(_, q)) => match gate.earliest(q) {
                    Ok(e) => Some(e),
                    Err(err) => fail(&mut out, "gate", &err.to_string(), &st, stats_path),
                },
                None => None,
            }
        } else {
            None
        };
        if let Some(e) = due {
            let now = ns(epoch);
            if now >= e {
                let (o, q) = queue.pop_front().unwrap();
                let w = ns(epoch);
                writeln!(out, "GRANT {gen} {o} {q} {}", w.saturating_sub(q)).unwrap();
                out.flush().unwrap();
                inflight = Some((o, q, e, w));
                continue;
            }
            let left = e - now;
            if left > 200_000 {
                match rx.recv_timeout(Duration::from_nanos(left - 150_000)) {
                    Ok(m) => handle(m, &mut out, &mut st, &mut queue, &mut next_ord, &mut inflight, &mut gate, &mut draining, gen, max_pending, stats_path),
                    Err(mpsc::RecvTimeoutError::Timeout) => {}
                    Err(mpsc::RecvTimeoutError::Disconnected) => fail(&mut out, "reader_gone", "", &st, stats_path),
                }
            } else {
                match rx.try_recv() {
                    Ok(m) => handle(m, &mut out, &mut st, &mut queue, &mut next_ord, &mut inflight, &mut gate, &mut draining, gen, max_pending, stats_path),
                    Err(_) => std::hint::spin_loop(),
                }
            }
            continue;
        }
        if draining && queue.is_empty() && inflight.is_none() {
            writeln!(out, "DRAINED {gen} {} {} {}", st.accepted, st.granted, st.rejected).unwrap();
            out.flush().unwrap();
            st.write(stats_path, None);
            return;
        }
        match rx.recv() {
            Ok(m) => handle(m, &mut out, &mut st, &mut queue, &mut next_ord, &mut inflight, &mut gate, &mut draining, gen, max_pending, stats_path),
            Err(_) => fail(&mut out, "reader_gone", "", &st, stats_path),
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn handle(
    m: Msg,
    out: &mut impl Write,
    st: &mut Stats,
    queue: &mut VecDeque<(u64, u64)>,
    next_ord: &mut u64,
    inflight: &mut Option<(u64, u64, u64, u64)>,
    gate: &mut Gate,
    draining: &mut bool,
    gen: u64,
    max_pending: usize,
    sp: &str,
) {
    let (l, t) = match m {
        Msg::Line(l, t) => (l, t),
        Msg::TooLong => fail(out, "frame_too_long", "", st, sp),
        Msg::Eof => fail(out, "eof_before_drain", &format!("pending {} inflight {}", queue.len(), inflight.is_some()), st, sp),
    };
    let v: Vec<&str> = l.split_whitespace().collect();
    let num = |i: usize| -> Option<u64> { v.get(i).and_then(|x| x.parse().ok()) };
    let g = num(1);
    if g != Some(gen) {
        fail(out, "generation", &l, st, sp);
    }
    match (v.first().copied(), v.len()) {
        (Some("ENQUEUE"), 3) => {
            let o = num(2).unwrap_or(u64::MAX);
            if *draining {
                fail(out, "enqueue_after_drain", &l, st, sp);
            }
            if o != *next_ord {
                let code = if o < *next_ord { "duplicate_or_decreasing_ordinal" } else { "ordinal_gap" };
                fail(out, code, &l, st, sp);
            }
            *next_ord = next_ord.checked_add(1).unwrap_or_else(|| fail(out, "ordinal_wrap", &l, st, sp));
            if queue.len() >= max_pending {
                st.rejected += 1;
                writeln!(out, "REJECT {gen} {o} backpressure").unwrap();
                out.flush().unwrap();
                return;
            }
            st.accepted += 1;
            queue.push_back((o, t));
        }
        (Some("ACK"), 3) => {
            let o = num(2);
            match *inflight {
                Some((io, q, e, w)) if Some(io) == o => {
                    if let Err(err) = gate.commit(q, t) {
                        fail(out, "commit", &err.to_string(), st, sp);
                    }
                    st.granted += 1;
                    st.rows.push([io, q, e, w, t]);
                    *inflight = None;
                }
                _ => fail(out, "wrong_ack", &l, st, sp),
            }
        }
        (Some("DRAIN"), 2) => *draining = true,
        _ => fail(out, "malformed", &l, st, sp),
    }
}

// ----------------------------------------------------------------------------- virtual-time checks
fn check(p: Policy, g: u64, d: u64, u: &[u64]) -> u64 {
    let mut bad = 0;
    for j in 1..u.len() {
        let gap1 = u[j] - u[j - 1];
        let ok1 = match p {
            Policy::Uniform => gap1 >= g.div_ceil(2),
            Policy::TwoGap => gap1 >= d,
            _ => true,
        };
        let ok2 = j < 2 || !matches!(p, Policy::Pair | Policy::TwoGap) || u[j] - u[j - 2] >= g;
        bad += (!ok1 || !ok2) as u64;
    }
    bad
}

fn virt(out_path: &str) {
    let (g, d) = (22_283_516u64, 1_014_787u64);
    let mut rows = Vec::new();
    for p in [Policy::Uniform, Policy::Pair, Policy::TwoGap] {
        // four ingress sources, bursty, merged by (time, source) into one global sequence
        let mut x: u64 = 0x9e37_79b9_7f4a_7c15;
        let mut srcs: Vec<Vec<u64>> = vec![Vec::new(); 4];
        for (k, s) in srcs.iter_mut().enumerate() {
            let mut t = 0u64;
            for _ in 0..25_000 {
                x ^= x << 13;
                x ^= x >> 7;
                x ^= x << 17;
                if x % 5 != 0 {
                    t += (x >> 8) % 260_000_000;
                }
                s.push(t + k as u64 % 2); // repeated timestamps across sources
            }
        }
        let mut all: Vec<(u64, usize)> = srcs.iter().enumerate().flat_map(|(k, v)| v.iter().map(move |&t| (t, k))).collect();
        all.sort();
        let mut gate = Gate::new(p, g, d).unwrap();
        let mut grants: Vec<u64> = Vec::with_capacity(all.len());
        let mut clock = 0u64;
        let mut cancelled_ok = true;
        let mut fenced_ok = true;
        let mut stall_burst = 0u64;
        let mut oversleep = 0u64;
        for (j, &(a, _)) in all.iter().enumerate() {
            // a cancelled ticket before its grant: reading earliest() must not change state
            if j % 9973 == 17 {
                let before = gate.clone();
                let _ = gate.earliest(a);
                cancelled_ok &= before == gate;
            }
            let e = gate.earliest(a).unwrap();
            let mut actual = e.max(clock);
            if j % 10 == 9 {
                actual += 1_000_000; // +1 ms oversleep on every tenth grant
                oversleep += 1;
            }
            if j == 50_000 {
                actual += 100_000_000; // one 100 ms dispatch stall
            }
            gate.commit(a, actual).unwrap();
            clock = actual;
            grants.push(actual);
            if j > 50_000 && j < 50_010 && grants[j] - grants[j - 1] < d && p == Policy::TwoGap {
                stall_burst += 1;
            }
            if j == 75_000 {
                // lost owner epoch: fence the gate at the current clock; the next grant waits a quiet period
                gate.fence(clock);
                let nxt = gate.earliest(a).unwrap();
                let need = match p {
                    Policy::Uniform => g.div_ceil(2),
                    _ => g,
                };
                fenced_ok &= nxt >= clock + need;
            }
        }
        let viol = check(p, g, d, &grants);
        rows.push(format!(
            "{{\"policy\":\"{}\",\"tickets\":{},\"violations\":{},\"stall_burst\":{},\"oversleeps\":{},\"cancel_ok\":{},\"fence_ok\":{},\"last_grant_ns\":{}}}",
            p.letter(),
            grants.len(),
            viol,
            stall_burst,
            oversleep,
            cancelled_ok,
            fenced_ok,
            grants.last().unwrap()
        ));
    }
    fs::write(out_path, format!("{{\"pair_ns\":{g},\"adjacent_ns\":{d},\"rows\":[{}]}}\n", rows.join(","))).unwrap();
    println!("[{}]", rows.join(","));
}

fn main() {
    let a: Vec<String> = env::args().collect();
    match a.get(1).map(|s| s.as_str()) {
        Some("serve") => serve(&a[2]),
        Some("virtual") => virt(&a[2]),
        _ => {
            eprintln!("usage: e77_dispatch serve STATS.json | virtual OUT.json");
            std::process::exit(2);
        }
    }
}
