"""28L E78 (REGISTRY-28L.md): does the real S issuer supply the dispatch times the E76 simulation assumed?

The E76 replay releases parent j at u_j = max(e_j, u_(j-1) + S): history advances at the previous IDEAL release.
The live issuer (scripts/e77_dispatch.rs, unchanged) writes GRANT, the client dispatches the shallow wave and ACKs,
and the gate commits at the ACK receipt, so a backlogged issuer pays o = write - earliest and h = ack - write on
every interval: ack_j - ack_(j-1) = S + o_j + h_j. This module measures (o, h) against two real `se e38-serve`
shards on the generated E77 fixture (laptop timings, not 953-shard hardware) and replays them through the frozen
E73/E76 coupled kernel at the three 28J rows. Nothing in 28J is modified.

  e78_ack.py j27                                   interval certificate for J27 from the saved pooled order statistics
  e78_ack.py live SE FX ISSUER ROW SEED PRIV       one isolated capture: open-loop S and F, then the backlogged S loop
  e78_ack.py busy PRIV OUT                         validate every capture, export sanitized busy (o, h) pairs, aggregates
  e78_ack.py screen BIN ROW OUT                    80 cells x {ack, write} + ideal S, sensitivities, parity
  e78_ack.py band BIN ROW OUT                      full 4,100-cell ACK band (stops at the first failing cell)
  e78_ack.py summary                               runs/phase28l/summary.json and forecast scoring
"""
import gzip
import hashlib
import json
import math
import os
import selectors
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

OUT = Path(os.environ.get("E78_OUT") or ROOT / "runs/phase28l")
NS = 10**9
SEEDS = (78101, 78102, 78103)
WARM, TIMED = 100, 2000
DEPTH = 32                                   # backlogged loop: initial queue, then one ENQUEUE per GRANT
ROWS = {  # name: (q, H, G, scenario, upper-tick miss rate)
    "D32_50": (50, 46, 8, "D32", 61.0),
    "A1_50": (50, 46, 8, "A1", 61.0),
    "D32_70": (70, 52, 9, "D32", 85.0),
}
ORDER = ("D32_50", "A1_50", "D32_70")
BAND28J = {"D32_50": "e76-band-d32_50-46-8-S", "A1_50": "e76-band-a1_50-46-8-S", "D32_70": "e76-band-d32_above50-70-52-9-D32-S"}
ROWKEY = {"D32_50": "50 46+8 D32", "A1_50": "50 46+8 A1", "D32_70": "70 52+9 D32"}


def plan(row):
    q, H, G, scn, lam = ROWS[row]
    p = json.loads((ROOT / "runs/phase28j/e75-plans.json").read_text())[f"{H} {scn}"]
    return p["pair_ns"], p["adjacent_ns"], -(-p["pair_ns"] // 2)


def nr(x, p):
    """Nearest rank, one-based rank ceil(n p) (the e77_live.pct rule)."""
    s = sorted(x)
    return s[max(0, math.ceil(len(s) * p) - 1)] if s else None


# ----------------------------------------------------------------------------- 1.2 J27 interval certificate
def removal_bounds(X, m, k):
    """For sorted X (len n) and ANY removal of m entries leaving sorted Y: X[k] <= Y[k] <= X[k+m] (one-based)."""
    return X[k - 1], X[k + m - 1]


def j27(out=None):
    live = json.loads((ROOT / "runs/phase28j/e77-live.json").read_text())
    reg = next(f for f in json.loads((ROOT / "docs/registry-28j.json").read_text())["forecasts"] if f["id"] == "J27")
    t = live["t_overshoot_ms"]
    per = {sd: live["seeds"][sd]["T"] for sd in live["seeds"]}
    n_seed = {sd: v["overshoot_ms"]["n"] for sd, v in per.items()}
    granted = {sd: v["granted"] for sd, v in per.items()}
    miss = {sd: v["missing"] for sd, v in per.items()}
    warm, parents = live["warm"], live["parents"]
    n, m = t["n"], warm * len(per)
    nt = n - m
    k = math.ceil(.99 * nt)
    rank = {"p50": math.ceil(.5 * n), "p95": math.ceil(.95 * n), "p99": math.ceil(.99 * n), "max": n}
    pre = {"pooled_n": n == 6300, "per_seed_n": all(v == warm + parents for v in n_seed.values()), "granted": all(v == warm + parents for v in granted.values()),
           "missing_zero": all(v == 0 for v in miss.values()), "seeds": len(per) == 3, "removed_exactly_warmups": m == 300 and nt == 6000,
           "pct_rule_nearest_rank": True}
    lo_rank, hi_rank = k, k + m                         # X[5940] <= Y[5940] <= X[6240]
    lo = t["p50"] if lo_rank >= rank["p50"] else None   # X[3150] <= X[5940]
    hi = t["max"]                                       # X[6240] <= X[6300]
    res = {"registered": {"id": "J27", "path": reg["path"], "def": reg["def"], "lo": reg["lo"], "hi": reg["hi"]},
           "saved_pooled": t, "ranks_in_pooled": rank, "timed_n": nt, "removed": m, "timed_p99_rank": k, "enclosing_pooled_ranks": [lo_rank, hi_rank],
           "preconditions": pre, "interval_ms": [lo, hi], "argument": "X[3150] <= X[5940] <= Y[5940] <= X[6240] <= X[6300]",
           "classification": "held (interval-certified)" if all(pre.values()) and lo is not None and reg["lo"] <= lo and hi <= reg["hi"] else "unrecoverable",
           "exact_timed_value": None, "note": "2.446959 ms is the pooled p99 over 6,300 grants including 300 warm-ups; the timed-only p99 was never retained"}
    if out:
        Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("interval_ms", "classification", "preconditions")}))
    return res


# ----------------------------------------------------------------------------- 2.1 live capture
def stream78(seed, rate, n):
    import queue25a as QA
    m = QA.common_parents(seed, max(100.0, rate + 1))     # prefix-identical to any smaller max_rate (queue25a.check_common)
    arr = list(QA.at_rate(m, rate, 1000))[:n]
    if len(arr) < n:
        raise ValueError("stream too short")
    return [t for t, _ in arr], [i for _, i in arr]


def hello(issuer, stats_path, gen, G, d):
    iss = subprocess.Popen([issuer, "serve", str(stats_path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    iss.stdin.write(f"HELLO 1 {gen} S {G} {d} 4096\n".encode())
    line = b""
    while not line.endswith(b"\n"):
        line += iss.stdout.read(1)
    if line.split() != [b"READY", b"1", str(gen).encode()]:
        raise RuntimeError(f"issuer not ready: {line!r}")
    return iss


def run_backlog(procs, issuer, scratch, ix, pool, gens, G, d, gen, n=None, depth=DEPTH, timeout_s=120):
    """Continuously backlogged S: 32 tickets up front, one more ENQUEUE on every GRANT (after its ACK) until n; no sleeps."""
    import e77_live as L
    n = WARM + TIMED if n is None else n
    sel = selectors.DefaultSelector()
    rd = [L.Lines(p.stdout) for p in procs]
    for k, p in enumerate(procs):
        sel.register(p.stdout, selectors.EVENT_READ, ("srv", k))
    sp = Path(scratch) / f"bl-{os.getpid()}-{time.time_ns()}.json"
    iss = hello(issuer, sp, gen, G, d)
    ird = L.Lines(iss.stdout)
    sel.register(iss.stdout, selectors.EVENT_READ, ("iss", 0))
    rec = [{"t_enq": None, "t_grant": None, "t_disp": None, "t_ack": None, "t_done": None, "replies": {}, "dups": 0, "bad": 0} for _ in range(n)]
    errors, nxt, done_n, bad_n, drained = [], 0, 0, 0, False

    def enqueue():
        nonlocal nxt
        rec[nxt]["t_enq"] = time.monotonic_ns()
        iss.stdin.write(f"ENQUEUE {gen} {nxt}\n".encode())
        nxt += 1
        if nxt == n:
            iss.stdin.write(f"DRAIN {gen}\n".encode())

    for _ in range(min(depth, n)):
        enqueue()
    deadline = time.monotonic_ns() + timeout_s * NS
    while not (drained and done_n + bad_n >= n):
        if time.monotonic_ns() > deadline:
            errors.append("timeout")
            break
        for key, _ in sel.select(timeout=.05):
            kind, k = key.data
            if kind == "iss":
                lines, eof = ird.read()
                for ln in lines:
                    v = ln.split()
                    if v[0] == "GRANT":
                        j = int(v[2])
                        if rec[j]["t_grant"] is not None:
                            errors.append(f"duplicate grant {j}")
                            continue
                        rec[j]["t_grant"] = time.monotonic_ns()
                        rec[j]["t_disp"] = time.monotonic_ns()
                        for s, p in enumerate(procs):
                            p.stdin.write((json.dumps(dict(pool[ix[j]], id=j, gen=gens[s]), separators=(",", ":")) + "\n").encode())
                        iss.stdin.write(f"ACK {gen} {j}\n".encode())
                        rec[j]["t_ack"] = time.monotonic_ns()
                        if nxt < n:
                            enqueue()
                    elif v[0] == "DRAINED":
                        drained = True
                    else:
                        errors.append("issuer: " + ln)
                if eof:
                    sel.unregister(iss.stdout)
                    if not drained:
                        errors.append("issuer closed before DRAINED")
                        drained = True
            else:
                lines, eof = rd[k].read()
                t = time.monotonic_ns()
                for ln in lines:
                    v, dg = L.norm(ln)
                    j = v.get("id")
                    if not isinstance(j, int) or not 0 <= j < n:
                        errors.append("reply without a valid id")
                        continue
                    r = rec[j]
                    if k in r["replies"]:
                        r["dups"] += 1
                        continue
                    ok = "error" not in v and v.get("proof_ok") is True and v.get("gen") == gens[k]
                    r["replies"][k] = dg if ok else None
                    if not ok:
                        bad_n += r["bad"] == 0
                        r["bad"] += 1
                    if len(r["replies"]) == 2 and r["t_done"] is None and all(x is not None for x in r["replies"].values()):
                        r["t_done"] = t
                        done_n += 1
                if eof:
                    sel.unregister(procs[k].stdout)
                    errors.append(f"shard {k} closed")
    try:
        iss.stdin.close()
    except OSError:
        pass
    try:
        iss.wait(timeout=10)
    except subprocess.TimeoutExpired:
        iss.kill()
        iss.wait()
    st = json.loads(sp.read_text()) if sp.exists() else None
    sp.unlink(missing_ok=True)
    sel.close()
    for r in rd:
        os.set_blocking(r.f.fileno(), True)
    return rec, st, errors


def client_deltas(rec, warm, keys):
    out = {}
    for name, (a, b) in keys.items():
        x = [(r[b] - r[a]) / 1e6 for r in rec[warm:] if r.get(a) is not None and r.get(b) is not None]
        out[name] = {"n": len(x), "mean": sum(x) / len(x) if x else None, "p50": nr(x, .5), "p99": nr(x, .99), "max": max(x) if x else None}
    return out


def live(se, fx, issuer, row, seed, priv):
    """One isolated process: fixes the plan, rate and a fresh generation for this capture, verifies them, and runs
    open-loop S and F (order alternates by seed) then the backlogged S loop. Raw vectors stay in PRIV."""
    import e77_live as L
    seed = int(seed)
    q, H, G_, scn, lam = ROWS[row]
    G, d, S = plan(row)
    L.PLAN = {"pair_ns": G, "adjacent_ns": d}
    L.RATE = lam
    si = SEEDS.index(seed)
    base_gen = 780000 + 1000 * ORDER.index(row) + 10 * si
    times, ix = stream78(seed, lam, WARM + TIMED)
    pool = L.requests()
    procs = L.servers(se, fx)
    res = {"row": row, "seed": seed, "rate": lam, "plan": {"pair_ns": G, "adjacent_ns": d, "S_ns": S}, "arms": {}}
    raw = {"row": row, "seed": seed, "S_ns": S}
    try:
        gens = L.gen_of(procs)
        arms = ("S", "F") if si % 2 == 0 else ("F", "S")
        res["arm_order"] = list(arms)
        digests = {}
        for k, arm in enumerate(arms):
            L.EPOCH = base_gen + k
            t0 = time.time()
            rec, st, err = L.run_arm(arm, procs, issuer, priv, times, ix, pool, gens)
            dg = [tuple(r["replies"].get(s) for s in (0, 1)) for r in rec]
            digests[arm] = dg
            g = {"completed": sum(r["t_done"] is not None for r in rec), "missing": sum(r["t_done"] is None for r in rec),
                 "bad_or_duplicate": sum(r["bad"] + r["dups"] for r in rec), "errors": err[:5], "error_count": len(err), "wall_s": time.time() - t0,
                 "cold_warm_timed": [1, WARM, TIMED], "generation": L.EPOCH}
            if arm == "S":
                g["returned_plan"] = {k2: st.get(k2) for k2 in ("policy", "pair_ns", "adjacent_ns")} if st else None
                g["plan_ok"] = bool(st and st["policy"] == "S" and st["pair_ns"] == G and st["adjacent_ns"] == d)
                g |= {"granted": st["granted"] if st else None, "accepted": st["accepted"] if st else None, "rejected": st["rejected"] if st else None,
                      "issuer_error": st["error"] if st else "no stats", "issuer_cpu_ticks": st["cpu_ticks"] if st else None}
                g["client"] = client_deltas(rec, WARM, {"enqueue_to_dispatch": ("t_enq", "t_disp"), "dispatch_to_done": ("t_disp", "t_done"),
                                                        "intended_to_dispatch": ("t_int", "t_disp"), "intended_to_done": ("t_int", "t_done")})
                raw["open_rows"] = st["rows"] if st else None
                raw["open_client"] = [[r["t_int"], r["t_enq"], r["t_grant"], r["t_disp"], r["t_done"]] for r in rec]
            res["arms"][arm] = g
            print(row, seed, arm, {k2: v for k2, v in g.items() if k2 not in ("client",)}, flush=True)
        eq = sum(a != b or None in a or None in b for a, b in zip(digests["F"], digests["S"]))
        res["open_equality"] = {"checked": len(digests["F"]), "unequal": eq}
        L.EPOCH = base_gen + 5
        t0 = time.time()
        rec, st, err = run_backlog(procs, issuer, priv, ix, pool, gens, G, d, L.EPOCH)
        dgb = [tuple(r["replies"].get(s) for s in (0, 1)) for r in rec]
        res["backlog"] = {"completed": sum(r["t_done"] is not None for r in rec), "missing": sum(r["t_done"] is None for r in rec),
                          "bad_or_duplicate": sum(r["bad"] + r["dups"] for r in rec), "errors": err[:5], "error_count": len(err), "wall_s": time.time() - t0,
                          "generation": L.EPOCH, "returned_plan": {k2: st.get(k2) for k2 in ("policy", "pair_ns", "adjacent_ns")} if st else None,
                          "plan_ok": bool(st and st["policy"] == "S" and st["pair_ns"] == G and st["adjacent_ns"] == d),
                          "granted": st["granted"] if st else None, "accepted": st["accepted"] if st else None, "rejected": st["rejected"] if st else None,
                          "issuer_error": st["error"] if st else "no stats", "issuer_cpu_ticks": st["cpu_ticks"] if st else None,
                          "unequal_vs_F": sum(a != b or None in a or None in b for a, b in zip(digests["F"], dgb)),
                          "client": client_deltas(rec, WARM, {"grant_to_ack_write": ("t_grant", "t_ack"), "dispatch_to_done": ("t_disp", "t_done"),
                                                               "enqueue_to_dispatch": ("t_enq", "t_disp")})}
        raw["busy_rows"] = st["rows"] if st else None
        print(row, seed, "backlog", {k2: v for k2, v in res["backlog"].items() if k2 != "client"}, flush=True)
    finally:
        for p in procs:
            try:
                p.stdin.close()
            except OSError:
                pass
        for p in procs:
            try:
                p.wait(timeout=20)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
    body = json.dumps(raw, separators=(",", ":")).encode()
    res["raw_sha256"] = hashlib.sha256(body).hexdigest()
    (Path(priv) / f"raw-{row}-{seed}.json").write_bytes(body)
    (Path(priv) / f"cap-{row}-{seed}.json").write_text(json.dumps(res, indent=1) + "\n", newline="\n")


# ----------------------------------------------------------------------------- 2.1.3-6 validation and the recurrence
def validate(rows, S, warm=None, n=None):
    """Per-record checks on the issuer clock. Returns (faults, timed o, timed h, backlogged flags, queued, last warm ACK)."""
    warm = WARM if warm is None else warm
    n = WARM + TIMED if n is None else n
    f = {"count": 0, "ordinals": 0, "order": 0, "recurrence": 0, "identity": 0}
    if rows is None or len(rows) != n:
        f["count"] = 1
        return f, [], [], [], [], None
    prev = None
    o, h, bl, qd = [], [], [], []
    for j, (ordn, q, e, w, a) in enumerate(rows):
        f["ordinals"] += ordn != j
        f["order"] += not (q <= e <= w <= a)
        exp = q if prev is None else max(q, prev + S)
        f["recurrence"] += e != exp
        b = prev is not None and e == prev + S
        if b:
            f["identity"] += (a - prev) != S + (w - e) + (a - w)
        if j >= warm:
            o.append(w - e)
            h.append(a - w)
            bl.append(b)
            qd.append(q)
        prev = a
    return f, o, h, bl, qd, rows[warm - 1][4]


def reconstruct(queued, o, h, S, prev_ack, boundary="ack"):
    """Independent checker: queued times + measured deltas + the frozen S -> every (earliest, write, ack)."""
    out, pa = [], prev_ack
    for q, ob, ah in zip(queued, o, h):
        e = q if pa is None else max(q, pa + S)
        w = e + ob
        a = w + ah
        out.append((e, w, a))
        pa = a if boundary == "ack" else w
    return out


def bstats(o, h):
    b = [(x + y) / 1e6 for x, y in zip(o, h)]
    run = cur = 0
    for x in b:
        cur = cur + 1 if x > 1.0 else 0
        run = max(run, cur)
    return {"n": len(b), "mean_ms": sum(b) / len(b), "p50_ms": nr(b, .5), "p95_ms": nr(b, .95), "p99_ms": nr(b, .99), "p999_ms": nr(b, .999),
            "max_ms": max(b), "longest_run_over_1ms": run, "o_mean_ms": sum(o) / len(o) / 1e6, "h_mean_ms": sum(h) / len(h) / 1e6,
            "o_p99_ms": nr([x / 1e6 for x in o], .99), "h_p99_ms": nr([x / 1e6 for x in h], .99)}


def busy(priv, out):
    priv = Path(priv)
    res, pairs, faults_all = {"rows": {}}, {}, 0
    for row in ORDER:
        q, H, G_, scn, lam = ROWS[row]
        G, d, S = plan(row)
        rr = {"S_ns": S, "rate": lam, "seeds": {}, "open": {}}
        seq = []
        for sd in SEEDS:
            cp, rp = priv / f"cap-{row}-{sd}.json", priv / f"raw-{row}-{sd}.json"
            if not cp.exists():
                rr["seeds"][sd] = {"status": "blocked: no capture"}
                continue
            cap = json.loads(cp.read_text())
            raw_b = rp.read_bytes()
            raw = json.loads(raw_b)
            ok_raw = hashlib.sha256(raw_b).hexdigest() == cap["raw_sha256"]
            ent = {"raw_sha256_ok": ok_raw}
            for kind, key in (("open", "open_rows"), ("busy", "busy_rows")):
                f, o, h, bl, qd, pa = validate(raw[key], S)
                rec = reconstruct(qd, o, h, S, pa)
                rows = raw[key] or []
                recon_bad = sum((e, w, a) != tuple(r[2:5]) for (e, w, a), r in zip(rec, rows[WARM:])) if len(rows) == WARM + TIMED else 1
                arm = cap["arms"]["S"] if kind == "open" else cap["backlog"]
                corr = {"missing": arm["missing"], "bad_or_duplicate": arm["bad_or_duplicate"], "errors": arm["error_count"], "rejected": arm["rejected"],
                        "issuer_error": arm["issuer_error"], "plan_ok": arm["plan_ok"], "granted": arm["granted"],
                        "unequal": cap["open_equality"]["unequal"] if kind == "open" else arm["unequal_vs_F"]}
                bad = sum(f.values()) + recon_bad + corr["missing"] + corr["bad_or_duplicate"] + corr["errors"] + (corr["rejected"] or 0) + corr["unequal"] \
                    + (corr["issuer_error"] is not None) + (not corr["plan_ok"]) + (corr["granted"] != WARM + TIMED) + (not ok_raw)
                x = {"faults": f, "reconstruct_mismatch": recon_bad, "correctness": corr, "valid": bad == 0, "backlogged": sum(bl), "timed": len(bl)}
                if o:
                    x |= bstats(o, h)
                if kind == "busy":
                    empty = len(bl) - sum(bl)
                    x["ineligible_empty_queue"] = empty
                    x["backlog_ok"] = empty <= .01 * TIMED
                    x["valid_timing_trace"] = x["valid"] and x["backlog_ok"]
                    x["util_upper"] = lam * (S / NS + x.get("mean_ms", 0) / 1e3) if o else None
                    x["cpu_fraction"] = cap["backlog"]["issuer_cpu_ticks"] / 100 / cap["backlog"]["wall_s"] if cap["backlog"]["issuer_cpu_ticks"] is not None else None
                    x["client"] = cap["backlog"]["client"]
                    if x["valid_timing_trace"]:
                        seq += list(zip(o, h))
                        pairs.setdefault(row, {})[sd] = [[a, b] for a, b in zip(o, h)]
                else:
                    x["client"] = cap["arms"]["S"]["client"]
                    x["cpu_fraction"] = cap["arms"]["S"]["issuer_cpu_ticks"] / 100 / cap["arms"]["S"]["wall_s"] if cap["arms"]["S"]["issuer_cpu_ticks"] is not None else None
                faults_all += not x["valid"]
                ent[kind] = x
            rr["seeds"][sd] = ent
        valid = [rr["seeds"][sd]["busy"] for sd in SEEDS if "busy" in rr["seeds"].get(sd, {}) and rr["seeds"][sd]["busy"]["valid_timing_trace"]]
        rr["valid_busy_captures"] = len(valid)
        rr["blocked"] = len(valid) < len(SEEDS)
        rr["worst_mean_ms"] = max(v["mean_ms"] for v in valid) if valid else None
        rr["util_upper_max"] = max(v["util_upper"] for v in valid) if valid else None
        rr["row_rejected_util"] = any(v["util_upper"] >= 1 for v in valid)
        if seq:
            rr["combined"] = bstats([a for a, _ in seq], [b for _, b in seq])
            rr["combined_mean_ns"] = sum(a + b for a, b in seq) / len(seq)
        res["rows"][row] = rr
        print(row, "valid", len(valid), "worst mean ms", rr["worst_mean_ms"], "util", rr["util_upper_max"], flush=True)
    res["invalid_captures"] = faults_all
    body = json.dumps({"note": "issuer-clock (o, h) pairs in ns per timed backlogged ticket, chronological; synthetic fixture, laptop; "
                               "no ids, epochs, messages or paths", "pairs": pairs}, separators=(",", ":"))
    with gzip.open(OUT / "e78-busy-deltas.json.gz", "wt", encoding="utf-8") as g:
        g.write(body)
    res["deltas_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")


def load_pairs(row, single=None):
    with gzip.open(OUT / "e78-busy-deltas.json.gz", "rt", encoding="utf-8") as g:
        p = json.loads(g.read())["pairs"][row]
    if single is not None:
        return [tuple(x) for x in p[str(single)]]
    return [tuple(x) for sd in SEEDS for x in p[str(sd)]]


# ----------------------------------------------------------------------------- 2.2 replay
def ack_schedule(elig, S, pairs, offset):
    """Integer ns. elig already includes the unchanged upstream issuer; history advances at ACK."""
    write, ack, prev = [], [], None
    L = len(pairs)
    for j, e in enumerate(elig):
        ob, ah = pairs[(offset + j) % L] if L else (0, 0)
        earliest = e if prev is None else max(e, prev + S)
        w = earliest + ob
        a = w + ah
        write.append(w)
        ack.append(a)
        prev = a
    return write, ack


def release_for(times, row, boundary, pairs, offset, svc=None):
    import e75_gate as EG
    G, d, S = plan(row)
    a = [EG.to_ns(t) for t in times]
    elig = EG.issuer(a, EG.ISSUER_NS if svc is None else svc, EG.HOP_NS)
    if boundary == "ideal":
        u = EG.release("S", G, d, elig)
    else:
        w, k = ack_schedule(elig, S, pairs, offset)
        u = k if boundary == "ack" else w
    rel = [x / NS for x in u]
    if any(r < t for r, t in zip(rel, times)) or any(rel[j] < rel[j - 1] for j in range(1, len(rel))):
        raise ValueError("release before arrival or out of order")
    return rel


def offset_for(seed, L):
    return (7919 * seed + 97) % L


def _unit(args):
    import e73_replay as X
    import e76_replay as R
    binp, spec, row, boundary, variant, actives, scratch = args
    times = X.inputs(spec)[1]
    G, d, S = plan(row)
    if boundary == "ideal":
        pairs, mean_b = [], 0.0
    elif variant.startswith("single-"):
        pairs = load_pairs(row, int(variant.split("-")[1]))
        mean_b = sum(a + b for a, b in pairs) / len(pairs)
    else:
        pairs = load_pairs(row)
        mean_b = sum(a + b for a, b in pairs) / len(pairs)
    svc = 300_000 if variant == "svc300" else None
    off = offset_for(spec["seed"], len(pairs)) if pairs else 0
    rel = release_for(times, row, boundary, pairs, off, svc)
    T, times, ids, r = R.index_with(binp, spec, scratch, rel)
    out = []
    w = R.work(r, spec)
    wsig = hashlib.sha256(json.dumps([w["io_busy"], w["cpu_busy"], w["disk_MB_executed"]]).encode()).hexdigest()
    for a in actives:
        m = R.metrics(spec, T, times, ids, r, rel, a, S + mean_b)
        m.pop("_lat", None)
        out.append({k: spec.get(k) for k in ("seed", "rate", "lost", "view", "tick")} | {"boundary": boundary, "variant": variant, "active": a, "offset": off,
                   "work_sig": wsig, "disk_MB": w["disk_MB_executed"], "cpu_s": w["cpu_busy_s"]} |
                   {k: m[k] for k in ("p50", "p95", "p99", "p999", "max_ms", "judge_p99", "max_host_util", "max_disk_util", "rho_coord", "rho_gpu",
                                      "growing", "admit_p99_ms", "admit_growing", "gate_util", "gate_backlog_max", "passes", "passes_e76", "parents", "scored")})
    return out


def jobs_for(binp, row, boundary, variant, seeds, ticks, states, views, actives):
    import e73_replay as X
    import e76_replay as R
    q, H, G, scn, lam = ROWS[row]
    scratch = os.environ["E73_SCRATCH"]
    tr = X.traces_path(scratch)
    jobs = []
    for view in views:
        for lost in states:
            for tk in ticks:
                for sd in seeds:
                    b = X.base_spec(tr, q, H, G, view, R.SC[scn]) | {"seed": sd, "rate": round(2 * q * .6 + tk, 4), "scenario": R.SC[scn], "tick": tk}
                    if lost is not None:
                        b["lost"] = lost
                    jobs.append((binp, b, row, boundary, variant, actives, scratch))
    return jobs


def run_jobs(pool, jobs, stop_first=False, chunk=40):
    out = []
    for k in range(0, len(jobs), chunk):
        out += [c for r in pool.map(_unit, jobs[k:k + chunk], chunksize=1) for c in r]
        if stop_first and any(not c["passes_e76"] for c in out):
            break
    return out


def summ(cs):
    import e76_grid as EG6
    return EG6.summ(cs) if cs else {"cells": 0}


def ckey(c):
    return (c["view"], c["lost"], c["tick"], c["seed"], c["active"])


def screen(binp, row, out):
    from multiprocessing import Pool
    import e73_replay as X
    q, H, G, scn, lam = ROWS[row]
    wl = json.loads((ROOT / "runs/phase28j/e76-grid.json").read_text())["static"][ROWKEY[row]]["worst_loss"]
    t0 = time.time()
    res = {"row": row, "worst_loss": wl, "cells": {}}
    bz = json.loads((OUT / "e78-busy.json").read_text())["rows"][row]
    if bz["blocked"] or bz["row_rejected_util"]:
        res |= {"blocked": bz["blocked"], "rejected_util": bz["row_rejected_util"], "note": "row stopped before replay (registered rule)"}
        Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
        print(row, "stopped", res, flush=True)
        return
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        # parity first: 12 archived band cells (4 per band) with zeroed deltas
        arch = {}
        for rw in ORDER:
            with gzip.open(ROOT / f"runs/phase28j/{BAND28J[rw]}.cells.json.gz", "rt") as g:
                cs = json.loads(g.read())
            pick = []
            for view in ("historical", "matched"):
                for act in (ROWS[rw][2], ROWS[rw][2] - 1):
                    c = next(c for c in cs if c["view"] == view and c["active"] == act and c["tick"] == .5 and c["lost"] is not None)
                    pick.append(c)
            arch[rw] = pick
        par = []
        if row == ORDER[0]:
            import e76_replay as R
            scratch = os.environ["E73_SCRATCH"]
            tr = X.traces_path(scratch)
            jobs = []
            for rw, pick in arch.items():
                qq, HH, GG, sc2, _ = ROWS[rw]
                for c in pick:
                    b = X.base_spec(tr, qq, HH, GG, c["view"], R.SC[sc2]) | {"seed": c["seed"], "rate": c["rate"], "scenario": R.SC[sc2], "tick": c["tick"], "lost": c["lost"]}
                    jobs.append(((binp, b, rw, "ack", "zero", (c["active"],), scratch), c, rw))
            got = pool.map(_unit_zero, [j[0] for j in jobs], chunksize=1)
            for (jb, c, rw), g in zip(jobs, got):
                g = g[0]
                par.append({"row": rw, "key": [c["view"], c["lost"], c["tick"], c["seed"], c["active"]], "p99_err_s": abs(g["p99"] - c["p99"]) / 1e3,
                            "judge_err_s": abs(g["judge_p99"] - c["judge_p99"]) / 1e3, "decision_equal": g["passes_e76"] == c["passes_e76"],
                            "bitwise_schedule": g["bitwise_schedule"]})
            res["parity"] = {"cells": par, "n": len(par), "max_p99_err_s": max(p["p99_err_s"] for p in par),
                             "pass": len(par) >= 12 and all(p["p99_err_s"] <= 1e-8 and p["decision_equal"] and p["bitwise_schedule"] for p in par)}
            print("parity", res["parity"]["n"], res["parity"]["max_p99_err_s"], res["parity"]["pass"], flush=True)
        for bd in ("ideal", "ack", "write"):
            jb = jobs_for(binp, row, bd, "main", X.SEEDS, (0, 1), (None, wl), ("historical", "matched"), (G, G - 1))
            cs = run_jobs(pool, jb)
            res["cells"][bd] = cs
            print(row, bd, sum(c["passes_e76"] for c in cs), "/", len(cs), round(max(c["p99"] for c in cs) / 1e3, 3), flush=True)
        sens = {}
        for var in [f"single-{s}" for s in SEEDS] + ["svc300"]:
            jb = jobs_for(binp, row, "ack", var, X.SEEDS, (1,), (wl,), ("historical",), (G - 1,))
            sens[var] = run_jobs(pool, jb)
        res["sensitivity"] = {k: {"cells": v, "pass": sum(c["passes_e76"] for c in v), "worst_p99_s": max(c["p99"] for c in v) / 1e3} for k, v in sens.items()}
    ideal = {ckey(c): c for c in res["cells"]["ideal"]}
    for bd in ("ack", "write"):
        cs = res["cells"][bd]
        res[bd] = summ(cs) | {"pass_cells": sum(c["passes_e76"] for c in cs), "all_pass": len(cs) == 80 and all(c["passes_e76"] for c in cs),
                              "work_mismatch": sum(c["work_sig"] != ideal[ckey(c)]["work_sig"] for c in cs),
                              "parents_mismatch": sum(c["parents"] != ideal[ckey(c)]["parents"] or c["scored"] != ideal[ckey(c)]["scored"] for c in cs),
                              "admit_growing": sum(c["admit_growing"] for c in cs), "growing": sum(bool(c["growing"]) for c in cs),
                              "max_gate_util": max(c["gate_util"] for c in cs)}
    res["ideal"] = summ(res["cells"]["ideal"]) | {"pass_cells": sum(c["passes_e76"] for c in res["cells"]["ideal"])}
    sel = [c for c in res["cells"]["ack"] if c["tick"] == 1 and c["view"] == "historical" and c["lost"] == wl and c["active"] == G - 1]
    rat = sorted((c["p99"] / ideal[ckey(c)]["p99"], c["seed"]) for c in sel)
    res["total_ratio"] = {"ratios": {str(s): r for r, s in rat}, "median": rat[len(rat) // 2][0] if len(rat) == 5 else None}
    selw = [c for c in res["cells"]["write"] if c["tick"] == 1 and c["view"] == "historical" and c["lost"] == wl and c["active"] == G - 1]
    rw_ = sorted(c["p99"] / ideal[ckey(c)]["p99"] for c in selw)
    res["total_ratio_write"] = rw_[len(rw_) // 2] if len(rw_) == 5 else None
    res["both_boundaries_all_pass"] = res["ack"]["all_pass"] and res["write"]["all_pass"]
    res["elapsed_s"] = time.time() - t0
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(row, "ack", res["ack"]["pass_cells"], "write", res["write"]["pass_cells"], "ratio", res["total_ratio"]["median"], flush=True)


def _unit_zero(args):
    """Zeroed deltas (o = h = 0) at the ACK boundary: must reproduce the ideal S schedule bitwise and the 28J cell."""
    import e73_replay as X
    import e75_gate as EG
    binp, spec, row, boundary, variant, actives, scratch = args
    times = X.inputs(spec)[1]
    G, d, S = plan(row)
    a = [EG.to_ns(t) for t in times]
    elig = EG.issuer(a, EG.ISSUER_NS, EG.HOP_NS)
    w, k = ack_schedule(elig, S, [(0, 0)] * 7, 0)
    same = k == EG.release("S", G, d, elig) and w == k
    import e76_replay as R
    rel = [x / NS for x in k]
    T, times, ids, r = R.index_with(binp, spec, scratch, rel)
    m = R.metrics(spec, T, times, ids, r, rel, actives[0], S)
    return [{"p99": m["p99"], "judge_p99": m["judge_p99"], "passes_e76": m["passes_e76"], "bitwise_schedule": same}]


def band(binp, row, out):
    from multiprocessing import Pool
    import e73_replay as X
    q, H, G, scn, lam = ROWS[row]
    wl = json.loads((ROOT / "runs/phase28j/e76-grid.json").read_text())["static"][ROWKEY[row]]["worst_loss"]
    states = [None] + sorted({0, 10, 23, wl})
    ticks = [i / 20 for i in range(-20, 21)]
    t0 = time.time()
    jb = jobs_for(binp, row, "ack", "main", X.CONFIRM, ticks, states, ("historical", "matched"), (G, G - 1))
    need = len(jb) * 2
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        cs = run_jobs(pool, jb, stop_first=True)
    keys = {ckey(c) for c in cs}
    util_ok = all(c["gate_util"] < 1 for c in cs)
    res = {"row": row, "boundary": "ack", "states": states, "required": need, "cells_run": len(cs), "unique": len(keys) == len(cs),
           "complete": len(cs) == need, "pass_all": len(cs) == need and all(c["passes_e76"] for c in cs) and util_ok, "util_all_below_1": util_ok,
           "summary": summ(cs), "elapsed_s": time.time() - t0}
    with gzip.open(Path(out).with_suffix(".cells.json.gz"), "wt") as g:
        g.write(json.dumps(cs))
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print("band", row, res["pass_all"], res["cells_run"], "/", need, json.dumps(res["summary"]), flush=True)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "j27":
        j27(sys.argv[2] if len(sys.argv) > 2 else None)
    elif c == "live":
        live(*sys.argv[2:8])
    elif c == "busy":
        busy(sys.argv[2], sys.argv[3])
    elif c == "screen":
        screen(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "band":
        band(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        raise SystemExit(__doc__)
