"""E46 (27A, REGISTRY-27A.md): depth 160 / 144 / 128 as a degraded tier, from cached logits only.

R and C lists are sliced in lexical input order (before sorting by logit) and judged within the slice; each depth is
compared with the same arm at 160 on identical queries. Full 160 must reproduce the archived means within 1e-8. Paired
bootstrap: 27A xorshift32, 20,000 draws, seed 270037 per set. Run in WSL.

  e46_depth.py OUT.json
"""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e40_judge as J  # noqa: E402
from e27a_ref import paired_delta  # noqa: E402

HOME = Path.home()
E40 = HOME / "se-runs/e40"


def main(out):
    from e40_eval import QRELS
    pub = {s: json.loads(Path(f"runs/phase26a/e40-{s}.json").read_text())["means"] for s in ("dev", "dl19", "dl20")}
    res = {}
    for s in ("dev", "dl19", "dl20"):
        L = json.load(gzip.open(E40 / f"out/{s}-lists.json.gz", "rt"))
        z = J.logits(E40 / f"judge-{s}")
        rel = J.graded(QRELS[s][0])
        dl = s.startswith("dl")
        per = {}
        missing = 0
        for q in sorted(L):
            if q not in rel or (dl and not any(g > 0 for g in rel[q].values())):
                continue
            Rq = rel[q]
            for arm in ("R", "C"):
                for dep in (160, 144, 128):
                    ids = L[q][arm][:dep]
                    if any((q, str(d)) not in z for d in ids):
                        missing += 1
                        continue
                    order = [d for _, _, d in sorted((-z[(q, str(d))], i, d) for i, d in enumerate(ids))]
                    v = J.ndcg10(order, Rq) if dl else J.mrr10(order, {d for d, g in Rq.items() if g >= 1})
                    per.setdefault((arm, dep), []).append(v)
        n = len(per[("R", 160)])
        m = {f"{a}{d}": sum(v) / n for (a, d), v in per.items()}
        d = {}
        for a in ("R", "C"):
            for dep in (144, 128):
                mean, lo2, lo1, hi1, hi2 = paired_delta(per[(a, dep)], per[(a, 160)])
                d[f"{a}{dep}-{a}160"] = {"mean": mean, "lo95_two": lo2, "lo95_one": lo1, "hi95_one": hi1, "hi95_two": hi2}
        res[s] = {"queries": n, "missing_pairs_lists": missing, "means": m, "deltas": d,
                  "reproduces_160": {a: abs(m[f"{a}160"] - pub[s][a]) < 1e-8 for a in ("R", "C")}}
        print(s, json.dumps({"means": {k: round(v, 5) for k, v in m.items()}, "R128": round(d["R128-R160"]["mean"], 5),
                             "C128": round(d["C128-C160"]["mean"], 5), "repro": res[s]["reproduces_160"], "missing": missing}), flush=True)
    r128 = {s: -res[s]["deltas"]["R128-R160"]["mean"] for s in res}
    res["gate_R128"] = {"loss": r128, "passes": r128["dev"] <= 0.003 and r128["dl19"] <= 0.005 and r128["dl20"] <= 0.005}
    res["F24_C128_minus_C160_dev"] = res["dev"]["deltas"]["C128-C160"]["mean"]
    Path(out).write_text(json.dumps(res, indent=1), newline="\n")
    print(json.dumps(res["gate_R128"]), "F24", res["F24_C128_minus_C160_dev"])


if __name__ == "__main__":
    main(*sys.argv[1:])
