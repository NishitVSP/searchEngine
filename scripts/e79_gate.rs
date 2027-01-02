// Round 29 E79 (REGISTRY-29.md): reference stream CLI around the shared grant clock crates/se/src/ack_gate.rs.
//   rustc --edition 2021 -O scripts/e79_gate.rs -o e79_gate
//   e79_gate stream   stdin: "POLICY S B OFFSET N L", then N eligible ns, then L pairs "o h"; stdout: N lines "r w a v"
//   Errors print "ERR <kind>" and exit 3 (fail closed).
#[path = "../crates/se/src/ack_gate.rs"]
#[allow(dead_code)]
mod ack_gate;

use ack_gate::{replay, Policy};
use std::io::{self, Read, Write};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    if a.get(1).map(|s| s.as_str()) != Some("stream") {
        eprintln!("usage: e79_gate stream < input");
        std::process::exit(2);
    }
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_whitespace();
    let fail = |m: &str| -> ! {
        println!("ERR {m}");
        std::process::exit(3);
    };
    let pol = Policy::parse(it.next().unwrap_or("")).unwrap_or_else(|| fail("policy"));
    let mut num = || -> u64 { it.next().and_then(|x| x.parse().ok()).unwrap_or_else(|| fail("number")) };
    let (gap, tol, off, n, l) = (num(), num(), num() as usize, num() as usize, num() as usize);
    let e: Vec<u64> = (0..n).map(|_| num()).collect();
    let p: Vec<(u64, u64)> = (0..l).map(|_| (num(), num())).collect();
    match replay(pol, gap, tol, &e, &p, off) {
        Ok(rows) => {
            let out = io::stdout();
            let mut w = io::BufWriter::new(out.lock());
            for r in rows {
                writeln!(w, "{} {} {} {}", r[0], r[1], r[2], r[3]).unwrap();
            }
        }
        Err(err) => fail(&err.to_string()),
    }
}
