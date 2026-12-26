# Five cheap levers beat buying more GPUs

The engine's next gains come from judging better-chosen documents and removing work it does not need. A bigger or deeper judge is not where they are. Three moves rank first:

1. **Close the 0.02–0.03 routing gap with graph-based adaptive re-ranking (GAR).** This gap is the one quality target the project still misses. GAR adds +.02–.06 nDCG@10 at a fixed judging budget. Its neighbour list costs 32–40 bytes per page, which fits on the NVMe the fleet already has. The project loses relevance in ranges the router skips inside each shard, and a within-shard neighbour graph reaches exactly those ranges.
2. **Port the selector's Python feature step to Rust.** It takes 127 ms, and it is what blocks the cheaper designs that judge 128 chosen candidates instead of 160. In 25A's Gate D, that step made no GPU count feasible. In 25A's sensitivity with the step at 0 ms, the learned 128 row would run on 46+6 at 50 q/s ($26,396 against $26,697) and carry 61–66 q/s on the fixed fleet, against about 53 q/s today. That row's quality fell short, so the payoff depends on a selector such as the LambdaRank control holding quality. Perplexity reports that taking Python off its live request path removed 1.4–5 s stalls.
3. **Serve fewer, better pages.** RAM sets the 46-host floor, so at 50 q/s only the page count or bytes per page move dollars. On Perplexity's data, a quality-selected half-size index keeps all but 0.2 points of tail recall. Here it would remove about 23 hosts, roughly $8k a month.

Two engineering fixes protect claims the project already makes:

- The 100 q/s row assumes 6 GB/s per host read through mmap. A 2026 study suggests 16 cores cannot handle page faults at that rate, so cold postings should move to io_uring direct block reads.
- With 953-way fan-out, each shard's p99.999 becomes the query's p99. Tied requests and per-shard deadlines address this for about 1–5% extra CPU.

Drop these popular levers: CPU judging, late-interaction precomputation (0.2–1 PB), dense or learned-sparse first stages at 100B, a bigger reranker (about $14k a month), and learned per-query depth.

For a Firecrawl application, the benchmark is Perplexity's December 2026 engine. Its pipeline is a superset of this one, at about 10x the throughput and half the tail latency. Firecrawl's own open-web search relays an upstream provider, and its own indexes hold 30–70M documents, about one shard of this design. The strongest pitch is therefore three things: the measured cost of owning an open-web index, one shard running live, and the evaluation discipline that Firecrawl's Evals posting asks for. All twelve experiments below run at $0. Two questions cannot be settled at $0: the AX102 CPU ratio and FP8 throughput on Blackwell.

## The bill is floored by RAM and Python, not by GPU arithmetic

**RAM, not CPU, sets the 50 q/s bill.** The reference configuration is the 25A row: **$26,697 a month for 46 AX102 hosts and 7 GEX45 judge GPUs at 50 q/s**, scoring dev MRR@10 .3520, DL19 .7129 and DL20 .6660 (DECISION-REPORT-25A.md). The capacity model sets RAM per page to hosts × 128 GB / (2 replicas × 100B pages) (python/v7_cost.py). At the measured 29.44 bytes per page, that formula gives exactly 46 hosts.

The consequence is that **at 50 q/s only the page count, bytes per page and the GPU count move dollars**. CPU and disk savings buy headroom instead. That headroom is worth money only near 75–100 q/s, where the bill rises to 58–60 hosts and the 100 q/s row becomes disk-limited (25B). The project's own 24F directive reached the same conclusion: a CPU saving at 50 q/s was worth about $0–301 a month.

**Software overhead, not tensor arithmetic, limits the GPUs.** The capacity model credits each GEX45 with 2,143 pairs per second, and the fixed 46+7 fleet is judge-bound near 53 q/s. Python blocks the design meant to relieve that bound: it judges 128 candidates a selector picks from a larger pool. Its 127 ms Python feature step means no count of 6–9 GPUs passes the p99 rule (Gate D, DECISION-REPORT-25A.md). The arithmetic shows how far the GPU is from its limits:

- MiniLM-L6 needs about 23 MFLOP per token.
- At up to 192 document tokens plus 32 query tokens, 2,143 pairs per second is roughly 11 TFLOP/s of model arithmetic.
- The previous-generation RTX 4000 SFF Ada already peaks at **76.7 dense FP16 tensor TFLOPS**, and 153.4 in FP8 ([TechPowerUp](https://www.techpowerup.com/gpu-specs/rtx-4000-sff-ada-generation.c4139)).
- The utilization estimate is mine. Blackwell peak figures were not sourced. Even so, the judge is doing a small fraction of the arithmetic its card can do.

The sentence-transformers maintainers' July 2026 re-measurement explains the gap. For very small cross-encoders, inference "is dominated by tokenization and Python overhead". ONNX Runtime is now only break-even with PyTorch fp16, and FlashAttention-2 backends measured "at or below plain fp16 everywhere" ([sbert.net](https://sbert.net/docs/cross_encoder/usage/efficiency.html)).

The project has already harvested the standard fixes. E16 measured CUDA graphs, torch.compile and length bucketing, and the corpus stores already hold pre-tokenized ids of at most 192 tokens. Some of the levers the research notes propose are therefore done. What remains is:

- removing the Python request step;
- lower precision;
- fused, padding-free kernels, as in Hugging Face's Rust-based TEI ([TEI](https://huggingface.co/docs/text-embeddings-inference/en/index)) or ByteTransformer ([arXiv 2210.03052](https://arxiv.org/abs/2210.03052));
- fewer or shorter pairs.

**The relevance gap has two different causes.** DL19 at .713 equals RankGPT-4 re-ranking BM25's top 100 (.713) and sits just under RankZephyr (.719) ([Rank-DistiLLM](https://arxiv.org/html/2405.07920v3)). DL19 is therefore limited by its candidates, not by its judge. DL20 at .666 sits below a plain monoELECTRA-base trained on MS MARCO labels (.698), so DL20 is partly judge-limited.

The project's own yardstick for any relevance lever comes from the 25A table. Judging 320 candidates instead of 160 adds **+.0105 dev, +.0064 DL19 and +.0133 DL20 for +$2,842 a month** (48+14 against 46+7). A lever has to beat about a hundredth of nDCG per $2.8k to be worth registering.

**The disk ceiling rests on an untested assumption.** At design peak the fleet performs about 1,240 shard searches per host per second, at about 3.9 MB each, or roughly 4.9 GB/s per host. The capacity model allows DISK_GBS = 6.0. The engine reads its index and stores through memmap2, which is mmap.

A 2026 re-evaluation of mmap is directly relevant. It measured 4 KB random mmap reads under memory pressure at about **2.6 GB/s on 24 Zen 4 cores, with no device I/O at all**, purely from fault and eviction work. Deep-queue io_uring was 3–4x faster ([Zussman, CIDR 2027 preprint](https://talzussman.com/papers/mmap_cidr2027.pdf)).

The drives are not the limit. A Samsung PM9A3-class datacenter drive is rated at 850,000 random-read IOPS ([Icecat PM9A3 sheet](https://icecat.biz/p/samsung/mzql21t9hcjr-00w07/internal+solid+state+drives-pm9a3-116321057.html)), so two drives approach 6.5–7 GB/s at 4 KB. However, Hetzner does not name the drive it installs ([Hetzner AX102](https://www.hetzner.com/dedicated-rootserver/ax102/)). The only measured AX102 disk run is a light 2-job, 50/50 mixed fio test that reached 1.52 GB/s at 4 KB ([VPSBenchmarks](https://www.vpsbenchmarks.com/yabs/hetzner-32c-125gb-42212)).

So 6 GB/s per host is physically possible but implausible through 4 KB page faults. If postings are read in contiguous spans of 64 KB or more, fault counts fall 16x and mmap may be fine. Nobody has measured which case applies.

**The CPU ratio g has comfortable public bounds.** g is the ratio of AX102 time to GitHub-runner time for the same shard search. Public benchmarks put it at **0.91–0.99 single-threaded and 1.00–1.14 with all cores busy on integer kernels** ([Spare Cores](https://sparecores.com/server/azure/Standard_D4as_v7); [PassMark](https://www.cpubenchmark.net/cpu.php?cpu=AMD+Ryzen+9+7950X3D&id=5234)). That is below the 1.24–1.26 bracket where 25B found the 46-host row breaking.

One caveat: if the runner benchmark already loaded the SMT sibling threads, the 1.31 SMT gain must not be applied a second time. The definitive test is not free. Even a few hours on an AX102 costs **€0.415 an hour plus €129 setup** ([Hetzner price API](https://website-price-api.hetzner.com/api/v1/products/ROBOT_1721%2BROBOT_1266)).

## A 40-byte neighbour graph targets the routing gap directly

**GAR is the best-evidenced way to close the gap without extra judging.** Graph-based adaptive re-ranking uses the same judging budget c but changes what is judged. It alternates between the next initial candidates and the corpus-graph neighbours of the documents the judge has already scored highest. The published results, all with MonoT5-base:

| Setting (BM25 first stage) | Plain re-ranking | GAR, BM25 graph | GAR, TCT dense graph |
|---|---|---|---|
| DL19, c=100 | .665 | .697 | .722 |
| DL20, c=100 | .672 | .695 | .714 |

At c=100 with the TCT graph, GAR beats plain re-ranking at c=1,000 (.699): **more quality at a tenth of the judging** ([MacAvaney, Tonellotto & Macdonald, CIKM 2022](https://arxiv.org/html/2208.08942v1)). The graph is cheap:

- Eight neighbours as uint32 ids is 32 bytes per passage.
- Effectiveness is stable for k ≥ 6 neighbours and batch sizes up to 128.
- Gains shrink over strong first stages, for example SPLADE improves only from .750 to .762.

At 100B pages the ids need 37 bits, so a 5-byte id gives **40 bytes per page, about 4 TB fleet-wide**, or roughly 2% of the fleet's NVMe (my arithmetic).

**Why GAR fits this engine better than the literature implies.** The loss to exhaustive search comes from ranges the router does not score inside each shard. A page's lexical neighbours often sit in those skipped ranges. A graph built only within each shard is therefore not merely a cheap approximation of a global graph; it reaches into exactly what routing left out. Because the 160 judgments stay fixed, the GPU count does not move.

GAR has three costs, and none is measured at scale:

- **Construction.** A BM25 graph needs one document-as-query search per page. Assume a truncated document query costs one to five ordinary shard searches at 8.2 ms each. One shard's graph then takes about 240–1,200 core-hours. The fleet takes roughly 20–100 AX102-months, or $6k–30k one-off, repeated on each rebuild (my estimate).
- **Latency.** Alternating batches turns one GPU call of 160 pairs into at least two sequential calls, plus one extra store fetch on the critical path.
- **Graph choice.** Only 3% of passages agree on 7–8 neighbours between the BM25 and dense graphs, and the dense graph gave the larger gains. If the cost model's page encoder still produces its 24-byte semantic code per page, a nearest-neighbour graph over those codes is a cheaper route to dense-style neighbours. That is my inference, not a tested design.

**Distillation is the only relevance lever that adds no bytes and no per-query cost.** Rank-DistiLLM gave monoELECTRA-base **+.033 on DL19 and +.013 on DL20** over the same model trained on MS MARCO labels, using BM25 candidate pools ([Rank-DistiLLM](https://arxiv.org/html/2405.07920v3)). Several details of that paper constrain how to use it here:

- **Candidate source matters.** Single-stage distillation on BM25 candidates scored worse (.644 and .622), so teacher labels should come from the routed pool.
- **Less teacher data is needed than expected.** Effectiveness peaked at 50 sampled passages per query and about 10,000 training queries, and listwise losses were unnecessary.
- **The LLM teacher is expensive.** RankZephyr needs 24 s per 100 passages on an A100, about 67 A100-hours for the full set (my arithmetic). That is out of reach on free Colab.
- **A cross-encoder teacher is affordable.** monoELECTRA-large needs 0.215 s per 100 passages. 10,000 queries × 50 passages is about 18 A100-minutes, which is a few hours on a T4 (my arithmetic).

No source tested a 22M-parameter MiniLM-L6 student, and Astra's 25B directive parked distillation for scheduling reasons. It remains the natural lever for DL20, which is the set that is limited by its judge.

**A shallow pre-filter could buy depth at today's GPU cost.** Shallow cross-encoders trained with generalized BCE (gBCE) dominate full-size ones under tight latency budgets. TinyBERT-gBCE (4.4M parameters) reached DL19 .652 at a 25 ms budget, against .431 for MonoBERT-Large ([Petrov et al., ECIR 2024](https://arxiv.org/abs/2403.20222)). The sentence-transformers table lists TinyBERT-L2 at 9,000 documents per second against MiniLM-L6 at 1,800 ([sbert.net](https://sbert.net/docs/cross_encoder/pretrained_models.html)).

TinyBERT over the routed 320 plus MiniLM-L6 over its top 96 costs about the same as MiniLM-L6 over 160 (my arithmetic), but it draws from the 320-deep pool that earned +.0105 dev. No published study measures this cascade.

Two lines of evidence urge caution:

- Supervised per-query cutoffs did not beat well-chosen fixed depths in the SIGIR 2024 ranked-list-truncation reproduction ([Meng et al.](https://arxiv.org/html/2404.18185v1)).
- The project's own Credit selector was retired, and its learned row lost to the LambdaRank control.

The cascade differs from those because its filter is itself a cross-encoder, not a set of hand features, so it is worth one measurement.

**Shorter judge inputs save less than the notes assume, and the quality margin is thin.** Truncation cuts cost almost linearly at these lengths:

- Going from 192 document tokens to 160 saves about 15% of judge FLOPs, and going to 128 saves about 30% (my arithmetic).
- Rau et al. found 64–256 tokens viable but naive truncation "ineffective for aggressive truncation" ([ACM TOIS 2024](https://dl.acm.org/doi/full/10.1145/3640460)).
- FineWeb pages average 211.7 tokens before truncation (E16), so a cut to 128 removes real text.
- E18's document DL20 gate had only a 0.0018 margin.

This lever ranks below GAR and distillation.

**The rest of the relevance literature does not fit this budget.** The project's own E4a numbers settle learned sparse retrieval: pruned uniCOIL without expansion cost 73 bytes per page at 2.07x BM25 latency, about $31.6k a month, and SPLADE++ about $672k. Three more results point the same way:

- After MonoT5 re-ranking, BM25, Doc2Query and Doc2Query-- were statistically tied on DL19 and DL20 ([Mackenzie et al., SIGIR 2024](https://jmmackenzie.io/pdf/mzzm24-sigir.pdf)).
- On NAVER's 9B-title web index, SPLADE ran 1.9–6.3x slower than BM25 ([Won et al.](https://arxiv.org/html/2511.22263v1)).
- Billion-scale ANN keeps about **32 bytes per vector in RAM** even with product-quantized (PQ) codes ([AiSAQ](https://arxiv.org/html/2404.06004v2)). At 100B pages that is 3.2 TB, more than the entire BM25 RAM index.

Per-query techniques fare no better:

- **LLM query expansion** costs a >2 s LLM call and raises search time from 16 to 177 ms ([query2doc](https://arxiv.org/html/2303.07678v2)). It also "generally harms stronger models" ([Weller et al.](https://arxiv.org/abs/2309.08541)).
- **RM3** lifts DL19 recall@1k from .750 to .814 but drops dev MRR@10 from .184 to .157 ([Pyserini](https://castorini.github.io/pyserini/2cr/msmarco-v1-passage.html)), and it roughly doubles BM25 work in a fleet whose CPU already binds in View A.
- **A bigger reranker** is not affordable. Perplexity runs a 250M-parameter FP8 reranker in production, so the idea works at scale. But a base-size model costs about 5x MiniLM-L6, which scales the project's $2.8k per 160 judgments to roughly $14k a month (my arithmetic).

## Pages, page faults and the 953-way tail set the remaining bill

**The Rust port is the cheapest unlock on the table.** Perplexity rewrote its API, retrieval and snippet services in Rust. It reports that "removing Python from the live request path eliminated 1.4- to 5-second event-loop stalls", and that p99 fell below 250 ms at 1,000 QPS from over 800 ms on the old stack ([Perplexity, Dec 2026](https://www.perplexity.ai/hub/blog/improving-perplexity-search-api)). The project's 127 ms Python step is the same pattern at smaller scale.

Its value is conditional, and the condition should be stated plainly. The current certified-160 row has no selector on its request path. The port pays only if a selector judging 128 holds 160-level quality. The learned 128 row did not; the 25B directive names the LambdaRank control as the only selector still worth engineering. If one does hold, 25A's zero-cost sensitivity already prices the result: one GPU fewer at 50 q/s, and 61–66 q/s instead of about 53 on the fixed fleet. Exactness can be checked request by request against the Python outputs.

**Serving a quality-selected subset is the largest dollar lever at 50 q/s.** Perplexity's selection pipeline:

1. It keeps a 300B-document archive.
2. Filtering and deduplication remove about 130B pages.
3. A selection model removes another 70B.
4. That leaves 100B live documents, about 1 in 13 of the URLs it knows.

Its recall on hard tail pages is **87.3% at 25B, 87.7% at 50B and 87.9% at 100B**, with "diminishing gains" beyond ([Perplexity](https://www.perplexity.ai/hub/blog/improving-perplexity-search-api)). Two academic results agree:

- Query-agnostic neural quality estimators prune more than 25% of passages with statistically equivalent effectiveness ([Chang et al., SIGIR 2024](https://arxiv.org/abs/2407.12170)).
- On ClueWeb09, a simple spam classifier, run over 1B pages in 48 hours on one PC, significantly improved nearly all TREC 2009 runs ([Cormack, Smucker & Clarke](https://arxiv.org/abs/1004.5168)).

Because hosts scale with pages, serving 50B pages halves the RAM floor to 23 hosts. That is about $8.4k a month less with the model's 20% contingency, and pruning 25% would save about $4k (my arithmetic). The GPU count does not change, because it depends on queries, not pages.

Three caveats apply:

- FineWeb is already a quality-filtered crawl, so its marginal pages are better than the tail Perplexity discards.
- Perplexity's curve comes from its own logs and selection model.
- The MS MARCO-based quality target cannot see the effect, because those sets carry their own corpora. Measuring it needs a FineWeb tail-recall proxy.

**Make bytes per search a controlled quantity.** The I/O path should change in three ways:

- **Cold postings:** read only the blocks whose block-max can beat the current threshold, through io_uring with O_DIRECT and one batched submission per shard search.
- **Hot postings:** pin a user-space cache chosen by the ratio of query-term frequency to list size. At the term level, an infinite cache's ceiling is 95%, and static posting caches stayed stable across weeks of query logs ([Baeza-Yates](https://pdfs.semanticscholar.org/7a56/7bf6c1bbc55dd3246956d0d2f3a87d29c14d.pdf)).
- **Resident data:** keep mmap, with MADV_POPULATE_READ and huge pages. These gave 1.37x and 1.5–1.8x in the 2026 mmap study ([Zussman](https://talzussman.com/papers/mmap_cidr2027.pdf)), on a kernel with MGLRU.

At device level, io_uring needs deep queues to approach NVMe limits, and without SPDK about half of a 64-core server's cores go to the OS at 12M IOPS ([Haas & Leis, PVLDB 2023](https://www.vldb.org/pvldb/vol16/p2090-haas.pdf)). At this fleet's 1M-IOPS scale that overhead is tolerable.

This rewrite does more than raise the 100 q/s ceiling. It turns the 3.9 MB per search from an accident of readahead into a number the engine controls, and it takes fault-handling CPU out of the g budget.

**Topical re-sharding is the big bet, and it pays only at high load.** The base cost model's probe_frac of 0.526 means a routed query still costs about 53% of an exhaustive one, and every miss touches all 953 shards (cost_model.py; SCALING.md). Selective search does far better on smaller corpora:

- On ClueWeb09-English, 500M documents in 807–1,000 topical shards, it evaluated **94–99% fewer postings** for early precision ([Kulkarni & Callan, TOIS 2015](https://www.cs.cmu.edu/~callan/Papers/tois15-akulkarni.pdf)).
- A learned resource ranker trained without human labels reached MAP@1000 non-inferior to exhaustive search while searching 8 of 123 shards ([Dai, Kim & Callan, SIGIR 2017](https://www.cs.cmu.edu/~yubink/yubinkimSIGIR2017.pdf)).

The project's original PLAN picked topical shards. The built design partitions documents without regard to topic and routes only inside each shard.

The risks are real ([Kim et al., IRJ 2016](https://www.cs.cmu.edu/~callan/Papers/IRJ16-yubink.pdf)):

- Against stronger baselines, selective search lost quality: 2011 P@10 fell to .24–.25 against .36 for exhaustive search.
- The largest topical shard held 12x the mean.
- The five most popular Gov2 shards drew 29% of all selections.

The cost is a full re-index of 100B pages and a new interaction with the 25C ring placement. The benefit is also limited, because the RAM floor caps savings at 50 q/s. At 100 q/s it would pull the 60-host fleet back toward 46 and cut disk reads by about an order of magnitude. Simulate it at $0 before committing to anything.

**The 953-way fan-out makes tail masking worth more than median trimming.** For the query p99 to stay under T, each shard must exceed T with probability no more than 1 − 0.99^(1/953) ≈ 1.05 × 10⁻⁵ (my arithmetic). In other words, each shard's p99.999, or each host's p99.98, must stay under the query's p99 target. Google's own measurements show the size of the effect ([Dean & Barroso](https://cacm.acm.org/research/the-tail-at-scale/)):

- Waiting for the slowest 5% of leaves accounted for half of the p99: 140 ms for all leaves against 70 ms for 95% of them.
- Hedging after the p95 latency cut BigTable's p99.9 from 1,800 ms to 74 ms for 2% more requests.
- Tied requests with cancellation cut p99.9 by nearly 40% for under 1% extra disk use.

For a degraded host, Elasticsearch's adaptive replica selection cut p99 by 61% and raised throughput from 41 to 88 q/s, at the price of a worse median ([Elastic](https://www.elastic.co/blog/improving-response-latency-in-elasticsearch-with-adaptive-replica-selection)).

CAPACITY.md says hedging is "not modelled". Because View A is CPU-bound, **tied requests with cancellation beat plain hedges here**. Two further controls fit the existing design:

- **A per-shard predictive stop rule** enforced a 10 ms p99 at RBO .879, and 25 ms at .967, on ClueWeb09-B ([Mackenzie, Petri & Moffat](https://arxiv.org/abs/2104.08976)). It caps any one shard's work and hands the remainder to the existing repair pass. RBO measures overlap with the exhaustive top 10, not relevance, so the nDCG target must be re-checked.
- **Canary requests** to one or two shards before full fan-out protect against a "query of death".

**Hetzner's 2026 catalogue adds a placement constraint the plan should state.** The GEX45 is delivered only in HEL1 and cannot take a 10G uplink ([Hetzner GEX45](https://www.hetzner.com/dedicated-rootserver/gex45/)). The AX102 fleet belongs in HEL1 too, to keep the judge hop inside one data centre. At 1 Gbit, re-replicating a lost host's 3.84 TB takes about 9 hours (my arithmetic), which widens the second-loss window that the 25C geometry guards.

The cache assumption survives review. Finite result caches on public web logs reach 38–51%, against ceilings of 50–60% ([Mele et al.](https://arxiv.org/abs/2001.03010); [Cambazoglu et al.](https://www.site.uottawa.ca/~nelkadri/CSI5389/Papers/27-Cambazoglu_et_al_WWW2010.pdf)), so 40% is inside the published band. All of that evidence comes from human query logs of 2006–2010, though. Agent traffic is unmeasured, and cache hits do not help the tail of the queries that miss.

## Twelve $0 experiments, ranked, each with a kill rule

The ranking weighs expected gain against cost and risk at the current 46+7 / 50 q/s operating point. The gains are as published or as derived above. Costs and risks are my judgement.

| Rank | Lever | Moves | Expected gain | Cost | Risk | Test |
|---|---|---|---|---|---|---|
| 1 | GAR with a within-shard k=8 graph | Gap to exhaustive (the unmet target) | +.02–.06 nDCG@10 at fixed budget (MS MARCO passage) | 40 B/page NVMe (~4 TB); $6k–30k one-off build (est.); one extra GPU round | Medium | X2 |
| 2 | Rust feature + LightGBM step | Unlocks judging 128: GPUs, q/s ceiling | −127 ms per request; if a selector holds quality, 46+6 at 50 q/s and 53 → 61–66 q/s (25A) | Engineering only | Low to build; payoff depends on a selector | X1 |
| 3 | Quality-selected subset + spam pruning | Hosts (RAM floor) | 50B served: ~−23 hosts, ~−$8.4k/mo; tail recall −0.2 pp (Perplexity data) | Classifier pass; product framing changes | Medium–high | X3 |
| 4 | Tied requests, per-shard stop, ARS | p99, p99.9, degraded host | p99.9 −40% (tied) to −96% (hedged); ARS p99 −61% with one stressed node | <1–5% shard CPU | Low–medium | X4 |
| 5 | io_uring O_DIRECT block reads + pinned hot set | 100 q/s disk row, g | 3–4x mmap under memory pressure; protects the 6 GB/s assumption | Engine rewrite of the read path | Medium | X5 |
| 6 | Distilled MiniLM-L6 | DL20 | +.013 DL20 / +.033 DL19 for ELECTRA-base | Teacher labels; zero runtime cost | Medium | X8 |
| 7 | TinyBERT-gBCE pre-filter, 320 → 96 | dev/DL20 at equal GPU | Up to the +.0105 dev of judging 320, at 160's cost (inference) | Colab training | Medium | X7 |
| 8 | FP8/FP4 judge on GEX45 | GPUs | ~2x dense tensor rate (Ada FP8 153 vs FP16 77 TFLOPS) | Engine port | Medium; throughput not testable at $0 | X9 |
| 9 | Judge input 192 → 160/128 tokens | GPUs | −15% to −30% judge FLOPs (est.) | None | High on documents (gate margin .0018) | X6 |
| 10 | Topical re-sharding across shards | CPU and disk at 75–100 q/s | 94–99% fewer postings (ClueWeb09); 60 → ~46 hosts at 100 q/s | Full re-index | High | X10 |
| 11 | Impact-ordered score-at-a-time BM25F | Shard CPU | 10x keyword retrieval at Perplexity; but range-based DaaT beat score-at-a-time (JASS) in academic tests | New layout | Medium–high | Single-shard A/B |
| — | Drop: CPU judge, ColBERT/PreTTR, dense or learned-sparse first stage, bigger reranker, LLM expansion, RM3 fusion, learned per-query depth, early exit on 6 layers | — | Each fails on cost, storage, or evidence above | — | — | — |

The experiments below use only the laptop's RTX 3050, free Colab T4s and free GitHub runners. The kill rules are proposals for Astra to tighten before any run. They follow the project's practice of fixing predictions and acceptance rules first.

| ID | Hardware | Protocol | Suggested kill rule |
|---|---|---|---|
| X1 | GitHub runner | Port feature extraction and LightGBM tree evaluation into the Rust coordinator. Replay 25A's requests and compare features and scores to Python per request. Time p50/p99 under load. | Stop on any score mismatch beyond float tolerance. Otherwise re-run Gate D with the Rust timing. |
| X2 | Laptop CPU + RTX 3050 | Build a BM25 document-as-query graph (k=8) over MS MARCO passage, globally and within 8 pseudo-shards. Run routed Q+3 at c=160 with GAR (batches of ~80) against routed 160, routed 320 and exhaustive 160, on dev, DL19, DL20 and the E13g document set. Log build core-hours per million pages and added latency. | Keep if GAR closes at least half of the routed-to-exhaustive gap on every set at 160 judgments. Kill below +.005 dev MRR@10. |
| X3 | GitHub runners | Score the 104.9M FineWeb shard with a cheap spam/quality classifier trained on honeypot labels. Build top-25/50/75% sub-indexes and measure their top-10 overlap with the full shard on a fixed query log. Replicate 25% quality pruning on MS MARCO passage. Re-run the cost model at 25B, 50B and 75B. | Keep if 50% retains ≥98% of the full top-10 overlap and MS MARCO pruning costs ≤.002 nDCG@10. |
| X4 | Laptop (25B replay) | Add tied requests with cancellation, p95 hedges, ARS-style replica choice, a per-shard predictive stop, a drop-slowest-k deadline and one degraded host. Measure the nDCG cost of dropped shards on pseudo-sharded MS MARCO. | Keep a policy that cuts p99 by ≥20% for ≤2% shard CPU and ≤.001 nDCG@10. |
| X5 | Laptop NVMe (WSL2) + runner | Record one shard's block-access trace for 10k queries. Replay it through mmap, mmap plus a pinned hot set, and io_uring O_DIRECT block reads. Report bytes per search, CPU-seconds per GB and GB/s per core. | Switch if CPU per GB halves or bytes per search fall ≥30%. If not, flag DISK_GBS = 6.0 as unsupported. |
| X6 | RTX 3050 | Truncate stored token ids to 128 and 160, against 192; test lead-only and lead+evidence; run all passage sets and the document DL19/DL20 set. | Keep only if every set loses ≤.002 and the document gate holds. |
| X7 | Colab T4 + RTX 3050 | Train TinyBERT-gBCE with the authors' public code (128 negatives). Score routed top 320, then run MiniLM-L6 on the top 64, 96 and 128. | Keep if ≥+.005 dev MRR@10 over MiniLM-L6 at 160, at ≤1.0x judge time. |
| X8 | Colab T4 | Label 50 routed candidates for ~10k training queries with the strongest open cross-encoder teacher that fits (or RankZephyr on a 2k subset). Fine-tune MiniLM-L6 from its MS MARCO checkpoint with RankNet. | Keep if DL20 rises ≥.010 with dev and DL19 not worse. |
| X9 | Any GPU | Simulated (fake-quant) INT8 and FP8 MiniLM-L6 on every set. Defer throughput to the first paid GEX45 hour. | Keep if every set loses ≤.002. |
| X10 | GitHub runners | Split MS MARCO passage and the 104.9M shard into 128 size-balanced topical sub-shards with k-means. Train a selector on exhaustive top-2K overlap. Find the share scored at ≤.01 nDCG@10 loss at depth 160. | Pursue fleet re-sharding only if ≤15% of the corpus scored holds quality, against today's 53%. |
| X11 | GitHub runner | Re-time the shard search with SMT siblings idle and with them loaded, to fix which g bound applies. | Informational. The definitive AX102 run costs about €130. |
| X12 | Laptop + Firecrawl free tier | Add evidence snippets with tokens-per-answer, site:/quote/date operators, SimHash near-duplicate removal, and a fresh mini-shard fed by fetched pages with measured crawl-to-searchable latency. Build a private 200-query live set. | Report as capability metrics, not gates. |

Three things stay unmeasurable at $0, and the report to a reviewer should say so plainly:

- the AX102's real g and NVMe ceiling;
- FP8 or FP4 throughput on the GEX45's Blackwell card, since neither the Ampere RTX 3050 nor the Turing T4 has FP8;
- real 953-way network fan-out.

## Perplexity's December 2026 stack is the bar Firecrawl will use

**The project matches the leaders on index size but trails on throughput and latency.** It projects the same served index size as the two AI-native leaders:

| System | Served index | Disclosed latency | List price per 1,000 searches |
|---|---|---|---|
| Perplexity Search API | 100B live documents; 1.3T known URLs | ~110 ms p50, ~225 ms p99 in production; p99 <250 ms at 1,000 QPS | $1 (fast tier) |
| Exa | 100B pages served; >2T URLs tracked | Lite 289/473 ms p50/p95; Auto 1,150/2,720 ms (measured by Perplexity) | $4 Lite, $7 Auto |
| Brave | 40B pages; >100M added or refreshed per day | not disclosed; up to 100 QPS per plan | $5 |
| Firecrawl /search | Upstream provider for the open web; own indexes of 30–70M docs | demo shows 0.42 s for 10 results | $1.98–2.53 |
| This project (projected) | 100B pages | p99 ~0.25–0.5 s at 50 q/s (simulated) | $0.21 for the whole modelled bill, at full utilization |

Sources: [Perplexity](https://www.perplexity.ai/hub/blog/improving-perplexity-search-api), [Exa FAQ](https://exa.ai/docs/admin/faqs), [Exa pricing](https://exa.ai/blog/search-api-pricing-compared), [Brave](https://brave.com/blog/search-api-growth/), [Firecrawl Search](https://www.firecrawl.dev/search), [Firecrawl ZDR post](https://www.firecrawl.dev/blog/zero-data-retention), and DECISION-REPORT-25A.md for the project row ($206 per million queries). Exa's latencies were measured by Perplexity, a competitor.

**Perplexity's five-stage pipeline is a superset of this one.** Its stages are:

1. hybrid BM25F plus NVMe-resident vectors;
2. keyword and phrase rescoring of 6,000 candidates;
3. a GBDT first pass that keeps 50–200;
4. a 250M-parameter FP8 reranker within a sub-200 ms budget;
5. trust-aware mixing and evidence extraction.

The project has stages 1, 3 and 4: BM25F, a LambdaRank selector and MiniLM-L6.

One disagreement deserves an honest answer rather than imitation. Perplexity's pre-sorted, score-at-a-time BM25F index gave **10x faster keyword retrieval, +11 points of recall@500 and −10% CPU** against its previous stack ([Perplexity](https://www.perplexity.ai/hub/blog/improving-perplexity-search-api)). Yet on ClueWeb09-B, range-based document-at-a-time anytime ranking, which is the project's design, was faster than JASS, a score-at-a-time engine, at equal overlap with exhaustive results ([Mackenzie et al.](https://arxiv.org/abs/2104.08976)). The right framing is "we chose the other branch, and here is the evidence", backed by a one-shard A/B.

**For Firecrawl, owning the index is a strategic question.** Firecrawl's open-web /search is "backed by an upstream search provider", and the self-hosted code falls back to SearXNG and DuckDuckGo. Firecrawl's own indexes are a Research Index of about 43M abstracts, a Developer Index of 70M+ pages and a Government & Legal Index of 30M pages ([Firecrawl ZDR post](https://www.firecrawl.dev/blog/zero-data-retention); [providers.ts](https://github.com/firecrawl/firecrawl/blob/f3149aa88cb3b62b6b6851cbf3863c927a357c3f/apps/api/src/search/providers.ts)). Each is roughly one 104.9M-page shard of this design.

The supply side is shrinking:

- Bing's Search APIs retired on 11 August 2025 ([Microsoft](https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement)).
- Google's Custom Search JSON API shuts on 1 January 2027 ([Google](https://developers.google.com/custom-search/v1/overview)).
- Brave tells API buyers that without "a full-scale, independent Web index, your entire business is at risk" ([Brave](https://brave.com/blog/search-api-growth/)).

That makes the project's cost model an answer to a live Firecrawl question: what does owning the open-web index cost?

One correction to the research notes strengthens that answer. The bill already carries crawler, page-text storage, off-site backup, encoder-GPU and index-builder lines (cost_model.py), with a base crawl of 8,359 new pages per second. That is about 722M pages a day, against Brave's 100M a day on 40B pages and Perplexity's 50,000 pages per second. The remaining honest qualifiers for the $0.21 per 1,000 figure are utilization, operations staff and margin, not a missing crawl budget.

**Close the agent-capability gap cheaply.** Perplexity groups its 61 internal suites into seven areas: freshness, evidence extraction, controls (site:, quotes, snapshots), verticals, core ranking, multilingual and local, and trust and safety ([Perplexity](https://www.perplexity.ai/hub/blog/improving-perplexity-search-api)). The project covers only core ranking. The cheapest credible additions build on existing parts:

| Addition | Builds on | Perplexity's comparable result |
|---|---|---|
| Report tokens per answer for agent-facing snippets | E13g's lead+evidence selector | Snippets 70% shorter, cutting token cost per task |
| Native operators with adaptive pre- or post-filtering | — | Adaptive filtering cut filtered p99 3x |
| SimHash near-duplicate removal plus a trust prior in final mixing | SimHash already picked in DECISIONS.md | High-trust documents in the top 10 rose 72% |
| A small fresh shard with measured crawl-to-searchable latency | Pages fetched through Firecrawl's free tier | — |

The evaluation also needs a private live query set. Both Perplexity and Brave argue that static agent benchmarks leak answers ([Brave](https://brave.com/blog/search-api-benchmarks/)), and DL19/DL20 alone will draw that criticism.

**Lead the application with evaluation rigor.** Firecrawl's culture page stresses ownership and speed ([Firecrawl careers](https://www.firecrawl.dev/careers)). Its Research Engineer – Evals posting asks for "the engineering depth to build real evaluation systems, not just run existing ones" ([Ashby](https://jobs.ashbyhq.com/firecrawl/25092c0e-9a32-4191-af79-050738213704)). Hiring reportedly runs through a paid work trial ([Calibrd](https://www.calibrd.com/interview-prep/firecrawl-interview)).

The project's distinctive asset is therefore its method, not its 100B projection:

- a ledger of 378 pre-registered predictions, 281 held and 97 missed;
- verifiers;
- negative results published as results, such as the retired flow-pack, the retired Credit loss and the failed Gate D.

A concrete code-level signal is also available. PR #6038 left Firecrawl's open-source core with an `Extension.searchProviders` interface ([PR #6038](https://github.com/firecrawl/firecrawl/issues/6038)). Implementing a provider backed by the one-shard engine would show the work running inside Firecrawl's own stack. That is my suggestion, not a researched hiring signal.

## Conclusion

The project's binding constraints have moved, and the improvement plan should move with them. Early phases fought FLOPs and postings. Now RAM per page sets the bill. A Python step blocks the cheaper judging designs, and an untested page-fault path backs the 100 q/s row. Relevance is lost in ranges the router skips, not in the judge. Spending to judge more candidates is therefore the expensive way to buy quality. Judging better-chosen neighbours (GAR) and training the same 22M judge on a stronger teacher are cheaper routes to the 0.01 target. The largest dollar lever is not an engineering change at all. It is a product decision about how many of the crawled pages to serve, and Perplexity's own numbers argue for serving fewer.

For Astra's next directive, the evidence supports registering two things now: GAR on routed runs (X2), and the Rust feature port (X1) as the prerequisite for any selector line. The index-selection curve (X3) should enter as a cost-model sensitivity. Topical re-sharding should stay a simulation (X10) until it shows a scored share under about 15% at equal quality. For the Firecrawl pitch, the frame that matters is a measured, falsifiable estimate of what independence from upstream search providers costs, plus one live shard that already behaves like the vertical indexes Firecrawl runs today. Raw index size will not impress a reviewer who has read Perplexity's December post.
