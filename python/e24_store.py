"""E24 store capture helpers (E24.md, directive §7.2).

  e24_store.py manifest ORDER.txt PFX_DIR COPY_DIR OUT.json   20 stores in E13h's merge order; 5 emulated index-host
        owners (store i: primary i % 5, secondary (i + 2) % 5) and owner 5 = a coordinator holding the secondary of the
        last store (E24's 44-host design keeps 42 of 953 backups, 4.4%, on coordinators). Secondary copies are byte copies
        in COPY_DIR (both copies readable, digests compared).
  e24_store.py skew REQUESTS PAGES_PER_STORE.json OUT.tsv      skewed concentration: each request's 160 candidates moved
        into the store holding most of them (same local offsets modulo its size), plus every store's last record and a
        duplicate id in the first request
  e24_store.py report DIR                                      summary.json / summary.md from the fetch outputs
"""
import json
import sys
from pathlib import Path


def manifest(order, pfx, copy, out):
    names = [l.strip() for l in open(order) if l.strip()]
    socks = [f"/tmp/e24/o{i}.sock" for i in range(6)]
    stores = []
    for i, n in enumerate(names):
        k = n.rsplit("-", 1)[1]
        sec = 5 if i == len(names) - 1 else (i + 2) % 5
        stores.append({"id": i, "name": n, "path": f"{pfx}/e13prefix-{k}/prefix.sepx", "copy": f"{copy}/{i}.sepx",
                       "owners": [i % 5, sec]})
    Path(out).write_text(json.dumps({"generation": 1, "socks": socks, "stores": stores}, indent=1))


def skew(requests, sizes, out):
    pages = json.loads(Path(sizes).read_text())
    firsts = [0]
    for p in pages:
        firsts.append(firsts[-1] + p)
    def store_of(d):
        lo, hi = 0, len(pages)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if firsts[mid] <= d else (lo, mid)
        return lo
    with open(out, "w") as f:
        for qi, l in enumerate(open(requests)):
            q, ids = l.rstrip("\n").split("\t")
            ids = [int(x) for x in ids.split()]
            s = max(range(len(pages)), key=lambda i: sum(1 for d in ids if store_of(d) == i))
            moved = [firsts[s] + (d - firsts[store_of(d)]) % pages[s] for d in ids]
            if qi == 0:
                moved += [firsts[i + 1] - 1 for i in range(len(pages))] + [moved[0]]
            f.write(f"{q}\t" + " ".join(map(str, moved)) + "\n")


def report(d):
    d = Path(d)
    rows = {p.stem: json.loads(p.read_text()) for p in sorted(d.glob("fetch-*.json"))}
    summ = {k: {"p50": v["lat_ms"]["p50"], "p99": v["lat_ms"]["p99"], "max": v["lat_ms"]["max"], "mean": v["lat_ms"]["mean"],
                "requests": v["requests"], "pages": v["pages"], "bytes_per_request": v["bytes"] / max(1, v["requests"]),
                "failovers": v["failovers"], "drops": v["drops"], "owners_marked_down": v["owners_marked_down"],
                "checked": v["checked"], "mismatches": v["mismatches"]} for k, v in rows.items()}
    (d / "summary.json").write_text(json.dumps(summ, indent=1))
    lines = ["| Run | p50 ms | p99 ms | max ms | KB/request | failovers | drops | checked | mismatches |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k, v in summ.items():
        lines.append(f"| {k} | {v['p50']:.2f} | {v['p99']:.2f} | {v['max']:.2f} | {v['bytes_per_request'] / 1024:.1f} | {v['failovers']} | {v['drops']} | {v['checked']} | {v['mismatches']} |")
    (d / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    {"manifest": manifest, "skew": skew, "report": report}[sys.argv[1]](*sys.argv[2:])
