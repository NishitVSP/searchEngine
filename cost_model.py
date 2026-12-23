"""Monthly infrastructure cost of a web search engine serving N pages.

Every input is either a public price or an assumption that a phase of PLAN.md
replaces with a measurement. Run: python cost_model.py
Prices: Hetzner live USD price feed and configurator, 17 Dec 2026, excl. VAT.
"""
import math
import random
from dataclasses import dataclass, replace
from typing import Optional

BUDGET = 30_000

# USD/month, including one IPv4 at $1.90.
PRICE = {
    "AX42": 119 + 1.9,      # 8 cores, 64 GB, 2x0.5 TB NVMe          (crawler)
    "AX102": 304 + 1.9,     # 16 cores, 128 GB non-ECC, 2x1.92 TB NVMe (index, builder, router)
    "AX162-4": 2121.0,      # 48 cores, 256 GB ECC, 2x1.92 + 2x15.36 TB NVMe
                            # (EUR 1,799 at Hetzner's own AX162 USD/EUR ratio, 724/614)
    "SX135": 529 + 1.9,     # 12 cores, 128 GB, 8x22 TB HDD           (text, frontier)
    "GEX45": 249 + 1.9,     # RTX PRO 4000 Blackwell SFF               (embeddings)
}
B2_PER_TB = 6.95            # Backblaze B2, off-site copy of page text
INDEX_HW = {"AX102": (3.84, 16), "AX162-4": (34.56, 48)}   # raw NVMe TB, cores
SX135_TB = 176


@dataclass(frozen=True)
class Inputs:
    pages: float = 100e9
    index_bytes: float = 367.2      # NVMe bytes/page of the BM25 text + URL index, unpruned (the quality target
                                    # rules out 95% pruning: it alone loses 0.018 nDCG@10 on DL19, E5d).
                                    # 347 measured at 1M FineWeb pages with bisection, 95% pruning, 8-bit
                                    # impacts and the hybrid codec (Phase 2), x1.057 for no pruning (E5d); +0.2 for the router's
                                    # per-range table (rstats-64.bin: 22.6 MB at 104.9M pages, Stage 5)
    nav_bytes: float = 22           # navigation fields kept as BM25 fields (NAVIGATION.md): site and
                                    # homepage fields +9 (FineWeb 105M, final layout 329 vs 320), link
                                    # text +13 (MS MARCO, 746 vs 733)
    head_pages: float = 5e9         # head tier: refreshed faster, richer index
    head_extra_bytes: float = 200
    text_bytes: float = 1115        # compressed text + URL, on HDD
                                    # Phase 1: zstd + 1 MB trained dictionary, 1M FineWeb pages
    anchor_bytes: float = 180       # link text gathered per target page, compressed, on HDD. E6b (CRAWL.md):
                                    # (target, text) pairs deduped within each site, over 149 hosts drawn in
                                    # proportion to size, 50 pages each: 449 raw bytes per page, 180 with zstd.
                                    # E6a without that dedup: 1,070
    links_per_page: float = 80      # unique outlink targets per fetched HTML page (E6a: 80.0; 121 with repeats)
    link_sort_rate: float = 1.38e8  # link records/s one AX102 sorts by target: E6a 68.9M/s in memory on
                                    # a 4-vCPU runner, x2 for 16 cores
    replicas: int = 2
    nvme_fill: float = 0.75
    offload_tb: float = 0.0     # E24: index-fleet bytes held instead on the (already billed) coordinators' NVMe
    hdd_fill: float = 0.80
    refresh_days: float = 180
    head_refresh_days: float = 30
    fetch_overhead: float = 1.225   # fetches per new indexed page. E6a: Common Crawl's December 2026 index
                                    # holds 1.218 fetches per successful capture (redirects and errors
                                    # 0.182, robots.txt 0.035), / (1 - 0.58% exact duplicates)
    fetch_bytes: float = 50_354     # headers + payload as sent, per successful fetch. E6a: 375,770 Common
                                    # Crawl fetches; gzip -6 stands in for br and zstd, so it leans high
    crawler_gbps: float = 0.4       # sustained per 1 Gbit crawler
    crawler_cores: int = 8          # AX42
    parse_pages_core_s: float = 1661  # E6a: HTML tokenizing, links, text and SimHash, one runner core
    # AI-1 learned term weights, as factors on the BM25 index (LEARNED.md sections 12-14). E4d at 500K
    # FineWeb pages: doc-v2-mini pruned to 40% plus the URL field = 0.43x BM25's bytes, 0.58x its time.
    # E4e: its time grows as n^0.89 against BM25's n^0.61, so at 14M pages (where ns_per_doc is measured)
    # it is 1.30x BM25's time ($22,212). By the rule fixed before E4e, the base case is BM25 (1.0, 1.0).
    lsr_bytes_mult: float = 1.0
    lsr_ns_mult: float = 1.0
    qps: float = 50                 # average queries/s: 4.3M searches a day, a launch-stage search API. The
                                    # 50% CPU headroom (cpu_util) absorbs 2x peaks, so busy hours reach 100.
                                    # Established engines are 20x larger: Brave Search reported ~2.4B queries a
                                    # month (~930/s), DuckDuckGo 102M on 11 Jan 2021 (~1,180/s).
    cache_hit: float = 0.40         # share of queries answered by a result cache (not measured here: no public web
                                    # query log without an account). Published: a static + dynamic cache of 1M
                                    # entries answers 47% of AOL and 55% of MSN queries (Mele et al., arXiv
                                    # 2001.03010); lowered for entries that go stale as the index refreshes
                                    # (Cambazoglu et al., WWW 2010)
    probe_frac: float = 0.526       # query time vs an exhaustive search of the 95%-pruned layout (E3c's). E5d
                                    # (ROUTING.md): within 0.01 nDCG@10 of unpruned exhaustive search on DL19, DL20
                                    # and MS MARCO dev, the cheapest setting is the unpruned index, 64 topical
                                    # ranges, learned router, 5/16 of the corpus scored: 0.55x. E3f: a safe starting
                                    # threshold (each list's 10th impact) takes that to 0.957x: 0.526. (5% had been assumed.)
    ns_per_doc: float = 0.4888      # core-ns per page of an exhaustive search (block-max skipping), one query at
                                    # a time. Stage 5 (E10-RESULTS.md), by the rule fixed before it ran: the routed
                                    # base (top 10, 20/64) on 104.9M FineWeb pages in the production layout, with the
                                    # search process's memory group capped at 29.7 B/page (the base fleet has ~32):
                                    # 12.30 ms all in RAM + 54.0 extra disk reads x 0.272 ms (E3g local SSD) = 26.98 ms,
                                    # / (probe_frac 0.526 x pages). Was 0.322 (E3e's cap, whose measured pass could use
                                    # up to twice its cap). The hybrid codec is in the measured layout. Routing features
                                    # (0.03 ms) and the router model (0.10 ms) per shard are not in it.
    cpu_util: float = 0.5           # headroom so one replica can carry its twin's load
    smt_gain: float = 1.31          # queries a core serves with every core busy and both hyperthreads in use, vs
                                    # one query at a time on an idle machine (how ns_per_doc is timed). E3d
    gpu_docs_s: float = 1500        # pages/s per GEX45 through the page encoder: E4b measured 247 for a
                                    # 23M-param sparse encoder at 512 tokens on an RTX 3050 laptop; x6 to the
                                    # RTX PRO 4000 Blackwell by spec (FP32 4.4x .. FP16 tensor 8.7x), computed
    gr_gpus: int = 2                # GEX45s serving the generative navigational index
    training_usd: float = 600       # rented GPU hours for retraining models, per month
    builder_docs_s: float = 12000   # pages/s per AX102 index builder: Phase 3 measured ~3,100
                                    # pages/s per 4-vCPU runner for build + bisection, x4 for 16 cores
    price_mult: float = 1.0
    contingency: float = 0.20
    page_gpu_passes: Optional[tuple] = None   # E22: None = the legacy single page-encoder pass at gpu_docs_s;
                                              # a tuple of measured pages/s rates, one GEX45 pool per pass; () = none


@dataclass(frozen=True)
class BillingProfile:
    """E22 (directive 24 Dec §4.3): which build and maintenance work a deployment pays for. None keeps the Inputs value."""
    name: str = "legacy"
    page_gpu_passes: Optional[tuple] = None
    gr_gpus: Optional[int] = None
    training_usd: Optional[float] = None

    def apply(self, p):
        o = {k: getattr(self, k) for k in ("page_gpu_passes", "gr_gpus", "training_usd") if getattr(self, k) is not None}
        return replace(p, **o)


PROFILES = {
    "legacy": BillingProfile(),
    # the measured lexical pipeline: no neural page pass, no generative navigation, frozen weights (no GPU retraining)
    "fixed": BillingProfile("fixed", (), 0, 0.0),
    # the same, keeping the $600 (pre-contingency) training reserve for a maintained service
    "reserve": BillingProfile("reserve", (), 0, 600.0),
}


def bill(p: Inputs):
    m = p.price_mult
    lines = []

    # Index fleet: max of storage need and compute need, cheapest hardware wins.
    index_tb = p.replicas * (p.pages * (p.index_bytes * p.lsr_bytes_mult + p.nav_bytes) + p.head_pages * p.head_extra_bytes) / 1e12
    cores = p.qps * (1 - p.cache_hit) * p.probe_frac * p.pages * p.ns_per_doc * p.lsr_ns_mult * 1e-9 / p.cpu_util
    options = []
    for hw, (tb, c) in INDEX_HW.items():
        by_disk = math.ceil(max(0.0, index_tb - p.offload_tb) / (tb * p.nvme_fill))
        by_cpu = math.ceil(cores / (c * p.smt_gain))
        n = max(by_disk, by_cpu)
        n += (-n) % p.replicas
        options.append((n * PRICE[hw] * m, hw, n, "storage" if by_disk >= by_cpu else "compute"))
    cost, hw, n, bound = min(options)
    lines.append((f"Search index, {p.replicas} replicas ({bound}-bound)", hw, n, cost))

    text_tb = p.pages * (p.text_bytes + p.anchor_bytes) / 1e12
    n = math.ceil(2 * text_tb / (SX135_TB * p.hdd_fill))
    lines.append(("Page text + link text, 2 copies", "SX135", n, n * PRICE["SX135"] * m))
    lines.append(("URL frontier + seen-set", "SX135", 1, PRICE["SX135"] * m))

    new_pages_s = p.pages / (p.refresh_days * 86400) + p.head_pages / (p.head_refresh_days * 86400)
    gbps = new_pages_s * p.fetch_overhead * p.fetch_bytes * 8 / 1e9
    fetches_s = new_pages_s * p.fetch_overhead
    n = max(math.ceil(gbps / p.crawler_gbps),
            math.ceil(fetches_s / (p.crawler_cores * p.parse_pages_core_s * p.cpu_util)))
    lines.append(("Crawlers", "AX42", n, n * PRICE["AX42"] * m))

    if p.page_gpu_passes is None:
        n = math.ceil(new_pages_s / p.gpu_docs_s)
    else:
        if any(r <= 0 for r in p.page_gpu_passes):
            raise ValueError("invalid measured page-encoder rate")
        n = sum(math.ceil(new_pages_s / r) for r in p.page_gpu_passes)
    lines.append(("Page encoder GPUs (weights, quality, codes, shard)", "GEX45", n, n * PRICE["GEX45"] * m))
    lines.append(("Generative navigational index, serving", "GEX45", p.gr_gpus, p.gr_gpus * PRICE["GEX45"] * m))
    lines.append(("Model retraining, rented GPU hours", "GPU", "-", p.training_usd * m))
    n = math.ceil(new_pages_s / p.builder_docs_s) + 1
    lines.append(("Index builders (+1 spare)", "AX102", n, n * PRICE["AX102"] * m))
    n = math.ceil(new_pages_s * p.links_per_page / p.link_sort_rate)
    lines.append(("Link text: outlinks sorted to their targets", "AX102", n, n * PRICE["AX102"] * m))
    n = math.ceil(p.qps * 0.020 / (16 * p.cpu_util)) + 2   # 20 core-ms/query: merge, rerank, snippets
    lines.append(("Query routers + reranker", "AX102", n, n * PRICE["AX102"] * m))
    lines.append(("Staging", "AX102", 1, PRICE["AX102"] * m))
    lines.append(("Off-site copy of page text + link text", "B2", "-", text_tb * B2_PER_TB * m))
    lines.append(("Monitoring, failover IPs", "cloud", "-", 150 * m))

    sub = sum(l[3] for l in lines)
    info = {"index_tb": index_tb, "cores_needed": cores, "pages_per_s": new_pages_s,
            "crawl_gbps": gbps, "subtotal": sub, "options": options}
    return lines, sub * (1 + p.contingency), info


def total(p):
    return bill(p)[1]


def break_even(p, field, hi):
    """Value of `field` at which the total crosses BUDGET (others fixed). Above the base when the base
    is under budget; below it when the base is over budget (every listed input raises cost)."""
    base = getattr(p, field)
    under = lambda v: total(replace(p, **{field: v})) < BUDGET
    if under(base):
        lo, hi_ = base, hi
        if under(hi_):
            return math.inf
    else:
        lo, hi_ = base * 1e-6, base
        if not under(lo):
            return None
    for _ in range(60):
        mid = (lo + hi_) / 2
        lo, hi_ = (mid, hi_) if under(mid) else (lo, mid)
    return lo


# Prior ranges (low, high) for uncertain inputs. Subjective until measured.
RANGES = {
    "index_bytes": (330, 440),         # larger shards compress better .. unpruned without the hybrid codec
    "nav_bytes": (15, 45),
    "anchor_bytes": (120, 1070),       # all pages of a site, not 50 .. no dedup across pages (E6a)
    "links_per_page": (60, 120),
    "link_sort_rate": (2.8e8, 3.5e7),  # (cheap end, expensive end): x4 for 16 cores .. one core's rate
    "head_extra_bytes": (100, 400),
    "text_bytes": (900, 2000),         # measured 1,115 on FineWeb; other languages and longer pages
    "ns_per_doc": (0.10, 0.7),         # E3c law extrapolated to 7.1B-page shards .. index mostly on SSD
    "fetch_overhead": (1.15, 1.6),     # without duplicates .. timeouts, DNS failures and refetches not in the index
    "fetch_bytes": (40_000, 70_000),   # br and zstd sizes .. heavier pages
    "parse_pages_core_s": (2200, 500), # (cheap end, expensive end): fastest file .. with TLS and decompression
    "crawler_gbps": (0.6, 0.25),       # (cheap end, expensive end)
    "probe_frac": (0.45, 0.75),       # 1/4 of the corpus (0.016 short of the target) .. 3/4
    "gpu_docs_s": (2200, 570),        # mini at the top of the scaling range .. BERT-base (SPLADE++) at 4.4x..8.7x
    "training_usd": (300, 1500),
    "builder_docs_s": (24000, 6000),    # Phase 3 measured ~3,100 per 4-vCPU runner; x8 .. x2 for an AX102
    "price_mult": (0.95, 1.4),
    "cache_hit": (0.55, 0.30),        # (cheap end, expensive end): MSN at 1M entries .. heavy staleness
    "smt_gain": (1.45, 1.15),         # (cheap end, expensive end); the AX102's Zen 4 cores are not measured
}


def main():
    base = Inputs()
    lines, tot, info = bill(base)
    print("## Bill of materials, base case\n")
    print("| Line | Hardware | Count | $/month |\n|---|---|---:|---:|")
    for name, hw, n, c in lines:
        print(f"| {name} | {hw} | {n} | {c:,.0f} |")
    print(f"| Subtotal | | | {info['subtotal']:,.0f} |")
    print(f"| Contingency {base.contingency:.0%} | | | {tot - info['subtotal']:,.0f} |")
    print(f"| **Total** | | | **{tot:,.0f}** |\n")
    print(f"index {info['index_tb']:.1f} TB, cores needed {info['cores_needed']:.0f}, "
          f"fetch {info['pages_per_s']:,.0f} new pages/s, crawl {info['crawl_gbps']:.2f} Gbit/s")
    for c, hw, n, b in sorted(info["options"]):
        print(f"  index option {hw}: {n} servers, ${c:,.0f}, {b}-bound")

    print("\n## Break-even (one input moved, others at base)\n")
    print("| Input | Base | Break-even |\n|---|---:|---:|")
    for f, hi in [("index_bytes", 5000), ("text_bytes", 50_000), ("ns_per_doc", 20),
                  ("probe_frac", 1.0), ("qps", 100_000), ("price_mult", 5), ("pages", 1e12)]:
        be = break_even(base, f, hi)
        print(f"| {f} | {getattr(base, f):g} | {'-' if be is None else f'{be:,.3g}'} |")

    print("\n## Tornado (total $/month at each end of the prior range)\n")
    print("| Input | Range | Low end | High end | Swing |\n|---|---|---:|---:|---:|")
    rows = []
    for f, (a, b) in RANGES.items():
        ta, tb = total(replace(base, **{f: a})), total(replace(base, **{f: b}))
        rows.append((abs(tb - ta), f, a, b, ta, tb))
    for sw, f, a, b, ta, tb in sorted(rows, reverse=True):
        print(f"| {f} | {a:g} to {b:g} | {ta:,.0f} | {tb:,.0f} | {sw:,.0f} |")

    worst = replace(base, **{f: b for f, (a, b) in RANGES.items()})
    best = replace(base, **{f: a for f, (a, b) in RANGES.items()})
    print(f"\nAll inputs at cheap end: ${total(best):,.0f}   all at expensive end: ${total(worst):,.0f}")

    random.seed(7)
    samples = sorted(
        total(replace(base, **{f: random.triangular(min(a, b), max(a, b), getattr(base, f))
                               for f, (a, b) in RANGES.items()}))
        for _ in range(20_000))
    p = sum(s < BUDGET for s in samples) / len(samples)
    print(f"Monte Carlo over the priors: P(total < $30k) = {p:.0%}, "
          f"median ${samples[len(samples) // 2]:,.0f}, p90 ${samples[int(len(samples) * .9)]:,.0f}")

    print("\n## Cost vs. corpus size and load\n")
    print("| Pages | 100 QPS | 300 QPS | 1000 QPS |\n|---|---:|---:|---:|")
    for n in (10e9, 30e9, 100e9, 200e9):
        r = [total(replace(base, pages=n, head_pages=n * 0.05, qps=q)) for q in (100, 300, 1000)]
        print(f"| {n / 1e9:g}B | " + " | ".join(f"{x:,.0f}" for x in r) + " |")


if __name__ == "__main__":
    main()
