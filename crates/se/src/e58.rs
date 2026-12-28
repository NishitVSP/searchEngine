//! Served I0 and an untimed checker over private request/reply streams.
//! No documents, queries or candidate identifiers leave the measurement host.
use crate::{e31, e38, e42, e44, e48};
use anyhow::{ensure, Context, Result};
use serde::Deserialize;
use serde_json::{json, Value};
use std::io::{BufRead, BufReader};
use std::path::Path;

pub const MODEL_ID: &str = "7f75aef7eec26979";
const MODEL: &[u8] = include_bytes!("../../../runs/phase27c/models/I-full.txt");

pub fn bind(
    srv: &mut e38::Server,
    dir: &Path,
    model: &Path,
    champion: &Path,
    stamp: &Path,
    imp: e48::RouteImpl,
) -> Result<()> {
    ensure!(
        srv.engine == e38::Engine::U && srv.nranges == 64 && srv.reuse_ok,
        "I0 needs strict U and 64 ranges"
    );
    let now = std::time::Instant::now();
    let bytes = std::fs::read(model)?;
    ensure!(bytes == MODEL, "expected frozen E53 I-full");
    let forest = e48::Forest::parse(std::str::from_utf8(&bytes)?)?;
    ensure!(
        forest.features == 41 && forest.trees.len() == 48,
        "unexpected router schema"
    );
    e42::verify_manifest(&srv.ix, dir, champion, 64, false)?;
    e38::champions_bound_to_stamp(champion, stamp)?;
    let reader = e42::ListReader::open(dir, 64, "random".parse()?)?;
    ensure!(reader.advice_ok, "random advice rejected");
    srv.ix.e48 = Some(e48::Router {
        forest,
        reader,
        imp,
    });
    srv.generation.push_str(&format!("-i0-{MODEL_ID}"));
    srv.champion_verify_s = Some(now.elapsed().as_secs_f64());
    Ok(())
}

#[derive(Deserialize)]
struct Request {
    ord: usize,
    q: String,
    route: Vec<u32>,
    budget: u32,
}

#[derive(Deserialize)]
struct Wire {
    id: usize,
    gen: String,
    engine: String,
    domain: Vec<usize>,
    retained: Vec<(u64, u32, u32)>,
    certs: Vec<(usize, Option<u32>)>,
    proof_first: bool,
    proof_ok: bool,
    retried: bool,
    bypass: bool,
    fallback: u8,
    digest: String,
}

fn check(w: &Wire, r: &e31::Reply) -> Result<()> {
    ensure!(
        w.engine == "u" && w.proof_ok && r.proof_ok && !w.bypass && !r.bypass,
        "invalid proof"
    );
    ensure!(
        w.retried == r.retried && w.proof_first == r.proof_first && w.fallback == r.e48_fallback,
        "wrong proof metadata"
    );
    ensure!(
        w.domain == r.domain
            && w.certs == r.certs
            && w.retained == r.hits
            && w.digest == format!("{:016x}", r.digest),
        "wire and direct reference differ"
    );
    Ok(())
}

pub fn audit(srv: &e38::Server, requests: &Path, replies: &Path) -> Result<Value> {
    let lines = |p: &Path| -> Result<_> { Ok(BufReader::new(std::fs::File::open(p)?).lines()) };
    let mut reply = lines(replies)?;
    let (mut n, mut checked, mut prefix, mut tail, mut retries, mut fallback) =
        (0usize, 0usize, 0usize, 0usize, 0usize, 0usize);
    let mut contacts = [0usize; 2];
    let mut ranges = [0usize; 2];
    let mut strata = [[0usize; 3]; 4];
    let ix = &srv.ix;
    let rl = ix.meta.docs.div_ceil(64);
    for line in lines(requests)? {
        let req: Request = serde_json::from_str(&line?)?;
        let w: Wire = serde_json::from_str(&reply.next().context("missing reply")??)?;
        ensure!(
            w.id == n && req.ord == n && w.gen == srv.generation,
            "ordinal or generation mismatch at {n}"
        );
        let r = ix.e31_request(
            &req.q,
            e31::Arm::U,
            &req.route,
            req.budget,
            e31::Opts {
                m: 4,
                k: 160,
                nranges: 64,
            },
            true,
            None,
            false,
            &mut e31::Phases::default(),
        )?;
        check(&w, &r).with_context(|| format!("reply {n}"))?;
        let (exact, _) = ix.e17_exact(&req.q, 160, 64, &w.domain);
        let ceiling = w.certs.iter().filter_map(|(_, c)| *c).max().unwrap_or(0);
        let got = w
            .retained
            .iter()
            .map(|&(_, score, doc)| (score, doc))
            .filter(|x| x.0 > ceiling);
        let want = exact
            .iter()
            .map(|h| (h.score, h.doc))
            .filter(|x| x.0 > ceiling);
        ensure!(got.eq(want), "prefix mismatch at {n}");
        let docs: Vec<_> = w.retained.iter().map(|h| h.2).collect();
        ensure!(
            docs.iter()
                .all(|&d| d < ix.meta.docs && w.domain.contains(&((d / rl) as usize))),
            "hit outside domain"
        );
        let scores = ix.e44_complete(&req.q, &docs)?;
        ensure!(scores.len() == docs.len(), "short rescore");
        for (&(ext, sc, d), z) in w.retained.iter().zip(scores) {
            ensure!(
                u64::from(sc) == z && ext == ix.ext_id(d),
                "invalid point score or external id at {n}"
            );
            checked += 1;
            prefix += usize::from(sc > ceiling);
            tail += usize::from(!exact.iter().any(|h| h.doc == d));
        }
        retries += usize::from(w.retried);
        fallback += usize::from(w.fallback != 0);
        for (i, kind) in [e44::Kind::Probe, e44::Kind::Local].into_iter().enumerate() {
            let key = e44::threshold(kind, &r, n, 160).0;
            let need = e44::plan(&r, key, rl).0.len();
            contacts[i] += usize::from(need > 0);
            ranges[i] += need;
            if i == 0 {
                let row = &mut strata[n % 4];
                row[0] += 1;
                row[1] += usize::from(need > 0);
                row[2] += need;
            }
        }
        n += 1;
    }
    ensure!(
        reply.next().is_none() && n > 0,
        "extra replies or empty input"
    );
    Ok(
        json!({"requests":n,"hits":checked,"prefix":prefix,"outside_160":tail,"retries":retries,
        "fallback":fallback,"mismatches":0,"contacts":contacts,"ranges":ranges,"probe_strata":strata}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn validate_wire() {
        let r = e31::Reply {
            proof_ok: true,
            proof_first: true,
            hits: vec![(42, 3, 7)],
            domain: vec![0],
            ..Default::default()
        };
        let mut w = Wire {
            id: 0,
            gen: String::new(),
            engine: "u".into(),
            domain: vec![0],
            retained: r.hits.clone(),
            certs: vec![],
            proof_ok: true,
            proof_first: true,
            retried: false,
            bypass: false,
            fallback: 0,
            digest: "0000000000000000".into(),
        };
        assert!(check(&w, &r).is_ok());
        w.retained[0].1 += 1;
        assert!(check(&w, &r).is_err());
        w.retained = r.hits.clone();
        w.proof_ok = false;
        assert!(check(&w, &r).is_err());
    }
}
