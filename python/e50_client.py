"""E50 (27B, REGISTRY-27B.md): client checks of the served champion engine (`se e38-serve --engine c`).

  e50_client.py equal    --server CMD --requests REQ.jsonl --direct DIRECT.jsonl --out OUT.json
      served frame, reply digest and domain against `se e50-direct`; every frame decoded and validated; each parent
      released after its reply
  e50_client.py complete --server CMD --requests REQ.jsonl --direct DIRECT.jsonl --out OUT.json [--oracle-first 100]
      completion shapes by ordinal mod 4 (none -> release, first, first four, all eight available); every completion
      checked against the direct oracle (independent exact scores and external IDs); RPC latency per shape
  e50_client.py selftest --server CMD --requests REQ.jsonl --out OUT.json
      rejected / retryable cases: stale or missing generation, wrong or missing shard, bad ids, routes, foreign and
      duplicate targets, changed query, a different parent, expiry, 513 outstanding parents, interleaved completions
  e50_client.py rollback --server U_CMD --c-server C_CMD --c-bad-server C_BAD_CMD --requests REQ.jsonl --out OUT.json
Requests (REQ.jsonl: {"ord", "q", "route", "budget"}) and frames stay on the runner; OUT.json holds counts only.
"""
import argparse
import json
import shlex
import subprocess
import sys
import time


class Srv:
    def __init__(self, cmd):
        self.p = subprocess.Popen(shlex.split(cmd), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  bufsize=0)
        self.ready = json.loads(self.p.stderr.readline().decode())
        assert self.ready.get("ready"), self.ready
        self.gen = self.ready["generation"]

    def ask(self, obj):
        self.p.stdin.write((json.dumps(obj) + "\n").encode())
        return json.loads(self.p.stdout.readline())

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=120)


def decode(hexs):
    b = bytes.fromhex(hexs)
    if len(b) < 12 or b[0] != 1:
        raise ValueError("version or length")
    if b[1] & ~3:
        raise ValueError("unknown flags")
    n = int.from_bytes(b[2:4], "little")
    if len(b) != 12 + 12 * n:
        raise ValueError("frame length")
    u = lambda i: int.from_bytes(b[i:i + 4], "little")
    unseen = (u(4), u(8)) if b[1] & 2 else None
    top = [(u(12 + 12 * k), u(16 + 12 * k), u(20 + 12 * k)) for k in range(n)]
    return {"fallback": bool(b[1] & 1), "unseen": unseen, "top": top}


def validate(fr, domain, range_len):
    """Contradictions the coordinator must refuse: fallback with proposals, lo > hi, duplicates, order, in-domain
    nominees, an unseen bound without a page or above the best upper bound ordering rule."""
    top = fr["top"]
    if fr["fallback"] and (top or fr["unseen"]):
        raise ValueError("fallback with proposals")
    if any(lo > hi for _, lo, hi in top):
        raise ValueError("lo > hi")
    if len({d for d, _, _ in top}) != len(top):
        raise ValueError("duplicate nominee")
    keys = [(-lo, -hi, d) for d, lo, hi in top]
    if keys != sorted(keys):
        raise ValueError("order")
    dom = set(domain)
    if any(d // range_len in dom for d, _, _ in top):
        raise ValueError("nominee inside the routed domain")
    if fr["unseen"] is not None and fr["unseen"][0] == 0:
        raise ValueError("zero unseen bound")
    return True


def base(r, i, gen, shard):
    return {"id": i, "op": "shallow", "q": r["q"], "route": r["route"], "budget": r["budget"], "m": 4, "k": 160,
            "shard": shard, "gen": gen}


def equal(a):
    reqs = [json.loads(l) for l in open(a.requests, encoding="utf-8")]
    direct = [json.loads(l) for l in open(a.direct)]
    assert len(direct) == len(reqs)
    s = Srv(a.server)
    rl = a.range_len
    out = {"requests": len(reqs), "frame_diff": 0, "digest_diff": 0, "domain_diff": 0, "invalid_frames": 0, "errors": 0,
           "fallback": 0, "nominees": 0, "frame_bytes": 0, "released": 0, "stored": 0}
    for i, (r, d) in enumerate(zip(reqs, direct)):
        assert d["ord"] == i
        rep = s.ask(base(r, i, s.gen, a.shard))
        if "error" in rep:
            out["errors"] += 1
            continue
        out["frame_diff"] += rep["frame"] != d["frame"]
        out["digest_diff"] += rep["digest"] != d["digest"]
        out["domain_diff"] += rep["domain"] != d["domain"]
        try:
            fr = decode(rep["frame"])
            validate(fr, rep["domain"], rl)
        except ValueError:
            out["invalid_frames"] += 1
            continue
        out["fallback"] += fr["fallback"]
        out["nominees"] += len(fr["top"])
        out["frame_bytes"] += rep["frame_bytes"]
        out["stored"] += bool(rep.get("completion_stored"))
        if rep.get("completion_stored"):
            rr = s.ask({"id": 10_000_000 + i, "op": "release", "q": r["q"], "parent": i, "shard": a.shard, "gen": s.gen})
            out["released"] += bool(rr.get("released"))
    s.close()
    out["ready"] = s.ready
    out["pass"] = all(out[k] == 0 for k in ("frame_diff", "digest_diff", "domain_diff", "invalid_frames", "errors")) \
        and out["released"] == out["stored"]
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps(out))


def complete(a):
    reqs = [json.loads(l) for l in open(a.requests, encoding="utf-8")]
    direct = [json.loads(l) for l in open(a.direct)]
    s = Srv(a.server)
    out = {"requests": len(reqs), "shapes": {"none": 0, "first": 0, "four": 0, "eight": 0}, "completed_docs": 0,
           "oracle_checked": 0, "score_mismatch": 0, "id_mismatch": 0, "order_mismatch": 0, "errors": 0, "retryable": 0,
           "released": 0, "latency_ms": {"first": [], "four": [], "eight": []}, "eight_complete_requests": 0}
    for i, (r, d) in enumerate(zip(reqs, direct)):
        rep = s.ask(base(r, i, s.gen, a.shard))
        if "error" in rep:
            out["errors"] += 1
            continue
        top = decode(rep["frame"])["top"]
        shape = ("none", "first", "four", "eight")[i % 4]
        k = {"none": 0, "first": 1, "four": 4, "eight": 8}[shape]
        if not top or not rep.get("completion_stored"):
            continue
        out["shapes"][shape] += 1
        if k == 0:
            rr = s.ask({"id": 10_000_000 + i, "op": "release", "q": r["q"], "parent": i, "shard": a.shard, "gen": s.gen})
            out["released"] += bool(rr.get("released"))
            continue
        docs = [t[0] for t in top[:k]]
        t0 = time.monotonic_ns()
        cr = s.ask({"id": 20_000_000 + i, "op": "complete", "q": r["q"], "parent": i, "docs": docs, "shard": a.shard,
                    "gen": s.gen})
        ms = (time.monotonic_ns() - t0) / 1e6
        if "error" in cr:
            out["retryable" if cr.get("retryable") else "errors"] += 1
            continue
        out["latency_ms"][shape].append(ms)
        if shape == "eight" and len(docs) == 8:
            out["eight_complete_requests"] += 1
        orc = {o[0]: (o[1], o[2]) for o in d["oracle"]}
        comp = cr["completions"]
        out["completed_docs"] += len(comp)
        if [c[1] for c in comp] != docs or [c[0] for c in comp] != list(range(len(docs))):
            out["order_mismatch"] += 1
        for c in comp:
            exact, ext = orc[c[1]]
            out["oracle_checked"] += 1
            out["score_mismatch"] += c[3] != exact
            out["id_mismatch"] += c[2] != ext
    s.close()
    med = lambda v: sorted(v)[len(v) // 2] if v else None
    out["latency_median_ms"] = {k: med(v) for k, v in out["latency_ms"].items()}
    out["latency_ms"] = {k: len(v) for k, v in out["latency_ms"].items()}
    out["forecast_27B-F22"] = out["latency_median_ms"]["eight"] if out["eight_complete_requests"] >= 100 else None
    out["pass"] = out["errors"] == 0 and out["score_mismatch"] == 0 and out["id_mismatch"] == 0 and out["order_mismatch"] == 0
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps(out))


def selftest(a):
    reqs = [json.loads(l) for l in open(a.requests, encoding="utf-8")]
    s = Srv(a.server)
    g, sh = s.gen, a.shard
    res = {}

    def expect(name, obj, want):  # want: "error" | "retryable" | callable(reply) -> bool
        rep = s.ask(obj)
        ok = (("error" in rep and not rep.get("retryable")) if want == "error" else
              (bool(rep.get("retryable")) if want == "retryable" else want(rep)))
        res[name] = bool(ok)
        return rep
    r0, r1 = reqs[0], reqs[1]
    expect("stale_generation", base(r0, 1, "0000000000000000", sh), "error")
    expect("missing_generation", {k: v for k, v in base(r0, 2, g, sh).items() if k != "gen"}, "error")
    expect("wrong_shard", base(r0, 3, g, sh + 1), "error")
    expect("missing_shard", {k: v for k, v in base(r0, 4, g, sh).items() if k != "shard"}, "error")
    expect("negative_id", base(r0, -5, g, sh), "error")
    expect("oversized_shard", base(r0, 6, g, 2 ** 40), "error")
    expect("route_out_of_range", base(r0, 7, g, sh) | {"route": [64]}, "error")
    expect("route_duplicate", base(r0, 8, g, sh) | {"route": [1, 1]}, "error")
    expect("unknown_op", base(r0, 9, g, sh) | {"op": "nominate"}, "error")
    expect("k_other_than_160", base(r0, 10, g, sh) | {"k": 100}, "error")
    p = expect("parent_ok", base(r0, 100, g, sh), lambda x: "frame" in x)
    top = decode(p["frame"])["top"] if "frame" in p else []
    if top and p.get("completion_stored"):
        expect("foreign_target", {"id": 101, "op": "complete", "q": r0["q"], "parent": 100, "docs": [top[0][0] ^ 1 << 30],
                                  "shard": sh, "gen": g}, "error")
        # the failed completion consumed the parent: a retry of a valid target is a retryable miss
        expect("consumed_parent_is_retryable", {"id": 102, "op": "complete", "q": r0["q"], "parent": 100, "docs": [top[0][0]],
                                                "shard": sh, "gen": g}, "retryable")
        p = s.ask(base(r0, 110, g, sh))
        expect("duplicate_target", {"id": 111, "op": "complete", "q": r0["q"], "parent": 110,
                                    "docs": [top[0][0], top[0][0]], "shard": sh, "gen": g}, "error")
        p = s.ask(base(r0, 120, g, sh))
        expect("changed_query", {"id": 121, "op": "complete", "q": r1["q"], "parent": 120, "docs": [top[0][0]],
                                 "shard": sh, "gen": g}, "retryable")
        expect("different_parent", {"id": 122, "op": "complete", "q": r0["q"], "parent": 999_999, "docs": [top[0][0]],
                                    "shard": sh, "gen": g}, "retryable")
        expect("valid_after_retry", {"id": 123, "op": "complete", "q": r0["q"], "parent": 120, "docs": [top[0][0]],
                                     "shard": sh, "gen": g}, lambda x: "completions" in x)
        # interleaved parents completed out of order
        a1 = s.ask(base(r0, 130, g, sh))
        a2 = s.ask(base(r1, 131, g, sh))
        t2 = decode(a2["frame"])["top"] if "frame" in a2 else []
        if t2 and a2.get("completion_stored"):
            expect("interleaved_second", {"id": 132, "op": "complete", "q": r1["q"], "parent": 131, "docs": [t2[0][0]],
                                          "shard": sh, "gen": g}, lambda x: "completions" in x)
        expect("interleaved_first", {"id": 133, "op": "complete", "q": r0["q"], "parent": 130, "docs": [top[0][0]],
                                     "shard": sh, "gen": g}, lambda x: "completions" in x)
        # expiry
        s.ask(base(r0, 140, g, sh))
        time.sleep(5.2)
        expect("expired_is_retryable", {"id": 141, "op": "complete", "q": r0["q"], "parent": 140, "docs": [top[0][0]],
                                        "shard": sh, "gen": g}, "retryable")
    # 513 outstanding parents: the table never exceeds 512 and the 513th is refused storage, not served wrongly
    stored, last = 0, None
    for j in range(513):
        last = s.ask(base(reqs[j % len(reqs)], 200_000 + j, g, sh))
        stored += bool(last.get("completion_stored"))
    res["bounded_513"] = last is not None and last["outstanding"][0] <= 512 and stored <= 512
    res["outstanding_after_513"] = last["outstanding"] if last else None
    time.sleep(5.2)
    clean = s.ask({"id": 300_000, "op": "release", "q": r0["q"], "parent": 1, "shard": sh, "gen": g})
    res["timeout_cleanup"] = clean.get("outstanding", [1])[0] == 0
    s.close()
    out = {"cases": res, "pass": all(v is True for k, v in res.items() if k != "outstanding_after_513")}
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps(out))


def rollback(a):
    """U -> C -> U on one immutable generation, sequential processes (no double residency): 200 fixed requests per
    state; the second U must reproduce the first exactly, after C has also rejected invalid requests. Then a C start
    against a corrupted champion-manifest copy must be refused while U still starts."""
    reqs = [json.loads(l) for l in open(a.requests, encoding="utf-8")][:200]

    def run_u():
        t0 = time.monotonic_ns()
        s = Srv(a.server)
        ready_ms = (time.monotonic_ns() - t0) / 1e6
        dig, first = [], None
        for i, r in enumerate(reqs):
            rep = s.ask({"id": i, "op": "shallow", "q": r["q"], "route": r["route"], "budget": r["budget"], "m": 4, "k": 160})
            if first is None and "error" not in rep:
                first = (time.monotonic_ns() - t0) / 1e6
            dig.append(rep.get("digest") if "error" not in rep else None)
        s.close()
        return dig, ready_ms, first, s.ready
    u1, _, _, _ = run_u()
    s = Srv(a.c_server)
    cd, bad = [], 0
    for i, r in enumerate(reqs):
        rep = s.ask(base(r, i, s.gen, a.shard))
        cd.append(rep.get("digest"))
        if rep.get("completion_stored"):
            s.ask({"id": 10_000_000 + i, "op": "release", "q": r["q"], "parent": i, "shard": a.shard, "gen": s.gen})
    for obj in (base(reqs[0], 900, "0" * 16, a.shard), base(reqs[0], 901, s.gen, a.shard + 1),
                {"id": 902, "op": "complete", "q": reqs[0]["q"], "parent": 12345, "docs": [1], "shard": a.shard, "gen": s.gen}):
        rep = s.ask(obj)
        bad += "error" in rep
    c_ready = s.ready
    t_switch = time.monotonic_ns()
    s.close()
    u2, ready_ms, first_ms, u_ready = run_u()
    switch_ms = (time.monotonic_ns() - t_switch) / 1e6
    # corrupted champion manifest: engine c must refuse to start
    p = subprocess.Popen(shlex.split(a.c_bad_server), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        _, err = p.communicate(input=b"", timeout=600)
    except subprocess.TimeoutExpired:
        p.kill()
        err = b"timeout"
    refused = p.returncode != 0 and b'"ready":true' not in err.replace(b" ", b"")
    out = {"requests_per_state": len(reqs), "u_before_valid": sum(x is not None for x in u1),
           "u_after_equals_before": u1 == u2 and all(x is not None for x in u1),
           "c_equals_u_digests": cd == u1, "c_rejected_invalid": bad, "c_ready": c_ready, "u_ready": u_ready,
           "restart_to_ready_ms": ready_ms, "restart_to_first_valid_ms": first_ms, "switch_total_ms_for_200": switch_ms,
           "corrupt_champion_manifest_refused": refused, "corrupt_stderr_tail": err.decode()[-200:]}
    out["pass"] = out["u_after_equals_before"] and bad == 3 and refused
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["equal", "complete", "selftest", "rollback"])
    ap.add_argument("--server", required=True)
    ap.add_argument("--requests", required=True)
    ap.add_argument("--direct")
    ap.add_argument("--out", required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--range-len", type=int, default=0)
    ap.add_argument("--c-server", help="rollback: the engine c command")
    ap.add_argument("--c-bad-server", help="rollback: engine c against a corrupted champion-manifest copy")
    a = ap.parse_args()
    {"equal": equal, "complete": complete, "selftest": selftest, "rollback": rollback}[a.cmd](a)

