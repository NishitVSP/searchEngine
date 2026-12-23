"""E13h compression audit (docs/astra-directive-2026-12-23b.md, section 2.1): the 100k-page sample (E14b) against the
104.9M-page corpus, from se prefix-stats of every shard store and of the sample re-coded with the same model.
  python e13h_audit.py AUDIT_DIR      (AUDIT_DIR: the e13h-audit run's artifacts) -> runs/phase13-e13/audit.json + table
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CODEBOOK = 7_844_676


def summarize(stats):
    h = np.zeros(256); by = np.zeros(256)
    pages = tokens = payload = offs = counts = table = head = files = 0
    for s in stats:
        h += np.array(s["count_histogram"]); by += np.array(s["payload_bytes_by_count"])
        pages += s["pages"]; tokens += s["tokens"]; payload += s["payload"]; offs += s["offsets"]
        counts += s["counts"]; table += s["group_table"]; head += s["header_and_model"]; files += s["file_bytes"]
    n = np.arange(256)
    cdf = np.cumsum(h) / h.sum()
    q = lambda p: int(np.searchsorted(cdf, p))
    full = h[240] if len(h) > 240 else 0
    return {"pages": int(pages), "non_empty_pages": int(pages - h[0]), "empty_records": int(h[0]), "tokens": int(tokens),
            "mean_prefix": float((n * h).sum() / h.sum()), "median_prefix": q(0.5), "p90_prefix": q(0.9), "p99_prefix": q(0.99),
            "share_under_64": float(h[:64].sum() / h.sum()), "share_under_192": float(h[:192].sum() / h.sum()),
            "share_under_240": float(h[:240].sum() / h.sum()), "share_at_240_truncated": float(full / h.sum()),
            "bits_per_token": float(payload * 8 / tokens), "payload_bytes_per_page": payload / pages,
            "directory_bytes_per_page": (offs + counts + table) / pages, "offsets_per_page": offs / pages, "counts_per_page": counts / pages,
            "group_table_per_page": table / pages, "header_and_model_per_page": head / pages, "file_bytes_per_page": files / pages,
            "bits_per_token_at_240": float(by[240] * 8 / (240 * full)) if full else None,
            "bits_per_token_under_240": float(by[:240].sum() * 8 / max(1, (n[:240] * h[:240]).sum())),
            "hist": h.tolist()}


def main():
    A = Path(sys.argv[1])
    shards = {int(p.parent.name.split("-")[-1]): json.loads(p.read_text()) for p in A.glob("audit-shard-*/stats.json")}
    sample = json.loads((A / "audit-sample/stats.json").read_text())
    corp = summarize(shards.values())
    samp = summarize([sample])
    per = {i: s["file_bytes"] / s["pages"] for i, s in sorted(shards.items())}
    corp["shard_bytes_per_page"] = per
    corp["shard_weighted_bytes_per_page"] = float(np.mean(list(per.values())))
    corp["page_weighted_bytes_per_page"] = corp["file_bytes_per_page"]
    corp["shard_bytes_per_page_min_max"] = [min(per.values()), max(per.values())]
    # what the corpus would cost with the sample's length distribution and the corpus's per-length bytes (decomposition)
    hc, hs = np.array(corp["hist"]), np.array(samp["hist"])
    byc = np.zeros(256)
    for s in shards.values():
        byc += np.array(s["payload_bytes_by_count"])
    per_len_c = np.divide(byc, hc, out=np.zeros(256), where=hc > 0)
    mix = float((per_len_c * hs).sum() / hs.sum())
    dec = {"sample payload B/page": samp["payload_bytes_per_page"], "corpus payload B/page": corp["payload_bytes_per_page"],
           "corpus per-length bytes on the sample's length mix": mix,
           "explained by the length mix": samp["payload_bytes_per_page"] - mix if False else mix - corp["payload_bytes_per_page"],
           "explained by bytes per token at the same lengths": samp["payload_bytes_per_page"] - mix}
    out = {"sample": {k: v for k, v in samp.items() if k != "hist"}, "corpus": {k: v for k, v in corp.items() if k != "hist"},
           "decomposition": dec, "sample_reproduced_payload": samp["payload_bytes_per_page"] * samp["pages"]}
    (ROOT / "runs/phase13-e13/audit.json").write_text(json.dumps(out, indent=1))
    rows = [("Total pages", "pages"), ("Non-empty pages", "non_empty_pages"), ("Empty records", "empty_records"), ("Total tokens", "tokens"),
            ("Mean prefix (tokens)", "mean_prefix"), ("Median prefix", "median_prefix"), ("p90 / p99 prefix", None),
            ("Under 64 tokens", "share_under_64"), ("Under 192 tokens", "share_under_192"), ("Under 240 tokens", "share_under_240"),
            ("Truncated at 240", "share_at_240_truncated"), ("Bits per token (payload)", "bits_per_token"),
            ("Bits per token, 240-token pages", "bits_per_token_at_240"), ("Bits per token, shorter pages", "bits_per_token_under_240"),
            ("Payload B/page", "payload_bytes_per_page"), ("Directory B/page (offsets + counts + groups)", "directory_bytes_per_page"),
            ("Header + context model B/page (as built: one per store)", "header_and_model_per_page"), ("File B/page", "file_bytes_per_page")]
    print("| Input property | 100k sample (E14b) | 104.94M corpus (E13h) |")
    print("|---|---:|---:|")
    for lab, k in rows:
        if k is None:
            print(f"| {lab} | {samp['p90_prefix']} / {samp['p99_prefix']} | {corp['p90_prefix']} / {corp['p99_prefix']} |")
            continue
        f = lambda v: f"{v:,}" if isinstance(v, int) else (f"{v:.1%}" if k.startswith("share") else f"{v:,.3f}")
        print(f"| {lab} | {f(samp[k])} | {f(corp[k])} |")
    print()
    print(json.dumps(dec, indent=1))
    print("shard-weighted", corp["shard_weighted_bytes_per_page"], "page-weighted", corp["page_weighted_bytes_per_page"], "min/max", corp["shard_bytes_per_page_min_max"])


if __name__ == "__main__":
    main()
