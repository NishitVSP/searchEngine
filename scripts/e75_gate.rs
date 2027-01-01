// 28J E75 (REGISTRY-28J.md): command-line driver around the shared gate core crates/se/src/admission.rs.
// Standalone: rustc --edition 2021 -O scripts/e75_gate.rs -o e75_gate
//   e75_gate cases                         stdin lines "P G D n e1 .. en" -> stdout grant lines (test suite)
//   e75_gate stream P G D SVC HOP IN OUT   u64 LE arrivals (ns) -> u64 LE grants; P != F goes through the issuer first
//   e75_gate bench N RUNS                  decision microbenchmark (prints one JSON line)
#[path = "../crates/se/src/admission.rs"]
#[allow(dead_code)]
mod admission;

use admission::{issuer, schedule, Gate, Policy};
use std::env;
use std::fs;
use std::io::{self, BufRead, Write};
use std::time::Instant;

fn policy(s: &str) -> Policy {
    match s {
        "O" => Policy::Immediate,
        _ => Policy::parse(s).expect("policy"),
    }
}

fn main() {
    let a: Vec<String> = env::args().collect();
    match a[1].as_str() {
        "cases" => {
            let stdin = io::stdin();
            let mut out = io::BufWriter::new(io::stdout());
            for line in stdin.lock().lines() {
                let line = line.expect("line");
                let v: Vec<&str> = line.split_whitespace().collect();
                let (g, d, n): (u64, u64, usize) = (v[1].parse().unwrap(), v[2].parse().unwrap(), v[3].parse().unwrap());
                let e: Vec<u64> = v[4..4 + n].iter().map(|x| x.parse().unwrap()).collect();
                let u = schedule(policy(v[0]), g, d, &e).expect("schedule");
                let s: Vec<String> = u.iter().map(|x| x.to_string()).collect();
                writeln!(out, "{}", s.join(" ")).unwrap();
            }
        }
        "stream" => {
            let p = a[2].as_str();
            let (g, d, svc, hop): (u64, u64, u64, u64) = (a[3].parse().unwrap(), a[4].parse().unwrap(), a[5].parse().unwrap(), a[6].parse().unwrap());
            let buf = fs::read(&a[7]).expect("read");
            let arr: Vec<u64> = buf.chunks_exact(8).map(|c| u64::from_le_bytes(c.try_into().unwrap())).collect();
            let elig = if p == "F" { arr } else { issuer(&arr, svc, hop).expect("issuer") };
            let u = schedule(policy(p), g, d, &elig).expect("schedule");
            let mut out = Vec::with_capacity(8 * u.len());
            for x in &u {
                out.extend_from_slice(&x.to_le_bytes());
            }
            fs::write(&a[8], out).expect("write");
        }
        "bench" => {
            let n: usize = a[2].parse().unwrap();
            let runs: usize = a[3].parse().unwrap();
            // deterministic bursty arrivals (ns): xorshift gaps, one in eight simultaneous
            let mut x: u64 = 0x2545f4914f6cdd1d;
            let mut t: u64 = 0;
            let arr: Vec<u64> = (0..n)
                .map(|_| {
                    x ^= x << 13;
                    x ^= x >> 7;
                    x ^= x << 17;
                    if x % 8 != 0 {
                        t += x % 40_000_000;
                    }
                    t
                })
                .collect();
            let mut raw = Vec::new();
            let mut empty = Vec::new();
            let mut sum: u64 = 0;
            for _ in 0..runs {
                let t0 = Instant::now();
                let mut g = Gate::new(Policy::TwoGap, 28_000_000, 1_000_000).unwrap();
                for &e in &arr {
                    let u = g.earliest(e).unwrap();
                    g.commit(e, u).unwrap();
                    sum = sum.wrapping_add(u);
                }
                raw.push(t0.elapsed().as_nanos() as f64 / n as f64);
                let t1 = Instant::now();
                for &e in &arr {
                    sum = sum.wrapping_add(std::hint::black_box(e));
                }
                empty.push(t1.elapsed().as_nanos() as f64 / n as f64);
            }
            let f = |v: &Vec<f64>| v.iter().map(|x| format!("{:.4}", x)).collect::<Vec<_>>().join(",");
            println!("{{\"n\":{},\"runs\":{},\"raw_ns\":[{}],\"empty_ns\":[{}],\"checksum\":{}}}", n, runs, f(&raw), f(&empty), sum);
        }
        _ => {
            eprintln!("usage: e75_gate cases | stream | bench");
            std::process::exit(2);
        }
    }
    io::stdout().flush().unwrap();
}
