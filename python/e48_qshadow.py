"""E48 (27B) secondary shadow (directive 4.6): the same out-of-fold models at the existing Q budgets (budgets-E21-Q per
shard, the frozen routes), exact overlap identity against the whole-domain head H. No new model, no tuning; the
features keep the Q+3 realized size (b / n) the models were fitted with, so this is a transfer check of the order.
  e48_qshadow.py OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e48_eval as E  # noqa: E402

HOME = Path.home()


def main(out):
    d = {k: v for k, v in np.load(HOME / "se-runs/e48/data.npz").items()}
    qids = [l.split("\t", 1)[0] for l in open(HOME / "se-runs/e27/t2ktrain.tsv", encoding="utf-8")]
    nq, NSH = len(qids), 14
    bq = np.zeros((nq, NSH), np.int64)
    for s in range(NSH):
        W = HOME / f"se-runs/e27/t2ktrain/w/{s}"
        B = dict((l.split()[0], int(l.split()[1])) for l in open(W / "budgets-E21-Q.tsv"))
        ub = {json.loads(l)["qid"]: json.loads(l)["ub"] for l in open(W / "q.feat.jsonl")}
        route = {l.split("\t")[0]: [int(x) for x in l.rstrip("\n").split("\t")[1].split(",") if x] for l in open(W / "q.route")}
        for qi, q in enumerate(qids):
            b = B.get(q, 4)
            el = [r for r in route[q] if ub[q][r] > 0]
            bq[qi, s] = len(el) if b == 0 else min(b, len(el))
    dq = dict(d)
    dq["b"] = bq[d["q"], d["s"]].astype(np.int32)
    y = d["y"].astype(np.int64)
    sel = {"R": E.select(dq, None)}
    for a in ("M", "W", "I"):
        sel[a] = E.select(dq, np.load(HOME / f"se-runs/e48/oof-{a}.npy"))
    ov = {a: np.bincount(d["q"], weights=y * v, minlength=nq).astype(np.int64) for a, v in sel.items()}
    H = d["per_q"][:, 2].astype(np.int64)
    den = int((H - ov["R"]).sum())
    G = {a: float((ov[a] - ov["R"]).sum() / den) for a in ov}
    res = {"budget": "E21-Q", "visited_Q": int(bq.sum()), "visited_Q3": int(d["per_q"][:, 0].sum() * 0 + np.bincount(d["q"] * NSH + d["s"], weights=E.select(d, None)).sum()),
           "R_overlap": int(ov["R"].sum()), "missing_H_at_Q": den, "G": G, "net_hits": {a: int((ov[a] - ov["R"]).sum()) for a in ov},
           "coverage_160": {a: float(ov[a].sum() / H.sum()) for a in ov},
           "note": "secondary shadow calculation; models fitted at Q+3 sizes; not a gate"}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
