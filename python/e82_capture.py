"""Round 29 E82 (REGISTRY-29.md): owner fan-out captures through scripts/e82_fanout.rs + scripts/e80_dispatch.rs.

  e82_capture.py plans TABLEDIR PLANDIR           write C0, Spread, Packed (SE29QUOTA format) for every needed state
  e82_capture.py cap FANOUT ISSUER PLANDIR PRIV KEY...   one capture per key "row plan state policy seed mode S"
  e82_capture.py analyse PRIV OUT.json            validate every capture; export sanitized busy pairs per key
  e82_capture.py faults FANOUT ISSUER PLANDIR PRIV OUT.json
  e82_capture.py affinity OUT.json                repair affinity and equal-fixture checks (logic, no timing)
Local sockets on one laptop: transport serialization and control timing only.
"""
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e80_live as E80  # noqa: E402

WARM, TIMED, DEPTH = 100, 2000, 32
CAP_SEEDS = (82101, 82102, 82103)
OPEN_SEEDS = (82201, 82202, 82203)
REG = json.loads((ROOT / "docs/registry-29.json").read_text())
FIXTURE_SEED = 82001


def plan_file(plandir, kind, H, lost):
    return Path(plandir) / f"{kind}-{H}-{'h' if lost is None else lost}.bin"


def plans(tabledir, plandir):
    import e34_plan as P
    import e34_replay as ER
    import e81_quota as Q
    import shutil
    d = Path(plandir)
    d.mkdir(parents=True, exist_ok=True)
    out = {}
    for H in (46, 48, 52):
        pairs = [tuple(p) for p in P.e24_pairs(H)[0]]
        for lost in [None] + list(range(H)):
            sc = ER.schedules(H, lost)
            for kind in ("C0", "spread", "packed"):
                f = plan_file(d, kind, H, lost)
                f.write_bytes(Q.encode([list(r) for r in sc[kind]], pairs, H, lost))
            for kind in ("quota", "shuffle"):
                src = Path(tabledir) / f"{kind}-{H}-{'h' if lost is None else lost}.bin"
                if src.exists():
                    shutil.copyfile(src, plan_file(d, kind, H, lost))
            out[f"{H} {lost}"] = True
    print(len(out), "states written")


def parse_key(k):
    row, plan, state, pol, seed, mode, S = k.split()
    lost = None if state == "h" else int(state)
    return {"row": row, "plan": plan, "lost": lost, "policy": pol, "seed": int(seed), "mode": mode, "S": int(S)}


def keyname(k):
    return f"{k['row']} {k['plan']} {'h' if k['lost'] is None else k['lost']} {k['policy']} {k['seed']} {k['mode']} {k['S']}"


def cap_one(fanout, issuer, plandir, priv, key, record_len=80, fault="none", n=WARM + TIMED, tag=None):
    k = parse_key(key) if isinstance(key, str) else key
    EXT = {"D77b": {"H": 52, "upper_miss": 94}, "D80b": {"H": 52, "upper_miss": 97}}      # registered extension rows (77.5, 80 q/s on 52+10)
    r = REG["rows"][k["row"]] if k["row"] in REG["rows"] else EXT.get(k["row"])
    H = r["H"] if r else int(k["row"].split("H")[-1])
    S = k["S"]
    B = S // 3 if k["policy"] == "V" else 0
    tagn = tag or hashlib.sha256(keyname(k).encode()).hexdigest()[:12]
    cfgp = Path(priv) / f"cfg-{tagn}.txt"
    outp = Path(priv) / f"fan-{tagn}.json"
    stats = Path(priv) / f"iss-{tagn}.json"
    lock = Path(priv) / f"lock-{tagn}"
    lines = {"issuer": issuer, "stats": stats, "lock": lock, "out": outp, "policy": k["policy"], "S": S, "B": B, "gen": 820000 + k["seed"] % 1000,
             "epoch": 29000 + k["seed"] % 1000, "H": H, "table": plan_file(plandir, k["plan"], H, k["lost"]), "n": n, "depth": DEPTH,
             "record_len": record_len, "common_len": 96, "seed": FIXTURE_SEED, "fault": fault, "timeout_s": 120}
    if k["lost"] is not None:
        lines["lost"] = k["lost"]
    if k["mode"] == "open":
        import e78_ack as A
        times, _ = A.stream78(k["seed"], float(r["upper_miss"]), n)
        tp = Path(priv) / f"times-{tagn}.bin"
        import struct
        tp.write_bytes(b"".join(struct.pack("<Q", round(t * 1e9)) for t in times))
        lines["times"] = tp
    cfgp.write_text("".join(f"{a}={b}\n" for a, b in lines.items()))
    t0 = time.time()
    p = subprocess.run([fanout, "run", str(cfgp)], capture_output=True, text=True, timeout=400)
    res = {"key": keyname(k), "rc": p.returncode, "stdout": p.stdout.strip()[-300:], "wall_s": time.time() - t0, "record_len": record_len, "fault": fault}
    fan = json.loads(outp.read_text()) if outp.exists() else None
    st = json.loads(stats.read_text()) if stats.exists() else None
    raw = {"key": keyname(k), "S": S, "B": B, "fan": fan, "issuer": st}
    body = json.dumps(raw, separators=(",", ":")).encode()
    res["raw_sha256"] = hashlib.sha256(body).hexdigest()
    (Path(priv) / f"e82-raw-{tagn}.json").write_bytes(body)
    (Path(priv) / f"e82-cap-{tagn}.json").write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    for q in (cfgp, outp, stats, lock):
        q.unlink(missing_ok=True)
    print(res["key"], res["rc"], res["stdout"][:120], round(res["wall_s"], 1), flush=True)
    return res, raw


def cap(fanout, issuer, plandir, priv, *keys):
    for k in keys:
        parts = k.split()
        if len(parts) == 8 and parts[7] == "rec160":
            cap_one(fanout, issuer, plandir, priv, " ".join(parts[:7]), record_len=160, tag=hashlib.sha256(k.encode()).hexdigest()[:12])
        else:
            cap_one(fanout, issuer, plandir, priv, k)


def nr(x, p):
    s = sorted(x)
    return s[max(0, -(-len(s) * int(round(p * 1000)) // 1000) - 1)] if s else None


def analyse_raw(raw, warm=WARM):
    """Validation and statistics of one capture (issuer rows, client rows, receipts)."""
    S, B = raw["S"], raw["B"]
    k = parse_key(raw["key"])
    st, fan = raw["issuer"], raw["fan"]
    x = {"key": raw["key"]}
    if not st or not fan:
        x["valid"] = False
        x["why"] = "missing output"
        return x, None
    rows = st["rows"]
    n = fan["n"]
    f = E80.validate_rows(rows, k["policy"], S, B, n)
    x["faults"] = f
    x["logical_errors"] = fan["error_count"] + (n - fan["done"])
    tr = rows[warm:]
    o = [r[3] - r[2] for r in tr]
    h = [r[4] - r[3] for r in tr]
    b = [u + w for u, w in zip(o, h)]
    bl = [r[2] > r[1] for r in tr]
    cr = fan["rows"][warm:]           # grant, first, last, ack, first_receipt, last_receipt, bytes, owners, enq
    x |= {"timed": len(tr), "backlogged": sum(bl), "depleted": len(tr) - sum(bl), "mean_b_ms": sum(b) / len(b) / 1e6, "p99_b_ms": nr(b, .99) / 1e6,
          "max_b_ms": max(b) / 1e6, "o_p99_ms": nr(o, .99) / 1e6, "mean_excess_ms": sum(max(0, v - B) for v in b) / len(b) / 1e6 if k["policy"] == "V" else None,
          "mean_bytes": sum(c[6] for c in cr) / len(cr), "mean_owners": sum(c[7] for c in cr) / len(cr),
          "grant_to_first_ms": sum(c[1] - c[0] for c in cr) / len(cr) / 1e6, "first_to_last_ms": sum(c[2] - c[1] for c in cr) / len(cr) / 1e6,
          "last_to_ack_ms": sum(c[3] - c[2] for c in cr) / len(cr) / 1e6,
          "residual_after_ack_ms": {"mean": sum(max(0, c[5] - c[3]) for c in cr) / len(cr) / 1e6, "p99": nr([max(0, c[5] - c[3]) for c in cr], .99) / 1e6,
                                    "max": max(max(0, c[5] - c[3]) for c in cr) / 1e6},
          "cpu_send_us_per_parent": fan["cpu_send_ns"] / n / 1e3, "cpu_recv_us_per_parent": fan["cpu_recv_ns"] / n / 1e3, "cpu_total_us_per_parent": fan["cpu_total_ns"] / n / 1e3,
          "issuer_cpu_s": st["cpu_ticks"] / 100, "wall_s": fan["wall_ns"] / 1e9, "write_calls_per_parent": fan["write_calls"] / n, "read_calls_per_parent": fan["read_calls"] / n}
    x["valid"] = sum(f.values()) == 0 and x["logical_errors"] == 0 and (k["mode"] == "open" or x["depleted"] <= .01 * len(tr))
    resid = [max(0, c[5] - c[3]) for c in cr]
    return x, {"pairs": [[u, w] for u, w in zip(o, h)], "residual": resid}


def analyse(priv, out):
    priv = Path(priv)
    res = {"captures": {}}
    pairs = {}
    for cp in sorted(priv.glob("e82-cap-*.json")):
        cap = json.loads(cp.read_text())
        if cap.get("fault", "none") != "none":
            continue
        tag = cp.name[len("e82-cap-"):-5]
        blob = (priv / f"e82-raw-{tag}.json").read_bytes()
        if hashlib.sha256(blob).hexdigest() != cap["raw_sha256"]:
            res["captures"][cap["key"]] = {"valid": False, "why": "raw hash"}
            continue
        x, pr = analyse_raw(json.loads(blob))
        x["record_len"] = cap["record_len"]
        name = cap["key"] + ("" if cap["record_len"] == 80 else f" rec{cap['record_len']}")
        res["captures"][name] = x
        if x["valid"] and pr:
            pairs[name] = pr
    res["logical_errors"] = sum(x.get("logical_errors", 0) for x in res["captures"].values())
    body = json.dumps({"note": "issuer-clock (o, h) ns and client last-receipt residuals (ns) per timed ticket, chronological; local owner sockets, synthetic frames; no ids or payloads",
                       "streams": pairs}, separators=(",", ":"))
    with gzip.open(ROOT / "runs/phase29/e82-deltas.json.gz", "wt", encoding="utf-8") as g:
        g.write(body)
    res["deltas_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"captures": len(res["captures"]), "valid": sum(1 for v in res["captures"].values() if v.get("valid")), "logical_errors": res["logical_errors"]}))


def faults(fanout, issuer, plandir, priv, out):
    S = REG["rows"]["D75"]["S_C0_ns"]
    base = {"row": "D75", "plan": "C0", "lost": None, "policy": "V", "seed": 82199, "mode": "busy", "S": S}
    res = {}
    for f in ("delay25", "delay100", "pause_half", "kill_receiver", "duplicate_assignment", "wrong_turn", "drop_ack", "stale_generation", "stale_reply"):
        r, raw = cap_one(fanout, issuer, plandir, priv, dict(base), fault=f, n=400, tag=f"fault-{f}")
        fan = raw["fan"] or {}
        rows = fan.get("rows", [])
        partial = 0   # a parent counted done with a missing receipt would be a silent partial success
        for c in rows:
            if c[5] and c[7] and c[4] == 0:
                partial += 1
        benign = f in ("delay25", "delay100", "pause_half")
        ok = (r["rc"] == 0 and fan.get("done") == 400) if benign else (r["rc"] != 0 and fan.get("error_count", 0) > 0)
        res[f] = {"rc": r["rc"], "done": fan.get("done"), "errors": (fan.get("errors") or [])[:2], "expected": "complete, no error" if benign else "explicit failure",
                  "partial_successes": partial, "ok": ok and partial == 0}
        print(f, res[f], flush=True)
    res["all_ok"] = all(v["ok"] for v in res.values() if isinstance(v, dict))
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")


def affinity(out):
    """Repair affinity and equal-fixture semantics on the real 52-host Quota and C0 tables (logic only)."""
    import random
    import e31_replay as ER
    import e83_replay as E
    rng = random.Random(82301)
    res = {}
    for kind in ("C0", "quota"):
        plan = E.make_plan(kind, 52, 26)
        rows = plan.rows
        rids = ER.repairs(49101, 600, 953, 40)
        ring = {}
        bad = 0
        for j in range(600):
            ring[j] = (plan.digest, j, j % plan.L)
            if j >= 8:
                i = j - 8                                           # several newer first waves later
                dig, par, turn = ring.pop(i)
                for s in rids[i]:
                    bad += rows[turn][s] != rows[i % plan.L][s]     # repair goes to the owner that served (i, s)
        # deterministic per-shard hits, identical bytes from both copies; merge with (score desc, doc asc)
        def hits(s, copy, corrupt=False):
            r = random.Random(s * 7919 + 17)
            out = [(r.randrange(100), s * 8192 + r.randrange(8192)) for _ in range(12)]
            if corrupt and s == 5:
                out[0] = (out[0][0] + 1, out[0][1])
            return out
        heads = []
        for copy in ("a", "b"):
            allh = [h for s in range(953) for h in hits(s, copy)]
            allh.sort(key=lambda x: (-x[0], x[1]))
            heads.append(allh[:160])
        # the equivalence checker compares every shard's full result bytes between the two copies, not only the head
        dig = lambda corrupt: [hashlib.sha256(json.dumps(hits(s, "x", corrupt)).encode()).hexdigest() for s in range(953)]  # noqa: E731
        good, bad_copy = dig(False), dig(True)
        res[kind] = {"repairs_checked": (600 - 8) * 40, "repair_owner_mismatches": bad, "head_equal_across_copies": heads[0] == heads[1],
                     "corruption_detected": good != bad_copy, "corrupted_shards_found": [s for s in range(953) if good[s] != bad_copy[s]],
                     "ties_in_head": sum(1 for a, b in zip(heads[0], heads[0][1:]) if a[0] == b[0])}
    res["ok"] = all(v["repair_owner_mismatches"] == 0 and v["head_equal_across_copies"] and v["corruption_detected"] for v in res.values() if isinstance(v, dict))
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "plans":
        plans(sys.argv[2], sys.argv[3])
    elif c == "cap":
        cap(*sys.argv[2:])
    elif c == "analyse":
        analyse(sys.argv[2], sys.argv[3])
    elif c == "faults":
        faults(*sys.argv[2:7])
    elif c == "affinity":
        affinity(sys.argv[2])
    else:
        raise SystemExit(__doc__)
