"""27C E55 release: the eligibility JSON keyed by budget, written and committed before any t2kval judgment is read.

  python3 python/e27c_eligibility.py            writes runs/phase27c/eligibility.json from the committed E53/E54 files
An arm is eligible only when every E53 item at its budget and its own E54 price gate pass. W is never eligible as a
treatment (diagnostic only); a failed arm stays closed for every later set.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase27c"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    g = json.loads((P / "e53-gates.json").read_text())
    par = json.loads((P / "e53-parity.json").read_text())
    tj = json.loads((P / "e53-train-judge.json").read_text())
    jobs = {"I3": ("A", P / "e54-A.json"), "I0": ("B", P / "e54-B.json")}
    out = {"written_before_t2kval": True, "inputs_sha_file": sha(P / "inputs.sha"),
           "models": {"I-full": {"sha256": sha(P / "models/I-full.txt"), "fnv64": "7f75aef7eec26979"},
                      "W-full": {"sha256": sha(P / "models/W-full.txt"), "fnv64": "9da89054dd730b80"}},
           "budgets": {}, "eligible": [], "diagnostic_only": ["W3", "W0"], "controls": ["R3", "C", "H", "R0"]}
    for arm, b in (("I3", "Q3"), ("I0", "Q")):
        job, path = jobs[arm]
        x = g["budgets"][b]
        items = {"E53 screen": x["screen"]["pass"], "E53 mechanism": all(x["mechanism"]["checks"].values()),
                 "E53 Rust/Python parity": par[b]["same_keys"] and not par[b]["mismatch_cells_by_column"] and par[b]["max_ulp"] == 0,
                 "E53 raw LightGBM scores (full I)": all(m["max_abs"] <= 1e-10 and m["same_permutation"] for m in par[f"predict-I-{b}"].values()),
                 "E53 v1 serving check": json.loads((P / f"e53-v1check-{arm}.json").read_text())["clean"],
                 "E53 training judgment": tj["gates"][arm]["pass"]}
        if arm == "I0":
            items["E53 I0 vs R3 coverage"] = g["I0_vs_R3_coverage"]["gate_ge_.010_p5_gt_0"]
        blockers = []
        if path.exists():
            e = json.loads(path.read_text())
            items[f"E54 job {job} 104.9M correctness check"] = e["check"]["clean"]
            items[f"E54 job {job} cells valid"] = not e["invalid_cells"]
            items[f"E54 job {job} price gate"] = e["price_gate"] and e["price_gate_recomputed"]
            agg = e["aggregate"]
            detail = {c: {k: agg[c][k] for k in ("paid", "rust", "io", "p99")} for c in ("measure", "load")}
            item_hash = sha(path)
        else:
            blockers.append(f"E54 job {job} result missing")
            detail, item_hash = None, None
        blockers += [k for k, v in items.items() if v is not True]
        ok = not blockers
        out["budgets"][b] = {"arm": arm, "items": items, "e54_ratios": detail, "e54_file_sha256": item_hash,
                             "blockers": blockers, "eligible": ok}
        if ok:
            out["eligible"].append(arm)
    (P / "eligibility.json").write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    print(json.dumps({b: (v["eligible"], v["blockers"]) for b, v in out["budgets"].items()}))


if __name__ == "__main__":
    main()
