"""Storage feasibility (docs/astra-directive-2026-12-23.md, section 10): can E13g's index fleet shrink from 46 AX102 to 44?
Bytes per page against each fleet size's storage, RAM per page, compute in both cost views and disk bandwidth; and the
component audit of the bytes per page, as the cost model counts them and as measured.
  python -B python/e16_storage.py [E13H_SHARD_DIR]  -> runs/phase16-e16/storage.json + tables
E13H_SHARD_DIR (optional) holds the e13shard-* artifacts (build.json each) for the store's measured size at 105M.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402
import v7_cost  # noqa: E402

P = cm.Inputs()
TB, FILL, RAM = cm.INDEX_HW["AX102"][0], P.nvme_fill, 128e9
PAGES, REPL = P.pages, P.replicas
STORE = 257.94                       # E13g store, 100k-page sample (E14b)
HEAD = P.head_pages * P.head_extra_bytes / P.pages
MODEL = {"index (cost model: 347 at 1M pages x 1.057 + 0.2)": P.index_bytes, "navigation fields": P.nav_bytes,
         "head tier (5B pages x 200 B, spread)": HEAD, "E13g evidence store (100k sample)": STORE}
TOTAL = sum(MODEL.values())


def cap(S):
    return S * TB * 1e12 * FILL / (REPL * PAGES)


def ram(S, use=1.0):
    return S * RAM * use / (REPL * PAGES)


def compute_servers(view, cache=0.40, smt=1.31, q=50):
    """Index servers compute alone needs (storage left out), even."""
    if view == "A":
        r = e10_cost.quote(q, 0.911, extra=0.0, ns=0.322, cache=cache, smt=smt)
    else:   # V7's W time at the RAM per page of 44-46 servers (below 29.44 B/page, V6's flat W measurement)
        ns = v7_cost.V7["W-bpp2944"]["model"] * 1e6 / (0.526 * v7_cost.DOCS)
        r = e10_cost.quote(q, 1.0, extra=0.0, ns=ns, cache=cache, smt=smt)
    n = math.ceil(r["cores"] / (cm.INDEX_HW["AX102"][1] * smt))
    return n + n % 2


def disk(S, cache=0.40, q=50):
    rd = v7_cost.V7["W-bpp2944"]["read_mb"]          # read per shard-query at 29.44 B/page (the nearest measured)
    return v7_cost.SHARDS * rd * 1e6 * 2 * q * (1 - cache) / S / 1e9


def main():
    out = {"bytes_model": MODEL, "total_model": TOTAL}
    # measured index at the production shard size (Stage 5, 104.9M pages, text + URL, unpruned, hybrid codec)
    s5 = json.loads((ROOT / "runs/phase10-e10/stage5/index.json").read_text())
    n = s5["docs"]
    files = {l.split()[-1]: int(l.split()[4]) for l in (ROOT / "runs/phase10-e10/stage5/index-files.txt").read_text().splitlines()[1:]}
    meas = {k: v / n for k, v in s5["bytes"].items()}
    meas.update({"kth tables": (files["kth.bin"] + files["kth-200.bin"]) / n, "router range table": files["rstats-64.bin"] / n})
    out["index_measured_105M"] = meas
    out["index_measured_total"] = sum(meas.values())
    store = {"payload": 25477271 / 1e5, "offsets": 2.0, "counts": 1.0, "group table": 9384 / 1e5, "context model (one per 105M shard)": 7844676 / n}
    out["store_sample"] = store
    if len(sys.argv) > 1:
        b = [json.loads(p.read_text()) for p in sorted(Path(sys.argv[1]).glob("e13shard-*/build.json"))]
        if b:
            pg = sum(x["pages"] for x in b)
            out["store_measured_105M"] = {"shards": len(b), "pages": pg, "bytes_per_page": sum(x["bytes"] for x in b) / pg,
                                          "payload": sum(x["payload"] for x in b) / pg, "offsets": sum(x["offsets"] for x in b) / pg,
                                          "counts": sum(x["counts"] for x in b) / pg, "table": sum(x["table"] for x in b) / pg,
                                          "context model, once per shard": 7844676 / (pg / len(b))}
    rows = []
    for S in (40, 42, 44, 46, 48):
        rows.append({"servers": S, "storage_bpp": cap(S), "ram_bpp": ram(S), "ram_bpp_95": ram(S, .95), "ram_bpp_90": ram(S, .90),
                     "bytes_to_remove_model": max(0.0, TOTAL - cap(S)), "disk_gbs_peak_cache40": disk(S), "disk_gbs_peak_cache30": disk(S, .30)})
    out["fleet"] = rows
    out["compute_servers"] = {f"{v} {lab}": compute_servers(v, **kw) for v in ("A", "B")
                              for lab, kw in (("nominal", {}), ("cache 30%", {"cache": .30}), ("SMT 1.15", {"smt": 1.15}),
                                              ("cache 30% + SMT 1.15", {"cache": .30, "smt": 1.15}))}
    out["v6_lowest_measured_ram_bpp"] = 26.50
    (ROOT / "runs/phase16-e16").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/phase16-e16/storage.json").write_text(json.dumps(out, indent=1))

    print("Bytes per page, as the cost model counts them:", {k: round(v, 2) for k, v in MODEL.items()}, "total", round(TOTAL, 2))
    print("Index measured at 104.9M pages (Stage 5):", {k: round(v, 2) for k, v in meas.items()}, "total", round(out["index_measured_total"], 2))
    print("Store, 100k sample:", {k: round(v, 3) for k, v in store.items()})
    if "store_measured_105M" in out:
        print("Store measured at 105M (E13h):", {k: round(v, 3) if isinstance(v, float) else v for k, v in out["store_measured_105M"].items()})
    print()
    print("| AX102 | Storage B/page | RAM B/page (100 / 95 / 90%) | Bytes to remove (model) | Disk GB/s/server at peak, cache 40 / 30% |")
    print("|---:|---:|---|---:|---|")
    for r in rows:
        print(f"| {r['servers']} | {r['storage_bpp']:.1f} | {r['ram_bpp']:.2f} / {r['ram_bpp_95']:.2f} / {r['ram_bpp_90']:.2f} | {r['bytes_to_remove_model']:.2f} | "
              f"{r['disk_gbs_peak_cache40']:.2f} / {r['disk_gbs_peak_cache30']:.2f} |")
    print()
    print("Index servers compute alone needs at 50 q/s:", out["compute_servers"])


if __name__ == "__main__":
    main()
