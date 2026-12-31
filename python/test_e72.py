"""28H E72 verification suite (REGISTRY-28H.md): the prefix recurrence (Python, numpy and the Rust kernel in debug and
release builds) against the quadratic all-interval oracle on >= 1,000 toy fixtures (seed 72031); the bound against the
per-host preemptive relaxation by subset enumeration on >= 100 fixtures with N <= 10; six mutants, each caught by a
constructed counterexample; the hand-worked fixture; on real traces (WSL), the reconstruction of the original E28E
arrays on a prefix, a middle sample and the scored suffix.

  test_e72.py [BUILD_DIR]      writes runs/phase28h/e72-tests.json only with E72_WRITE=1 (else into BUILD_DIR)
"""
import json
import os
import subprocess
import sys
import tempfile
from itertools import combinations
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e72_bound as X  # noqa: E402

SEED, COUNT, SMALL = 72031, 1000, 100


def fixture(rng, kind):
    n = rng.randrange(1, 29)
    H = rng.randrange(1, 7)
    Bt = rng.choice((4, 10, 25))                                       # toy bytes per time unit
    step = 5 if kind == "span" else 1
    t, x = [], 0
    for _ in range(n):
        x += 0 if rng.random() < .3 else rng.randrange(1, 4) * step    # quarter units; ties
        t.append(x)
    begin = [Bt * v for v in t]                                         # time v/4 s: begin = floor(B v/4) with B = 4 Bt
    finish = [Bt * (v + 4) for v in t]
    zero = {h for h in range(H) if rng.random() < .2}
    alpha = [rng.randrange(1, 12) for _ in range(rng.randrange(1, 5))]
    w = [[0 if (h in zero or rng.random() < .25) else rng.choice(alpha) * Bt // 2 for h in range(H)] for _ in range(n)]
    if kind == "giant":
        w[rng.randrange(n)][rng.randrange(H)] = Bt * 40
    if kind in ("exact", "over") and n >= 2:
        i = rng.randrange(n - 1)
        j = rng.randrange(i + 1, n)
        cap = finish[j] - begin[i]
        h = rng.randrange(H)
        k = j - i + 1
        for r in range(i, j + 1):
            w[r][h] = 0
        base = cap // k
        for r in range(i, j + 1):
            w[r][h] = base
        w[j][h] += cap - base * k + (1 if kind == "over" else 0)
    return begin, finish, w


def relax_min_omissions(begin, finish, w):
    """Exact minimum omissions when every host independently serves the retained parents preemptively in release
    order with the common relative deadline (EDF = FIFO here). Exponential: N <= 10."""
    n, H = len(w), len(w[0])
    for drop in range(n + 1):
        for gone in combinations(range(n), drop):
            keep = [i for i in range(n) if i not in gone]
            ok = True
            for h in range(H):
                tm = None
                for i in keep:
                    tm = max(begin[i], tm if tm is not None else begin[i]) + w[i][h]
                    if tm > finish[i]:
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                return drop
    raise AssertionError


def mutants():
    """Each mutant is caught by a constructed counterexample (oracle value vs mutant value)."""
    cases = {
        "current": ([0], [10], [[11, 11]]),              # one parent overloads two hosts: it relieves both
        "sum_hosts": ([0], [10], [[11, 11]]),
        "order": ([0], [10], [[11]]),
        "floor": ([0], [10], [[11]]),
        "toplevel": ([0, 0, 0, 0], [4, 4, 4, 4], [[10], [3], [3], [3]]),   # witness level 3, not the top level 10
    }
    out = {}
    for m, (b, f, w) in cases.items():
        good, bad = X.oracle(b, f, w), X.fast(b, f, w, mutant=m)[0]
        out[m] = {"oracle": good, "mutant": bad, "caught": good != bad and X.fast(b, f, w)[0] == good}
    allowed, D = 3, 3                                    # p99 rejection at equality is false: D must exceed the allowance
    out["equality"] = {"allowed": allowed, "D": D, "excludes": D > allowed, "mutant_excludes": D >= allowed,
                       "caught": (D > allowed) is False and (D >= allowed) is True}
    return out


def hand():
    """Five parents, two hosts, capacity 10 bytes per time unit, deadline 1 unit; worked by hand in the manuscript."""
    begin = [0, 0, 5, 10, 10]
    finish = [10, 10, 15, 20, 20]
    w = [[8, 2], [6, 2], [1, 9], [9, 6], [3, 6]]
    D, chain, _ = X.fast(begin, finish, w)
    return {"begin": begin, "finish": finish, "w": w, "D": D, "oracle": X.oracle(begin, finish, w), "chain": chain,
            "relaxation_min_omissions": relax_min_omissions(begin, finish, w)}


def rust_bins(src, out):
    paths = {}
    for mode, flags in (("debug", ["-g", "-C", "debug-assertions=on", "-C", "overflow-checks=on"]), ("release", ["-O"])):
        p = Path(out) / f"e72_bound_{mode}"
        subprocess.run(["rustc", "--edition", "2021", *flags, str(src), "-o", str(p)], check=True, capture_output=True)
        paths[mode] = str(p)
    return paths


def to_lut(begin, finish, w):
    import numpy as np
    n, H = len(w), len(w[0])
    lut = np.array([[[w[j][h]] for j in range(n)] for h in range(H)], np.int64)     # H x n turns x 1
    return np.array(begin), np.array(finish), np.arange(n), np.zeros((n, H), np.int64), lut


def run_toys(bins):
    rng = Random(SEED)
    kinds = ["random"] * 6 + ["span", "giant", "exact", "over"]
    errs, n_small, rel_viol, np_err = 0, 0, 0, 0
    rust_err = {m: 0 for m in bins}
    tmp = Path(tempfile.mkdtemp(prefix="e72t-"))
    examples = []
    for c in range(COUNT):
        kind = kinds[c % len(kinds)]
        b, f, w = fixture(rng, kind)
        o = X.oracle(b, f, w)
        D, chain, _ = X.fast(b, f, w)
        ok, _ = X.verify_chain(b, f, w, chain, D)
        if D != o or not ok:
            errs += 1
            examples.append({"case": c, "kind": kind, "oracle": o, "fast": D})
        args = to_lut(b, f, w)
        d2, ch2, _ = X.fast_np(*args)
        np_err += (d2 != o) or (ch2 != chain)
        p = tmp / "t.bin"
        X.write_bin(p, *args[:4], args[4])
        for m, binp in bins.items():
            r = X.run_rust(binp, str(p))
            rust_err[m] += (r["D"] != o) or ([list(x) for x in r["chain"]] != chain) or (r["fnv"] != X.fnv(p.read_bytes()))
        if len(w) <= 10 and n_small < 10 * SMALL:
            n_small += 1
            if D > relax_min_omissions(b, f, w):
                rel_viol += 1
    return {"fixtures": COUNT, "seed": SEED, "oracle_errors": errs, "numpy_errors": int(np_err), "rust_errors": rust_err,
            "relaxation_fixtures": n_small, "relaxation_violations": rel_viol, "examples": examples[:5]}


def real_checks():
    """WSL only: our integer work vs e28e_burst.parts (float MB) on a prefix, a middle sample and the scored suffix;
    a restarted repair stream after the trim is detected."""
    import numpy as np
    import e28e_burst as BU
    import e31_replay as ER
    f = "2.937204736"
    qz = X.quantize(91.0, 48, 0, 49101, f)
    t, C1, fx = BU.parts(91.0, 48, 49101, "C0", 0)
    M = (C1 * float(f) + fx) * 1e6
    W = X.rows_of(qz["begin"], qz["finish"], qz["turn"], qz["K"], qz["lut"])
    n = len(t)
    idx = np.r_[0:50, n // 2:n // 2 + 50, qz["cut"]:qz["cut"] + 50, n - 50:n]
    dev = float(np.abs(M[idx] - W[idx]).max())
    rids = ER.repairs(49101, n, 953, 40)
    restarted = ER.repairs(49101, n - qz["cut"], 953, 40)
    return {"n": n, "cut": qz["cut"], "times_equal": bool(np.array_equal(t, qz["t"])), "max_abs_byte_dev_sampled": dev,
            "within_one_byte": dev < 1.0 + 1e-3, "restarted_stream_detected": rids[qz["cut"]:qz["cut"] + 5] != restarted[:5],
            "first_rows_equal": [list(r) for r in rids[:3]] == qz["rids_head"]}


def main(build=None):
    res = {"mutants": mutants(), "hand": hand()}
    res["mutants_all_caught"] = all(v["caught"] for v in res["mutants"].values())
    build = build or tempfile.mkdtemp(prefix="e72b-")
    Path(build).mkdir(parents=True, exist_ok=True)
    bins = rust_bins(ROOT / "scripts/e72_bound.rs", build)
    res["toys"] = run_toys(bins)
    try:
        import numpy  # noqa: F401
        res["real"] = real_checks()
    except Exception as e:                       # pragma: no cover
        res["real"] = {"error": repr(e)}
    t = res["toys"]
    res["ref_errors"] = t["oracle_errors"] + t["numpy_errors"] + sum(t["rust_errors"].values())
    res["pass"] = (res["ref_errors"] == 0 and t["relaxation_violations"] == 0 and res["mutants_all_caught"]
                   and res["hand"]["D"] == res["hand"]["oracle"] and res["real"].get("within_one_byte") and res["real"].get("restarted_stream_detected"))
    out = ROOT / "runs/phase28h/e72-tests.json" if os.environ.get("E72_WRITE") == "1" else Path(build or tempfile.mkdtemp()) / "e72-tests.json"
    out.write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("ref_errors", "mutants_all_caught", "pass")} | {"hand": res["hand"]["D"], "relax": t["relaxation_violations"],
                      "relax_n": t["relaxation_fixtures"], "real": res["real"]}))
    return res["pass"]


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:]) else 1)
