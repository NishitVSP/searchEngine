"""E10 stage 0 report (E10-ADDENDUM.md section 2): 0a coverage, 0b validity and gates.

usage: e10_stage0_report.py OUT      (OUT from scripts/e10-stage0.sh)
"""

import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
KEY = {"dl19": "nDCG@10", "dl20": "nDCG@10", "dev": "MRR@10"}
FINAL = {"dl19": 0.704, "dl20": 0.635, "dev": 0.306}


def runs(path):
    by = {}
    for l in open(path):
        qid, _, d, r, *_ = l.split()
        by.setdefault(qid, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}


print("## 0a: the proposer\n")
print("| Set | Queries | Disabled | No candidate | No pair | **Accepted** |\n|---|---:|---:|---:|---:|---:|")
for s in KEY:
    st = json.loads((out / f"{s}.proposals.stats.json").read_text())
    print(f"| {s} | {st['queries']} | {st['disabled']} | {st['no_candidate']} | {st['no_pair']} | **{st['accepted']}** ({st['accepted'] / st['queries']:.1%}) |")
dev = json.loads((out / "dev.proposals.stats.json").read_text())
print(f"\nCoverage gate: accepted on dev {dev['accepted']:,} vs ≥1,396 required -> **{'pass' if dev['accepted'] >= 1396 else 'FAIL'}**.")
rv = out / "review.tsv"
if rv.exists():
    lab = [l.rstrip("\n").split("\t")[-1] for l in open(rv, encoding="utf-8")][1:]
    yes = sum(x.strip().lower() in ("1", "y", "yes") for x in lab)
    filled = sum(bool(x.strip()) for x in lab)
    print(f"Precision gate: {yes}/{filled} reviewed substitutes preserve intent (≥60/100 required) -> "
          f"**{'pass' if filled == len(lab) and yes >= 60 else ('FAIL' if filled == len(lab) else 'not yet labeled')}**.\n")

if not (out / "dev" / "L.pre.quality.json").exists():
    sys.exit(0)
print("## 0b: exact pools on all 8.8M passages, same MiniLM judge\n")
ex = {s: json.loads((out / s / "exchange.json").read_text()) for s in KEY}
print("| Set | Queries with an exchange | Exchanged slots | L R@160 | E10 R@160 | Δ | L judged | E10 judged | Δ | FINAL |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
q = {}
for s, k in KEY.items():
    g = lambda m, st: json.loads((out / s / f"{m}.{st}.quality.json").read_text())
    lp, ep, lj, ej = g("L", "pre")["R@160"], g("E10", "pre")["R@160"], g("L", "judged")[k], g("E10", "judged")[k]
    q[s] = (lp, ep, lj, ej)
    print(f"| {s} | {ex[s]['with_exchange']}/{ex[s]['queries']} | {ex[s]['exchanged_slots']} | {lp:.4f} | {ep:.4f} | {ep - lp:+.4f} | "
          f"{lj:.4f} | {ej:.4f} | {ej - lj:+.4f} | {FINAL[s]:.3f} |")
same = {s: runs(out / s / "L.trec") == runs(out / s / "W-pre.trec") for s in KEY}
sets = {s: all(set(a) == set(runs(out / s / "W-pre.trec").get(qid, [])) for qid, a in runs(out / s / "L.trec").items()) for s in KEY}
print(f"\nValidity, L = W (BM25 top 160 from se search): identical order {same}; identical sets {sets}.")
g1 = q["dev"][1] - q["dev"][0] >= 0.003
g2 = q["dev"][3] - q["dev"][2] >= 0
g3 = all(q[s][1] - q[s][0] >= -0.005 for s in ("dl19", "dl20"))
print(f"\nGates: dev R@160 gain ≥ .003: **{'pass' if g1 else 'FAIL'}**; dev MRR@10 change ≥ 0: **{'pass' if g2 else 'FAIL'}**; "
      f"no DL set loses > .005 R@160: **{'pass' if g3 else 'FAIL'}**. Stage 0b {'PASSES' if g1 and g2 and g3 else 'FAILS: E10 stops; finish W against FINAL'}.")
(out / "summary.json").write_text(json.dumps({"proposer": dev, "pools": q, "exchange": ex, "valid_same_order": same, "valid_same_sets": sets,
                                              "gates": {"dev_r160": g1, "dev_mrr": g2, "dl_r160": g3}}, indent=1))
