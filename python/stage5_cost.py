"""Stage 5 re-pricing (E10-RESULTS.md, "Stage 5"): the frozen rules, then a reconciliation of every design at 50 and
100 q/s from the measured times, then a fixed-point check of fleet size against the RAM it gives each page.

usage: stage5_cost.py STAGE5_RESULTS_DIR   (summary.json, index-files.txt from .github/workflows/e10-stage5.yml)

Frozen rules (fixed before the results):
  W:    r* = max(0.911, r_rel(12%), r_rel(5%), r_abs(12%), r_abs(5%)) <= 0.990, priced by e10_cost.py with
        --extra 194 + rstats bytes, --throughput 4000, --router_ms = gather (5%) + merge.
  base: ns_per_doc := model ms of the base at 5% x 1e6 / (0.526 x pages); index_bytes += rstats bytes/page.

Reconciliation (reported beside the rules, not replacing them): each design's per-shard model ms at 5%, including
router features and the router model, as its effective time per page; FINAL with its 48-byte sketch and page
encoder; W96 / W192 with their prefix bytes and judge GPUs (e10_cost.py's judge and router arithmetic).
"""

import json
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402

RAM_GB = 128          # AX102
SSD_READ_MS = 0.272   # E3g
CAP_FRAC = {"r12": 0.12, "r5": 0.05}
LAYOUT = 593          # bytes/page the caps were computed from


def main():
    d = Path(sys.argv[1])
    s = json.loads((d / "summary.json").read_text())
    docs = s["docs"]
    rstats = next(int(l.split()[4]) for l in (d / "index-files.txt").read_text().splitlines() if "rstats-64.bin" in l)
    rs_b = rstats / docs
    route = s["route_model_ms"]
    base0 = cm.Inputs()
    # the cost model's index bytes before Stage 5 were 367; it now includes the rstats table. Price every design
    # on 367 + the measured rstats bytes either way, so this script gives the same answer before and after.
    adj = 367 + rs_b - base0.index_bytes
    out = {"docs": docs, "rstats_bytes": rstats, "rstats_bytes_per_page": rs_b}
    lines = []

    # 1. W's frozen rule
    r_star = s["r_star"]
    wq = {q: e10_cost.quote(q, r_star, extra=194 + adj, throughput=4000, router_ms=s["router_ms_per_miss"]) for q in (50, 100)}
    out["frozen_W"] = {"r_star": r_star, "reject": r_star > 0.990, "bill": {q: v["total"] for q, v in wq.items()}}
    lines += [f"**Frozen W rule:** r* = {r_star:.3f} (limit 0.990): {'REJECT' if r_star > 0.990 else 'not rejected on CPU'}. "
              f"e10_cost.py on the cost model as it stood: ${wq[50]['total']:,.0f} at 50 q/s, ${wq[100]['total']:,.0f} at 100 "
              f"({wq[50]['servers']} index servers, {wq[50]['judge_gpus']} judge GPUs). W96 is already suspended by Test 1.", ""]

    # 2. The base's frozen rule
    ns_new = s["model_ms"]["base-r5"] * 1e6 / (base0.probe_frac * docs)
    base0 = replace(base0, ns_per_doc=0.322) if abs(base0.ns_per_doc - 0.322) > 1e-9 else base0  # the rule starts from the old value
    nb = replace(base0, ns_per_doc=ns_new, index_bytes=base0.index_bytes + adj)
    base_new = {q: cm.total(replace(nb, qps=q)) for q in (50, 100)}
    _, _, info = cm.bill(nb)
    out["frozen_base"] = {"ns_per_doc_old": base0.ns_per_doc, "ns_per_doc_new": ns_new, "bill_old": cm.total(base0),
                          "bill_new": base_new, "ns_per_doc_12pct": s["model_ms"]["base-r12"] * 1e6 / (base0.probe_frac * docs)}
    lines += [f"**Frozen base rule:** ns_per_doc {base0.ns_per_doc:.3f} -> **{ns_new:.4f}** (base at 5%: {s['model_ms']['base-r5']:.2f} model ms "
              f"per {docs / 1e6:.1f}M pages; at 12%: {out['frozen_base']['ns_per_doc_12pct']:.4f}), index_bytes + {rs_b:.3f}. "
              f"Headline ${cm.total(base0):,.0f} -> **${base_new[50]:,.0f}** at 50 q/s, ${base_new[100]:,.0f} at 100.", ""]

    # 3. RAM-consistent pricing (sensitivity beside the frozen rules): for each design, hardware type and even fleet
    #    size S, the RAM S gives each page sets the query time (disk reads interpolated between the measured 12% and
    #    5% caps; below 5% unmeasured, so not allowed); the smallest S that covers its own compute and storage wins.
    RAM = {"AX102": 128, "AX162-4": 256}
    p5, p12 = LAYOUT * 0.05, LAYOUT * 0.12
    def t_at(cfg, ram_pp):
        if ram_pp < p5:
            return None
        f5, f12 = s["faults"][f"{cfg}-r5"], s["faults"][f"{cfg}-r12"]
        f = f12 if ram_pp >= p12 else f5 + (f12 - f5) * (ram_pp - p5) / (p12 - p5)
        return s["mean_ms"][f"{cfg}-none"] + max(0.0, f - s["faults"][f"{cfg}-none"]) * SSD_READ_MS + route["r5"]
    gpu_final = 1 / (1 / base0.gpu_docs_s + 1 / (317 * 6))
    designs = {"base": ("base", 0, None, None), "FINAL": ("FINAL", 48, None, gpu_final),
               "W96": ("W", 194, 4000, None), "W192": ("W", 386, 2254, None), "W192, judge at laptop speed": ("W", 386, 1683, None)}
    all_hw = dict(cm.INDEX_HW)
    res = {}
    for name, (cfg, extra, judge, gpu) in designs.items():
        for q in (50, 100):
            best = None
            for hw in all_hw:
                cm.INDEX_HW.clear(); cm.INDEX_HW[hw] = all_hw[hw]
                for S in range(2, 1200, 2):
                    ram_pp = S * RAM[hw] * 1e9 / (2 * base0.pages)
                    t = t_at(cfg, ram_pp)
                    if t is None:
                        continue
                    ns = t * 1e6 / (base0.probe_frac * docs)
                    if judge is None:
                        pp = replace(base0, qps=q, ns_per_doc=ns, index_bytes=base0.index_bytes + adj + extra,
                                     gpu_docs_s=gpu or base0.gpu_docs_s)
                        l, _, _ = cm.bill(pp)
                        need, tot, gpus = l[0][2], cm.total(pp), ""
                    else:
                        w = e10_cost.quote(q, 1.0, extra=extra + adj, throughput=judge, router_ms=s["router_ms_per_miss"], ns=ns)
                        need, tot, gpus = w["servers"], w["total"], w["judge_gpus"]
                    if S >= need:
                        tot += (S - need) * cm.PRICE[hw] * base0.price_mult * (1 + base0.contingency)
                        cand = (tot, hw, S, ram_pp, t, gpus)
                        if best is None or cand[0] < best[0]:
                            best = cand
                        break
            cm.INDEX_HW.clear(); cm.INDEX_HW.update(all_hw)
            res[f"{name}@{q}"] = best
    out["ram_consistent"] = res
    layout = lambda name: 367 + 22 + rs_b + designs[name][1]
    lines += ["RAM-consistent pricing (sensitivity beside the frozen rules): fleet size, hardware, RAM per page and query time solved together; "
              "no fleet with less RAM per page than the 5% cap (29.65 B) is allowed, since it is unmeasured.", "",
              "| Design | 50 q/s: $/month | servers | RAM per page (% of its layout) | ms per 105M shard | judge GPUs | 100 q/s: $/month | servers | ms |",
              "|---|---:|---|---|---:|---:|---:|---|---:|"]
    for name in designs:
        a_, b_ = res[f"{name}@50"], res[f"{name}@100"]
        lines.append(f"| {name} | {a_[0]:,.0f} | {a_[2]} {a_[1]} | {a_[3]:.1f} B ({a_[3] / layout(name):.1%}) | {a_[4]:.2f} | {a_[5]} | "
                     f"{b_[0]:,.0f} | {b_[2]} {b_[1]} | {b_[4]:.2f} |")
    (d / "cost.json").write_text(json.dumps(out, indent=1))
    (d / "cost.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
