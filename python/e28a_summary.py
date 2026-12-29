"""Assemble the 28A summary from the archived, sanitized evidence."""
import gzip
import hashlib
import json
from pathlib import Path

from e58_account import collect, dump, read, require
from e60_replay import aggregate

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase28a"


def forecasts(doc):
    registry = read(ROOT / "docs/registry-28a.json")
    scored = []
    for f in registry["forecasts"]:
        value = doc
        for k in f["path"].split("."):
            if k not in value and k in ("dl21", "dl22") and doc["e61"]["status"].startswith("blocked"):
                value = None
                break
            value = value[k]
        status = "blocked" if value is None else ("held" if f["min"] <= value <= f["max"] else "missed")
        scored.append(dict(f, value=value, status=status))
    return scored


def build(root=P):
    e58 = collect(root / "served")
    require(e58 == read(root / "served/e58.json"), "runner and independent accounting disagree")
    f = read(root / "frontier.json")
    require(e58["pass"] == f["e58_pass"] and not f["fleet_change"], "gate mismatch")
    b = aggregate(json.loads(gzip.decompress((root / "cells.json.gz").read_bytes())))
    require(b == read(root / "band.json"), "band aggregate")
    claims = {}
    for q, arms in b.items():
        disk = f["disk"][q]["I0"]["fits"]
        all_cells = all(p["passed"] == 205 for view in arms.values() for mode in view.values() for p in mode.values())
        claims[q] = {"all_band_states": all_cells, "disk":disk,
                     "conditional_headroom": e58["pass"] and all_cells and disk}
    d = {"round":"28A", "registration":"3b91c8f", "deployed":"R3", "promotion":False,
         "run":"https://github.com/NishitVSP/searchEngine/actions/runs/52351306096",
         "e58":e58, "e59":f["e59"], "e61":read(root / "e61.json"),
         "e60":{"prices":f["prices"], "disk":f["disk"], "band":b, "qualification":claims,
                "monthly_savings":0, "band_cells":6560, "bill":f["prices"]["anchors"]["50 Q+3 46+8"]},
         "types":{"e58":"measured served shard", "e59":"single-shard probes measured, E44 byte proxy assumed",
                  "e60":"analytical placement and prices, simulated band. Physical production bandwidth and CPU transfer unverified",
                  "e61":"unverified"}, "spend_usd":0}
    d["forecasts"] = forecasts(d)
    counts = {k:sum(x["status"]==k for x in d["forecasts"]) for k in ("held", "missed", "blocked", "untriggered")}
    d["outcomes"] = counts
    d["ledger"] = {"evaluated":467+counts["held"]+counts["missed"], "held":350+counts["held"],
                   "missed":117+counts["missed"]}
    d["sha256"] = {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted(root.rglob("*")) if p.is_file() and p.name not in ("summary.json","attempts.json","resources.json")}
    return d


if __name__ == "__main__":
    doc = build()
    dump(P / "summary.json", doc)
    print(doc["outcomes"], doc["ledger"], doc["e60"]["qualification"])
