# [the implementer] — 25A overnight, complete handoff

**Start here. This is the only file you need.** It contains this overnight assignment, the complete 25A directive, and all 13 sections of the original 24F with the six original Python blocks. No previous message or missing attachment is needed. The original follows the marker named in 25A. Read it from the file in chunks if the conversation preview ends early. Use the extraction script in 25A on this entire document. Check the original digest before registering E27.

**Decision.** Keep Q+3/160 as the nominal 50 q/s incumbent. Run the original selector gates. Add two independent, bounded experiments that can produce useful results by morning even if the selector dies. First, test the CPU queues in the 100B projection, including a new replica schedule. Second, measure whether an agent reading a short excerpt would receive the annotated answer. Finish the evidence and cost verifier before pursuing optional improvements. Preserve all earlier registrations. This cover adds to the work order and gives precedence to short, decisive tests. It does not change the original selector, allowable test access or earlier acceptance thresholds.

The public baseline reviewed was [4ec0bbd](https://github.com/NishitVSP/searchEngine/tree/4ec0bbd42be5c3903ed71479384455781db90aa0). Check actual HEAD and live jobs once. Use a single writer. Do not run any study until its code, data selection, decision rule, forecasts and direct comparators have a timestamped registration under the owner's commit procedure. The calculations and synthetic checks below are already known. Never count them as held forecasts. Use available free resources only. This handoff authorizes no deployment, paid service, external messages or new redistribution of benchmark material.

## Night plan

Treat the window as approximately eight elapsed hours from kickoff, adjusted to the owner's actual time if provided. Do not spend a fixed number of hours on a failed approach. Use spare time for the next eligible task. Do not stay idle simply because one job is running.

| Window | Do this | Evidence to leave |
|---|---|---|
| First 30 min | Verify both documents, status, disk and artifact IDs. Follow 25A's narrow artifact instruction. Prepare preregistration and tests. | Source hashes, actual start time, immutable registry IDs, first command |
| Early | Start E27 Gate A on v1 train. Stage the CPU-only E29 and E30 work below. | Accepted-packet manifest or precise missing-input diagnosis, versioned controls |
| While waiting | Run E29 analytical and queue checks, implement the one-command claims verification from 25A. Run E30 on one free CPU runner. | Host balance certificate, deadline and queue tables, reproducible evidence test |
| Middle | Continue E27 B/C if allowed, then the separately authorized genuine prefix comparison once decisions are sealed. Begin the local search/update example and 160 live loop. | First failing gate or frozen model, cost-control comparison and live sample |
| Later | Run the 25A guard and transfer tests permitted by its gates. Run E28 on training data only after E27 choices are locked. | Corrected prices, source offsets, real latency logs, E28 opportunity verdict |
| Final 45 min | Avoid launching a long new matrix. Reproduce from a clean tracked state, update README, CI, reports, ledger and outstanding-job manifest. | A readable morning report even if a legitimately long runner task continues |

This is a priority order. E27 C or D never blocks E29, E30, or the verifier. Use one laptop GPU process, one heavy WSL process, and complete GPU measurements serially. Aim for ≤4 concurrent small free runner jobs. Yield capacity to the original 14-way matrix if it actually qualifies. Avoid overlapping heavy local I/O with timings. Plan **an extra 1–4 runner-hours, zero GPU-hours and <0.5 GB extra local space** for E29 and E30. E30's only new dataset is about 4.37 MB on a runner. If the live loop, 138M evaluation and the two-child path cannot all finish, prioritize the 160 path and all eligible registered comparisons. Keep unfinished results marked pending. Avoid new feature branches of research after this list.

When a task fails operationally, preserve logs and inputs, fix the actual cause and permit one bounded retry with the same scientific settings. Use stage progress timestamps, a 20-minute no-progress check and a 5 h 40 min runner cutoff with log upload time left. A long compile showing normal CPU activity is progress. Do not dispatch the same job twice. Never cancel an unrelated workflow. Track run ID, commit, expected artifacts, start time and last confirmed progress in a resumable manifest. Any new result must identify the exact code and input hashes used.

---

## E29 — Does the index fleet actually keep up with bursts?

### The evidence gap

[The previous tail simulator](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/python/tail_latency.py) estimates one query on an otherwise idle fleet. [The new queue simulator](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/python/e26_queue.py) handles the coordinator and judge. Together they leave a question unanswered. How long do all 953 shard requests wait when *successive* cache misses arrive in bursts on the same index hosts?

[The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) explains why rare component delays matter to large fan-outs. [Predictive Parallelization](https://www.microsoft.com/en-us/research/publication/predictive-parallelization-taming-tail-latencies-in-web-search/) examines query variability and high-percentile web-search latency. [Tail-Tolerant Distributed Search](https://arxiv.org/abs/1707.07426) studies the loss from late search nodes. We will preserve complete answers and count late requests. Never turn missing shards into a latency win.

Using the [audited architecture](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/python/frontier_24f.py) and the [24E paired inputs](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/runs/phase24e/frontier/frontier-24e.json), the following is arithmetic under View A for Q+3/160. It is not a real AX102 benchmark.

```text
W = .911 × .526 × .322 × 100 × ((9.03 + .512)/9.555 + 40/953)
  = 16.05643 effective single-core seconds per cache miss over the fleet
C = 46 × 16 × 1.31 = 964.16 effective cores
r = 2 × 50 × (1−.40) = 60 misses/s
C/W = 60.0482 misses/s
rW/C = 99.9197% of projected peak CPU
```

Use the live unrounded cost parameters in code. This is the peak. The average rate buys headroom as designed. There is little additional margin **during** a two-times peak under this view. View B and a lower real repair rate could change the result substantially. Keep both. The old 250 ms p99 contract applies to the judge. Add a separate, explicitly exploratory 500 ms and 1,000 ms end-to-end service test. Never fail an old forecast on a newly invented requirement.

### E29a — A cheap necessary condition

Start with pooled CPU and equal work W per miss. Use the same 1,800-second H2 arrivals as 25A, seeds 7–11 and a fresh locked check on 25001–25005. For each 500 ms and 1,000 ms deadline, give the system every advantage. Pool the whole fleet into one perfectly divisible server. Ignore all network, disk stalls, judging and snippets. Allow any request that would miss to disappear at zero cost.

For equal work and a common relative deadline, accept each next request only when its earliest finish is on time. This maximizes on-time count under these assumptions. With ordered releases, deadlines are ordered too. Swapping an inversion in the execution order of equally sized admitted jobs preserves feasibility. Among all schedules finishing j admitted requests the earliest feasible j-th finish is attained by taking the earliest request that fits after j−1. Induction proves the greedy result. The code tests it against all subsets on tiny instances.

If even this optimistic model misses >1% of requests for a seed, no scheduler can reach 99% on time **for that same equal-work input and capacity**. Real per-query work varies, so the result alone cannot disprove the production system. Use all arrivals for the principal count. For an after-warmup lower bound, drop the warmup arrivals completely and restart empty. Never discard their latencies while allowing them to contribute to the lower-bound miss count. Run a distinct no-rejection FIFO simulation too. The ordinary service path has no drops.

### E29b — A replica schedule with an exact balance property

Use this as a new systems experiment. It may or may not improve tail latency. [Elasticsearch](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-shard-routing) and [OpenSearch](https://docs.opensearch.org/latest/search-plugins/searching-data/search-shard-routing/) already support adaptive replica selection. [Social Hash Partitioner](https://www.vldb.org/pvldb/vol10/p1418-pupyrev.pdf) studies balancing with low fan-out. [Parallelism-Optimizing Data Placement](https://people.eecs.berkeley.edu/~matei/papers/2023/vldb_podp.pdf) studies data placement for parallel performance. I did not find this particular two-bank rotation under the project's placement. Claim the construction and its measured comparison only, without asserting a first publication.

Use only the **lexical replica mapping** of [e24_place.py](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/python/e24_place.py), with m=23 hosts per group. Verify that it is applicable to your priced 46-host layout. If the current physical mapping differs, label it a proposed layout and verify storage and evidence ownership again. The variable m in this paragraph is unrelated to E17's m=4.

Each shard s has replicas on a=s mod 23 and b=23+(a+floor(s/23)) mod 23. Each bank stores 953 shards. Each has 10 hosts with 42 replicas and 13 with 41. Each left host has at least one shard in common with each right host, since 953≥23².

- **Control A.** Alternate full banks for consecutive misses. In 46 misses a heavy host serves 42 × 23 = 966 shard tasks, a light host 41 × 23 = 943. The target is 953. If all work is equal, demand on the hottest host is 966/953 times average. The old average CPU ceiling of 50.04 becomes about **49.37 average q/s** under this particular scheduling assumption. It would overload the busiest host by about 1.28% at the stated peak. This is conditional on equal shard work and that assignment rule. Check what the real path does.
- **Candidate B.** On 13 of each bank's 23 turns, designate a different light host on the other side. Send it one shared shard from each of the ten active heavy hosts. Every heavy host gives away 13 tasks and every light host receives ten. No duplicated searches. Every host now serves exactly 953 tasks per 46 consecutive misses. Twenty queries contact 23 hosts and 26 contact 24. Mean fan-out rises from 23 to 23.565, about 2.46%. This is an RPC trade-off, not a reduction in total shard work.
- **Control C.** Independently choose one of the two hosts for each shard by a seeded balanced coin per request, charging the actual additional host messages. Include the engine's own scheduling policy if different. A best-case all-host fractional work pool is diagnostic only.

Within the class of 23 turns per bank, exact count balance needs at least 26 additional host contacts, since every light host needs to receive some work on an opposite-bank turn. A full cover of this complete bipartite placement must contain all hosts on one side. Any uncontacted host on both sides would leave a shard without a worker. The rotation attains that bound for the stated class. It gives no universal optimality guarantee for cost or latency.

Apply the schedule to **accepted misses**, not incoming requests or qids. Each coordinator can use a local sequence counter with a different initial phase. A global 46-miss guarantee requires a single global sequence. With multiple coordinators claim balance over each completed local cycle only. Report a three-coordinator test with phase offsets 0,15,30 and a synchronized-start sensitivity. Keep logical ownership, generation, comparator and retry identities unchanged. Validate the 160 exact head. Changing which physical hosts combine messages can change the 24F packet reserve. Quarantine the learned arm from this scheduling experiment unless you directly revalidate its packet pools and its quality on that topology. Never transfer a prefix-only bill to learned admission.

```python
from collections import Counter, defaultdict
from itertools import combinations
from random import Random

def make_plan(n=953, half=23, rotate=True):
    # E24-style two-bank lexical layout. Hosts have global IDs 0..2*half-1.
    if not (half > 0 and n >= half * half):
        raise ValueError("requires a shard for every cross-bank host pair")
    copies = []
    for s in range(n):
        a = s % half
        b = half + (a + s // half) % half
        copies.append((a, b))
    slots = []
    for bank in (0, 1):
        edges = defaultdict(list)
        hosts = Counter()
        for s, pair in enumerate(copies):
            src, dst = pair[bank], pair[1-bank]
            hosts[src] += 1
            edges[src, dst].append(s)
        other = Counter(p[1-bank] for p in copies)
        low, r = divmod(n, half)
        heavy = sorted(h for h,c in hosts.items() if c == low+1)
        light = sorted(h for h,c in other.items() if c == low)
        assert len(heavy) == r and len(light) == half - r
        bank_slots = []
        for step in range(half):
            row = [pair[bank] for pair in copies]
            if rotate and r and step < len(light):
                dst = light[step]
                for h in heavy:
                    row[edges[h, dst][0]] = dst
            bank_slots.append(tuple(row))
        slots.append(bank_slots)
    return copies, [row for pair in zip(*slots) for row in pair]

def check_plan(n=953, half=23):
    copies, plan = make_plan(n, half)
    load = Counter()
    for row in plan:
        assert len(row) == n
        assert all(h in copies[s] for s,h in enumerate(row))
        load.update(row)
    assert len(load) == 2*half and set(load.values()) == {n}
    r = n % half
    assert sum(len(set(row)) for row in plan) == 2*half**2 + (2*(half-r) if r else 0)
    return Counter(len(set(row)) for row in plan)

def optimistic_deadlines(arrivals, service, limit):
    # Same work per request, fully pooled CPU, free rejection of misses.
    # For a lower bound start empty at the beginning of the scored cohort.
    if service <= 0 or limit <= 0:
        raise ValueError("nonpositive time")
    last = 0.0
    done = 0.0
    count = misses = 0
    for t in arrivals:
        if t < last:
            raise ValueError("nonmonotone arrivals")
        last = t
        count += 1
        end = max(done, t) + service
        if end <= t + limit:
            done = end
        else:
            misses += 1
    return misses, count

def exhaustive_check():
    rng = Random(251002)
    for _ in range(1000):
        n = rng.randrange(1,10)
        t = sorted(rng.randrange(21) for _ in range(n))
        s, limit = rng.randrange(1,7), rng.randrange(1,15)
        best = 0
        for k in range(1,n+1):
            for ids in combinations(range(n), k):
                finish = 0
                for i in ids:
                    finish = max(finish,t[i]) + s
                    if finish > t[i]+limit:
                        break
                else:
                    best = k
                    break
        assert optimistic_deadlines(t,s,limit) == (n-best,n)
    print("1000 deadline checks passed")

if __name__ == "__main__":
    print(check_plan())
    for half in range(2,20):
        for r in range(half):
            check_plan(half*half+r,half)
    exhaustive_check()
```

### E29c — Test inter-query queues and price the difference

Start in python/e29_fleet.py with the reference below. One host is a pooled FIFO server with 16 × SMT effective cores. Each parent contributes one aggregate job to each visited host. This approximation omits task granularity and combines the repair allowance with first-pass work. It is a scheduling sensitivity, not a physical model of storage. Keep seconds in the simulator.

```python
from math import ceil
from collections import Counter

def cpu_replay(arrivals, schedule, total_cpu_seconds, smt=1.31, extra_slow=None):
    """Parent-FIFO pooled CPU at each host. Inputs in seconds, CPU work in core-s.
    total_cpu_seconds is a per-parent sequence. Uniform shards within each parent.
    The output includes synchronized host completion before judging.
    """
    if len(arrivals) != len(total_cpu_seconds) or not schedule:
        raise ValueError("trace")
    extra_slow = extra_slow or {}
    jobs = [list(Counter(row).items()) for row in schedule]
    n = len(schedule[0])
    hosts = max(max(row) for row in schedule) + 1
    ready = [0.0]*hosts
    effort = [0.0]*hosts
    finished = []
    prior = 0.0
    for j,(a,work) in enumerate(zip(arrivals,total_cpu_seconds)):
        if a < prior or work <= 0:
            raise ValueError("sorted arrivals and positive work required")
        prior = a
        per_shard = work/(n*16*smt)
        end = a
        for h,count in jobs[j % len(jobs)]:
            need = per_shard * count * extra_slow.get(h,1.0)
            ready[h] = max(a, ready[h]) + need
            effort[h] += need
            end = max(end,ready[h])
        finished.append(end)
    return finished, effort

def summary_ms(arrivals, finished):
    if len(arrivals) != len(finished) or not arrivals:
        raise ValueError("empty or incomplete cohort")
    xs = sorted(1000*(b-a) for a,b in zip(arrivals,finished))
    return [xs[max(0,ceil(len(xs)*p)-1)] for p in (.50,.95,.99,1.0)]

def check_replay():
    # One heavy shard per host per wave in this fixture.
    row = [(0,1)]
    done, work = cpu_replay([0,.1,3],row,[32.0]*3,smt=1)
    assert done == [1.,2.,4.] and work == [3.,3.]
    done, work = cpu_replay([0,0],[(0,0),(1,1)],[16.,16.],smt=1)
    assert done == [1.,1.] and work == [1.,1.]
    assert summary_ms([0,0],done) == [1000.]*4
    print("toy timing checks passed")

if __name__ == "__main__":
    check_replay()
```

1. Use 25A's common_parents and at_rate. Run A/B/C and pooled control at 46/48/50/52/54/56 hosts, with Q+3/160 and Q/160 at 50 q/s, both cost views. Recheck 75/100 for the incumbent fleets if the implementation fits. Begin with the representative pilot on 46 and 48. If the general placement formula fails for larger fleets, build and validate a distinct assignment or leave that cell untested. Generate independent per-shard coin assignments in C with a fixed RNG keyed by seed and parent, independent of service and arrival streams. Vectorize or precompute assignment counts in blocks. Do not store a giant parent × 953 × scenarios tensor.
2. Use equal W for the proof. For ordinary replay also use query-correlated work. Prefer observed aligned qid timing traces where available. Preserve each parent's difficulty across all hosts, with an independent-shard sensitivity. If only elapsed times are available, explicitly label them as shape proxies normalized to the architecture's CPU mean. Synthetic fallback for a separately labeled sensitivity: multiply the parent workload by exp(σZ−σ²/2), σ=.25 and .75, Z standard normal independent of interarrival times. Both are assumptions. Never multiply the full fleet peak by two a second time. Do not mistake an effective SMT gain for 32 independent physical cores.
3. Controls for the repair assumption are the full charged scenario, the measured small-fan-out result where applicable and an optimistic zero-replay lower scenario. For per-host estimation assign real replay tasks to the hosts that actually own them where a trace exists. If separating repairs, subtract their allowance from W before scheduling round two. Keep response merging, network and disk separately itemized. Report missing observations. Use 0, 0.25 and 1 ms per one-way RPC as an explicitly synthetic network sensitivity, charged on the critical path per round. Sum actual wire bytes across messages. Do not sum parallel round trips into the latency.
4. Check all physical hosts for overload on CPU, read volume and IOPS. Report backlog by thirds, peak utilization, late fraction, p50/p95/p99, time to drain and worst single host. Inject one lost index host as an additional stress, sending every affected shard to its other replica and recalculating the message sets. One lost index host is a different scenario from the existing one-judge-GPU-down contract. The former may need more hosts. If a schedule would exceed one bank's network limits or violates placement, it fails the systems check.
5. For the end-to-end experiment, feed **actual index completion timestamps** into the paired coordinator and GPU queue. Preserve original arrival, qid and generation. Reorder by readiness, then original ordinal. Join the final reply to the right parent. Add measured snippet service if available, and report it separately. No new arrival draw between stages. Do not add percentile values. Keep slow and failed parents in the denominator. For a synthetic unit test, verify the end-to-end timeline on out-of-order completions, tied finishes, a burst and a very slow parent.
6. Report both the historical contract and the smallest **tested** fleet passing an exploratory 500 ms end-to-end p99 screen, with the 1,000 ms sensitivity beside it. For the new screen require no drops, no persistent backlog, every resource below saturation, all five seeds below the diagnostic threshold, and the existing judge contract. Hold out 25001–25005 for the chosen full-model comparison. If a CPU-only lower bound fails, proceed directly to the next larger fleet for that sensitivity. Never turn a model-only pass into a measured website SLA.

**Decision.** Promote rotation only as a scheduling candidate if canonical results match, no shard is lost or duplicated, mean healthy fan-out is ≤24 for the 46-host layout, and versus the best viable simple schedule it improves either matched provisioned cost by at least one two-host increment or matched first-stage p99 by ≥5% without losing capacity. Show overhead and worst seed. If equal-count balancing fails on unequal work, publish that as the limit. If the tested fleet lacks evidence for end-to-end p99, add an explicit scope qualifier to README. Do not silently change the original $26,697 capacity row.

---

## E30 — How much useful evidence fits in an agent's reading budget?

Make the local search API useful to a reviewer who asks, “Did the page actually contain the answer and did your result show it?” This is distinct from adding a chatbot. No generative model, paid judge or new page embedding.

### Research rationale

- [Firecrawl's search interface](https://docs.firecrawl.dev/features/search) returns highlights, and its [published focus benchmark](https://www.firecrawl.dev/blog/question-format-launch) evaluates evidence selection. This is motivation for evaluating the excerpt itself. Do not compare your numbers to that vendor benchmark.
- [Do RAG pipelines benefit from query-biased snippets?](https://arxiv.org/abs/2612.33889) reports a latency/accuracy trade-off in its KILT experiments. A shorter output can lose essential facts. [Equal Accuracy, Unequal Evidence](https://arxiv.org/abs/2607.10198) examines how search output changes agent behavior. Both are preprints.
- [EXIT, ACL Findings 2025](https://aclanthology.org/2025.findings-acl.253/) and [Prism-Reranker](https://arxiv.org/abs/2604.23734) address evidence selection with learned models. [Fetch-then-Explore](https://arxiv.org/abs/2608.02097) separates page selection from reading it. Here the new experiment measures an inexpensive lexical alternative with deterministic provenance. No claim of parity with those systems.

### Freeze before opening answer labels

Use [Stanford SQuAD 2.0](https://rajpurkar.github.io/SQuAD-explorer/), [paper](https://aclanthology.org/P18-2124/), [official dev-v2.0.json](https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json) only. [Release metadata](https://huggingface.co/datasets/rajpurkar/squad_v2/blob/fa4841721584174c3d4bdbc9c6366a32dc7f4bdf/dataset_infos.json) gives **4,370,528 bytes** and the checksum used below. Fetch on one free runner into RUNNER_TEMP. Do not add a dataset dependency to the quick demo. Record attribution and license, keep raw inputs and extracts temporary, and publish numerical aggregates, scripts and original examples. A failed checksum blocks that evaluation. No data substitution or tuning. The download was not evaluated by Astra.

One document per article, joining its supplied paragraphs in original order with two LF characters. Use every answerable dev question. Inputs to each selector are only question and joined article. Do not supply the annotated paragraph, answer, title metadata identifying the answer or answer offsets to a selector. Make the reference and Rust implementations operate on the same document serialization. Exclude impossible questions from this primary metric because their negatives are paragraph-specific. Report their count. Do not label them article-wide negatives.

**Primary outcome** is the fraction of queries where a returned interval fully contains at least one annotated answer at the **correct source occurrence**. The right text from another position does not count. Report micro mean, article-macro mean, number of questions and articles and article-cluster paired 95% bootstrap intervals using 10,000 resamples, seed 251004. Resample articles, then include all questions of each resampled article. Use total successes divided by total questions per draw for the micro metric. Report a separate long-input slice >512 whitespace words. The result is an answer-span coverage diagnostic on the given article. It is neither end-to-end QA accuracy nor a metric of the indexed web.

Secondary outcomes are returned words, UTF-8 bytes, best gold character intersection-over-union against the union of returned intervals, p50/p95 CPU selection time per page and p99 serialized response size. Include query-independent lead, maximum hit-count density, BM25 contiguous and BM25 two-span greedy at a fixed cap of 96 **whitespace words**. Also show the existing [280-byte HTML snippet](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/crates/se/src/server.rs) after instrumenting its raw interval as a separate production control. Its budget differs. If the pinned MiniLM tokenizer is already available, report actual WordPieces too. Never rename words to LLM tokens.

### One deterministic candidate

Choose the better of a single 96-word window or two non-overlapping 48-word windows on a stride-eight grid, including the last aligned-to-end window. Favor distinct query words, adjacent query pairs and rare terms on the current page. Limit the benefit of repetition. Charge one low-weight singleton equivalent for switching to two fragments. Keep each span verbatim. Return source order and leave a visible break between disjoint spans. Do not invent text connecting the two.

In the reference below each term or bigram is a feature. Its first occurrence contributes four weight units and its second one more. Later occurrences contribute nothing. Thus score(A ∪ B) ≤ score(A)+score(B) for non-overlapping event counts. For descending individual scores, stop scanning a pair branch when that upper bound minus the fixed penalty is strictly below the best found. This is exact over the specified window grid and objective only. Avoid claiming it always contains the correct answer.

```python
# Whitespace-word budgets. Keep character and UTF-8 offsets to the unmodified page.
from collections import Counter
from math import log
import re

IGNORE = set("a an and are as at be by did do does for from had has have how in is it of on or the to was were what when where which who why with".split())

def tokenize(text):
    return [(m.group().casefold().strip(".,:;!?()[]{}<>-_/\"'"), m.start(), m.end())
            for m in re.finditer(r"\S+", text)]

def starts(n, k):
    if n <= k:
        return [0]
    z = list(range(0,n-k+1,8))
    if z[-1] != n-k:
        z.append(n-k)
    return z

def extract(page, query, budget=96, exhaustive=False):
    if budget < 16 or budget % 2:
        raise ValueError("invalid budget")
    q = [w for w,_,_ in tokenize(query) if w and w not in IGNORE]
    qset = set(q)
    ts = tokenize(page)
    n = len(ts)
    if not n:
        return []
    words = [w for w,_,_ in ts]
    freq = Counter(w for w in words if w in qset)
    # Counts within this page only. Query-specific, bounded, integer weights.
    unigram = {x: round(100*(1+min(4,log((n+1)/(1+freq[x]))))) for x in qset}
    pairs = set(zip(q,q[1:]))
    events = []
    for i,w in enumerate(words):
        if w in unigram:
            events.append((i, i+1, w))
        if i and (words[i-1],w) in pairs:
            events.append((i-1, i+1, (words[i-1],w)))
    def weight(term):
        if isinstance(term,tuple):
            return (unigram[term[0]]+unigram[term[1]])//4
        return unigram[term]
    def score(c):
        return sum(weight(t)*(4+int(v>=2)) for t,v in c.items() if v)
    def windows(k):
        for i in starts(n,k):
            j = min(n,i+k)
            c = Counter(t for a,b,t in events if i <= a and b <= j)
            yield score(c), i, j, c
    # On ties prefer one excerpt, then earlier start(s).
    best = min(windows(budget),key=lambda x:(-x[0],x[1]))
    key = (-best[0],1,best[1])
    picked = [(best[1],best[2])]
    if n > budget:
        small = sorted(windows(budget//2), key=lambda x:(-x[0],x[1]))
        for i,(s,a,b,c) in enumerate(small):
            if not exhaustive and 2*s-400 < -key[0]:
                break
            for j in range(i+1,len(small)):
                t,u,v,d = small[j]
                if not exhaustive and s+t-400 < -key[0]:
                    break
                if not (b <= u or v <= a):
                    continue
                spans = sorted([(a,b),(u,v)])
                trial = (400-score(c+d),2,spans[0][0],spans[1][0])
                if trial < key:
                    key, picked = trial, spans
    return [(ts[a][1],ts[b-1][2]) for a,b in picked]

def check_extract():
    from random import Random
    rng = Random(251003)
    for _ in range(500):
        page = " ".join(rng.choices(["water","α","π","café","café","x","b","z","🚀"], k=rng.randrange(300)))
        q = rng.choice(["x water", "café b", "the", "z b α π", "🚀", "what water z", "unknown"])
        ans = extract(page,q)
        assert ans == extract(page,q,exhaustive=True)
        assert sum(len(page[a:b].split()) for a,b in ans) <= 96
        assert all(x[1] <= y[0] for x,y in zip(ans,ans[1:]))
        for a,b in ans:
            i,j = len(page[:a].encode()),len(page[:b].encode())
            assert page.encode()[i:j].decode() == page[a:b]
    print("500 excerpt checks passed")

if __name__ == "__main__":
    check_extract()
```

### Ready-to-use evaluation core

Combine this block and the preceding selector in python/e30_evidence.py. Add a thin CLI that calls evaluate_public(path), accumulating scores by article. Keep qids only in ephemeral working files. The checks exercise offsets and budgets alone. They do not run the public benchmark.

```python
# Use with tokenize, starts and extract from the block above.
import hashlib
import json
from pathlib import Path
from math import log

def cases(article):
    parts = [p["context"] for p in article["paragraphs"]]
    page = "\n\n".join(parts)
    offset = 0
    for p in article["paragraphs"]:
        context = p["context"]
        for qa in p["qas"]:
            if qa["is_impossible"]:
                continue
            gold = set()
            for answer in qa["answers"]:
                a = answer["answer_start"]
                b = a+len(answer["text"])
                if not (0 <= a < b <= len(context) and context[a:b] == answer["text"]):
                    raise ValueError("invalid official character offsets")
                gold.add((a+offset,b+offset))
            if not gold:
                raise ValueError("missing answer")
            yield qa["id"], page, qa["question"], sorted(gold)
        offset += len(context)+2

def baselines(page, query, budget=96):
    toks = tokenize(page)
    if not toks:
        return {k:[] for k in ("lead","density","bm25","split")}
    q = set(x for x,_,_ in tokenize(query) if x and x not in IGNORE)
    def block(i,k):
        return toks[i][1], toks[min(len(toks),i+k)-1][2]
    def scored(k):
        docs = []
        df = Counter()
        for i in starts(len(toks),k):
            tf = Counter(w for w,_,_ in toks[i:i+k] if w in q)
            df.update(tf.keys())
            docs.append((i,tf))
        N = len(docs)
        idf = {x: log(1+(N-d+.5)/(d+.5)) for x,d in df.items()}
        for i,tf in docs:
            z = sum(idf[x]*v*1.9/(v+0.9) for x,v in sorted(tf.items()))
            yield z,sum(tf.values()),i
    cont = list(scored(budget))
    b = max(cont, key=lambda x:(x[0],-x[2]))[2]
    d = max(cont, key=lambda x:(x[1],-x[2]))[2]
    spans = []
    for _,_,i in sorted(scored(budget//2),key=lambda x:(-x[0],x[2])):
        a,e = block(i,budget//2)
        if all(e<=u or a>=v for u,v in spans):
            spans.append((a,e))
        if len(spans)==2:
            break
    if len(spans)<2:
        spans = [block(b,budget)]
    return {"lead":[block(0,budget)],"density":[block(d,budget)],
            "bm25":[block(b,budget)],"split":sorted(spans)}

def score_spans(page, spans, gold):
    chars = sum(b-a for a,b in spans)
    size = sum(len(page[a:b].split()) for a,b in spans)
    if size>96 or any(not 0<=a<b<=len(page) for a,b in spans):
        raise ValueError("budget or source interval")
    if any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("out of order or overlapping")
    hit = int(any(a<=s and t<=b for s,t in gold for a,b in spans))
    best = 0.0
    for s,t in gold:
        inter = sum(max(0,min(t,b)-max(s,a)) for a,b in spans)
        best = max(best,inter/(chars+t-s-inter))
    return hit, size, best

def evaluate_public(path):
    raw = Path(path).read_bytes()
    if len(raw)!=4370528 or hashlib.sha256(raw).hexdigest() != "80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8":
        raise ValueError("unexpected version")
    data = json.loads(raw)["data"]
    seen = set()
    for aid,article in enumerate(data):
        for qid,page,q,gold in cases(article):
            if qid in seen:
                raise ValueError("duplicate")
            seen.add(qid)
            methods = baselines(page,q)
            methods["choice"] = extract(page,q)
            yield aid, qid, {k:score_spans(page,v,gold) for k,v in methods.items()}

def check_offsets():
    sample = {"paragraphs":[{"context":"A café","qas":[]},
        {"context":"π is here.","qas":[{"question":"Where is π?","is_impossible":False,
        "id":"fixture","answers":[{"answer_start":0,"text":"π"}]}]}]}
    qid,page,q,gold = next(cases(sample))
    assert gold==[(8,9)] and page[8:9]=="π"
    assert score_spans(page,[(0,6)],gold)[0]==0
    assert score_spans(page,[(8,9)],gold)==(1,1,1.0)
    assert all(score_spans(page,v,gold)[0]==1 for v in baselines(page,q).values())
    # A copied answer string at the wrong occurrence must not pass.
    assert score_spans("yes yes",[(0,3)],[(4,7)])[0]==0
    print("source offset checks passed")

if __name__ == "__main__":
    check_offsets()
```

For a minimal numerical smoke report after preregistration, use this main loop in addition to the per-article interval calculation.

```python
def numerical_report(path):
    n = 0
    sums = {}
    for aid,qid,arms in evaluate_public(path):
        n += 1
        for arm, values in arms.items():
            z = sums.setdefault(arm, [0,0,0.0])
            for j,v in enumerate(values):
                z[j] += v
    if n == 0:
        raise ValueError("empty release")
    return {"n": n, "means": {a:[x/n for x in v] for a,v in sums.items()}}
```

**Controls and gate.** Freeze the entire algorithm and numeric registry before running it. No after-the-fact change to the stopword list, widths or split penalty. Report every arm, including negative results. To recommend the new selector require a gain of ≥.010 absolute primary coverage vs **each** of contiguous BM25 and greedy split, positive lower endpoint of each paired 95% interval, and no loss >.005 against the best control on the long-input slice. Require zero invalid offsets or budget violations. Otherwise retain the simplest stronger result and retire this selection claim. All results are on a public development set. No claim of hidden-test generalization.

If it passes, port the scorer to Rust in an opt-in plain-text evidence path. Precompute each document's matching events and move pointers or prefix counts to avoid rescanning the body for every window. Keep the existing UI compatible. Test at least 1,000 Python/Rust interval identities across Unicode, repeated answers, duplicate words, absent terms and short pages. Use the first 1,000 eligible examples for speed, five interleaved same-session repetitions, same single thread and warm data. A candidate whose Rust p95 exceeds 2 ms per page or whose intervals differ stays experimental. Report full request latency as well. If the lexical prototype fails, keep the verified source-offset improvements for the existing snippets.

**Optional end-to-end diagnostic after a clean given-page run.** Index the same joined articles with the actual Rust BM25, query all eligible questions, freeze top four and provide 96 words per result. A success requires both retrieving the exact source article and selecting the gold occurrence there. Give source-page recall@4, conditional coverage and overall success. Their product must agree by count identity. Compare against the same retrieved articles with the two strongest fixed controls. Label this a small derived collection, not web retrieval. No test labels in generation.

### Do not accidentally make full-text reads free

The [cost model](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/cost_model.py) has a text storage line and a bundled 20 core-ms/query allowance covering several roles. Neither establishes request-time HDD latency. The ranking path's first 240 stored WordPieces cannot support arbitrary deep source offsets by itself.

- Separate cached complete responses, warm document cache hits, real cold body fetches and an excerpt-only fast mode. State which path can actually show a supporting passage. Measure whether the store's existing evidence window covers the same gold occurrence only when a validated map from WordPieces to original offsets exists.
- For 50 average q/s, 40% response-cache hits, doubled peak and ten full-page reads per uncached query, the upper planning load before document-cache hits is 600 logical reads/s. With two eight-disk hosts that averages 37.5 reads/s per drive under perfect balance, 75 under one-host loss. At 100 q/s those become 75 and 150. These are **demand estimates**, not disk capabilities. Include a second case where the cache stores IDs only. Then result-cache hits may still need source reads. Account for compressed size, alignment, duplicate reads, queueing and replication. A free runner SSD cannot establish physical HDD tail performance.
- Measure the actual response size, observed CPU and read amplification for top 1/4/10. Show the cost of the excerpt-capable API separately from ranked IDs. Subtract costs included in the existing coordinator allowance before adding incremental work. If the HDD path cannot be validated, mark full-page latency unverified. Keep the ranking-only model reproducible.

---

## Overnight registration and review sheet

The following 14 forecasts are **additional** to 25A's 18 and the original E27's 23. Record them once before measurement. Mark blocked, inapplicable, failed and passed distinctly. All numbers from known arithmetic, external studies and my synthetic tests are separate. If a cell has already been inspected, classify it as descriptive.

| ID | Outcome | Forecast |
|---|---|---:|
| N01 | Optimistic pooled bound, View A, 46 hosts, Q+3/160, equal W, H2 60/s, all arrivals, mean miss fraction at 500 ms across 7–11 | .020–.120 |
| N02 | Same at 1,000 ms | .008–.080 |
| N03 | Same 500 ms optimistic bound at 52 hosts | .000–.025 |
| N04 | B/A first-stage p99 ratio, 48 hosts, Q+3/160, View A normalized equal work, arithmetic mean of five seed ratios | .80–1.10 |
| N05 | B/A ratio as N04, parent-shared lognormal σ=.75, same factors per arm | .75–1.15 |
| N06 | Smallest tested even index-host count in 46–56 with FIFO rotation, Q+3/160, CPU-only p99 ≤500 ms, mean work, all five seeds, no backlogs growing over thirds by 25A stability rule | 50–56 |
| N07 | Rotated vs alternating first-round serialized host reply bytes at K160, 46-host emulation using existing compact host rows, no repairs, if trace permits | 1.00–1.06× |
| N08 | E30 answerable-query micro coverage at 96 words, contiguous BM25 | .35–.78 |
| N09 | Candidate minus contiguous BM25, absolute coverage | −.06 to +.06 |
| N10 | Candidate minus split BM25, absolute coverage | −.03 to +.09 |
| N11 | Candidate minus article lead, absolute coverage | +.12 to +.55 |
| N12 | Share of eligible queries returning two excerpts | .10–.70 |
| N13 | E30 conditional Rust speed trial, single-page p95 on the fixed cohort, if unlocked | .03–2.00 ms |
| N14 | E30 optional article retrieval, actual Rust source recall@4, all eligible queries | .65–.98 |

For N04–N06 seed numbers are 7–11, arrivals H2 at 60/s for 1,800 s, discard the first 10% of response observations only after simulating the full queue. Use σ=0 for N04 and N06. Compute nearest-rank p99. For N05 generate one shared multiplier per arrival with a separate fixed stream random.Random(500000+seed). N06 above 56 counts as a forecast miss when all registered host counts were tested and failed. For N07 no 953-way production network trace currently exists. Use only a clearly defined aggregation emulation if actual retained rows suffice, otherwise state unmeasured. Never substitute the mathematical fan-out ratio as a hit. Report N01–N03 as simulations under restrictive assumptions, without spending runner hours on full neural scoring.

**Independent checks already made outside the project.** The reference produced 20 turns with 23 hosts and 26 with 24 for the 953-shard mapping. It checked valid replica ownership and exactly 953 tasks per host over the cycle. The equal-work deadline algorithm matched exhaustive subset scheduling on 1,000 toy cases. The excerpt upper bound matched enumerating all legal grid pairs on 500 synthetic inputs with budget and Unicode checks. None of those checks measured the E27 selector, E28 relevance, real web response times or the Stanford benchmark. The supplied snippets are references to embed and test. They do not self-run an experiment.

### Return one morning packet

Use one integrated DECISION-REPORT-25A.md and a short docs/MORNING-25A.md. Add the following near the top, before the full 25A report sections.

1. **One line per completed result.** What held, what failed and what remains unmeasured? State whether the first 24F gate actually ran. Give the exact first stop if it failed.
2. **Credibility check.** Show the one command, CI result, one returned excerpt from original fixtures, exact offsets, a before/after update, and the first stage missing from a fully live path. Do not make a screenshot of synthetic data look like open-web results.
3. **Capacity vs response time.** Give the 46-host capacity assumption, hottest-host load, empirical or simulated queue outcome, serialized overhead and the price sensitivity of +2/+4/+6 hosts. At the historical unit price each pair costs about $734.16/month. Show simulated, measured and unsupported parts distinctly.
4. **Evidence delivered.** Give the best control, new method and paired intervals, source recall, excerpt success rate, representative response sizes and which price actually covers producing the text. Report both a win and a failure drawn from the controlled fixtures if appropriate.
5. **Status table.** Show preregistration commits, result paths, actual laptop/runner resources, blockers, remaining jobs, the last verified commit and one recommended next decision. Validate all numbers against machine-readable output. Avoid a stale “everything done” message if a job is still active.

Nothing else should start after these directives. Finish all independent work that fits the available window. Leave a resumable checkpoint when a real job or dependency is outstanding. Do not keep issuing empty polling loops or spend spare time on unregistered optimization.

## Embedded directives

The rest of this file is the exact previous complete 25A file, including 24F. Its raw SHA-256 is 60f6fc248403a50b295040ca9b6c7ab17e8a96dfffa9813925bf46fe4213e62a. The 24F extraction instructions in it work directly on the unmodified combined file. If you see only this cover, open the underlying Markdown file rather than relying on a truncated preview. Preserve each historical document verbatim.

---

