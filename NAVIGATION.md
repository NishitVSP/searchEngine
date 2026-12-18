# Navigational search at web scale: research, design, scenarios

Written 18 Dec 2026, after Phase 3 and before any code for it. Predictions in section 6 are fixed before the runs.

## 1. The problem, measured

Phase 3 searched 104.9M FineWeb pages for the names of 484 popular sites (Tranco top 10,000 whose homepage is in the corpus). The homepage came first for **13%** of them. Within a single 5M-page shard it came first for 46%.

**The cause is score saturation, not missing data.**
- BM25F adds a page's weighted term counts across fields, then saturates: `score = idf × tf' / (k1 + tf')`, which can never exceed `idf` (J21).
- For a one-word query like "github", thousands of pages repeat the word in their URL and text. They all reach the ceiling: in Phase 3 the top 12 results for "github" score exactly 6.44.
- The homepage reaches the same ceiling and then loses an arbitrary tie-break. For "nytimes" it scored 6.61 against 6.68 for the first result.
- More pages means more pages at the ceiling, so the problem grows with the corpus. Many of the winners are keyword-stuffed spam, e.g. `mytechorbit.com/www-yahoomail-com-yahoomail-com-login-yahoo-mail-sign-in/` for "yahoo".
- **Consequence:** giving the URL field a bigger weight inside BM25F cannot fix this, because the ceiling is reached anyway. The evidence that a page *is* the site's homepage has to be scored outside BM25F's saturation.

About 10-25% of web queries are navigational (P09, P10, P11), so this matters for any claim of a working search engine.

## 2. What the peer-reviewed literature says

| Paper | Finding that shapes the design |
|---|---|
| Kraaij et al., SIGIR 2002 (J14) | A prior on URL form (root, subroot, path, file) put more than 70% of entry pages at rank 1 and 89% in the top 10; plain content ranking "performs disappointingly" |
| Craswell et al., SIGIR 2001 (M06) | For site finding, BM25 on anchor text is twice as effective as BM25 on content, on 18.5M pages |
| Upstill et al., TOIS 2003 (J16) | Of URL type, in-degree and PageRank, only URL type gave consistent gains in realistic settings; link popularity helped find *popular* homepages |
| Craswell et al., SIGIR 2005 (J15) | Static evidence (PageRank, in-degree, URL length) should be added to BM25 through its own saturating transform, not mixed into term weights |
| Robertson et al., CIKM 2004 (J21) | BM25F combines fields before saturating: the reason extra field weight cannot break the tie |
| Kang & Kim, SIGIR 2003 (J18); Lee et al., WWW 2005 (J19) | Navigational and informational queries need different evidence; intent can be detected, mostly from anchor and click data |
| Ntoulas et al., WWW 2006 (L07) | Content features catch 86% of spam pages; the route to demoting keyword stuffing (later, with AI-1's quality score) |
| Fröbe et al., ECIR 2022 (M12); Eiron & McCurley, SIGIR 2003 (M09) | Anchor text still helps in the neural era, and behaves like user queries; anchor text for MS MARCO documents is public |
| Wang et al., WWW 2011 (J20) | Breaking domain names into words needs a web-scale language model |
| Craswell et al., CIKM 2020 (P12) | ORCAS: 18M real Bing clicks on MS MARCO documents |

## 3. Options considered

| Option | Evidence | Cost | Risk | Decision |
|---|---|---|---|---|
| Raise the URL field weight in BM25F | J21: capped by saturation | none | Does not work: measured above | No |
| **Homepage component**: a separate, separately saturated score for "this page is the root of a site whose name matches the query" | J14, J16 (URL type is the strongest, most consistent signal) | one extra short posting list per site | Brand-name domains owned by spammers | **Yes** |
| Site component on every page of the site | J16 (weaker) | ~2 postings per page | Boosts all pages of a big site for informational queries | Test as an ablation |
| **Whole-query concatenation** ("home depot" → `homedepot`) | Standard domain matching; avoids word breaking | one dictionary lookup per query | Short informational queries matching a domain | **Yes**, queries of 2-4 words |
| Word-breaking domain names ("bankofamerica" → "bank of america") | J20 | measured here: 3,500 names/s, too slow for streaming | Measured errors: "github" → "git hub", "expertsexchange" → "experts exchange" | No; concatenation covers the same cases |
| **Site popularity** from Common Crawl's domain ranks (harmonic centrality, M13), inside the homepage component | J16, J15 | free, 2.7 GB file, top 5M domains used | Circular with the Tranco test set (both reflect links) | **Yes**, reported with and without |
| Anchor text field | M06, M09, M12 | FineWeb has no links; needs Common Crawl link data, or our own crawler (Phase 6) | Spam anchors (M11) | Measure on MS MARCO, where anchors exist; FineWeb later |
| Query-independent URL prior for all queries | J14 | none | Pushes homepages into informational results | No: the homepage component only fires when the query matches the site's name |
| Navigational-intent classifier | J18, J19 | needs click or anchor data | Misclassification | Later (AI-3, Phase 7); the component above is intent-free |

## 4. Design

**At index time**, for each page, from its URL:
- **Site name:** the registrable domain's label from the Public Suffix List (`maps.google.co.uk` → `google`), plus subdomain labels except `www`, `m`, `amp` (→ `maps`). A hyphenated label also gets its joined form (`coca-cola` → `coca cola cocacola`). IP addresses and punycode labels are skipped.
- **Homepage field:** the site name, only on root pages (path empty, `/`, or `/index.*`, no query string).
  - With popularity on, the domain label is repeated by a popularity bucket from Common Crawl's domain ranks: 1 time, plus 1 each for the top 1M, 100k, 10k and 1k domains (at most 5). Term frequency then saturates as Craswell et al. (J15) recommend for static evidence.
- **Site field** (ablation only): the site name on every page.
- **Separate fields:** the homepage and site fields are indexed as their own terms (a prefix keeps them apart from content terms). They get their own idf and saturation, so their score adds on top of the content score instead of disappearing under its ceiling.

**At query time:**
- Each query term also looks up its homepage-field (and site-field) variant.
- A query of 2-4 words also looks up its concatenation, e.g. `homedepot`.
- Nothing else changes: the same BM25F, top-k pruning and shards. Phase 2's static pruning keeps the new postings because they carry high impact.

## 5. Scenarios

| Scenario | Example | Handled by | Tested on |
|---|---|---|---|
| Brand name repeated by spam pages | "yahoo" | Homepage component: spam pages are not the root of a site named yahoo | FineWeb Tranco set |
| Same name, several country sites | google.com vs google.de for "google" | Popularity bucket | FineWeb Tranco set, ORCAS |
| Multi-word brand | "home depot", "wells fargo" | Query concatenation | ORCAS, FineWeb |
| Brand different from domain | "new york times" → nytimes.com | Only anchor text can do this | MS MARCO with anchors; FineWeb gap stays visible |
| Subdomain site | "google maps" → maps.google.com | Subdomain labels in the site name | ORCAS |
| Homepage not in the corpus | the site has only deep pages crawled | Site field (ablation) | not in our test sets; noted |
| Lookalike or spam domain whose name matches | yahoo-mail-login.example | Exact-label match plus popularity; residual risk | Spot checks; spam classifier is later |
| Informational query that matches a site name | "python list comprehension" vs python.org | Homepage component adds one term's worth of score; content still has to match the other terms | TREC DL 2019/2020, MS MARCO dev: must not drop |
| Short informational query that concatenates into a domain | "best laptops" → bestlaptops.com | Accepted risk | TREC DL, MS MARCO dev |
| Shards with different statistics | idf of `github` homepage term per shard | Same as other terms; merged as in Phase 3 | FineWeb 20 shards |
| Pruned final layout | Phase 3 lost 0.46 → 0.35 per shard | High-impact postings survive pruning | FineWeb final layout |
| Index size and speed | extra postings, extra query terms | Measured | bytes/page, latency |
| Evaluation bias | popularity prior vs popularity-chosen targets | Report with and without; add ORCAS (real clicks) and mid-popularity Tranco sites | all |
| Tuning on the test set | choosing field weights | Choose on TREC DL 2019 + ORCAS dev; report TREC DL 2020 + ORCAS test + FineWeb | all |

## 6. Experiments and predictions (fixed before running)

**E1: MS MARCO documents (3.2M pages with URLs), one GitHub runner per configuration.**
- **Configurations:** base (text + URL, as Phase 3); + homepage component; + site component; + popularity; + query concatenation; + anchor text (as a BM25F field, and as a separate component).
- **Navigational test: ORCAS** queries whose clicked document is a site root. Split by query hash into dev and test, up to 5,000 each. Metrics: hit@1, MRR@10.
- **Informational tests:** TREC DL 2019 (dev) and 2020 (test) document judgments, nDCG@10; MS MARCO document dev, MRR@100.

**E2: FineWeb 105M pages, 20 runners, the configuration chosen on E1's dev sets.**
- **Navigational tests:** the Phase 3 Tranco top-10k set, plus up to 1,000 sites sampled from Tranco ranks 10k-1M (less popular).
- Also: bytes/page, latency and merged recall, against Phase 3.

| Prediction | Value |
|---|---|
| FineWeb Tranco-top hit@1, homepage component + concatenation, no popularity | 0.45-0.75 (from 0.13) |
| Same, with popularity | 0.60-0.85 |
| FineWeb Tranco mid-popularity hit@1, with popularity | 0.55-0.85 |
| ORCAS navigational MRR@10 | +0.10 or more over base |
| ORCAS navigational MRR@10, + anchor text on top | a further +0.03 or more |
| TREC DL 2019/2020 nDCG@10 | within ±0.01 of base |
| MS MARCO document dev MRR@100 | within ±0.005 of base |
| Bytes/page (FineWeb final layout) | +3% or less |
| Mean latency per shard | +5% or less |

**Adopted as the default** if navigation improves and the informational metrics stay within tolerance.

## 7. Not in this step

- **Anchor text for FineWeb:** needs Common Crawl's link data (WAT files) or our own crawler. Phase 6's crawler keeps links natively.
- **Spam demotion:** AI-1's quality score (Phase 4), using L07's content features.
- **Intent detection and learned site ranking:** AI-3 (Phase 7) and the AI-5 ranker; this step gives them the homepage, site and popularity signals as features.

## 8. Results (18 Dec 2026)

Full tables: [RESULTS.md](RESULTS.md), "Navigational search at scale".
- **E2, FineWeb 105M:** the exact homepage field with popularity takes hit@1 from 0.13 to 0.97 on top sites and from 0.31 to 0.97 on less popular ones, in the pruned production layout. Without popularity, top sites reach 0.84. Bytes/page +2.8%.
- **E1, real Bing queries (ORCAS):** link text as an ordinary BM25F field is selected by the rule fixed in advance: MRR@10 0.106 → 0.253 (test 0.259), and ordinary queries slightly improve. The exact homepage field alone gives +0.024 and leaves ordinary queries unchanged. The per-word homepage field and separately scored link text both reach higher ORCAS scores but cost TREC DL19 0.05-0.13 nDCG@10, so they are rejected.
- **Why FineWeb and ORCAS disagree:** FineWeb's queries are domain labels, exactly what the homepage field holds; real queries often are not. E1b measures how often.

**Adopted:**
- Index: site, homepage and per-word homepage fields with popularity buckets; link text as an ordinary field wherever the crawl has links (weight 10, b 0.6 after E1b; it was 3).
- Query: exact homepage field at weight 2 and query concatenation on every query; per-word homepage field off until AI-3 can tell navigational queries apart; site field off.

## 9. Follow-up experiments (predictions fixed before running)

**E1b: link text and the homepage field together; which queries each one finds.** MS MARCO, configurations `anchornav` (link text weight 3 + homepage fields) and `anchornav10` (link text weight 10), plus `nav` again. The top 10 of every ORCAS run is kept, and [python/navexp_analyze.py](python/navexp_analyze.py) splits ORCAS queries into three classes:
- **exact:** the query is a clicked site's name ("github", "bank of america");
- **name+words:** it contains the name plus other words ("facebook login");
- **other:** neither ("bofa").

**E2c: latency of the adopted setting on the same machines.** FineWeb, 4 of the 20 shards, ordinary (dev) queries three times on each machine: homepage fields off, the adopted setting, and the per-word field on.

| Prediction | Value |
|---|---|
| ORCAS dev MRR@10, link text + exact homepage field | 0.27-0.30 (link text alone 0.253) |
| TREC DL19 nDCG@10, same | within 0.01 of link text alone (0.529) |
| Link text weight 10 vs 3 | higher ORCAS MRR@10, lower DL19; the selection rule decides |
| Share of ORCAS queries in the exact class | 5-20% (the exact field moved overall hit@1 only 0.073 → 0.097) |
| Exact class hit@1 with the exact homepage field | 0.5 or more |
| Per-shard latency, adopted setting vs fields off | mean +5% or less, p99 +5% or less |
| Per-shard latency, per-word field on vs off | p50 +15% to +35% |

**Results (19 Dec 2026), details in [RESULTS.md](RESULTS.md):**
- **E1b:** link text plus the exact field reaches ORCAS dev MRR@10 0.263 at weight 3 and 0.283 at weight 10. The rule selects weight 10 with DL inside its limits.
  - Exact-name queries are only 3.4% of ORCAS, and the exact field lifts them to 0.92 hit@1.
  - Queries with the name plus other words (37%) are the gap left. Per-word matching would lift them to 0.54 but costs DL19 0.08, so it waits for the intent model (AI-3).
- **E2c:** the adopted setting costs ≤ 1.1% latency. The per-word field adds 34-43% at p50.
- Verdicts: 4 met, 3 missed. The exact class is smaller than predicted, link text at weight 3 fell short of the range, and the per-word field costs more latency than predicted.

