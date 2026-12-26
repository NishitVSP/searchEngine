# Morning summary, 26A (26 Dec 2026)

Full report: [DECISION-REPORT-26A.md](../DECISION-REPORT-26A.md). Registry: [REGISTRY-26A.md](../REGISTRY-26A.md),
registered at 8a361e7 before any endpoint. $0 spent. CI: see the last line of this file.

**In one line:** the live handler now serves the measured U path on the 104.9M-page shard, exactly and at the bench's
cost. Range champions (E40) recover routed-out relevant pages at the same judge depth: dev +.0085 MRR@10, DL19 +.017,
DL20 +.012. A local neighbour graph does not work, because relevant neighbours rarely share a shard. Its production cost misses the 5% limit (+6.5% reads at Q+3, +6.9% CPU at Q), so E40 is a measured
relevance gain, not a promoted change.

## 1. Which command served U? Did every response pass exactness?

**Commands.**
- `se e38-serve --engine u --manifest M --stamp S` (4 workers, bounded queue) served the measured U path.
  `se e17-serve --engine u` uses the same `Server::handle` → `Index::e31_request`.
- Still on older code: `se e17-serve --engine legacy` (default; kept to replay 25A) and `se serve` (the old interactive
  demo).

**Exactness.**
- **Every served reply was exact** on runner 51959197251: 6 closed-loop cells × 1,000 and 6 open-loop cells × 2,000.
  There were 0 errors, 0 missing replies and 0 digest differences from the direct bench.
- **`e31-check`** found 0 mismatches on four cohorts (Q+3 1,000; Q 1,000; Q+3 confirmation 2,000; Q+3 held-out load
  2,000).
- **Retries.** 5/1,000 at Q+3 and 9/1,000 at Q, all proven after the retry.

**By ordinal** (`python3 scripts/serve_demo.py`, local v1 shard 0):
- ordinal 0 is a normal reply (digest 25145c8985c63b4c);
- ordinal 109 was retried and then proven (451a80103768767a);
- a request with generation `deadbeef` is rejected: `stale generation deadbeef`, with the live generation
  9746bcda956b42c9;
- route 99 is rejected, and strict U without a manifest refuses to start.

**Cost of the handler** (medians of three pairs):
- **Closed loop.** Throughput is 0.99× the bench and CPU 1.01×.
- **Open loop at .85.** p99 0.95×, CPU 1.04×, throughput 1.00×. The p99 ratio swings 0.60-1.09 across seeds, so A01
  (1.00-1.25) is a miss below the interval.
- **Reads.** 3.83 MB per Q+3 request (A04 held).

## 2. How many 46+7 rows survive?

On the C0 replay (frozen 25B traces, SMT 1.31, 40% cache, 60 misses/s):

- **Healthy 46+7 survives.** 5/5 screening seeds (worst p99 493 ms, A05) and 205/205 guarded cells.
- **One host lost with 7 judges does not.** Two of 15 cells miss the 250 ms judge gate (judge p99 253 ms). The
  judge is the first failing resource.
- **46+8 survives every named loss** (A06: 5/5) and 205/205 guarded cells with the hottest owner lost.

**Break-even values.**
- **g (target / runner CPU).** Healthy: 1.24-1.27 (5/5 at 1.24, 3/5 at 1.27). With a host lost: 1.20-1.24.
- **SMT.** The CPU result depends only on g × 1.31 / SMT. At SMT 1.0 (no sibling benefit), 46+7 fails at g=1 (1/5).
  A03 measures that: h = 1.265 on a pinned Intel runner (A03 held), slightly below the 1.31 assumed.
- **Disk.** The hot owner's first wave needs 4.83 GB/s at 50 q/s (5.06 with a host lost), 5.70 at 75 and 5.79 at 100.
  Every row fails at 3 and 4.5 GB/s and fits at 6 and 7.5. Repair and evidence reads are unmeasured, so there is no
  all-in disk claim. 100 q/s leaves 1.8 MB per miss at 6 GB/s, so disk is likely its first failing resource.

**Costs under matched assumptions** (25B prices):
- 50 q/s: 46+7 $26,697 healthy; **46+8 $26,998 with failover**.
- 75 q/s Q: 46+9 $27,300.
- 100 q/s Q: 60+12 $33,341.

**Other conditions.** 30% cache fails (judge). 0 or 80 repairs pass. The judge speed sweep: at 50 q/s, 7 GPUs cover
0.9-1.0× the projected device time, and 8 are needed at 1.1-1.2×. No maximum q/s is claimed.

## 3. What limited the graph hypothesis?

**Same-shard reach.**
- **Before any graph score.** 109 of 1,600 training queries have a whole-domain positive that R misses (110 targets).
  37 of them share a v1 shard with one of the best 8 seeds (A07 .336).
- **On the fleet.** Under 953-way placement only 8.2% are reachable from 80 seeds, below the .25 bar for a local graph.
- **The pilot.** The reduced local pilot lost .0028 MRR and one pool on 400 training queries (A09 held; viability
  failed).
- **The 14-shard variant** gained +.0091, but it was not significant [−.0067, +.0257], and 84% of its neighbours sit on
  another shard.
- **Not the limit.** Latency (59 µs local query) and build CPU (proxy 0.15 ms/page on the 631k-page shard) are not the
  limit. Bytes (32 B/page) would also force 48 hosts.

## 4. Did E40 recover missed pages or just exchange winners?

**Both, with recovery dominating.**
- **Recall.** On dev, recall@160 of known positives rises from .641 to .660 (H .699), and 134 more queries have a
  positive in their pool. Of the 191 new positive pages, 187 are in the whole-domain 160.
- **Exchange.** 205 dev queries gain and 212 lose; the mean gain comes from the size of the wins.
- **Overlap and certified prefix.** No lexical-overlap violation. The certified prefix averages 18.3 positions, with
  552 queries certified to 160.

**Comparisons.**
- **R.** Dev N − R is +.0085 [.0056, .0115]; DL19 +.0171 and DL20 +.0121 (nDCG@10). Every held-out rule passes, and
  39-56% of the gap to whole-domain search is closed.
- **C.** C (lower-bound order) equals N to within 2 of 6,980 queries, so the need-ordering claim is retired at its
  gate.
- **P.** P (one more range, Q+4) gains about half as much: N − P is +.0047 on dev. P's production cost is unmeasured,
  so there is no efficiency claim.

**Cost.** On the 104.9M-page shard, nomination equals the oracle on 2,000 of 2,000 requests and adds 0.71 B/page.
- **CPU.** First-wave CPU rises 2.0% at Q+3 (A14 held) and 6.9% at Q.
- **Reads.** Physical reads rise 6.5% at Q+3.
- **Completions.** On the C0 replay, even charging the 64 completions as full repair contacts keeps 46+7 and 46+8
  inside the gates at g=1.

**Stopping gate.** None stopped E40 before the held-out screen. Production rule 5: fails on cost (reads 1.065 at Q+3 and CPU 1.069 at Q, limit 1.05). E40 is a candidate,
not the default: promotion needs v2, a document-layout check, both economic views, one-GPU-down queues and a
rollback.

## 5. Conditional assumptions, forecasts, resources

- **Conditional:**
  - the CPU transfer g and the SMT benefit;
  - the judge device time (transfer);
  - disk bandwidth, repair and evidence reads;
  - the 40% result cache (cited);
  - prices.
  - The 953-way service is simulated, not run.
- **Forecasts:**
  - held: A02-A10, A12-A14, A17, A18 (14);
  - missed: A01 (below), A11, A15, A16 (above) (4);
  - previewed or invalid: none.
- **Ledger.** 396 evaluated, 295 held, 101 missed (this round 14 held, 4 missed).
- **Versions.**
  - Index: generation 9a198d961e4fd094 on the 104.9M shard; 9746bcda956b42c9 on v1 shard 0.
  - Judge: MiniLM-L6 fbf9045, fp32.
  - Code: 6cbea08, 296f032, 2911c51, 1aa1b91 and the results commit.
- **Resources.** $0; about 4.2 runner-hours. The laptop's D: never fell below 9.7 GB free, and the WSL disk grew 0.4 GB.
  Nothing was downloaded.
- **Failed attempts.** The first SMT step stopped on a topology probe and was rerun once. One wrong subcommand name.
  One over-strict validation design, replaced before any score.
- **Test-label exposure.** Dev, DL19 and DL20 were scored once, after all training and locked gates. The locked 400
  had been used before.
- **Checks:**
  - `python3 scripts/verify.py --claims-only`;
  - `python3 python/test_e40.py`;
  - `python3 scripts/serve_demo.py`.

**Next decision** (largest uncertainty): Either buy one short session on the target server to measure the CPU transfer g and the SMT gain h
(about €130, outside the $0 budget), or keep the 50 q/s bill conditional: 46+8 at $26,998 while g × 1.31 / h ≤ 1.20.
Three runner models gave 8.2-14.3 ms per request tonight, so the runner cannot settle it.

## A paragraph for a Firecrawl reviewer

I built a search engine in Rust and measured its serving path on a 104.9-million-page web shard. That is the same
request handler a server would run, checked reply by reply against an independent exact search. I evaluated ranking
separately on judged passage collections through 138 million passages.

A model uses those measurements to estimate the infrastructure needed for 100 billion searchable pages, including two
copies, crawling, burst traffic and failover. Its current reference projects roughly $27,000 a month at 50 average
searches per second, under explicit cache, hardware and queue assumptions. That includes an eighth judge GPU so the
fleet survives a lost host. The CPU margin before that fleet misses its latency target is about 20%.

A new step that recovers pages the router skipped raised held-out ranking quality at the same neural cost (MS MARCO dev
MRR@10 +0.0085). It is not adopted, because it adds 6-7% to reads or CPU.

You can replay the evidence, change those assumptions and see which performance claim fails first. The 100-billion-page
fleet has not been deployed.

---
CI: run 51976726855 on f2fb274 passed (rust, cost-model). `python3 scripts/verify.py --claims-only`: 53 of 53 checks pass.
