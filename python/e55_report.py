"""27C E55 reporting (after the single evaluation; no selection): anonymized per-query rows and the descriptive tables.

  e55_report.py WORK OUTDIR        (WSL: reads WORK/heads, the merged judge logits and the archived qrels)
Writes OUTDIR/e55-perquery-SET.tsv.gz (ordinal = position in the sorted canonical query-ID strings; no query text or
document IDs) and OUTDIR/e55-report.json: H coverage at 1/10/40/80/160, positive-bearing rate, macro recall@160,
judged@10, signed H gap, fraction of the R3->H gap closed, new positives relative to R3 inside and outside H.
"""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e55_score as S  # noqa: E402

ARMS = ["R3", "C", "H", "R0", "I0", "W0"]
DEPTHS = (1, 10, 40, 80, 160)


def main(work, outdir):
    from e40_eval import QRELS
    from e40_judge import graded, ndcg10
    rep = {}
    for st in ("t2kval", "dev", "dl19", "dl20"):
        L = S.lists(work, st, ARMS)
        z = S.cached(st)
        W = Path(work) / f"judge-{st}"
        if (W / "judge.tsv").exists():
            for l in open(W / "judge.tsv"):
                s, q, d, v = l.split()
                z.setdefault((q, d), float(v))
        rel = graded(QRELS[st][0])
        dl = st.startswith("dl")
        thr = 2 if dl else 1
        qs = sorted(q for q in L["R3"] if q in rel and (not dl or any(g > 0 for g in rel[q].values())))
        assert len(qs) == S.COUNTS[st]
        cols = ["ord"] + [f"{a}_{c}" for a in ARMS for c in ("score", "pos_hit", "pos_recall", "judged10", "h1", "h10", "h40", "h80", "h160")]
        rows = []
        agg = {a: {"score": 0.0, "pos_hit": 0, "recall": 0.0, "judged10": 0.0, "h": [0.0] * len(DEPTHS), "new_in_H": 0, "new_beyond_H": 0}
               for a in ARMS}
        for i, q in enumerate(qs):
            R = rel[q]
            P = {d for d, g in R.items() if g >= thr}
            Hl = [int(d) for d in L["H"][q]]
            r3 = {int(d) for d in L["R3"][q]}
            Hs = set(Hl)
            row = [i]
            for a in ARMS:
                ids = L[a][q]
                order = [int(d) for _, _, d in sorted((-z[(q, str(d))], j, int(d)) for j, d in enumerate(ids))]
                sc = ndcg10(order, R) if dl else S.mrr10(order, P)
                s = {int(d) for d in ids}
                hit = int(bool(s & P))
                recall = len(s & P) / len(P) if P else 0.0
                jud = sum(1 for d in order[:10] if d in R) / 10
                hk = [len(s & set(Hl[:k])) / min(k, len(Hl)) if Hl else 0.0 for k in DEPTHS]
                new = (s & P) - r3
                A = agg[a]
                A["score"] += sc; A["pos_hit"] += hit; A["recall"] += recall; A["judged10"] += jud
                A["h"] = [x + y for x, y in zip(A["h"], hk)]
                A["new_in_H"] += len(new & Hs); A["new_beyond_H"] += len(new - Hs)
                row += [round(sc, 10), hit, round(recall, 10), jud] + [round(x, 10) for x in hk]
            rows.append(row)
        n = len(qs)
        with gzip.open(Path(outdir) / f"e55-perquery-{st}.tsv.gz", "wt", newline="\n") as f:
            f.write("\t".join(cols) + "\n")
            for r in rows:
                f.write("\t".join(map(str, r)) + "\n")
        out = {}
        for a in ARMS:
            A = agg[a]
            out[a] = {"mean": A["score"] / n, "positive_bearing": A["pos_hit"], "positive_hit_rate": A["pos_hit"] / n,
                      "macro_recall160": A["recall"] / n, "judged_at_10": A["judged10"] / n,
                      "H_coverage": {str(k): v / n for k, v in zip(DEPTHS, A["h"])},
                      "new_positives_vs_R3": {"inside_H": A["new_in_H"], "beyond_H": A["new_beyond_H"]}}
        h, r3 = out["H"]["mean"], out["R3"]["mean"]
        for a in ARMS:
            out[a]["signed_H_gap"] = out[a]["mean"] - h
            out[a]["R3_to_H_gap_closed"] = (out[a]["mean"] - r3) / (h - r3) if h - r3 > 0 else None
        rep[st] = {"queries": n, "metric": "nDCG@10" if dl else "MRR@10", "arms": out}
        print(st, {a: round(out[a]["mean"], 5) for a in ARMS}, "I0 gap closed", round(out["I0"]["R3_to_H_gap_closed"], 3), flush=True)
    (Path(outdir) / "e55-report.json").write_text(json.dumps(rep, indent=1) + "\n", newline="\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
