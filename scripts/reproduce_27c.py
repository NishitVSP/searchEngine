#!/usr/bin/env python3
"""27C: one exact reproduction command per measured stage, and the offline reviewer check.

  python3 scripts/reproduce_27c.py            print the commands and which local inputs are present (nothing runs)
  python3 scripts/reproduce_27c.py --check    offline, CPU only: verify.py --claims-only, test_e27c.py (aggregates
                                              recomputed: G denominators, gates, certificate arithmetic, pair ratios,
                                              price gate; negative mutations), test_e54.py; test_e53 / test_e55 / the
                                              E56 fixtures when numpy is installed
  python3 scripts/reproduce_27c.py --replay   deterministic replays that need numpy: the E55 held-out bootstrap from the
                                              anonymized per-query rows, and one E56 certificate (75 Q spread lost 0,
                                              seed 49101) from the committed 25B trace
Private inputs are listed by hash in runs/phase27c/inputs.sha; the laptop stages read them from the WSL home.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
R = HOME / "se-runs"
SC = "C:/Users/LENOVO/AppData/Local/Temp/se-27c-9ec892e"
STAGES = [
    ("E53 stable matrices, fits, gates (laptop, training 1,600)", [R / "e48/data.npz", R / "e27/t2ktrain"],
     f"python3 python/e53_stable.py --set t2ktrain --work WORK --phase build && ... --phase fit && ... --phase eval --out runs/phase27c/e53-gates.json"),
    ("E53 parity: Rust reconstruction, fast vs reference, e48-predict vs LightGBM", [R / "e23b-v1"],
     "cargo build --release -p se && se e53-features --index p0/idx --queries t2ktrain.tsv --route q.route --budgets BUDGET --cutoff 25 --out F --compare-fast"),
    ("E53 serving check on a v1 copy", [R / "e23b-v1"], "se e40-sidecar --index COPY && se e48-check --index COPY ... --budgets budgets-E21-Q.tsv --ref-budgets budgets-q3.tsv --model runs/phase27c/models/I-full.txt"),
    ("E53 training retrieval and judgment", [R / "e40/judge-t2ktrain"],
     "python3 python/e53_stable.py --phase routes ...; bash scripts/e55-local.sh t2ktrain ARM ROUTES BUDGET WORK; python3 python/e55_heads.py ...; "
     "python3 python/e55_score.py prep|tokens|score_new|validate|score --set t2ktrain --arms R3,C,H,R0,I3,W3,I0,W0 --stat xorshift48051"),
    ("E54 runners A and B (104.9M shard, run 52233019733)", [], "gh workflow run e54-router   # ARM=I3 and ARM=I0 matrix; python3 python/e54_account.py summarize"),
    ("E55 held-out routes (blind) and judged panels", [R / "e40"],
     "python3 python/e53_stable.py --phase heldout --set SET --work WORK; scripts/e55-local.sh; python3 python/e55_heads.py; python3 python/e55_score.py ... --stat pcg64"),
    ("E56 deadline certificates", [ROOT / "runs/phase25b/replay/traces.json.gz"], "python3 python/e56_disk.py run runs/phase27c/e56-disk.json --rows all --fifo"),
    ("E57 frontier accounting", [], "python3 python/e57_frontier.py runs/phase27c/e57-frontier.json runs/phase27c/e54-A.json runs/phase27c/e54-B.json"),
    ("E57 optional queue screen and band (WSL, E31_POOL=2)", [ROOT / "runs/phase25b/replay/traces.json.gz"],
     "python3 python/e57_screen.py OUT --views historical && python3 python/e57_screen.py OUT --views historical,matched --band"),
    ("E55 reporting rows and summary", [R / "e40"], "python3 python/e55_report.py WORK runs/phase27c && python3 python/e27c_summary.py"),
]


def has_numpy():
    try:
        import numpy  # noqa: F401
        return True
    except ImportError:
        return False


def bootstrap_replay():
    """The E55 held-out bootstrap from the published anonymized per-query rows: PCG64 seeds 55002-55004, 20,000 draws in
    blocks of 64, nearest-rank percentiles; must equal runs/phase27c/e55-heldout.json."""
    import gzip
    import json
    from math import ceil
    import numpy as np
    H = json.loads((ROOT / "runs/phase27c/e55-heldout.json").read_text())
    bad = 0
    for st, seed in (("dev", 55002), ("dl19", 55003), ("dl20", 55004)):
        rows = [l.rstrip("\n").split("\t") for l in gzip.open(ROOT / f"runs/phase27c/e55-perquery-{st}.tsv.gz", "rt")]
        head, rows = rows[0], rows[1:]
        col = {a: np.array([float(r[head.index(f"{a}_score")]) for r in rows]) for a in ("R3", "C", "H", "R0", "I0", "W0")}
        n = len(rows)
        g = np.random.Generator(np.random.PCG64(seed))
        idx = np.concatenate([g.integers(0, n, size=(64, n), dtype=np.int64) for _ in range(20000 // 64 + 1)])[:20000]
        for k, v in H["sets"][st]["diffs"].items():
            x, y = k.split("-")
            d = col[x] - col[y]
            m = np.sort(d[idx].mean(1))
            pct = [float(m[ceil(len(m) * p) - 1]) for p in (.025, .05, .95, .975)]
            ok = abs(float(d.mean()) - v["mean"]) < 1e-9 and all(abs(a - b) < 1e-9 for a, b in zip(pct, v["pct"]))
            bad += not ok
            if not ok:
                print("bootstrap mismatch", st, k, pct, v["pct"])
    print("bootstrap replay", "ok" if not bad else f"{bad} mismatches")
    return int(bad > 0)


def main():
    if "--check" in sys.argv:
        rc = subprocess.call([sys.executable, str(ROOT / "scripts/verify.py"), "--claims-only"])
        rc |= subprocess.call([sys.executable, "-B", str(ROOT / "python/test_e27c.py")])
        rc |= subprocess.call([sys.executable, "-B", str(ROOT / "python/test_e54.py")])
        if has_numpy():
            for t in ("python/test_e53.py", "python/test_e55.py"):
                rc |= subprocess.call([sys.executable, "-B", str(ROOT / t)])
            rc |= subprocess.call([sys.executable, "-B", str(ROOT / "python/e56_disk.py"), "test"])
        return rc
    if "--replay" in sys.argv:
        rc = bootstrap_replay()
        code = ("import sys; sys.path.insert(0, 'python'); import e56_disk as D; t, M, lam = D.demand(75, 'Q', 46, .40, 49101, 'spread', 0); "
                "b, picked, n = D.certificate(t, M); print({'parents': len(t), 'late_lower_bound': b}); assert len(t) == 160436 and b == 441")
        return rc | subprocess.call([sys.executable, "-B", "-c", code], cwd=ROOT)
    for name, needs, cmd in STAGES:
        tag = "runner or committed inputs" if not needs else ("inputs present" if all(p.exists() for p in needs) else "inputs missing")
        print(f"[{tag}] {name}\n    {cmd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
