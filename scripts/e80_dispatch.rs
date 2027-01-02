// Round 29 E80 (REGISTRY-29.md): the opt-in first-wave permit issuer around the shared grant clock
// crates/se/src/ack_gate.rs (policies A, C, W, V). One ordered queue, one unacknowledged grant, the clock committed
// at the ACK receipt, which the client sends only after every first-wave write. Control pipes only; no listener.
//
//   rustc --edition 2021 -O scripts/e80_dispatch.rs -o e80_dispatch
//   e80_dispatch serve STATS.json LOCKFILE     newline protocol on stdin/stdout (frames <= 1,024 bytes, checked while reading):
//     -> HELLO 2 generation policy S B max_pending        <- READY 2 generation policy S B
//     -> ENQUEUE generation ordinal                        <- GRANT generation ordinal queued_ns waited_ns
//     -> ACK generation ordinal                            (after the client wrote the whole first wave)
//     -> DRAIN generation                                  <- DRAINED generation accepted granted rejected
//   errors: "ERR code detail" then exit 3 (fail closed); a full queue answers "REJECT generation ordinal backpressure".
//   LOCKFILE is created exclusively: a second leader, or a restart whose predecessor did not release it (no fence),
//   is refused. Stats rows per grant: [ordinal, queued, earliest, write, ack, v_after] (issuer ns).
#[path = "../crates/se/src/ack_gate.rs"]
#[allow(dead_code)]
mod ack_gate;

use ack_gate::{Clock, Policy};
use std::collections::VecDeque;
use std::env;
use std::fs;
use std::io::{self, BufRead, Read, Write};
use std::sync::mpsc;
use std::time::{Duration, Instant};

const VERSION: u32 = 2;
const MAX_FRAME: usize = 1024;
const MAX_PENDING: usize = 4096;

enum Msg {
    Line(String, u64),
    TooLong,
    Eof,
}

struct Stats {
    accepted: u64,
    granted: u64,
    rejected: u64,
    rows: Vec<[u64; 6]>,
    policy: String,
    gap: u64,
    tol: u64,
    lock: String,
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
        let rows: Vec<String> = self.rows.iter().map(|r| format!("[{},{},{},{},{},{}]", r[0], r[1], r[2], r[3], r[4], r[5])).collect();
        let body = format!(
            "{{\"version\":{VERSION},\"policy\":\"{}\",\"S_ns\":{},\"B_ns\":{},\"accepted\":{},\"granted\":{},\"rejected\":{},\"error\":{},\"cpu_ticks\":{},\"rows\":[{}]}}\n",
            self.policy,
            self.gap,
            self.tol,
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

fn fail(out: &mut impl Write, code: &str, detail: &str, st: &Stats, path: &str) -> ! {
    let _ = writeln!(out, "ERR {code} {detail}");
    let _ = out.flush();
    st.write(path, Some(code));
    if !st.lock.is_empty() && code != "leader_exists" {
        let _ = fs::remove_file(&st.lock);
    }
    std::process::exit(3);
}

fn serve(stats_path: &str, lock: &str) {
    let epoch = Instant::now();
    let ns = move || epoch.elapsed().as_nanos() as u64;
    let stdout = io::stdout();
    let mut out = stdout.lock();
    let mut st = Stats { accepted: 0, granted: 0, rejected: 0, rows: Vec::new(), policy: String::new(), gap: 0, tol: 0, lock: String::new() };
    if fs::OpenOptions::new().write(true).create_new(true).open(lock).is_err() {
        fail(&mut out, "leader_exists", lock, &st, stats_path);
    }
    st.lock = lock.to_string();
    let (tx, rx) = mpsc::channel::<Msg>();
    std::thread::spawn(move || {
        let stdin = io::stdin();
        let mut lk = stdin.lock();
        let mut buf: Vec<u8> = Vec::with_capacity(MAX_FRAME + 1);
        loop {
            buf.clear();
            // bounded read: never allocate past MAX_FRAME + 1 for one frame
            let r = (&mut lk).take(MAX_FRAME as u64 + 1).read_until(b'\n', &mut buf);
            match r {
                Ok(0) | Err(_) => {
                    let _ = tx.send(Msg::Eof);
                    return;
                }
                Ok(_) => {
                    let t = ns();
                    if buf.len() > MAX_FRAME || *buf.last().unwrap() != b'\n' {
                        let _ = tx.send(if buf.len() > MAX_FRAME { Msg::TooLong } else { Msg::Eof });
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
    let (gen, mut clock, max_pending) = match rx.recv() {
        Ok(Msg::Line(l, _)) => {
            let v: Vec<&str> = l.split_whitespace().collect();
            if v.len() != 7 || v[0] != "HELLO" {
                fail(&mut out, "bad_hello", "expected HELLO 2 generation policy S B max_pending", &st, stats_path);
            }
            if v[1].parse::<u32>().ok() != Some(VERSION) {
                fail(&mut out, "version", v[1], &st, stats_path);
            }
            let gen: u64 = v[2].parse().unwrap_or_else(|_| fail(&mut out, "bad_generation", v[2], &st, stats_path));
            let pol = Policy::parse(v[3]).unwrap_or_else(|| fail(&mut out, "unknown_policy", v[3], &st, stats_path));
            let (s, b): (u64, u64) = match (v[4].parse(), v[5].parse()) {
                (Ok(s), Ok(b)) => (s, b),
                _ => fail(&mut out, "bad_gaps", &l, &st, stats_path),
            };
            let mp: usize = v[6].parse().unwrap_or(0);
            if mp == 0 || mp > MAX_PENDING {
                fail(&mut out, "bad_max_pending", v[6], &st, stats_path);
            }
            let c = Clock::new(pol, s, b).unwrap_or_else(|e| fail(&mut out, "incompatible_definition", &e.to_string(), &st, stats_path));
            st.policy = pol.letter().to_string();
            st.gap = s;
            st.tol = b;
            (gen, c, mp)
        }
        _ => fail(&mut out, "bad_hello", "no HELLO", &st, stats_path),
    };
    writeln!(out, "READY {VERSION} {gen} {} {} {}", st.policy, st.gap, st.tol).unwrap();
    out.flush().unwrap();
    let mut queue: VecDeque<(u64, u64)> = VecDeque::new();
    let mut next_ord: u64 = 0;
    let mut draining = false;
    loop {
        let due = if clock.in_flight().is_none() {
            match queue.front() {
                Some(&(_, q)) => Some(clock.due(q).unwrap_or_else(|e| fail(&mut out, "clock", &e.to_string(), &st, stats_path))),
                None => None,
            }
        } else {
            None
        };
        if let Some(e) = due {
            let now = ns();
            if now >= e {
                let (o, q) = queue.pop_front().unwrap();
                let w = ns();
                if let Err(err) = clock.issue(o, q, w) {
                    fail(&mut out, "issue", &err.to_string(), &st, stats_path);
                }
                if writeln!(out, "GRANT {gen} {o} {q} {}", w.saturating_sub(q)).and_then(|_| out.flush()).is_err() {
                    fail(&mut out, "grant_write", "epoch cancelled", &st, stats_path);
                }
                continue;
            }
            let left = e - now;
            if left > 200_000 {
                match rx.recv_timeout(Duration::from_nanos(left - 150_000)) {
                    Ok(m) => handle(m, &mut out, &mut st, &mut queue, &mut next_ord, &mut clock, &mut draining, gen, max_pending, stats_path),
                    Err(mpsc::RecvTimeoutError::Timeout) => {}
                    Err(mpsc::RecvTimeoutError::Disconnected) => fail(&mut out, "reader_gone", "", &st, stats_path),
                }
            } else {
                match rx.try_recv() {
                    Ok(m) => handle(m, &mut out, &mut st, &mut queue, &mut next_ord, &mut clock, &mut draining, gen, max_pending, stats_path),
                    Err(_) => std::hint::spin_loop(),
                }
            }
            continue;
        }
        if draining && queue.is_empty() && clock.in_flight().is_none() {
            writeln!(out, "DRAINED {gen} {} {} {}", st.accepted, st.granted, st.rejected).unwrap();
            out.flush().unwrap();
            st.write(stats_path, None);
            let _ = fs::remove_file(lock);
            return;
        }
        match rx.recv() {
            Ok(m) => handle(m, &mut out, &mut st, &mut queue, &mut next_ord, &mut clock, &mut draining, gen, max_pending, stats_path),
            Err(_) => fail(&mut out, "reader_gone", "", &st, stats_path),
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn handle(m: Msg, out: &mut impl Write, st: &mut Stats, queue: &mut VecDeque<(u64, u64)>, next_ord: &mut u64, clock: &mut Clock, draining: &mut bool, gen: u64, max_pending: usize, sp: &str) {
    let (l, t) = match m {
        Msg::Line(l, t) => (l, t),
        Msg::TooLong => fail(out, "frame_too_long", "", st, sp),
        Msg::Eof => fail(out, "eof_before_drain", &format!("pending {} inflight {}", queue.len(), clock.in_flight().is_some()), st, sp),
    };
    let v: Vec<&str> = l.split_whitespace().collect();
    if v.first().copied() == Some("HELLO") {
        fail(out, "second_leader", &l, st, sp);
    }
    let num = |i: usize| -> Option<u64> { v.get(i).and_then(|x| x.parse().ok()) };
    if num(1) != Some(gen) {
        fail(out, "generation", &l, st, sp);
    }
    match (v.first().copied(), v.len()) {
        (Some("ENQUEUE"), 3) => {
            let o = num(2).unwrap_or(u64::MAX);
            if *draining {
                fail(out, "enqueue_after_drain", &l, st, sp);
            }
            if o != *next_ord {
                fail(out, if o < *next_ord { "duplicate_or_decreasing_ordinal" } else { "ordinal_gap" }, &l, st, sp);
            }
            *next_ord += 1;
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
            let o = num(2).unwrap_or(u64::MAX);
            let p = match clock.in_flight() {
                Some(p) if p.ordinal == o => p,
                _ => fail(out, "wrong_ack", &l, st, sp),
            };
            match clock.accept_ack(o, t) {
                Ok(v) => {
                    st.granted += 1;
                    st.rows.push([p.ordinal, p.queued, p.earliest, p.written, t, v]);
                }
                Err(e) => fail(out, "ack", &e.to_string(), st, sp),
            }
        }
        (Some("DRAIN"), 2) => *draining = true,
        _ => fail(out, "malformed", &l, st, sp),
    }
}

fn main() {
    let a: Vec<String> = env::args().collect();
    match (a.get(1).map(|s| s.as_str()), a.len()) {
        (Some("serve"), 4) => serve(&a[2], &a[3]),
        _ => {
            eprintln!("usage: e80_dispatch serve STATS.json LOCKFILE");
            std::process::exit(2);
        }
    }
}
