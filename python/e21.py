"""E21 (E21.md): routing under measured production resource constraints, selected on train2k only.

Quality Q(q, b): E19's judged table at 8.8M (train2k for fitting; dev, DL19, DL20 for evaluation). Production costs per
(q, b), calibrated: the measured mean at budget b on the merged 104.9M web shard under the cap (E17 m = 16; CPU ms and
physical MB read), times the query's relative cost at that budget at 8.8M (its B0 ms over the budget's mean):
    C(q, b) = Cprod(b) * c(q, b) / mean_q c(q, b),   D(q, b) = Dprod(b) * c(q, b) / mean_q c(q, b).
(Per-query disk reads are not measured; D(q, b) is calibrated from the per-budget measurement, as labelled.)
Policy: per query, b = argmax  q_hat(q, b) - lc * C_hat(q, b) - ld * D_hat(q, b), with E19's frozen LightGBM quality
and CPU models (trained on the train split) giving q_hat and the relative cost; (lc, ld) from a fixed grid, chosen on
the validation split (E15's seed 1515) under the constraints on the validation means.
  e21.py fit W PROD1.json [PROD2.json ...]    -> runs/phase21-e21/policies-e21.json
  e21.py eval W                                -> runs/phase21-e21/eval.json
  e21.py budgets RT SET N_DOCS                 -> budgets of every E21 policy for a set's queries (production check)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e15 as E15  # noqa: E402
import e19  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs/phase21-e21"
BUDGETS = (2, 4, 6, 8, 12, 16, 24)
CPU_CAP = 1.04145          # x fixed-4 B0 CPU: the 46-server ceiling in the frozen view (directive 23c section 5.6)
DISK_CAP = {"Q": 4.8269, "Q30": 4.1373}     # MB per shard-query: 46 x 6 GB/s / (953 x 60 or 70 uncached peak q/s)
GRID = np.concatenate([[0.0], np.geomspace(1e-4, 0.1, 11)])   # 12 values per multiplier, 144 combinations


def production(paths):
    """Cprod(b) in units of the same run's fixed-4 B0 CPU (runs on different runner CPUs stay comparable) and Dprod(b)
    in physical MB per query, at E17 m = 16, from one or more E19b summaries (later files win). Returns (C, D, 1.0)."""
    c, d = {}, {}
    for p in paths:
        cfg = json.loads(Path(p).read_text())["configs"]
        base = cfg["fixed4-b0"]["cpu_ms_per_query"]
        for b in BUDGETS:
            k = f"fixed{b}-m16"
            if k in cfg:
                c[b] = cfg[k]["cpu_ms_per_query"] / base
                d[b] = cfg[k].get("cgroup_read_MB_per_query") or cfg[k]["read_MB_per_query"]
    missing = [b for b in BUDGETS if b not in c]
    if missing:
        raise SystemExit(f"no production measurement for budgets {missing}")
    return c, d, 1.0


def models():
    import lightgbm as lgb
    d = ROOT / "runs/phase19-e19"
    return lgb.Booster(model_file=str(d / "policy-e19-quality.lgb")), lgb.Booster(model_file=str(d / "policy-e19-cpu.lgb"))


def predictions(mq, mc, feats, qs):
    X = lambda f: np.array([E15.xrow(f, b) for b in BUDGETS], dtype=np.float64)
    return {q: (mq.predict(X(feats[q])), mc.predict(X(feats[q]))) for q in qs}


def costs(rows, qs, prod_c, prod_d, base):
    """Observed calibrated production costs per (query, budget), in units of fixed-4 B0 CPU and MB."""
    mean_c = {b: float(np.mean([rows[q][b]["ms"] for q in qs])) for b in BUDGETS}
    C = {q: np.array([prod_c[b] * rows[q][b]["ms"] / mean_c[b] / base for b in BUDGETS]) for q in qs}
    D = {q: np.array([prod_d[b] * rows[q][b]["ms"] / mean_c[b] for b in BUDGETS]) for q in qs}
    return C, D


def choose(P, prod_c, prod_d, base, mc_mean, lc, ld):
    """Per query, the budget index maximizing predicted quality - lc * predicted CPU - ld * predicted disk."""
    pc = np.array([prod_c[b] / base for b in BUDGETS]); pd = np.array([prod_d[b] for b in BUDGETS])
    return {q: int(np.argmax(qh - lc * pc * ch / mc_mean - ld * pd * ch / mc_mean)) for q, (qh, ch) in P.items()}


def fit(work, *prod_paths):
    W = Path(work)
    prod_c, prod_d, base = production(prod_paths)
    rows, feats, qs = e19.load_table(W, "train2k")
    rng = np.random.default_rng(1515)
    perm = list(rng.permutation(qs))
    val = set(perm[: len(qs) // 5]); tr = [q for q in qs if q not in val]; va = [q for q in qs if q in val]
    mq, mc = models()
    P = predictions(mq, mc, feats, va)
    Ptr = predictions(mq, mc, feats, tr)
    mc_mean = np.mean([ch for _, ch in Ptr.values()], axis=0)          # mean predicted CPU per budget, train split
    C, D = costs(rows, va, prod_c, prod_d, base)
    # D's choices on the same queries: the comparators' quality and cost
    import e19b
    pol_d = e19b.load_e15_policy(ROOT / "runs/phase15-e15")
    dch = {q: BUDGETS.index(e19b.choose(pol_d, feats[q])) for q in va}
    ev = lambda ch: {"quality": float(np.mean([rows[q][BUDGETS[ch[q]]]["q"] for q in va])),
                     "cpu": float(np.mean([C[q][ch[q]] for q in va])), "disk": float(np.mean([D[q][ch[q]] for q in va])),
                     "budget_mean": float(np.mean([BUDGETS[ch[q]] for q in va]))}
    res = {"budgets": list(BUDGETS), "production_cpu_ms": {str(b): prod_c[b] for b in BUDGETS},
           "production_read_MB": {str(b): prod_d[b] for b in BUDGETS}, "fixed4_b0_cpu_ms": base,
           "cpu_cap": CPU_CAP, "disk_caps": DISK_CAP, "grid": GRID.tolist(), "mc_mean_train": mc_mean.tolist(),
           "D_val": ev(dch)}
    cand = []
    for lc in GRID:
        for ld in GRID:
            ch = choose(P, prod_c, prod_d, base, mc_mean, lc, ld)
            cand.append({"lambda_cpu": float(lc), "lambda_disk": float(ld), **ev(ch)})
    for name, cap in DISK_CAP.items():
        ok = [c for c in cand if c["cpu"] <= CPU_CAP and c["disk"] <= cap]
        res[f"E21-{name}"] = max(ok, key=lambda c: (c["quality"], -c["cpu"], -c["disk"])) if ok else None
    # E21-T: the least CPU whose validation quality is at least D's (and within the nominal disk cap)
    ok = [c for c in cand if c["quality"] >= res["D_val"]["quality"] and c["disk"] <= DISK_CAP["Q"]]
    res["E21-T"] = min(ok, key=lambda c: (c["cpu"], -c["quality"])) if ok else None
    # the fixed-budget comparator: the largest fixed budget within both nominal caps on train2k (all queries)
    Ca, Da = costs(rows, qs, prod_c, prod_d, base)
    fixed_ok = [b for i, b in enumerate(BUDGETS) if np.mean([Ca[q][i] for q in qs]) <= CPU_CAP and np.mean([Da[q][i] for q in qs]) <= DISK_CAP["Q"]]
    res["fixed_comparator"] = max(fixed_ok) if fixed_ok else None
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "policies-e21.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("grid", "mc_mean_train")}, indent=1))


def policy_choices(spec, name, feats, qs):
    mq, mc = models()
    p = spec[name]
    prod_c = {int(b): v for b, v in spec["production_cpu_ms"].items()}; prod_d = {int(b): v for b, v in spec["production_read_MB"].items()}
    P = predictions(mq, mc, feats, qs)
    ch = choose(P, prod_c, prod_d, spec["fixed4_b0_cpu_ms"], np.array(spec["mc_mean_train"]), p["lambda_cpu"], p["lambda_disk"])
    return {q: BUDGETS[i] for q, i in ch.items()}


def evaluate(work):
    import e19b
    W = Path(work)
    spec = json.loads((OUT / "policies-e19.json" if False else OUT / "policies-e21.json").read_text())
    prod_c = {int(b): v for b, v in spec["production_cpu_ms"].items()}; prod_d = {int(b): v for b, v in spec["production_read_MB"].items()}
    base = spec["fixed4_b0_cpu_ms"]
    pol_d = e19b.load_e15_policy(ROOT / "runs/phase15-e15")
    out = {}
    for s in ("devfull", "dl19", "dl20"):
        rows, feats, qs = e19.load_table(W, s)
        C, D = costs(rows, qs, prod_c, prod_d, base)
        choices = {"D": {q: e19b.choose(pol_d, feats[q]) for q in qs}}
        for n in ("E21-Q", "E21-Q30", "E21-T"):
            if spec.get(n):
                choices[n] = policy_choices(spec, n, feats, qs)
        if spec.get("fixed_comparator"):
            choices["fixed"] = {q: spec["fixed_comparator"] for q in qs}
        qd = np.array([rows[q][choices["D"][q]]["q"] for q in qs])
        rec = {}
        for n, ch in choices.items():
            qq = np.array([rows[q][ch[q]]["q"] for q in qs])
            rec[n] = {"quality": float(qq.mean()), "minus_D": float((qq - qd).mean()), "minus_D_ci95": e19.boot_ci(qq - qd),
                      "cpu_vs_fixed4_b0_calibrated": float(np.mean([C[q][BUDGETS.index(ch[q])] for q in qs])),
                      "read_MB_calibrated": float(np.mean([D[q][BUDGETS.index(ch[q])] for q in qs])),
                      "budget_mean": float(np.mean(list(ch.values()))),
                      "budgets": {str(b): sum(v == b for v in ch.values()) for b in BUDGETS},
                      "gap_whole_index": e19.WHOLE[s] - float(qq.mean())}
        out[s] = rec
        print(s, json.dumps({n: (round(v["quality"], 4), round(v["minus_D"], 4), round(v["cpu_vs_fixed4_b0_calibrated"], 3),
                                 round(v["read_MB_calibrated"], 2), round(v["budget_mean"], 1)) for n, v in rec.items()}), flush=True)
    (OUT / "eval.json").write_text(json.dumps(out, indent=1))


def budgets(rt, s, n_docs):
    """For the production check: every E21 policy's budget per query of set `s` (features computed as e19b does)."""
    spec = json.loads((OUT / "policies-e21.json").read_text())
    rt = Path(rt)
    sc = {json.loads(l)["qid"]: json.loads(l)["scores"] for l in open(rt / f"{s}.scores.jsonl")}
    ft, _ = E15.R.load(rt, s, E15.NR)
    queries = dict(l.rstrip("\n").split("\t", 1) for l in open(rt / f"{s}.tsv", encoding="utf-8"))
    stems = {}
    for l in open(rt / f"{s}.qt.jsonl", encoding="utf-8"):
        r = json.loads(l)
        stems[r["qid"]] = [x["df"] for x in r["stems"]]
    feats = {q: E15.features_of(sc[q], *ft[q], queries[q], stems.get(q, []), n_docs=int(n_docs)) for q in queries if q in sc and q in ft}
    for n in ("E21-Q", "E21-Q30", "E21-T"):
        if spec.get(n):
            ch = policy_choices(spec, n, feats, list(feats))
            with open(rt / f"budgets-{n}.tsv", "w") as f:
                for q, b in ch.items():
                    f.write(f"{q}\t{b}\n")
            print(n, "mean budget", round(float(np.mean(list(ch.values()))), 2))


if __name__ == "__main__":
    {"fit": fit, "eval": evaluate, "budgets": budgets}[sys.argv[1]](*sys.argv[2:])
