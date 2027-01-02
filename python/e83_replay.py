"""Round 29 E83 (REGISTRY-29.md): schedule-aware coupled replay with explicit immutable plans and grant clocks.

The unchanged E73 kernel (scripts/e73_kernel.rs, binary from 28J) runs every cell. What changes per cell is passed
explicitly, never through globals:
  plan    an immutable owner table (rows x 953, period L) for one fleet state; repairs use the original parent's row
  clock   policy F/I/A/C/W/V with S, B and a named timing source of paired (o, h) ns, offset (7919 s + 97) mod L
The latency origin stays the offered arrival; gate load = rate x the clock's saturated interval (e79_gate).
"""
import gzip
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e73_replay as X  # noqa: E402
import e75_gate as EG  # noqa: E402
import e76_replay as R  # noqa: E402
import e79_gate as G79  # noqa: E402

NS = 10**9
REG = json.loads((ROOT / "docs/registry-29.json").read_text())
ROWS = REG["rows"]
SCN = {"D32": "treatment_d32", "A1": "historical_jobs12"}


@dataclass(frozen=True)
class Plan:
    kind: str            # C0, spread, packed, quota, shuffle
    H: int
    lost: object
    rows: tuple          # tuple of tuples
    digest: str

    @property
    def L(self):
        return len(self.rows)


def _digest(rows):
    return hashlib.sha256(np.asarray(rows, dtype="<u2").tobytes()).hexdigest()


def make_plan(kind, H, lost, tabledir=None):
    import e34_replay as E
    if kind in ("C0", "spread", "packed"):
        rows = E.schedules(H, lost)[kind]
    elif kind in ("quota", "shuffle"):
        import e81_check as K
        import e34_plan as P
        import e81_quota as Q
        td = tabledir or os.environ.get("R29_TABLES")
        f = Path(td) / f"{kind}-{H}-{'h' if lost is None else lost}.bin" if td else None
        pairs = [tuple(p) for p in P.e24_pairs(H)[0]]
        if f is not None and f.exists():
            blob = f.read_bytes()
        else:                                   # rebuild deterministically from committed code (reviewer / CI path)
            rows0, info = Q.table(pairs, H, lost)
            if rows0 is None:
                raise ValueError(f"no quota table for {H} {lost}: {info}")
            if kind == "shuffle":
                rows0, _ = Q.shuffle_rows(rows0, H, lost)
            blob = Q.encode(rows0, pairs, H, lost)
        if kind == "quota":
            ok, why, _ = K.check_state(blob, pairs, H, lost, Q.generation_digest(pairs, H, lost))
            if not ok:
                raise ValueError(f"quota table rejected: {why}")
        rows = Q.decode(blob)["rows"]
    else:
        raise ValueError(kind)
    rows = tuple(tuple(int(h) for h in r) for r in rows)
    import e49_capacity as C
    pl = C.placement(H)
    C.check_plan([list(r) for r in rows], pl, lost, H)
    return Plan(kind, H, lost, rows, _digest(rows))


_MASTER_V = {}


def _inputs_explicit(spec):
    """e73_replay.inputs line for line, with the arrival master chosen explicitly (SCV v) instead of patched globals."""
    import e31_replay as ER
    import e76_sens as SV
    import queue25a as QA
    T = ER._traces(spec["traces"])
    seed, rate, v = spec["seed"], spec["rate"], spec["scv"]
    pol, an = T["policy_ms"], T["analysis_ms_per_shard"]
    A = T["arms"][spec.get("arm", "UQ")]
    rep = T["repair"][spec.get("rep", "Q")]
    if (seed, v) not in _MASTER_V:
        _MASTER_V.clear()
        _MASTER_V[(seed, v)] = SV.common_parents_v(seed, v, QA.MAX_RATE)
    arr = list(QA.at_rate(_MASTER_V[(seed, v)], rate, len(pol)))
    times = [a for a, _ in arr]
    ids = [i for _, i in arr]
    mult = spec.get("mult", 1.0) * spec.get("g", 1.0)
    mf, mr = spec.get("mult_first", 1.0), spec.get("mult_rep", 1.0)
    ar = spec.get("arm_ratio", 1.0)
    if spec.get("mf_arm_only"):
        first = [mult * (mf * ar * A[i] + pol[i] + an) for i in ids]
    else:
        first = [mult * mf * (ar * A[i] + pol[i] + an) for i in ids]
    rms = [mult * mr * rep[i] for i in ids]
    return T, times, ids, first, rms, None


def base_inputs(spec):
    if spec.get("scv") not in (None, 4):
        return _inputs_explicit(spec)
    return X.inputs({k: v for k, v in spec.items() if k not in ("schedule", "scv", "overlap_loss")})


def inputs_plan(spec, plan):
    """e73_replay.inputs with the owner rows taken from the explicit plan (state checked)."""
    if plan.H != spec["hosts"] or plan.lost != spec.get("lost"):
        raise ValueError("plan does not match the cell's fleet state")
    T, times, ids, first, rms, _ = base_inputs(spec)
    return T, times, ids, first, rms, [list(r) for r in plan.rows]


def index_plan(binp, spec, scratch, release_s, plan):
    """e76_replay.index_with with an explicit plan; returns T, times, ids, r (with the payload plan digest)."""
    T, times, ids, first, rms, rows = inputs_plan(spec, plan)
    n, H = len(times), spec["hosts"]
    dk = spec.get("disk") or {}
    f = dk.get("f", 0.0)
    if dk.get("corr"):
        u = X.corr_u(first, ids, T, spec, permute=73031 if dk["corr"] == "permuted" else None)
        f_mb = f * u * dk.get("f_scale", 1.0)
    else:
        f_mb = np.full(n, f * dk.get("f_scale", 1.0))
    mode = dk.get("mode", 1 if f > 0 else 0)
    ev, owner = X.evidence_maps(H, spec.get("lost"))
    r_mb = dk.get("r", X.R_MB if f > 0 else 0.0) * dk.get("r_scale", 1.0)
    z_mb = X.Z_MB if mode else 0.0
    if mode != 1:
        ev = [0.0] * H
    rids = X.repairs_np(spec["seed"], n)
    at = times if release_s is None else release_s
    if len(at) != n:
        raise ValueError("release length")
    tag = f"{os.getpid()}-{time.time_ns()}"
    tmp = os.environ.get("E76_TMP") or scratch
    pin, pout = Path(tmp) / f"e76-{tag}.in", Path(tmp) / f"e76-{tag}.out"
    X.write_in(pin, at, first, rms, f_mb, rows, rids, ev, owner, mode, 160 if mode == 2 else 0, X.ev_key(spec["seed"]),
               spec.get("smt", 1.31), dk.get("bw", 6000.0) if f > 0 else float("inf"), r_mb, z_mb, spec.get("outside_ms", 0.0) / 1000.0,
               3 if spec.get("overlap_loss") else 0)
    raw = pin.read_bytes()
    t0 = time.time()
    try:
        r = X.run_kernel(binp, str(pin), str(pout))
    finally:
        pin.unlink(missing_ok=True)
        pout.unlink(missing_ok=True)
    # the payload's owner table must be this plan's, byte for byte
    L, S_ = len(rows), len(rows[0])
    hdr = 4 + 4 + 8 + 4 * 7 + 8 + 5 * 8
    off = hdr + 8 * n * 4
    table = raw[off:off + 2 * L * S_]
    if hashlib.sha256(table).hexdigest() != plan.digest:
        raise ValueError("kernel payload table differs from the plan")
    r["kernel_s"] = time.time() - t0
    r["f_mb_sum"] = float(np.sum(f_mb))
    r["plan_digest"] = plan.digest
    r["_rids"] = rids
    return T, times, ids, r


def clock_release(times, policy, S, B, pairs, offset, svc=None, hop=None, add_ns=0, resid=None):
    """Release times (s) on the ACK boundary for policy F/I/A/C/W/V, plus the clock rows (ns). With resid (the measured
    client last-receipt residual per ticket, aligned with pairs), the index release is ACK + residual with an ordinal
    prefix max (FIFO transport); the issuer history is unchanged."""
    if policy == "F":
        return None, None
    a = [EG.to_ns(t) for t in times]
    elig = EG.issuer(a, EG.ISSUER_NS if svc is None else svc, EG.HOP_NS if hop is None else hop)
    pp = [(o, h + add_ns) for o, h in pairs] if add_ns else pairs
    rows = G79.schedule(policy, elig, pp, offset, S, B if policy == "V" else None)
    if resid:
        L = len(resid)
        rel, m = [], 0
        for j, x in enumerate(rows):
            m = max(m, x[2] + resid[(offset + j) % L])
            rel.append(m / NS)
    else:
        rel = [x[2] / NS for x in rows]
    if any(r < t for r, t in zip(rel, times)) or any(rel[j] < rel[j - 1] for j in range(1, len(rel))):
        raise ValueError("release before arrival or out of order")
    return rel, rows


def interval_ns(policy, S, B, pairs, add_ns=0):
    if policy == "F":
        return None
    pp = [(o, h + add_ns) for o, h in pairs] if add_ns else pairs
    return G79.saturated_interval(policy, S, pp, B if policy == "V" else None) if policy != "I" else float(S)


def per_host_work(r, plan, spec, rids):
    """Independent per-host first-wave and repair call counts from the plan and keyed repairs (not from the kernel)."""
    n = len(r["done"])
    H = spec["hosts"]
    first = np.zeros(H, np.int64)
    rep = np.zeros(H, np.int64)
    rows = np.asarray(plan.rows, np.int64)
    turn = np.arange(n) % plan.L
    cnt = np.zeros((plan.L, H), np.int64)
    for t in range(plan.L):
        np.add.at(cnt[t], rows[t], 1)
    first = cnt[turn].sum(axis=0)
    own = rows[turn[:, None], np.asarray(rids, np.int64)]
    np.add.at(rep, own.ravel(), 1)
    return first, rep


KEEP = ("p50", "p95", "p99", "p999", "max_ms", "judge_p99", "max_host_util", "max_disk_util", "rho_coord", "rho_gpu", "growing", "admit_p99_ms",
        "admit_growing", "gate_util", "gate_backlog_max", "passes", "passes_e76", "parents", "scored", "mean_ms")


def cell(args):
    """One kernel run, evaluated at each active judge count. args: dict with binp, spec, plan, policy, S, B, pairs,
    offset, actives, scratch, svc, add_ns, label."""
    a = args
    spec, plan = a["spec"], a["plan"]
    times = base_inputs(spec)[1]
    rel, rows = clock_release(times, a["policy"], a["S"], a["B"], a["pairs"], a["offset"], a.get("svc"), None, a.get("add_ns", 0), a.get("resid"))
    T, times, ids, r = index_plan(a["binp"], spec, a["scratch"], rel, plan)
    if spec.get("coord_extra_ms"):           # cost-audit sensitivity: measured fan-out CPU added to every coordinator service
        T = dict(T, coord_ms=[c + spec["coord_extra_ms"] for c in T["coord_ms"]])
    gate = interval_ns(a["policy"], a["S"], a["B"], a["pairs"], a.get("add_ns", 0))
    w = R.work(r, spec)
    first, rep = per_host_work(r, plan, spec, r["_rids"])
    n = len(times)
    checks = {"first_calls": int(first.sum()) == n * 953, "repair_calls": int(rep.sum()) == n * 40,
              "lost_idle": spec.get("lost") is None or (first[spec["lost"]] == 0 and rep[spec["lost"]] == 0)}
    out = []
    for act in a["actives"]:
        m = R.metrics(spec, T, times, ids, r, rel, act, gate)
        m.pop("_lat", None)
        row = {k: spec.get(k) for k in ("seed", "rate", "lost", "view", "tick")} | {"policy": a["policy"], "plan": plan.kind, "plan_digest": plan.digest[:16],
                                                                                    "active": act, "offset": a["offset"], "label": a.get("label"), "S": a["S"], "B": a["B"]}
        row |= {k: m[k] for k in KEEP}
        row |= {"disk_MB": w["disk_MB_executed"], "cpu_s": w["cpu_busy_s"], "f_mb_sum": w["f_mb_sum"], "first_per_host_max": int(first.max()),
                "work_checks": all(checks.values())}
        if rows is not None:
            wr = [x[1] for x in rows]
            row["min_write_gap_ns"] = int(min(wr[j] - wr[j - 1] for j in range(1, len(wr))))
            row["early_vs_prev_ack"] = int(sum(rows[j][1] < rows[j - 1][2] for j in range(1, len(rows))))
        out.append(row)
    return out


def spec_for(row, view, lost, tick, seed, rate_override=None, extra=None):
    q, H, Gp = ROWS[row]["q"], ROWS[row]["H"], ROWS[row]["G"]
    tr = X.traces_path(os.environ["E73_SCRATCH"])
    b = X.base_spec(tr, q, H, Gp, view, SCN[ROWS[row]["input"]]) | {"seed": seed, "rate": round(2 * q * .6 + tick, 4) if rate_override is None else rate_override,
                                                                  "scenario": SCN[ROWS[row]["input"]], "tick": tick}
    if lost is not None:
        b["lost"] = lost
    if extra:
        b = b | extra
    return b


def offset_for(seed, L):
    return (7919 * seed + 97) % L


def run_pool(jobs, workers=None, stop_first=False, chunk=40):
    from multiprocessing import Pool
    out = []
    with Pool(int(workers or os.environ.get("E31_POOL", "2"))) as pool:
        for k in range(0, len(jobs), chunk):
            out += [c for r in pool.map(cell, jobs[k:k + chunk], chunksize=1) for c in r]
            if stop_first and any(not c["passes_e76"] for c in out):
                break
    return out


def ckey(c):
    return (c["view"], c["lost"], c["tick"], c["seed"], c["active"])


def atomic_write(path, obj):
    p = Path(path)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1) + "\n", newline="\n")
    tmp.replace(p)


def save_cells(path, cells):
    with gzip.open(path, "wt") as g:
        g.write(json.dumps(cells))
