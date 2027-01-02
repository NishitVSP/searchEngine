"""Round 29 E80 (REGISTRY-29.md): the E79 grant clock live, between two real `se e38-serve` shards on the generated
E77 fixture. GRANT -> the whole shallow wave written (partial writes looped) -> ACK; replies read independently.
Timings are laptop timings on a 2 x 8,192-row fixture: a two-shard statement only.

  e80_live.py capture SE FX ISSUER ROW SEED CHALLENGER PRIV     one isolated (row, seed): open-loop and backlogged arms
  e80_live.py analyse PRIV OUT.json                             validate every capture, export sanitized busy pairs
  e80_live.py faults SE FX ISSUER PRIV OUT.json                 mandatory fault matrix
"""
import gzip
import hashlib
import json
import os
import selectors
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e77_live as L  # noqa: E402
import e78_ack as E78  # noqa: E402
import e79_gate as G79  # noqa: E402

NS = 10**9
SEEDS = (80101, 80102, 80103)
ROWS = ("D50", "A50", "D70")
WARM, TIMED, DEPTH = 100, 2000, 32
REG = json.loads((ROOT / "docs/registry-29.json").read_text())


def row_cfg(row):
    r = REG["rows"][row]
    G, d, S = E78.plan(r["e78"])
    if S != r["S_C0_ns"]:
        raise ValueError("plan gap")
    return {"S": S, "B": S // 3, "rate": float(r["upper_miss"]), "e78": r["e78"]}


def write_all(fd, data):
    while data:
        n = os.write(fd, data)
        data = data[n:]


def start_issuer(issuer, scratch, gen, policy, S, B, tag):
    sp = Path(scratch) / f"iss-{tag}-{os.getpid()}-{time.time_ns()}.json"
    lock = Path(scratch) / f"lock-{tag}-{os.getpid()}-{time.time_ns()}"
    iss = subprocess.Popen([issuer, "serve", str(sp), str(lock)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    Bv = B if policy == "V" else 0
    write_all(iss.stdin.fileno(), f"HELLO 2 {gen} {policy} {S} {Bv} 4096\n".encode())
    line = b""
    while not line.endswith(b"\n"):
        c = iss.stdout.read(1)
        if not c:
            break
        line += c
    want = f"READY 2 {gen} {policy} {S} {Bv}".encode()
    if line.strip() != want:
        raise RuntimeError(f"issuer not ready: {line!r}")
    return iss, sp, lock


def drive(procs, issuer, scratch, ix, pool, gens, policy, S, B, gen, times=None, n=WARM + TIMED, depth=DEPTH, timeout_s=150, hooks=None):
    """One arm. times given: open-loop at the intended times; times None: backlogged (depth tickets, one more per GRANT).
    policy F: no issuer, dispatch at the intended time. Returns rec, stats, errors."""
    hooks = hooks or {}
    sel = selectors.DefaultSelector()
    rd = [L.Lines(p.stdout) for p in procs]
    for k, p in enumerate(procs):
        sel.register(p.stdout, selectors.EVENT_READ, ("srv", k))
    iss = ird = sp = lock = None
    if policy != "F":
        iss, sp, lock = start_issuer(issuer, scratch, gen, policy, S, B, policy)
        ird = L.Lines(iss.stdout)
        sel.register(iss.stdout, selectors.EVENT_READ, ("iss", 0))
    rec = [{"t_int": None, "t_enq": None, "t_grant": None, "t_first": None, "t_last": None, "t_ack": None, "t_done": None, "replies": {}, "dups": 0, "bad": 0}
           for _ in range(n)]
    errors, nxt, done_n, bad_n, drained = [], 0, 0, 0, policy == "F"
    dead = set()
    origin = time.monotonic_ns() + 300_000_000
    due = [origin + round(t * 1e9) for t in times] if times is not None else None

    def dispatch(j):
        r = rec[j]
        r["t_first"] = time.monotonic_ns()
        for k, p in enumerate(procs):
            if k in dead:
                continue
            line = (json.dumps(dict(pool[ix[j]], id=j, gen=gens[k]), separators=(",", ":")) + "\n").encode()
            try:
                write_all(p.stdin.fileno(), line)
            except (BrokenPipeError, OSError):
                dead.add(k)
                errors.append(f"shard {k} stdin closed")
        r["t_last"] = time.monotonic_ns()

    closed = []

    def iss_write(b):
        """An issuer that failed closed (exit 3) is an explicit failure of the run, never a crash or a silent success."""
        if closed:
            return
        try:
            write_all(iss.stdin.fileno(), b)
        except (BrokenPipeError, OSError):
            closed.append(1)
            errors.append("issuer pipe closed (issuer failed closed)")

    def enqueue():
        nonlocal nxt
        j = nxt
        rec[j]["t_enq"] = time.monotonic_ns()
        if times is not None:
            rec[j]["t_int"] = due[j]
        iss_write(f"ENQUEUE {gen} {j}\n".encode())
        nxt += 1
        if nxt == n:
            iss_write(f"DRAIN {gen}\n".encode())

    if times is None:
        for _ in range(min(depth, n)):
            enqueue()
    deadline = time.monotonic_ns() + ((round(times[-1] * 1e9) if times is not None else 0) + timeout_s * NS) + 300_000_000
    last_progress = time.monotonic_ns()
    while True:
        now = time.monotonic_ns()
        if times is not None:
            while nxt < n and due[nxt] <= now:
                if policy == "F":
                    rec[nxt]["t_int"] = due[nxt]
                    dispatch(nxt)
                    nxt += 1
                else:
                    enqueue()
        if nxt == n and done_n + bad_n >= n and drained:
            break
        if closed and nxt == n:
            break
        if now > deadline:
            errors.append("timeout")
            break
        if hooks.get("zero_progress_s") and now - last_progress > hooks["zero_progress_s"] * NS:
            errors.append("zero progress timeout")
            break
        wait = .05 if times is None or nxt >= n else max(0.0, min((due[nxt] - now) / 1e9, .05))
        for key, _ in sel.select(timeout=wait):
            kind, k = key.data
            if kind == "iss":
                lines, eof = ird.read()
                for ln in lines:
                    v = ln.split()
                    if v and v[0] == "GRANT":
                        j = int(v[2])
                        if rec[j]["t_grant"] is not None:
                            errors.append(f"duplicate grant {j}")
                            continue
                        rec[j]["t_grant"] = time.monotonic_ns()
                        last_progress = rec[j]["t_grant"]
                        if hooks.get("pause_before_writes_ms") and j == hooks.get("at", 50):
                            time.sleep(hooks["pause_before_writes_ms"] / 1e3)
                        dispatch(j)
                        if hooks.get("pause_before_ack_ms") and j == hooks.get("at", 50):
                            time.sleep(hooks["pause_before_ack_ms"] / 1e3)
                        if hooks.get("duplicate_ack") and j == hooks.get("at", 50):
                            iss_write(f"ACK {gen} {j}\n".encode())
                        iss_write(f"ACK {gen} {j}\n".encode())
                        rec[j]["t_ack"] = time.monotonic_ns()
                        if times is None and nxt < n:
                            enqueue()
                    elif v and v[0] == "DRAINED":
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
                    vv, dg = L.norm(ln)
                    j = vv.get("id")
                    if not isinstance(j, int) or not 0 <= j < n:
                        errors.append("reply without a valid id")
                        continue
                    r = rec[j]
                    if k in r["replies"]:
                        r["dups"] += 1
                        continue
                    ok = "error" not in vv and vv.get("proof_ok") is True and vv.get("gen") == gens[k]
                    r["replies"][k] = dg if ok else None
                    if not ok:
                        bad_n += r["bad"] == 0
                        r["bad"] += 1
                    if len(r["replies"]) == 2 and r["t_done"] is None and all(x is not None for x in r["replies"].values()):
                        r["t_done"] = t
                        done_n += 1
                        last_progress = t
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
        st = json.loads(sp.read_text()) if sp.exists() else None
        sp.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)
    sel.close()
    for r in rd:
        os.set_blocking(r.f.fileno(), True)
    return rec, st, errors


def summarize(rec, st, errors, policy, wall):
    miss = sum(r["t_done"] is None for r in rec)
    bad = sum(r["bad"] + r["dups"] for r in rec)
    g = {"policy": policy, "completed": len(rec) - miss, "missing": miss, "bad_or_duplicate": bad, "errors": errors[:5], "error_count": len(errors), "wall_s": wall,
         "warm": WARM, "timed": len(rec) - WARM}
    if st:
        g |= {"granted": st["granted"], "accepted": st["accepted"], "rejected": st["rejected"], "issuer_error": st["error"], "issuer_cpu_ticks": st["cpu_ticks"],
              "returned": {"policy": st["policy"], "S_ns": st["S_ns"], "B_ns": st["B_ns"]}}
    return g


def capture(se, fx, issuer, row, seed, challenger, priv):
    seed = int(seed)
    cfg = row_cfg(row)
    S, B, rate = cfg["S"], cfg["B"], cfg["rate"]
    si = SEEDS.index(seed)
    base_gen = 800000 + 10000 * ROWS.index(row) + 100 * si
    times, ix = E78.stream78(seed, rate, WARM + TIMED)
    pool = L.requests()
    procs = L.servers(se, fx)
    open_arms = list(dict.fromkeys(["F", "A", challenger, "V"]))
    busy_arms = list(dict.fromkeys(["A", challenger, "V"]))
    rot = si % len(open_arms)
    open_arms = open_arms[rot:] + open_arms[:rot]
    rotb = si % len(busy_arms)
    busy_arms = busy_arms[rotb:] + busy_arms[:rotb]
    res = {"row": row, "seed": seed, "rate": rate, "S_ns": S, "B_ns": B, "challenger": challenger, "open_order": open_arms, "busy_order": busy_arms, "arms": {}}
    raw = {"row": row, "seed": seed, "S_ns": S, "B_ns": B, "open": {}, "busy": {}}
    dig = {}
    k = 0
    try:
        gens = L.gen_of(procs)
        for mode, arms in (("open", open_arms), ("busy", busy_arms)):
            for pol in arms:
                k += 1
                t0 = time.time()
                rec, st, err = drive(procs, issuer, priv, ix, pool, gens, pol, S, B, base_gen + k, times if mode == "open" else None)
                g = summarize(rec, st, err, pol, time.time() - t0)
                g["plan_ok"] = pol == "F" or bool(st and st["policy"] == pol and st["S_ns"] == S and st["B_ns"] == (B if pol == "V" else 0))
                dig[(mode, pol)] = [tuple(r["replies"].get(s) for s in (0, 1)) for r in rec]
                res["arms"][f"{mode} {pol}"] = g
                raw[mode][pol] = {"rows": st["rows"] if st else None,
                                  "client": [[r["t_int"], r["t_enq"], r["t_grant"], r["t_first"], r["t_last"], r["t_ack"], r["t_done"]] for r in rec]}
                print(row, seed, mode, pol, {x: g[x] for x in ("completed", "missing", "bad_or_duplicate", "error_count", "plan_ok")}, flush=True)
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
    ref = dig[("open", "F")]
    res["equality"] = {f"{m} {p}": sum(a != b or None in a or None in b for a, b in zip(ref, d)) for (m, p), d in dig.items() if (m, p) != ("open", "F")}
    body = json.dumps(raw, separators=(",", ":")).encode()
    res["raw_sha256"] = hashlib.sha256(body).hexdigest()
    (Path(priv) / f"e80-raw-{row}-{seed}.json").write_bytes(body)
    (Path(priv) / f"e80-cap-{row}-{seed}.json").write_text(json.dumps(res, indent=1) + "\n", newline="\n")


# ----------------------------------------------------------------------------- validation
def due_of(policy, S, B, q, prev):
    if prev is None:
        return q
    _, _, e0, w0, a0, v0 = prev
    if policy == "A":
        return max(q, a0 + S)
    if policy == "C":
        return max(q, a0 + max(1, S - G79.C_COMP_NS))
    if policy == "W":
        return max(q, a0, w0 + S)
    if policy == "V":
        return max(q, v0 + S)
    raise ValueError(policy)


def validate_rows(rows, policy, S, B, n=WARM + TIMED):
    f = {"count": 0, "ordinals": 0, "order": 0, "recurrence": 0, "committed": 0}
    if rows is None or len(rows) != n:
        f["count"] = 1
        return f
    prev = None
    for j, r in enumerate(rows):
        o, q, e, w, a, v = r
        f["ordinals"] += o != j
        f["order"] += not (q <= e <= w <= a)
        f["recurrence"] += e != due_of(policy, S, B, q, prev)
        f["committed"] += v != (max(e, a - B) if policy == "V" else a)
        prev = r
    return f


def envelope(client, policy, S, B, warm=WARM):
    """Client clock only: first write of j vs last write of i (i < j). V: >= (j-i)S - B; A: consecutive >= S; C: >= S - 700 us."""
    import numpy as np
    fw = np.array([c[3] for c in client[warm - 1:]], dtype=np.int64)
    lw = np.array([c[4] for c in client[warm - 1:]], dtype=np.int64)
    bad = 0
    n = len(fw)
    if policy == "V":
        for k in range(1, n):
            bad += int((fw[k:] - lw[:-k] < k * S - B).sum())
    elif policy in ("A", "C"):
        g = S if policy == "A" else max(1, S - G79.C_COMP_NS)
        bad += int((fw[1:] - lw[:-1] < g).sum())
    return bad


def analyse(priv, out):
    import numpy as np
    priv = Path(priv)
    res = {"captures": {}, "rows": {}}
    pairs_out = {}
    real_err = 0
    for row in ROWS:
        cfg = row_cfg(row)
        S, B = cfg["S"], cfg["B"]
        rr = {}
        for sd in SEEDS:
            cp = priv / f"e80-cap-{row}-{sd}.json"
            if not cp.exists():
                continue
            cap = json.loads(cp.read_text())
            blob = (priv / f"e80-raw-{row}-{sd}.json").read_bytes()
            raw = json.loads(blob)
            ent = {"raw_ok": hashlib.sha256(blob).hexdigest() == cap["raw_sha256"], "equality": cap["equality"], "arms": {}}
            for mode in ("open", "busy"):
                for pol, d in raw[mode].items():
                    g = cap["arms"][f"{mode} {pol}"]
                    x = {"missing": g["missing"], "bad_or_duplicate": g["bad_or_duplicate"], "errors": g["error_count"], "plan_ok": g["plan_ok"]}
                    real_err += g["missing"] + g["bad_or_duplicate"] + (cap["equality"].get(f"{mode} {pol}", 0) if pol != "F" or mode != "open" else 0)
                    if pol != "F":
                        rows = d["rows"]
                        x["faults"] = validate_rows(rows, pol, S, B)
                        x["envelope_violations"] = envelope(d["client"], pol, S, B)
                        tr = rows[WARM:]
                        o = [r[3] - r[2] for r in tr]
                        h = [r[4] - r[3] for r in tr]
                        b = [u + w for u, w in zip(o, h)]
                        bl = [tr[j][2] > tr[j][1] for j in range(len(tr))]            # earliest > queued: backlogged
                        x |= {"mean_b_ms": sum(b) / len(b) / 1e6, "p99_b_ms": G79_nr(b, .99) / 1e6, "max_b_ms": max(b) / 1e6, "o_p99_ms": G79_nr(o, .99) / 1e6,
                              "mean_excess_ms": sum(max(0, v - B) for v in b) / len(b) / 1e6, "backlogged": sum(bl), "timed": len(tr),
                              "cpu_fraction": g["issuer_cpu_ticks"] / 100 / g["wall_s"] if g.get("issuer_cpu_ticks") is not None else None,
                              "grant_to_ack_client_ms": float(np.mean([(c[5] - c[2]) / 1e6 for c in d["client"][WARM:]])),
                              "longest_stall_ms": max(b) / 1e6}
                        if mode == "busy":
                            x["depleted"] = len(tr) - sum(bl)
                            x["valid_trace"] = sum(x["faults"].values()) == 0 and x["depleted"] <= .01 * len(tr) and g["missing"] == 0 and g["error_count"] == 0 \
                                and cap["equality"].get(f"busy {pol}", 1) == 0 and ent["raw_ok"]
                            if x["valid_trace"]:
                                pairs_out.setdefault(row, {}).setdefault(pol, {})[str(sd)] = [[u, w] for u, w in zip(o, h)]
                        if mode == "open":
                            x["intended_to_done_p99_ms"] = G79_nr([(c[6] - c[0]) / 1e6 for c in d["client"][WARM:] if c[6] is not None], .99)
                    ent["arms"][f"{mode} {pol}"] = x
            rr[str(sd)] = ent
        res["captures"][row] = rr
        busyV = [rr[s]["arms"]["busy V"] for s in rr if "busy V" in rr[s]["arms"]]
        res["rows"][row] = {"v_mean_b_ms_max": max((x["mean_b_ms"] for x in busyV), default=None),
                            "v_o_p99_pooled_ms": (G79_nr([o for s in rr for o in _o_of(priv, row, s, "V")], .99) / 1e6) if busyV else None,
                            "valid_busy": {p: sum(1 for s in rr if rr[s]["arms"].get(f"busy {p}", {}).get("valid_trace")) for p in ("A", "C", "W", "V")}}
    res["real_reply_errors"] = real_err
    body = json.dumps({"note": "issuer-clock (o, h) ns per timed backlogged ticket, chronological, two-server fixture, laptop; no ids, epochs or payloads", "pairs": pairs_out},
                      separators=(",", ":"))
    with gzip.open(ROOT / "runs/phase29/e80-busy-deltas.json.gz", "wt", encoding="utf-8") as g:
        g.write(body)
    res["deltas_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"real_reply_errors": real_err, "rows": res["rows"]}))


def _o_of(priv, row, sd, pol):
    raw = json.loads((Path(priv) / f"e80-raw-{row}-{sd}.json").read_bytes())
    rows = raw["busy"][pol]["rows"][WARM:]
    return [r[3] - r[2] for r in rows]


def G79_nr(x, p):
    s = sorted(x)
    return s[max(0, -(-len(s) * int(p * 1000) // 1000) - 1)] if s else None


# ----------------------------------------------------------------------------- faults
def issuer_lines(issuer, scratch, lines, lock=None, timeout=10, raw_tail=""):
    sp = Path(scratch) / f"f-{os.getpid()}-{time.time_ns()}.json"
    lk = Path(lock) if lock else Path(scratch) / f"flock-{os.getpid()}-{time.time_ns()}"
    p = subprocess.run([issuer, "serve", str(sp), str(lk)], input="".join(x + "\n" for x in lines) + raw_tail, capture_output=True, text=True, timeout=timeout)
    st = json.loads(sp.read_text()) if sp.exists() else None
    sp.unlink(missing_ok=True)
    if not lock:
        lk.unlink(missing_ok=True)
    return p.returncode, p.stdout.splitlines(), st


def faults(se, fx, issuer, priv, out):
    S, B = row_cfg("D50")["S"], row_cfg("D50")["B"]
    H = f"HELLO 2 7 V {S} {B} 4096"
    res, silent = {}, 0
    cases = {
        "stale_generation": [H, "ENQUEUE 8 0"],
        "second_leader_hello": [H, H],
        "duplicate_ack": [H, "ENQUEUE 7 0"],                  # ACK sent twice below via the live driver; here: ack without grant
        "out_of_order_ordinal": [H, "ENQUEUE 7 0", "ENQUEUE 7 2"],
        "malformed_length": [H, "ENQUEUE 7 " + "9" * 1100],
        "short_write": [H, "ENQUEUE 7 0"],
        "version_mismatch": [f"HELLO 1 7 V {S} {B} 4096"],
        "incompatible_definition": [f"HELLO 2 7 V {S} {S} 4096"],
        "queue_at_capacity": [f"HELLO 2 7 V {S} {B} 4"] + [f"ENQUEUE 7 {j}" for j in range(10)],
    }
    cases["duplicate_ack"] = [H, "ACK 7 0"]
    for name, lines in cases.items():
        rc, o, st = issuer_lines(issuer, priv, lines, raw_tail="ACK 7" if name == "short_write" else "")   # a frame cut mid-write, no newline
        err = next((x for x in o if x.startswith("ERR")), None)
        rej = sum(1 for x in o if x.startswith("REJECT"))
        ok_explicit = rc != 0 and err is not None
        res[name] = {"rc": rc, "err": err, "rejects": rej, "explicit_failure": ok_explicit}
        silent += (rc == 0)
    # restarted issuer without fence: the lock of a killed predecessor remains
    lk = Path(priv) / f"stale-lock-{os.getpid()}"
    lk.write_text("held")
    rc, o, st = issuer_lines(issuer, priv, [H], lock=lk)
    res["restart_without_fence"] = {"rc": rc, "err": (next((x for x in o if x.startswith("ERR")), "") or "").replace(str(lk), "<scratch lock>"), "explicit_failure": rc != 0}
    lk.unlink(missing_ok=True)
    silent += rc == 0
    # DRAIN with in-flight work: must drain exactly
    sp, lock = Path(priv) / "drain.json", Path(priv) / "drain.lock"
    p = subprocess.Popen([issuer, "serve", str(sp), str(lock)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    p.stdin.write(f"HELLO 2 7 V {S} {B} 16\n")
    p.stdin.flush()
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
    sp.unlink(missing_ok=True)
    res["drain_with_inflight"] = {"grants": got, "drained": drained, "ok": got == list(range(5)) and drained == ["DRAINED", "7", "5", "5", "0"] and not lock.exists()}
    # live faults against the real shards (short runs, seed 80199)
    pool = L.requests()
    times, ix = E78.stream78(80199, 61.0, 120)
    live = {}
    for name, hooks, kill in (("pause_100ms_before_writes", {"pause_before_writes_ms": 100, "at": 60}, None),
                              ("pause_100ms_before_ack", {"pause_before_ack_ms": 100, "at": 60}, None),
                              ("duplicate_ack_live", {"duplicate_ack": True, "at": 30}, None),
                              ("killed_receiver", {}, 40),
                              ("zero_progress_timeout", {"zero_progress_s": 2}, "stop")):
        procs = L.servers(se, fx)
        try:
            gens = L.gen_of(procs)
            if kill == "stop":
                os.kill(procs[1].pid, signal.SIGSTOP)
            rec, st, err = [None] * 3
            if isinstance(kill, int):
                rec, st, err = _drive_kill(procs, issuer, priv, ix, pool, gens, S, B, times, kill)
            else:
                rec, st, err = drive(procs, issuer, priv, ix, pool, gens, "V", S, B, 7900 + len(live), times, n=120, timeout_s=15, hooks=hooks)
            done = sum(r["t_done"] is not None for r in rec)
            partial = sum(1 for r in rec if r["t_done"] is not None and (len(r["replies"]) < 2 or None in r["replies"].values()))
            ent = {"completed": done, "of": 120, "partial_successes": partial, "errors": err[:3], "explicit": done < 120 and len(err) > 0}
            if name.startswith("pause"):
                rows = st["rows"] if st else []
                ent["records_ok"] = bool(rows) and sum(validate_rows(rows, "V", S, B, len(rows)).values()) == 0
                ent["envelope_violations"] = envelope([[r["t_int"], r["t_enq"], r["t_grant"], r["t_first"], r["t_last"], r["t_ack"], r["t_done"]] for r in rec], "V", S, B, warm=1)
                ent["ok"] = done == 120 and partial == 0 and ent["records_ok"] and ent["envelope_violations"] == 0
            elif name == "duplicate_ack_live":
                ent["ok"] = ent["explicit"] and partial == 0
            else:
                ent["ok"] = ent["explicit"] and partial == 0
            silent += partial
            live[name] = ent
        finally:
            for p in procs:
                try:
                    if kill == "stop":
                        os.kill(p.pid, signal.SIGCONT)
                    p.kill()
                except OSError:
                    pass
                p.wait()
    res["live"] = live
    res["silent_faults"] = silent
    res["all_ok"] = silent == 0 and all(v.get("explicit_failure", True) for v in res.values() if isinstance(v, dict) and "explicit_failure" in v) \
        and res["drain_with_inflight"]["ok"] and res["queue_at_capacity"]["rejects"] == 5 and all(v["ok"] for v in live.values())
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"silent_faults": silent, "all_ok": res["all_ok"], "live": {k: v["ok"] for k, v in live.items()}}))


def _drive_kill(procs, issuer, priv, ix, pool, gens, S, B, times, kill_after):
    """Kill shard 1 after kill_after completions (a synthetic child this harness started)."""
    import threading
    box = {}

    def killer():
        time.sleep(times[kill_after] + 0.3)
        procs[1].kill()
    th = threading.Thread(target=killer, daemon=True)
    th.start()
    rec, st, err = drive(procs, issuer, priv, ix, pool, gens, "V", S, B, 7990, times, n=120, timeout_s=15)
    return rec, st, err


# ----------------------------------------------------------------------------- true replica check (semantics only)
def replica(se, scratch, out, n=200, kill_at=100):
    """Two independently built copies of the same generated shard (identical corpus, separate index builds), identical
    E38 shallow requests to both, normalized answers compared; then copy A (a child this harness started) is stopped
    and the remaining requests are redirected to copy B. Two copies of one tiny index are not production occupancy."""
    import shutil
    d = Path(scratch)
    copies = []
    for tag in ("A", "B"):
        cd = d / f"replica-{tag}"
        if cd.exists():
            shutil.rmtree(cd)
        cd.mkdir(parents=True)
        c = cd / "corpus0.jsonl"
        L.corpus(c, 0)
        i, w = cd / "shard0", cd / "w0"
        w.mkdir()
        log = cd / "build.log"
        L.sh([se, "index", "--corpus", str(c), "--out", str(i), "--threads", "2", "--mem-mb", "64"], log)
        L.sh([se, "kth", "--index", str(i), "--k", "10"], log)
        L.sh([se, "kth", "--index", str(i), "--k", "200"], log)
        L.sh([se, "range-stats", "--index", str(i), "--ranges", "64", "--min-df", "4096"], log)
        L.sh([se, "e31-manifest", "--index", str(i), "--ranges", "64"], log)
        L.sh([se, "e38-verify", "--index", str(i), "--manifest", str(i / "e31-manifest.json"), "--stamp", str(w / "stamp.json")], log)
        c.unlink()
        copies.append(cd)
    procs = []
    for cd in copies:
        p = subprocess.Popen([se, "e38-serve", "--index", str(cd / "shard0"), "--floor", "--engine", "u", "--workers", "1", "--queue", "256",
                              "--manifest", str(cd / "shard0/e31-manifest.json"), "--stamp", str(cd / "w0/stamp.json"), "--summary", str(cd / "w0/summary.json")],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=os.environ | L.ENV, bufsize=0)
        procs.append(p)
    pool = L.requests()
    gens = []
    for p in procs:
        p.stdin.write((json.dumps({"id": 10**9, "op": "shallow", "q": "c0", "route": [0, 1, 2, 3], "budget": 1}) + "\n").encode())
        gens.append(json.loads(p.stdout.readline())["gen"])

    def ask(p, j, gen):
        p.stdin.write((json.dumps(dict(pool[j % len(pool)], id=j, gen=gen), separators=(",", ":")) + "\n").encode())
        v = json.loads(p.stdout.readline())
        ok = "error" not in v and v.get("proof_ok") is True and v.get("gen") == gen
        v.pop("us", None)
        v.pop("cpu_ns", None)
        v.pop("gen", None)
        return ok, hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()
    equal = bad = 0
    for j in range(kill_at):
        a, b = ask(procs[0], j, gens[0]), ask(procs[1], j, gens[1])
        bad += not (a[0] and b[0])
        equal += a == b
    procs[0].kill()
    procs[0].wait()
    answered = 0
    for j in range(kill_at, n):
        try:
            ask(procs[0], j, gens[0])
            bad += 1                                   # a dead copy must never answer
        except (BrokenPipeError, OSError, ValueError, json.JSONDecodeError):
            ok, dg = ask(procs[1], j, gens[1])         # redirect to the live copy
            answered += ok
    procs[1].stdin.close()
    procs[1].wait(timeout=20)
    res = {"copies": 2, "generations": gens, "generations_differ": gens[0] != gens[1], "compared": kill_at, "equal_answers": equal, "invalid": bad,
           "redirected": n - kill_at, "redirected_answered": answered, "ok": equal == kill_at and bad == 0 and answered == n - kill_at,
           "scale": "two copies of one generated 8,192-row shard (semantics only)"}
    for cd in copies:
        shutil.rmtree(cd, ignore_errors=True)
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "capture":
        capture(*sys.argv[2:9])
    elif c == "analyse":
        analyse(sys.argv[2], sys.argv[3])
    elif c == "faults":
        faults(*sys.argv[2:7])
    elif c == "replica":
        replica(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        raise SystemExit(__doc__)
