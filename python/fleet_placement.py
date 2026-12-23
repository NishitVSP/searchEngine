"""Whole-shard placement (docs/astra-directive-2026-12-23b.md, section 2.3): 953 logical 104.9M-page shards, 2 copies on
different AX102 servers, each server's usable NVMe = 3.84 TB x 75% (the cost model's fill). Greedy largest-first onto the
two least-loaded eligible servers (the directive's constructive test); then one server lost and its copies re-placed.

Shard bytes = pages x bytes/page, with bytes/page per shard drawn from the measured spread: the 20 Stage 5 partitions'
index bytes/page and E13h's store bytes/page (5.25M pages each). A 104.9M-page shard is the sum of 20 such parts, so
its spread is the parts' spread / sqrt(20) if parts mix independently; the upper-quantile case uses the largest
part's bytes/page for every shard (no averaging), the +5% / +10% cases scale every shard.
  python -B python/fleet_placement.py E13H_SHARD_DIR  -> runs/phase16-e16/placement.json + table
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PAGES, SHARD = 100e9, 104_938_071
NSHARDS = math.ceil(PAGES / SHARD)
LAST = PAGES - (NSHARDS - 1) * SHARD
USABLE = 3.84e12 * 0.75
RAW = 3.84e12
S5_ZIP = {0: 1907802510, 1: 1906708449, 2: 1909366733, 3: 1908056354, 4: 1911994106, 5: 1909745452, 6: 1909147553, 7: 1908479516,
          8: 1904951230, 9: 1903786101, 10: 1904385277, 11: 1903402328, 12: 1902256234, 13: 1901055180, 14: 1899728821,
          15: 1898795020, 16: 1890110606, 17: 1889822958, 18: 1887566298, 19: 1889196078}   # s5idx-n artifact bytes


def place(sizes, servers, cap):
    loads = [0.0] * servers
    copies = [0] * servers
    where = {}
    for sid, size in sorted(enumerate(sizes), key=lambda x: (-x[1], x[0])):
        elig = sorted((i for i in range(servers) if loads[i] + size <= cap), key=lambda i: (loads[i], i))
        if len(elig) < 2:
            return {"feasible": False, "failed_shard": sid, "peak": max(loads)}
        a, b = elig[:2]
        for i in (a, b):
            loads[i] += size; copies[i] += 1
        where[sid] = (a, b)
    return {"feasible": True, "loads": loads, "copies": copies, "where": where, "peak": max(loads), "mean": sum(loads) / servers}


def fail_one(res, sizes, servers, cap):
    """Lose the most loaded server; re-place each of its copies on the least-loaded eligible server that holds no copy
    of that shard. Returns the peak and whether everything fits under `cap`."""
    lost = int(np.argmax(res["loads"]))
    loads = list(res["loads"]); loads[lost] = -1
    moved = [(sid, sizes[sid]) for sid, (a, b) in res["where"].items() if lost in (a, b)]
    for sid, size in sorted(moved, key=lambda x: -x[1]):
        other = [x for x in res["where"][sid] if x != lost][0]
        elig = sorted((i for i in range(servers) if i not in (lost, other) and loads[i] + size <= cap), key=lambda i: (loads[i], i))
        if not elig:
            return {"fits": False, "lost": lost, "moved": len(moved), "peak": max(loads)}
        loads[elig[0]] += size
    return {"fits": True, "lost": lost, "moved": len(moved), "peak": max(loads)}


def main():
    shard_dir = Path(sys.argv[1])
    store = {}
    for p in shard_dir.glob("e13shard-*/build.json"):
        b = json.loads(p.read_text())
        store[int(p.parent.name.split("-")[1])] = (b["pages"], b["bytes"] - b["codebook"])
    pages = np.array([store[i][0] for i in range(20)], dtype=float)
    store_bpp = np.array([store[i][1] for i in range(20)]) / pages
    idx_bpp = np.array([S5_ZIP[i] for i in range(20)]) / pages
    idx_rel = idx_bpp / idx_bpp.mean()          # relative spread of index bytes/page across partitions
    store_rel = store_bpp / store_bpp.mean()
    out = {"logical_shards": NSHARDS, "last_shard_pages": LAST, "usable_per_server": USABLE,
           "partition_spread": {"index_cv": float(idx_rel.std() / idx_rel.mean()), "store_cv": float(store_rel.std() / store_rel.mean()),
                                "index_max_rel": float(idx_rel.max()), "store_max_rel": float(store_rel.max())}, "cases": []}
    rng = np.random.default_rng(2303)
    # E13h re-run (240 tokens, run 51286933606): 258.344 B/page with one context model per shard
    designs = {"cost-model index + 240-token store (657.54 B)": (367.2, 22 + 10, 258.344),
               "measured index + 240-token store (635.46 B)": (345.12, 22 + 10, 258.344)}
    for dname, (ib, other, sb) in designs.items():
        for case in ("mean", "spread (parts mixed)", "upper quantile (largest part everywhere)", "+5%", "+10%"):
            n = NSHARDS
            if case == "spread (parts mixed)":
                # each shard: 20 parts drawn from the measured partitions (with replacement)
                draw = rng.integers(0, 20, size=(n, 20))
                ir, sr = idx_rel[draw].mean(axis=1), store_rel[draw].mean(axis=1)
            elif case.startswith("upper"):
                ir, sr = np.full(n, idx_rel.max()), np.full(n, store_rel.max())
            else:
                ir = sr = np.ones(n)
            mult = {"+5%": 1.05, "+10%": 1.10}.get(case, 1.0)
            bpp = (ib * ir + other + sb * sr) * mult
            sizes = bpp * SHARD
            sizes[-1] = bpp[-1] * LAST
            for S in (40, 42, 44, 46, 48):
                r = place(list(sizes), S, USABLE)
                rec = {"design": dname, "case": case, "servers": S, "feasible": r["feasible"], "bytes_per_page_mean": float(bpp.mean())}
                if r["feasible"]:
                    rec.update(peak_tb=r["peak"] / 1e12, peak_fill=r["peak"] / RAW, max_copies=max(r["copies"]), min_copies=min(r["copies"]),
                               headroom_gb=(USABLE - r["peak"]) / 1e9)
                    f75 = fail_one(r, list(sizes), S, USABLE)
                    f100 = fail_one(r, list(sizes), S, RAW)
                    rec.update(one_down_fits_75=f75["fits"], one_down_fits_raw=f100["fits"], one_down_peak_fill=f100["peak"] / RAW,
                               one_down_moved=f100["moved"])
                out["cases"].append(rec)
    (ROOT / "runs/phase16-e16").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/phase16-e16/placement.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["partition_spread"]))
    print("| Bytes/page design | Case | AX102 | Fits (75% fill) | Peak TB / raw fill | Copies max-min | Headroom GB | One server lost: fits at 75% / raw, peak fill |")
    print("|---|---|---:|---|---|---|---:|---|")
    for r in out["cases"]:
        if r["servers"] not in (42, 44, 46):
            continue
        if r["feasible"]:
            print(f"| {r['design'][:24]} | {r['case']} | {r['servers']} | yes | {r['peak_tb']:.3f} / {r['peak_fill']:.1%} | {r['max_copies']}-{r['min_copies']} | "
                  f"{r['headroom_gb']:.0f} | {'yes' if r['one_down_fits_75'] else 'no'} / {'yes' if r['one_down_fits_raw'] else 'no'}, {r['one_down_peak_fill']:.1%} |")
        else:
            print(f"| {r['design'][:24]} | {r['case']} | {r['servers']} | **no** | | | | |")


if __name__ == "__main__":
    main()
