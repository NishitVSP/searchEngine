"""28J E77 (REGISTRY-28J.md): the opt-in first-wave dispatcher against real `se e38-serve` processes.

A generated synthetic corpus (no web text, `.invalid` URLs) is indexed into two disjoint 8,192-row shards with the
existing release `se` binary. Each parent asks the single issuer (scripts/e77_dispatch.rs, the shared Rust gate core)
for one grant, then writes its shallow request to both shard servers and ACKs; F dispatches at arrival without the
issuer. Replies are normalized (only the two clock fields `us` and `cpu_ns`) and compared by original ordinal.
A correctness fixture: timings on a small generated index are not a web-scale speed claim.

  e77_live.py fixture SE DIR                               corpus + two shards (index, kth, range-stats, manifest, stamp)
  e77_live.py run SE DIR ISSUER OUT.json [PARENTS WARM]    positive test: seeds 77101-77103, arms F S K T at 61/s
  e77_live.py faults SE DIR ISSUER OUT.json                injected protocol and child-process faults
  e77_live.py demo SE DIR ISSUER                           100-parent demonstration (not a registered timing)
"""
import hashlib
import json
import os
import random
import selectors
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

ROWS = 8192
PLAN = {"pair_ns": 22283516, "adjacent_ns": 1014787}          # 50 q/s, 46+8, D32 (runs/phase28j/e75-plans.json)
RATE = 61.0
SEEDS = (77101, 77102, 77103)
ENV = {"SE_POSTINGS_ADVICE": "lookahead-heads", "SE_LOOKAHEAD_KB": "32"}
EPOCH = 28                                                  # the issuer's protocol generation (an integer epoch)


# ----------------------------------------------------------------------------- fixture
def corpus(path, shard, seed=77001):
    rng = random.Random(seed * 10 + shard)
    common = [f"c{k}" for k in range(10)]
    probs = [.95, .9, .85, .8, .75, .7, .65, .6, .58, .55]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        rows = []
        for i in range(ROWS):
            if i >= ROWS // 2 and (i - ROWS // 2) % 50 == 0:
                toks = rows[i - ROWS // 2]                      # exact duplicates: equal-score ties
            else:
                toks = [c for c, p in zip(common, probs) if rng.random() < p]
                toks += [f"m{rng.randrange(200)}" for _ in range(rng.randrange(3, 12))]
                toks += [f"r{(i * 7 + shard) % 997}", f"r{(i * 13 + 5) % 997}"]
                rng.shuffle(toks)
            rows.append(toks)
            f.write(json.dumps({"id": shard * ROWS + i, "text": " ".join(toks), "url": f"https://d{shard}-{i}.invalid/p",
                                "title": f"t{i % 300}", "anchor": ""}) + "\n")


def sh(cmd, log):
    with open(log, "a") as lf:
        lf.write("$ " + " ".join(cmd) + "\n")
        lf.flush()
        subprocess.run(cmd, check=True, stdout=lf, stderr=lf, env=os.environ | ENV)


def fixture(se, d):
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    log = d / "build.log"
    out = {}
    for s in (0, 1):
        c, i, w = d / f"corpus{s}.jsonl", d / f"shard{s}", d / f"w{s}"
        w.mkdir(exist_ok=True)
        corpus(c, s)
        sh([se, "index", "--corpus", str(c), "--out", str(i), "--threads", "2", "--mem-mb", "64"], log)
        sh([se, "kth", "--index", str(i), "--k", "10"], log)
        sh([se, "kth", "--index", str(i), "--k", "200"], log)
        sh([se, "range-stats", "--index", str(i), "--ranges", "64", "--min-df", "4096"], log)
        sh([se, "e31-manifest", "--index", str(i), "--ranges", "64"], log)
        sh([se, "e38-verify", "--index", str(i), "--manifest", str(i / "e31-manifest.json"), "--stamp", str(w / "stamp.json")], log)
        out[s] = {"corpus_sha256": hashlib.sha256(c.read_bytes()).hexdigest(), "rows": ROWS}
        c.unlink()                                              # regenerable; keep scratch small
    (d / "fixture.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))


def requests(n=1000, seed=77002):
    rng = random.Random(seed)
    out = []
    for k in range(n):
        terms = [f"c{rng.randrange(10)}"] + [f"m{rng.randrange(200)}" for _ in range(rng.randrange(0, 3))]
        if rng.random() < .5:
            terms.append(f"r{rng.randrange(997)}")
        if rng.random() < .1:
            terms.append(f"zzq{k}")                             # no-match term
        rng.shuffle(terms)
        route = rng.sample(range(64), 4)
        out.append({"op": "shallow", "q": " ".join(terms), "route": route, "budget": rng.choice((1, 2, 3, 4)), "m": 4, "k": 160})
    return out


def servers(se, d, workers=1):
    procs = []
    for s in (0, 1):
        i, w = Path(d) / f"shard{s}", Path(d) / f"w{s}"
        p = subprocess.Popen([se, "e38-serve", "--index", str(i), "--floor", "--engine", "u", "--workers", str(workers), "--queue", "256",
                              "--manifest", str(i / "e31-manifest.json"), "--stamp", str(w / "stamp.json"), "--summary", str(w / "server-summary.json")],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=os.environ | ENV, bufsize=0)
        procs.append(p)
    return procs


def norm(line):
    v = json.loads(line)
    v.pop("us", None)
    v.pop("cpu_ns", None)
    return v, hashlib.sha256(json.dumps(v, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# ----------------------------------------------------------------------------- one stream through one arm
class Lines:
    """Non-blocking newline reader over a pipe."""

    def __init__(self, f):
        self.f, self.buf = f, b""
        os.set_blocking(f.fileno(), False)

    def read(self):
        try:
            chunk = os.read(self.f.fileno(), 1 << 16)
        except BlockingIOError:
            return [], False
        if not chunk:
            return [], True
        self.buf += chunk
        *lines, self.buf = self.buf.split(b"\n")
        return [x.decode() for x in lines], False


def stream(seed, parents, warm):
    import queue25a as QA
    m = QA.common_parents(seed, 70.0)
    arr = list(QA.at_rate(m, RATE, 1000))[:parents + warm]
    if len(arr) < parents + warm:
        raise ValueError("stream too short")
    return [t for t, _ in arr], [i for _, i in arr]


def run_arm(arm, procs, issuer_bin, scratch, times, req_ix, pool, gens, kill_after=None, timeout_s=90):
    """Returns per-parent records and the issuer stats. Any missing, duplicate or invalid reply is counted, never dropped.
    gens: each shard's own index generation string (requests carry it, replies must echo it)."""
    gen = EPOCH
    n = len(times)
    sel = selectors.DefaultSelector()
    rd = [Lines(p.stdout) for p in procs]
    for k, r in enumerate(rd):
        sel.register(procs[k].stdout, selectors.EVENT_READ, ("srv", k))
    iss, ird, stats_path = None, None, None
    if arm != "F":
        stats_path = Path(scratch) / f"iss-{arm}-{os.getpid()}-{time.time_ns()}.json"
        iss = subprocess.Popen([issuer_bin, "serve", str(stats_path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
        ird = Lines(iss.stdout)
        iss.stdin.write(f"HELLO 1 {gen} {arm} {PLAN['pair_ns']} {PLAN['adjacent_ns']} 4096\n".encode())
        line = b""
        while not line.endswith(b"\n"):
            os.set_blocking(iss.stdout.fileno(), True)
            line += iss.stdout.read(1)
        os.set_blocking(iss.stdout.fileno(), False)
        if not line.startswith(b"READY"):
            raise RuntimeError("issuer not ready")
        sel.register(iss.stdout, selectors.EVENT_READ, ("iss", 0))
    rec = [{"t_int": None, "t_enq": None, "t_grant": None, "t_disp": None, "t_done": None, "replies": {}, "dups": 0, "bad": 0} for _ in range(n)]
    origin = time.monotonic_ns() + 300_000_000
    due = [origin + round(t * 1e9) for t in times]
    nxt, done_n, bad_n, drained, errors = 0, 0, 0, arm == "F", []
    dead = set()

    def dispatch(j):
        now = time.monotonic_ns()
        rec[j]["t_disp"] = now
        for k, p in enumerate(procs):
            if k in dead:
                continue
            line = (json.dumps(dict(pool[req_ix[j]], id=j, gen=gens[k]), separators=(",", ":")) + "\n").encode()
            try:
                p.stdin.write(line)
            except (BrokenPipeError, OSError):
                dead.add(k)
                errors.append(f"shard {k} stdin closed")

    deadline = origin + round(times[-1] * 1e9) + timeout_s * 10**9
    while True:
        now = time.monotonic_ns()
        while nxt < n and due[nxt] <= now:
            j = nxt
            rec[j]["t_int"] = due[j]
            if arm == "F":
                dispatch(j)
            else:
                rec[j]["t_enq"] = time.monotonic_ns()
                iss.stdin.write(f"ENQUEUE {gen} {j}\n".encode())
            nxt += 1
            if nxt == n and arm != "F":
                iss.stdin.write(f"DRAIN {gen}\n".encode())
        if nxt == n and done_n + bad_n >= n and drained:
            break
        if now > deadline:
            errors.append("timeout")
            break
        wait = max(0.0, min((due[nxt] - now) / 1e9 if nxt < n else .05, .05))
        for key, _ in sel.select(timeout=wait):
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
                        dispatch(j)
                        iss.stdin.write(f"ACK {gen} {j}\n".encode())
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
                    v, dg = norm(ln)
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
                        if kill_after is not None and done_n == kill_after:
                            procs[1].kill()
                if eof:
                    sel.unregister(procs[k].stdout)
                    dead.add(k)
                    errors.append(f"shard {k} closed")
        if dead and nxt == n and drained:
            break
    st = None
    if iss is not None:
        try:
            iss.stdin.close()
        except OSError:
            pass
        try:
            iss.wait(timeout=10)
        except subprocess.TimeoutExpired:
            iss.kill()
            iss.wait()
        st = json.loads(Path(stats_path).read_text()) if Path(stats_path).exists() else None
        if stats_path and Path(stats_path).exists():
            Path(stats_path).unlink()
    sel.close()
    for r in rd:
        os.set_blocking(r.f.fileno(), True)
    return rec, st, errors


def pct(x, p):
    import numpy as np
    x = np.sort(np.asarray(x, dtype=float))
    return float(x[max(0, int(np.ceil(len(x) * p)) - 1)]) if len(x) else None


def check_gaps(rec, arm, G, d):
    """Constraint check at the dispatch boundary (client clock): S ceil(G/2), K pair, T adjacent + pair."""
    u = [r["t_disp"] for r in rec if r["t_disp"] is not None]
    bad = 0
    for j in range(1, len(u)):
        g1 = u[j] - u[j - 1]
        ok = (arm != "S" or g1 >= -(-G // 2)) and (arm != "T" or g1 >= d) and (j < 2 or arm not in ("K", "T") or u[j] - u[j - 2] >= G)
        bad += not ok
    return bad


def gen_of(procs):
    """Probe one warm-up request per shard to learn each shard's served generation (two distinct indexes)."""
    gens = []
    for k, p in enumerate(procs):
        p.stdin.write((json.dumps({"id": 10**9, "op": "shallow", "q": "c0", "route": [0, 1, 2, 3], "budget": 1}) + "\n").encode())
        os.set_blocking(p.stdout.fileno(), True)
        gens.append(json.loads(p.stdout.readline())["gen"])
    if len(set(gens)) != len(gens) or not all(gens):
        raise RuntimeError("shard generations are not distinct and non-empty")
    return gens


def run(se, d, issuer, out, parents=2000, warm=100):
    import numpy as np
    pool = requests()
    procs = servers(se, d)
    res = {"fixture": json.loads((Path(d) / "fixture.json").read_text()), "rate": RATE, "plan": PLAN, "parents": parents, "warm": warm, "seeds": {}}
    try:
        gens = gen_of(procs)
        res["generation_field"] = "per-shard generation verified on every reply"
        digests = {}
        for si, sd in enumerate(SEEDS):
            times, ix = stream(sd, parents, warm)
            arms = ["F", "S", "K", "T"]
            arms = arms[si:] + arms[:si]                     # rotate the leading arm by seed
            res["seeds"][sd] = {"order": arms}
            for arm in arms:
                t0 = time.time()
                rec, st, err = run_arm(arm, procs, issuer, d, times, ix, pool, gens)
                timed = rec[warm:]
                lat = [(r["t_done"] - r["t_int"]) / 1e6 for r in timed if r["t_done"] is not None]
                wait = [(r["t_disp"] - r["t_int"]) / 1e6 for r in timed if r["t_disp"] is not None]
                miss = sum(1 for r in rec if r["t_done"] is None)
                bad = sum(r["bad"] for r in rec) + sum(r["dups"] for r in rec)
                dg = [tuple(r["replies"].get(k) for k in (0, 1)) for r in rec]
                digests[(sd, arm)] = dg
                over = [(row[3] - row[2]) / 1e6 for row in st["rows"]] if st else []
                g = {"arm": arm, "completed": len(rec) - miss, "missing": miss, "bad_or_duplicate": bad, "errors": err[:5], "error_count": len(err),
                     "p50_ms": pct(lat, .5), "p95_ms": pct(lat, .95), "p99_ms": pct(lat, .99), "max_ms": max(lat) if lat else None,
                     "admit_p50_ms": pct(wait, .5), "admit_p99_ms": pct(wait, .99), "early_at_dispatch": check_gaps(rec, arm, PLAN["pair_ns"], PLAN["adjacent_ns"]) if arm != "F" else 0,
                     "overshoot_ms": over, "issuer_cpu_ticks": st["cpu_ticks"] if st else None, "granted": st["granted"] if st else None,
                     "issuer_error": st["error"] if st else None, "wall_s": time.time() - t0,
                     "rolling_digest": hashlib.sha256(json.dumps(dg).encode()).hexdigest()}
                res["seeds"][sd][arm] = g
                print(sd, arm, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in g.items() if k not in ("overshoot_ms", "errors")}, flush=True)
        # reply equality across arms, per seed and original ordinal
        eq = {"checked": 0, "unequal": 0}
        for sd in SEEDS:
            ref = digests[(sd, "F")]
            for arm in ("S", "K", "T"):
                for a, b in zip(ref, digests[(sd, arm)]):
                    eq["checked"] += 1
                    eq["unequal"] += a != b or None in a or None in b
        res["equality"] = eq
        arms = [res["seeds"][sd][a] for sd in SEEDS for a in ("F", "S", "K", "T")]
        res["reply_errors"] = sum(a["missing"] + a["bad_or_duplicate"] for a in arms) + eq["unequal"]
        res["dispatch_early_count"] = sum(a["early_at_dispatch"] for a in arms if a["arm"] != "F")
        t_over = [x for sd in SEEDS for x in res["seeds"][sd]["T"]["overshoot_ms"]]
        res["t_overshoot_ms"] = {"n": len(t_over), "p50": pct(t_over, .5), "p95": pct(t_over, .95), "p99": pct(t_over, .99), "max": max(t_over) if t_over else None}
        res["timed_parents"] = parents * len(SEEDS) * 4
        res["shard_replies"] = 2 * (parents + warm) * len(SEEDS) * 4
        for sd in SEEDS:
            for a in ("F", "S", "K", "T"):
                res["seeds"][sd][a]["overshoot_ms"] = {"n": len(res["seeds"][sd][a]["overshoot_ms"]), "p99": pct(res["seeds"][sd][a]["overshoot_ms"], .99)}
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
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res.get(k) for k in ("reply_errors", "dispatch_early_count", "t_overshoot_ms", "equality", "timed_parents", "shard_replies")}))


# ----------------------------------------------------------------------------- faults
def issuer_case(issuer, scratch, lines, timeout=10):
    sp = Path(scratch) / f"fault-{os.getpid()}-{time.time_ns()}.json"
    p = subprocess.run([issuer, "serve", str(sp)], input="".join(x + "\n" for x in lines), capture_output=True, text=True, timeout=timeout)
    st = json.loads(sp.read_text()) if sp.exists() else None
    if sp.exists():
        sp.unlink()
    return p.returncode, p.stdout.splitlines(), st


def faults(se, d, issuer, out):
    G, dd = PLAN["pair_ns"], PLAN["adjacent_ns"]
    H = f"HELLO 1 7 T {G} {dd} 4096"
    cases = {
        "stale_generation": [H, "ENQUEUE 8 0"],
        "duplicate_ordinal": [H, "ENQUEUE 7 0", "ENQUEUE 7 0"],
        "out_of_order_submit": [H, "ENQUEUE 7 0", "ENQUEUE 7 2"],
        "incorrect_ack": [H, "ENQUEUE 7 0", "ACK 7 5"],
        "invalid_profile_policy": ["HELLO 1 7 X 10 4 16", "ENQUEUE 7 0"],
        "invalid_profile_gaps": ["HELLO 1 7 T 10 6 16", "ENQUEUE 7 0"],
        "frame_too_long": [H, "ENQUEUE 7 " + "9" * 1100],
        "issuer_eof_before_drain": [H, "ENQUEUE 7 0"],
        "backpressure": [f"HELLO 1 7 T {G} {dd} 4"] + [f"ENQUEUE 7 {j}" for j in range(10)],
        "shutdown_full_channel": [f"HELLO 1 7 T {G} {dd} 2", "ENQUEUE 7 0", "ENQUEUE 7 1", "ENQUEUE 7 2"],
    }
    res, silent = {}, 0
    for name, lines in cases.items():
        rc, outl, st = issuer_case(issuer, d, lines)
        drained = any(x.startswith("DRAINED") for x in outl)
        err = next((x for x in outl if x.startswith("ERR")), None)
        rej = sum(1 for x in outl if x.startswith("REJECT"))
        success = rc == 0 or drained
        silent += success
        res[name] = {"rc": rc, "err": err, "rejects": rej, "drained": drained, "explicit_failure": (rc != 0 and err is not None), "silent_success": success}
    # a valid DRAIN with work pending (must drain and count exactly; not a fault)
    p = subprocess.Popen([issuer, "serve", str(Path(d) / "drain.json")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    p.stdin.write(f"HELLO 1 7 T {G} {dd} 16\n")
    assert p.stdout.readline().startswith("READY")
    for j in range(5):
        p.stdin.write(f"ENQUEUE 7 {j}\n")
    p.stdin.write("DRAIN 7\n")
    p.stdin.flush()
    got, drained = [], None
    for ln in p.stdout:
        if ln.startswith("GRANT"):
            j = int(ln.split()[2])
            got.append(j)
            p.stdin.write(f"ACK 7 {j}\n")
            p.stdin.flush()
        elif ln.startswith("DRAINED"):
            drained = ln.split()
            break
    p.stdin.close()
    p.wait(timeout=10)
    (Path(d) / "drain.json").unlink(missing_ok=True)
    res["drain_with_pending"] = {"grants": got, "drained": drained, "ok": got == list(range(5)) and drained == ["DRAINED", "7", "5", "5", "0"]}
    # a stalled or terminated fixture child that this harness started: kill shard 1 during a short live run
    pool = requests()
    procs = servers(se, d)
    try:
        gens = gen_of(procs)
        times, ix = stream(77109, 60, 0)
        rec, st, err = run_arm("T", procs, issuer, d, times, ix, pool, gens, kill_after=10, timeout_s=15)
        partial = sum(1 for r in rec if r["t_done"] is not None and len([v for v in r["replies"].values() if v]) < 2)
        incomplete = sum(1 for r in rec if r["t_done"] is None)
        res["terminated_child"] = {"completed": sum(1 for r in rec if r["t_done"] is not None), "incomplete": incomplete, "partial_successes": partial,
                                   "errors": err[:3], "explicit_failure": incomplete > 0 and len(err) > 0}
        silent += partial + (0 if res["terminated_child"]["explicit_failure"] else 1)
    finally:
        for p in procs:
            try:
                p.kill()
            except OSError:
                pass
            p.wait()
    res["silent_fault_successes"] = silent
    res["all_explicit"] = silent == 0 and all(v.get("explicit_failure", True) for k, v in res.items() if isinstance(v, dict) and "explicit_failure" in v) \
        and res["drain_with_pending"]["ok"] and res["backpressure"]["rejects"] == 5
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk in ("err", "rejects", "explicit_failure", "ok", "incomplete", "partial_successes")}) for k, v in res.items()}))


def demo(se, d, issuer):
    pool = requests()
    procs = servers(se, d)
    try:
        gens = gen_of(procs)
        times, ix = stream(77199, 100, 0)
        rows = {}
        for arm in ("F", "T"):
            rec, st, err = run_arm(arm, procs, issuer, d, times, ix, pool, gens, timeout_s=20)
            lat = [(r["t_done"] - r["t_int"]) / 1e6 for r in rec if r["t_done"] is not None]
            wait = [(r["t_disp"] - r["t_int"]) / 1e6 for r in rec if r["t_disp"] is not None]
            rows[arm] = {"completed": len(lat), "p50_ms": pct(lat, .5), "p99_ms": pct(lat, .99), "admit_p99_ms": pct(wait, .99), "errors": len(err),
                         "digest": hashlib.sha256(json.dumps([tuple(r["replies"].get(k) for k in (0, 1)) for r in rec]).encode()).hexdigest()}
        rows["equal_replies"] = rows["F"]["digest"] == rows["T"]["digest"]
        return rows
    finally:
        for p in procs:
            try:
                p.stdin.close()
            except OSError:
                pass
            p.wait(timeout=20)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "fixture":
        fixture(sys.argv[2], sys.argv[3])
    elif c == "run":
        run(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], *(int(x) for x in sys.argv[6:8]))
    elif c == "faults":
        faults(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    elif c == "demo":
        print(json.dumps(demo(sys.argv[2], sys.argv[3], sys.argv[4]), indent=1))
    else:
        raise SystemExit(__doc__)
