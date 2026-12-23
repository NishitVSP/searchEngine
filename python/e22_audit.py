"""E22 (E22.md, directive 24 Dec §4): the bill of the system that runs.

  e22_audit.py reconcile   the exact legacy headline (E21-Q m16, E20 queue, 50 q/s, both views), its line items, the
                           2- vs 3-builder identity, and the fixed / reserve profiles -> runs/phase24-dec/audit/reconcile.json
  e22_audit.py manifest    the deployed pipeline's steps with their executables, models and per-page / per-miss calls
                           (code facts from this repository) -> runs/phase24-dec/audit/manifest.json
"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402

OUT = ROOT / "runs/phase24-dec/audit"
AX, GPU = cm.PRICE["AX102"] * 1.2, cm.PRICE["GEX45"] * 1.2
REFRESH = 100e9 / (180 * 86400) + 5e9 / (30 * 86400)
ARCH = "E21-Q, E17 m=16, E20 measured queue"


def lines_for(profile, q=50):
    """The e10 quote's own line items (view A inputs), with the profile applied."""
    base = cm.Inputs()
    a = json.loads((ROOT / "runs/phase23c/frontier/archs.json").read_text())[ARCH]
    extra = 258.344 + (345.12 - base.index_bytes)
    p = replace(base, qps=q, probe_frac=base.probe_frac * 0.911 * a["cpu_mult"], index_bytes=base.index_bytes + extra,
                builder_docs_s=e10_cost.CFG["builder_docs_s"], cache_hit=0.40, ns_per_doc=0.322, smt_gain=1.31)
    p = profile.apply(p)
    lines, sub, info = cm.bill(p)
    return [(l[0], l[1], l[2], round(l[3] * 1.2, 2)) for l in lines], info


def frontier_total(profile_name, q=50, view="A"):
    import importlib, os
    os.environ["FRONTIER_PROFILE"] = profile_name
    os.environ.update({"FRONTIER_CORRECTED": "1", "FLOOR_BPP": "24.9908", "FLOOR_MODEL": "1.030", "FLOOR_READS": "1.131"})  # as frontier_23c
    import capacity_frontier as cf
    importlib.reload(cf)
    archs = json.loads((ROOT / "runs/phase23c/frontier/archs.json").read_text())
    a = {"store": 258.344, "index": 345.12, "host_ms": cf.HOST_E16, **archs[ARCH]}
    return cf.bill(a, view, q, {}, {})


def reconcile():
    res = {"refresh_pages_s": REFRESH, "builders_e10_quote": math.ceil(REFRESH / e10_cost.CFG["builder_docs_s"]) + 1,
           "builder_rate_e10": e10_cost.CFG["builder_docs_s"], "builder_rate_generic": cm.Inputs().builder_docs_s}
    for name in ("legacy", "fixed", "reserve"):
        prof = cm.PROFILES[name]
        r = {}
        for view in ("A", "B"):
            for q in (50, 100):
                b = frontier_total(name, q, view)
                r[f"{view}@{q}"] = {"total_exact": round(b["total_exact"], 2), "servers": b["servers"], "gpus": b["gpus"]}
        ln, info = lines_for(prof)
        r["line_items_view_A_50"] = ln
        res[name] = r
    leg = res["legacy"]["A@50"]["total_exact"]
    res["identity_check"] = {"legacy_exact": leg, "two_builder_variant": round(leg - AX, 2),
                             "fixed_minus_legacy": round(res["fixed"]["A@50"]["total_exact"] - leg, 2),
                             "expected_8_gpus_and_720": round(-(8 * GPU + 720), 2)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reconcile.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("legacy", "fixed", "reserve")}, indent=1))
    for n in ("legacy", "fixed", "reserve"):
        print(n, {k: v for k, v in res[n].items() if k != "line_items_view_A_50"})


STEPS = [
    # (step, executable and args, model and hash, GPU per page, GPU per miss, notes) -- code facts at this commit
    ("crawl / fetch", "crawler (cost line: Crawlers, AX42)", None, 0, 0, "not implemented here; priced by the cost model"),
    ("stream / parse", "python python/fineweb_stream.py", None, 0, 0, "FineWeb parquet -> JSONL; CPU"),
    ("index (BM25F impacts)", "se index --corpus ... (text 1.0/b 0.4, url 10.0/b 0.75)", None, 0, 0,
     "impacts are BM25F quantized on CPU (crates/se/src/build.rs); no learned term weights"),
    ("graph bisection + codec", "se rewrite --order bp --bp-chunk 1000000 --codec hybrid", None, 0, 0, "CPU (crates/se/src/rewrite.rs)"),
    ("shard assignment", "corpus file order: 5 FineWeb files per partition, partitions merged into 104.9M-page shards", None, 0, 0,
     "no model assigns shards"),
    ("k-th tables, range stats", "se kth --k 10 / 200; se range-stats --ranges 64 --min-df 4096", None, 0, 0, "CPU"),
    ("evidence tokens", "python python/e13h.py tokens docs.bin tokens.setk",
     "WordPiece tokenizer of cross-encoder/ms-marco-MiniLM-L6-v2@fbf9045 (tokenizer only, no model weights)", 0, 0, "CPU"),
    ("evidence store", "se prefix-build --context-model runs/phase13-e13/context-model-255.bin --max-tokens 240", "static 255-context code (trained once)",
     0, 0, "CPU (crates/se/src/prefix.rs)"),
    ("router features + route", "se route-features; LightGBM runs/phase10-e10/router/router.lgb", "LightGBM (CPU)", 0, 0, "per miss, coordinator CPU"),
    ("routing budget (E21-Q)", "python/e19b.py choose (LightGBM policy-e19-*.lgb)", "LightGBM (CPU)", 0, 0, "per shard-query, CPU"),
    ("first stage (E17)", "se e17-shard / certified_shallow", None, 0, 0, "index-server CPU"),
    ("evidence decode + selection (E20 coordinator)", "se e20-coord", None, 0, 0, "coordinator CPU"),
    ("judge", "python/e20_worker.py (E16 vec+pad=len8+b=160)", "MiniLM-L6 fbf9045 (frozen)", 0, 160,
     "the only neural work in the deployed path: 160 pairs per miss on the judge GPUs (billed separately)"),
    ("navigation", "lexical fields only (NAVIGATION.md: homepage field, site popularity, link text)", None, 0, 0,
     "no generative decoder exists in the code; the measured production index has text and url fields only, the bill keeps "
     "22 B/page for the navigation fields"),
    ("retraining", "router / policy LightGBM fits (python/router.py, e21.py fit) on CPU; context code built once; judge frozen",
     None, 0, 0, "no scheduled GPU training in the code"),
]
MISSING = ["spam / quality filtering (none in the pipeline)", "near-duplicate detection (none)",
           "link-text and homepage fields in the measured production index (priced at 22 B/page, not built in Stage 5)",
           "incremental updates (refresh is priced as full rebuilds by the builders)", "snippet serving (page text priced on SX135)"]


def manifest():
    rows = [{"step": s, "executable": e, "model": m, "gpu_calls_per_page": gp, "gpu_pairs_per_miss": gm, "evidence": n}
            for s, e, m, gp, gm, n in STEPS]
    out = {"commit_basis": "this repository at the E22 commit", "steps": rows, "missing_functionality": MISSING,
           "code_facts": {"page_encoder_calls_per_page": sum(r["gpu_calls_per_page"] for r in rows),
                          "generative_calls_per_query": 0, "scheduled_gpu_training_hours": 0}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["code_facts"]), len(rows), "steps")


if __name__ == "__main__":
    {"reconcile": reconcile, "manifest": manifest}[sys.argv[1]]()
