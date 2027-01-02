// Round 29 E82 (REGISTRY-29.md): the first-wave fan-out made real on this laptop. One process, one poll() loop:
// the issuer control pipe (scripts/e80_dispatch.rs runs as a separate process), one pre-opened UnixStream pair per
// simulated owner, and the event-driven receivers on the far ends. Per GRANT the client builds one framed message per
// contacted owner from the plan table (synthetic profile v1, fixed before measuring), writes them all (handling
// backpressure by servicing receivers), then ACKs. Each receiver parses and validates every frame against the plan
// and sends one receipt per (parent, owner). Local sockets: no inter-machine latency, index service or SSD claim.
//
//   rustc --edition 2021 -O scripts/e82_fanout.rs -o e82_fanout
//   e82_fanout run CONFIG      key=value lines; writes OUT (json) with per-parent client timings and counters
#![allow(clippy::too_many_arguments)]
use std::collections::{HashMap, VecDeque};
use std::fs;
use std::io::{Read, Write};
use std::os::unix::io::AsRawFd;
use std::os::unix::net::UnixStream;
use std::process::{Command, Stdio};
use std::time::Instant;

#[repr(C)]
struct PollFd {
    fd: i32,
    events: i16,
    revents: i16,
}
#[repr(C)]
struct Timespec {
    sec: i64,
    nsec: i64,
}
extern "C" {
    fn poll(fds: *mut PollFd, n: u64, timeout: i32) -> i32;
    fn fcntl(fd: i32, cmd: i32, ...) -> i32;
    fn clock_gettime(clk: i32, ts: *mut Timespec) -> i32;
}
const POLLIN: i16 = 1;
const POLLOUT: i16 = 4;
const MAGIC: &[u8; 4] = b"SE29";
const RMAGIC: &[u8; 4] = b"SR29";
const HDR: usize = 40;
const VERSION: u16 = 1;

fn thread_cpu_ns() -> u64 {
    let mut t = Timespec { sec: 0, nsec: 0 };
    unsafe { clock_gettime(3, &mut t) };
    t.sec as u64 * 1_000_000_000 + t.nsec as u64
}
fn nonblock(fd: i32) {
    unsafe {
        let fl = fcntl(fd, 3);
        fcntl(fd, 4, fl | 0o4000);
    }
}
fn die(msg: &str) -> ! {
    println!("ERR {msg}");
    std::process::exit(3);
}

struct Cfg(HashMap<String, String>);
impl Cfg {
    fn get(&self, k: &str) -> &str {
        self.0.get(k).map(|s| s.as_str()).unwrap_or_else(|| die(&format!("config {k}")))
    }
    fn num(&self, k: &str) -> u64 {
        self.get(k).parse().unwrap_or_else(|_| die(&format!("config number {k}")))
    }
    fn opt(&self, k: &str) -> Option<&str> {
        self.0.get(k).map(|s| s.as_str())
    }
}

struct Table {
    h: usize,
    l: usize,
    rows: Vec<Vec<u8>>, // l x 953 owner ids
}
fn load_table(p: &str) -> Table {
    let b = fs::read(p).unwrap_or_else(|_| die("table read"));
    let m = b"SE29QUOTA\x00";
    if b.len() < 90 || &b[..10] != m {
        die("table magic");
    }
    let u16at = |o: usize| u16::from_le_bytes([b[o], b[o + 1]]) as usize;
    let (n, h, l) = (u16at(12), u16at(14), u16at(16));
    if n != 953 || b.len() != 10 + 16 + 64 + n * l {
        die("table size");
    }
    let body = &b[90..];
    Table { h, l, rows: (0..l).map(|t| body[t * n..(t + 1) * n].to_vec()).collect() }
}

// deterministic synthetic fixture: 15 seeded base permutations of 0..64, rotations by shard
struct Fixture {
    bases: Vec<[u8; 64]>,
    common: Vec<u8>,
    gen_tag: Vec<u64>,
    budget: Vec<u8>,
}
fn splitmix(x: &mut u64) -> u64 {
    *x = x.wrapping_add(0x9e37_79b9_7f4a_7c15);
    let mut z = *x;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^ (z >> 31)
}
fn fixture(seed: u64, common_len: usize) -> Fixture {
    let mut s = seed;
    let mut bases = Vec::new();
    for _ in 0..15 {
        let mut p: [u8; 64] = [0; 64];
        for (i, x) in p.iter_mut().enumerate() {
            *x = i as u8;
        }
        for i in (1..64).rev() {
            let j = (splitmix(&mut s) % (i as u64 + 1)) as usize;
            p.swap(i, j);
        }
        bases.push(p);
    }
    let common = (0..common_len).map(|_| splitmix(&mut s) as u8).collect();
    let gen_tag = (0..953).map(|_| splitmix(&mut s)).collect();
    let budget = (0..953).map(|_| (splitmix(&mut s) % 4 + 1) as u8).collect();
    Fixture { bases, common, gen_tag, budget }
}
fn perm(fx: &Fixture, s: usize) -> [u8; 64] {
    let b = &fx.bases[(s / 64) % 15];
    let r = s % 64;
    let mut p = [0u8; 64];
    for i in 0..64 {
        p[i] = b[(i + r) % 64];
    }
    p
}

struct Conn {
    snd: UnixStream, // client side
    rcv: UnixStream, // owner side
    out: VecDeque<u8>,
    rin: Vec<u8>,    // receiver read buffer
    rout: VecDeque<u8>,
    sin: Vec<u8>,    // client read buffer (receipts)
    dead: bool,
    delay_until: Option<Instant>,
    seen_parent: HashMap<u64, ()>,
}

fn build_frame(buf: &mut Vec<u8>, epoch: u64, parent: u64, turn: u16, owner: u16, shards: &[u16], fx: &Fixture, rec_len: usize, fault: &str) {
    let common_len = fx.common.len();
    let payload = HDR - 4 + common_len + shards.len() * rec_len;
    buf.extend_from_slice(&(payload as u32).to_le_bytes());
    buf.extend_from_slice(MAGIC);
    buf.extend_from_slice(&VERSION.to_le_bytes());
    buf.extend_from_slice(&(HDR as u16).to_le_bytes());
    buf.extend_from_slice(&epoch.to_le_bytes());
    buf.extend_from_slice(&parent.to_le_bytes());
    let t = if fault == "wrong_turn" && parent == 150 { turn.wrapping_add(1) } else { turn };
    buf.extend_from_slice(&t.to_le_bytes());
    buf.extend_from_slice(&owner.to_le_bytes());
    buf.extend_from_slice(&(shards.len() as u16).to_le_bytes());
    buf.extend_from_slice(&(common_len as u16).to_le_bytes());
    buf.extend_from_slice(&(rec_len as u16).to_le_bytes());
    buf.extend_from_slice(&0u16.to_le_bytes());
    buf.extend_from_slice(&fx.common);
    for (i, &s) in shards.iter().enumerate() {
        let sid = if fault == "duplicate_assignment" && parent == 150 && i == 1 { shards[0] } else { s };
        buf.extend_from_slice(&sid.to_le_bytes());
        buf.push(fx.budget[s as usize]);
        buf.push(4);
        buf.extend_from_slice(&160u16.to_le_bytes());
        buf.extend_from_slice(&64u16.to_le_bytes());
        buf.extend_from_slice(&perm(fx, s as usize));
        buf.extend_from_slice(&fx.gen_tag[s as usize].to_le_bytes());
        for k in 80..rec_len {
            buf.push(((s as usize * 131 + k * 17 + parent as usize) % 251) as u8); // incompressible padding (sensitivity)
        }
    }
}

// receiver: validates one complete frame; returns the shard count or an error
fn validate(fr: &[u8], owner: u16, epoch: u64, tab: &Table, fx: &Fixture, rec_len: usize, seen: &mut HashMap<u64, ()>) -> Result<(u64, u16), String> {
    if fr.len() < HDR || &fr[4..8] != MAGIC {
        return Err("magic".into());
    }
    let u16at = |o: usize| u16::from_le_bytes([fr[o], fr[o + 1]]);
    let u64at = |o: usize| u64::from_le_bytes(fr[o..o + 8].try_into().unwrap());
    if u16at(8) != VERSION {
        return Err("version".into());
    }
    if u16at(10) as usize != HDR {
        return Err("header_len".into());
    }
    if u64at(12) != epoch {
        return Err("generation".into());
    }
    let parent = u64at(20);
    let turn = u16at(28) as usize;
    if u16at(30) != owner {
        return Err("wrong_recipient".into());
    }
    let ns = u16at(32) as usize;
    let cl = u16at(34) as usize;
    let rl = u16at(36) as usize;
    if u16at(38) != 0 {
        return Err("flags".into());
    }
    if cl != fx.common.len() || rl != rec_len || fr.len() != HDR + cl + ns * rl {
        return Err("length".into());
    }
    if turn != (parent as usize) % tab.l {
        return Err("wrong_turn".into());
    }
    if seen.insert(parent, ()).is_some() {
        return Err("duplicate_parent".into());
    }
    if fr[HDR..HDR + cl] != fx.common[..] {
        return Err("common".into());
    }
    let row = &tab.rows[turn];
    let expect: Vec<u16> = (0..953u16).filter(|&s| row[s as usize] as u16 == owner).collect();
    if expect.len() != ns {
        return Err("coverage".into());
    }
    let mut prev: i32 = -1;
    for (i, &want) in expect.iter().enumerate() {
        let o = HDR + cl + i * rl;
        let sid = u16at(o);
        if sid as i32 <= prev {
            return Err("duplicate_or_order".into());
        }
        prev = sid as i32;
        if sid != want {
            return Err("membership".into());
        }
        let (b, m, k, rlen) = (fr[o + 2], fr[o + 3], u16at(o + 4), u16at(o + 6));
        if !(1..=4).contains(&b) || b != fx.budget[sid as usize] || m != 4 || k != 160 || rlen != 64 {
            return Err("fields".into());
        }
        let mut mask: u64 = 0;
        for x in &fr[o + 8..o + 72] {
            if *x >= 64 {
                return Err("route".into());
            }
            mask |= 1u64 << x;
        }
        if mask != u64::MAX {
            return Err("route_permutation".into());
        }
        if u64::from_le_bytes(fr[o + 72..o + 80].try_into().unwrap()) != fx.gen_tag[sid as usize] {
            return Err("generation_tag".into());
        }
    }
    Ok((parent, ns as u16))
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    if a.len() != 3 || a[1] != "run" {
        eprintln!("usage: e82_fanout run CONFIG");
        std::process::exit(2);
    }
    let txt = fs::read_to_string(&a[2]).unwrap_or_else(|_| die("config read"));
    let cfg = Cfg(txt.lines().filter_map(|l| l.split_once('=')).map(|(k, v)| (k.trim().to_string(), v.trim().to_string())).collect());
    let tab = load_table(cfg.get("table"));
    let hh = cfg.num("H") as usize;
    if tab.h != hh {
        die("table H");
    }
    let lost: Option<usize> = cfg.opt("lost").and_then(|x| x.parse().ok());
    let n = cfg.num("n") as usize;
    let depth = cfg.num("depth") as usize;
    let rec_len = cfg.num("record_len") as usize;
    let epoch = cfg.num("epoch");
    let gen = cfg.num("gen");
    let fault = cfg.opt("fault").unwrap_or("none").to_string();
    let fx = fixture(cfg.num("seed"), cfg.num("common_len") as usize);
    let open_times: Option<Vec<u64>> = cfg.opt("times").map(|p| {
        let b = fs::read(p).unwrap_or_else(|_| die("times"));
        b.chunks(8).map(|c| u64::from_le_bytes(c.try_into().unwrap())).collect()
    });
    let live: Vec<usize> = (0..hh).filter(|&h| Some(h) != lost).collect();
    // precomputed immutable shard lists by (turn, owner)
    let mut lists: Vec<Vec<Vec<u16>>> = vec![vec![Vec::new(); hh]; tab.l];
    for t in 0..tab.l {
        for s in 0..953 {
            lists[t][tab.rows[t][s] as usize].push(s as u16);
        }
    }
    let mut conns: Vec<Option<Conn>> = (0..hh)
        .map(|h| {
            if Some(h) == lost {
                return None;
            }
            let (s, r) = UnixStream::pair().unwrap_or_else(|_| die("socketpair"));
            s.set_nonblocking(true).unwrap();
            r.set_nonblocking(true).unwrap();
            Some(Conn { snd: s, rcv: r, out: VecDeque::new(), rin: Vec::new(), rout: VecDeque::new(), sin: Vec::new(), dead: false, delay_until: None, seen_parent: HashMap::new() })
        })
        .collect();
    // issuer
    let mut child = Command::new(cfg.get("issuer"))
        .arg("serve")
        .arg(cfg.get("stats"))
        .arg(cfg.get("lock"))
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap_or_else(|_| die("spawn issuer"));
    let mut cin = child.stdin.take().unwrap();
    let mut cout = child.stdout.take().unwrap();
    let hello = format!("HELLO 2 {gen} {} {} {} 4096\n", cfg.get("policy"), cfg.get("S"), cfg.get("B"));
    cin.write_all(hello.as_bytes()).unwrap();
    let mut rl = Vec::new();
    let mut byte = [0u8; 1];
    while !rl.ends_with(b"\n") {
        if cout.read(&mut byte).unwrap_or(0) == 0 {
            die("issuer closed before READY");
        }
        rl.push(byte[0]);
    }
    if !String::from_utf8_lossy(&rl).starts_with("READY 2") {
        die(&format!("not ready {}", String::from_utf8_lossy(&rl)));
    }
    nonblock(cout.as_raw_fd());
    let t0 = Instant::now();
    let now = || t0.elapsed().as_nanos() as u64;
    // per parent: grant_recv, first_write, last_write, ack_sent, first_receipt, last_receipt, bytes, owners, enq
    let mut rec: Vec<[u64; 9]> = vec![[0; 9]; n];
    let mut pend_receipts: Vec<u16> = vec![0; n];
    let mut ibuf: Vec<u8> = Vec::new();
    let mut nxt = 0usize;
    let mut drained = false;
    let mut done = 0usize;
    let (mut w_calls, mut r_calls, mut bytes_total, mut frames) = (0u64, 0u64, 0u64, 0u64);
    let (mut cpu_send, mut cpu_recv) = (0u64, 0u64);
    let mut current: Option<usize> = None; // parent whose frames are still being written
    let mut killed_once = false;
    let mut errors: Vec<String> = Vec::new();
    let cpu_start = thread_cpu_ns();
    let open_origin = 300_000_000u64;
    let enqueue = |j: usize, cin: &mut std::process::ChildStdin, rec: &mut Vec<[u64; 9]>, t: u64| {
        rec[j][8] = t;
        cin.write_all(format!("ENQUEUE {gen} {j}\n").as_bytes()).unwrap_or_else(|_| die("enqueue write"));
        if j + 1 == n {
            cin.write_all(format!("DRAIN {gen}\n").as_bytes()).unwrap_or_else(|_| die("drain write"));
        }
    };
    if open_times.is_none() {
        while nxt < depth.min(n) {
            enqueue(nxt, &mut cin, &mut rec, now());
            nxt += 1;
        }
    }
    let mut stall_ns: u64 = 0;
    let deadline = cfg.opt("timeout_s").and_then(|x| x.parse::<u64>().ok()).unwrap_or(300) * 1_000_000_000;
    let mut last_progress = now();
    loop {
        if drained && done == n && current.is_none() {
            break;
        }
        let tn = now();
        if tn > deadline + open_times.as_ref().map_or(0, |v| v[v.len() - 1] + open_origin) || tn - last_progress > 20_000_000_000 {
            errors.push("timeout".into());
            break;
        }
        if let Some(ts) = &open_times {
            while nxt < n && open_origin + ts[nxt] <= tn {
                enqueue(nxt, &mut cin, &mut rec, tn);
                nxt += 1;
            }
        }
        // poll set: issuer stdout, then per conn: snd (in + out if pending), rcv (in + out if pending)
        let mut pfd = vec![PollFd { fd: cout.as_raw_fd(), events: POLLIN, revents: 0 }];
        let mut idx: Vec<(usize, bool)> = Vec::new();
        for (h, c) in conns.iter().enumerate() {
            if let Some(c) = c {
                if c.dead {
                    continue;
                }
                pfd.push(PollFd { fd: c.snd.as_raw_fd(), events: POLLIN | if c.out.is_empty() { 0 } else { POLLOUT }, revents: 0 });
                idx.push((h, true));
                let rd = c.delay_until.map_or(true, |d| Instant::now() >= d);
                pfd.push(PollFd { fd: c.rcv.as_raw_fd(), events: (if rd { POLLIN } else { 0 }) | if c.rout.is_empty() { 0 } else { POLLOUT }, revents: 0 });
                idx.push((h, false));
            }
        }
        let to = if let Some(ts) = &open_times {
            if nxt < n { (((open_origin + ts[nxt]).saturating_sub(now())) / 1_000_000).min(50) as i32 } else { 50 }
        } else {
            50
        };
        let to = if conns.iter().flatten().any(|c| c.delay_until.is_some()) { to.min(1) } else { to };
        let r = unsafe { poll(pfd.as_mut_ptr(), pfd.len() as u64, to) };
        if r < 0 {
            continue;
        }
        // issuer control
        if pfd[0].revents != 0 {
            let mut b = [0u8; 4096];
            loop {
                match cout.read(&mut b) {
                    Ok(0) => {
                        if !drained {
                            errors.push("issuer closed".into());
                            drained = true;
                        }
                        break;
                    }
                    Ok(k) => ibuf.extend_from_slice(&b[..k]),
                    Err(_) => break,
                }
            }
            while let Some(p) = ibuf.iter().position(|&x| x == b'\n') {
                let line: Vec<u8> = ibuf.drain(..=p).collect();
                let s = String::from_utf8_lossy(&line).trim().to_string();
                let v: Vec<&str> = s.split_whitespace().collect();
                match v.first().copied() {
                    Some("GRANT") => {
                        let j: usize = v[2].parse().unwrap();
                        if current.is_some() || rec[j][0] != 0 {
                            die("grant while busy or duplicate");
                        }
                        let c0 = thread_cpu_ns();
                        rec[j][0] = now().max(1);
                        last_progress = rec[j][0];
                        let turn = j % tab.l;
                        let start = j % live.len();
                        let mut owners = 0u64;
                        let mut by = 0u64;
                        let mut first = 0u64;
                        for k in 0..live.len() {
                            let h = live[(start + k) % live.len()];
                            let sh = &lists[turn][h];
                            if sh.is_empty() {
                                continue;
                            }
                            if fault == "pause_half" && j == 150 && k == live.len() / 2 {
                                std::thread::sleep(std::time::Duration::from_millis(50));
                            }
                            let mut fr = Vec::with_capacity(HDR + fx.common.len() + sh.len() * rec_len);
                            let ep = if fault == "stale_generation" && j == 150 { epoch + 1 } else { epoch };
                            build_frame(&mut fr, ep, j as u64, turn as u16, h as u16, sh, &fx, rec_len, &fault);
                            by += fr.len() as u64;
                            owners += 1;
                            let c = conns[h].as_mut().unwrap();
                            if first == 0 {
                                first = now().max(1);
                            }
                            // try an immediate write; remainder stays buffered
                            match c.snd.write(&fr) {
                                Ok(k) => {
                                    w_calls += 1;
                                    c.out.extend(&fr[k..]);
                                }
                                Err(_) => {
                                    w_calls += 1;
                                    c.out.extend(&fr);
                                }
                            }
                        }
                        rec[j][1] = first;
                        rec[j][6] = by;
                        rec[j][7] = owners;
                        pend_receipts[j] = owners as u16;
                        bytes_total += by;
                        frames += owners;
                        current = Some(j);
                        cpu_send += thread_cpu_ns() - c0;
                    }
                    Some("DRAINED") => drained = true,
                    _ => errors.push(format!("issuer: {s}")),
                }
            }
        }
        // sockets
        for (pi, &(h, is_snd)) in idx.iter().enumerate() {
            let rv = pfd[pi + 1].revents;
            if rv == 0 {
                continue;
            }
            let c = match conns[h].as_mut() {
                Some(c) => c,
                None => continue,
            };
            if is_snd {
                if rv & POLLOUT != 0 && !c.out.is_empty() {
                    let (a1, _) = c.out.as_slices();
                    match c.snd.write(a1) {
                        Ok(k) => {
                            w_calls += 1;
                            c.out.drain(..k);
                        }
                        Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {}
                        Err(_) => {
                            c.dead = true;
                            errors.push(format!("broken pipe {h}"));
                        }
                    }
                }
                if rv & POLLIN != 0 {
                    let mut b = [0u8; 4096];
                    if let Ok(k) = c.snd.read(&mut b) {
                        c.sin.extend_from_slice(&b[..k]);
                    }
                    while c.sin.len() >= 20 {
                        let fr: Vec<u8> = c.sin.drain(..20).collect();
                        if &fr[..4] != RMAGIC {
                            errors.push("receipt magic".into());
                            continue;
                        }
                        let p = u64::from_le_bytes(fr[4..12].try_into().unwrap()) as usize;
                        let o = u16::from_le_bytes([fr[12], fr[13]]) as usize;
                        let cnt = u16::from_le_bytes([fr[14], fr[15]]) as usize;
                        let ep = u32::from_le_bytes(fr[16..20].try_into().unwrap()) as u64;
                        if o != h || p >= n || ep != (epoch & 0xffff_ffff) || cnt != lists[p % tab.l][h].len() || pend_receipts[p] == 0 {
                            errors.push(format!("bad receipt parent {p} owner {o}"));
                            continue;
                        }
                        let t = now();
                        if rec[p][4] == 0 {
                            rec[p][4] = t;
                        }
                        pend_receipts[p] -= 1;
                        if pend_receipts[p] == 0 {
                            rec[p][5] = t;
                            done += 1;
                            last_progress = t;
                        }
                    }
                }
            } else {
                if rv & POLLIN != 0 {
                    let c1 = thread_cpu_ns();
                    let mut b = [0u8; 65536];
                    if fault == "kill_receiver" && h == live[0] && !killed_once && c.seen_parent.len() >= 100 {
                        killed_once = true;
                        // read part of a frame then close the owner end
                        let _ = c.rcv.read(&mut b[..17]);
                        c.dead = true;
                        let _ = c.rcv.shutdown(std::net::Shutdown::Both);
                        errors.push(format!("receiver {h} killed mid-frame"));
                        continue;
                    }
                    match c.rcv.read(&mut b) {
                        Ok(0) => {}
                        Ok(k) => {
                            r_calls += 1;
                            c.rin.extend_from_slice(&b[..k]);
                        }
                        Err(_) => {}
                    }
                    loop {
                        if c.rin.len() < 4 {
                            break;
                        }
                        let len = u32::from_le_bytes(c.rin[..4].try_into().unwrap()) as usize + 4;
                        if len > 4 + 65535 * 2 {
                            errors.push("frame too long".into());
                            c.rin.clear();
                            break;
                        }
                        if c.rin.len() < len {
                            break;
                        }
                        let fr: Vec<u8> = c.rin.drain(..len).collect();
                        match validate(&fr, h as u16, epoch, &tab, &fx, rec_len, &mut c.seen_parent) {
                            Ok((p, cnt)) => {
                                let mut r = Vec::with_capacity(20);
                                r.extend_from_slice(RMAGIC);
                                r.extend_from_slice(&p.to_le_bytes());
                                r.extend_from_slice(&(h as u16).to_le_bytes());
                                r.extend_from_slice(&cnt.to_le_bytes());
                                let ep = if fault == "stale_reply" && p == 150 { epoch + 1 } else { epoch };
                                r.extend_from_slice(&((ep & 0xffff_ffff) as u32).to_le_bytes());
                                c.rout.extend(&r);
                                if (fault == "delay25" || fault == "delay100") && h == live[0] && p == 150 {
                                    let ms = if fault == "delay25" { 25 } else { 100 };
                                    c.delay_until = Some(Instant::now() + std::time::Duration::from_millis(ms));
                                }
                            }
                            Err(e) => errors.push(format!("owner {h} rejected frame: {e}")),
                        }
                    }
                    cpu_recv += thread_cpu_ns() - c1;
                }
                if let Some(d) = c.delay_until {
                    if Instant::now() >= d {
                        c.delay_until = None;
                    }
                }
                if rv & POLLOUT != 0 && !c.rout.is_empty() {
                    let (a1, _) = c.rout.as_slices();
                    if let Ok(k) = c.rcv.write(a1) {
                        c.rout.drain(..k);
                    }
                }
            }
        }
        // the current parent's writes complete -> ACK
        if let Some(j) = current {
            let all = live.iter().all(|&h| conns[h].as_ref().map_or(true, |c| c.out.is_empty() || c.dead));
            if all {
                if conns.iter().flatten().any(|c| c.dead) {
                    errors.push(format!("parent {j} not fully written"));
                    break;
                }
                rec[j][2] = now();
                if fault == "drop_ack" && j == 150 {
                    current = None;
                    errors.push("ack dropped (fault)".into());
                    stall_ns = now();
                    continue;
                }
                cin.write_all(format!("ACK {gen} {j}\n").as_bytes()).unwrap_or_else(|_| die("ack write"));
                rec[j][3] = now();
                current = None;
                if open_times.is_none() && nxt < n {
                    enqueue(nxt, &mut cin, &mut rec, now());
                    nxt += 1;
                }
            }
        }
        let _ = stall_ns;
    }
    let cpu_total = thread_cpu_ns() - cpu_start;
    drop(cin);
    let _ = child.wait();
    let rows: Vec<String> = rec.iter().map(|r| format!("[{}]", r.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))).collect();
    let errs: Vec<String> = errors.iter().take(20).map(|e| format!("\"{}\"", e.replace('"', "'"))).collect();
    let body = format!(
        "{{\"n\":{n},\"done\":{done},\"errors\":[{}],\"error_count\":{},\"bytes_total\":{bytes_total},\"frames\":{frames},\"write_calls\":{w_calls},\"read_calls\":{r_calls},\"cpu_total_ns\":{cpu_total},\"cpu_send_ns\":{cpu_send},\"cpu_recv_ns\":{cpu_recv},\"wall_ns\":{},\"rows\":[{}]}}\n",
        errs.join(","),
        errors.len(),
        now(),
        rows.join(",")
    );
    fs::write(cfg.get("out"), body).unwrap_or_else(|_| die("out write"));
    if !errors.is_empty() {
        println!("ERR {}", errors[0]);
        std::process::exit(3);
    }
    println!("OK {done}");
}
