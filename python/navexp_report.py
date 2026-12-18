"""Summarizes the navigational experiment (NAVIGATION.md, E1) and applies its selection rule:
the variant with the best ORCAS navigational dev MRR@10 whose TREC DL 2019 nDCG@10 is within
0.01 of the base. Its held-out numbers are TREC DL 2020, MS MARCO dev and ORCAS test.

usage: navexp_report.py RESULTS_DIR OUT_DIR    (RESULTS_DIR/<config>/<variant>.scores.json)
"""
import json, sys
from pathlib import Path


def main(res: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for cdir in sorted(d for d in res.iterdir() if d.is_dir()):
        config = cdir.name.removeprefix("navexp-")
        idx = json.loads((cdir / "index.json").read_text()) if (cdir / "index.json").exists() else {}
        for f in sorted(cdir.glob("*.scores.json")):
            s = json.loads(f.read_text())
            g = lambda k, m: s.get(k, {}).get(m)
            rows.append({"config": config, "variant": f.name.removesuffix(".scores.json"),
                         "bytes_per_doc": idx.get("bytes_per_doc"),
                         "dl19": g("dl19", "nDCG@10"), "dl20": g("dl20", "nDCG@10"), "dev": g("dev", "RR@100"),
                         "orcas_dev_hit1": g("orcas-dev", "P@1"), "orcas_dev_mrr": g("orcas-dev", "RR@10"),
                         "orcas_test_hit1": g("orcas-test", "P@1"), "orcas_test_mrr": g("orcas-test", "RR@10"),
                         "dev_ms": g("dev", "mean_ms"), "orcas_ms": g("orcas-test", "mean_ms")})
    base = next((r for r in rows if r["config"] == "base" and r["variant"] == "plain"), None) or \
        next((r for r in rows if r["config"] == "nav" and r["variant"] == "off"), None)  # the same ranking
    ok = [r for r in rows if base and r["dl19"] is not None and r["orcas_dev_mrr"] is not None
          and r["dl19"] >= base["dl19"] - 0.01]
    best = max(ok, key=lambda r: r["orcas_dev_mrr"]) if ok else None
    (out / "summary.json").write_text(json.dumps({"rows": rows, "base": base, "selected": best}, indent=1), encoding="utf-8")

    f = lambda x, n=3: "–" if x is None else f"{x:.{n}f}"
    md = ["## Navigational experiment E1: MS MARCO documents", "",
          "Selection rule (fixed in advance): best ORCAS dev MRR@10 with TREC DL 2019 nDCG@10 within 0.01 of the base.", "",
          "| Config | Variant | B/page | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@100 | ORCAS dev hit@1 / MRR@10 | ORCAS test hit@1 / MRR@10 | ms/query dev / ORCAS |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        mark = " **selected**" if r is best else ""
        md.append(f"| {r['config']} | {r['variant']}{mark} | {f(r['bytes_per_doc'], 0)} | {f(r['dl19'])} | {f(r['dl20'])} | "
                  f"{f(r['dev'])} | {f(r['orcas_dev_hit1'])} / {f(r['orcas_dev_mrr'])} | "
                  f"{f(r['orcas_test_hit1'])} / {f(r['orcas_test_mrr'])} | {f(r['dev_ms'], 1)} / {f(r['orcas_ms'], 1)} |")
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
