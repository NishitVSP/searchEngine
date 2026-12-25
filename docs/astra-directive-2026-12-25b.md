# ASTRA 25B overnight + 25C if time permits

**[the implementer], this is the only handoff you need.** The complete original 25B is embedded below. It has not been executed by Astra. Read the execution order here, the original 25B and the optional 25C specification before registering. Continue autonomously until the applicable work is complete or the overnight window ends. Do not ask the sleeping owner to choose between the predeclared branches.

## 1. Operating decision

Do **25B first**. It can fill a night by itself. Its main deliverable is a measured CPU demand curve for the real 104.9M shard, plus a defensible answer to whether a 46-host fleet can sustain 50 average searches/s at the declared latency target. Include the best cost/quality/throughput frontier the evidence supports. Preserve the 25A Q+3/160 incumbent, its scope caveats and all negative outcomes. A cheaper simulation alone does not change the quality default.

**25C is the only additional research authorized by this handoff.** It is a trace-only study of how to route two-replica shards at 75 and 100 average searches/s, including a failed host. It needs no new index, neural inference or paid infrastructure. It starts *after* 25B. The stop instruction at the end of the embedded 25B closes that round, permits the conditional 25C below, then stops. This cover controls scheduling only. It does not relax any registration, evidence or acceptance rule. The original text is byte-preserved in the final part of this file.

### Time and budget

- Record current UTC at kickoff, the owner’s local time if available, the latest project commit and live jobs. Work inside a single **eight-hour maximum** from kickoff, reserving at least the final 35 minutes for checking outputs and a concise handoff. Finish earlier if done. Never sleep simply to use up the window. Observe the project’s zero-spend limits, existing Git permissions, single-writer discipline and one-heavy-job laptop rule. Do not modify a second checkout, schedule a subsequent recurring job, expose a service, or purchase capacity.
- First verify the Stage 5 preservation run and its integrity. Only the preserved indexes are needed for the large run. The original's expiration is not a deadline if that copy is intact. If unavailable, apply 25B's explicit fallbacks without a full rebuild. No other agent should touch this checkout. Do not stop, overwrite or clean up another person's work.
- Aim to start the primary remote measurement by hour 2. While it runs, implement replay checks, cost reconciliation, the E33 clock audit and report scaffolding. Launch the one permitted independent measurement as soon as the registered validity prerequisites pass, even when the improvement is disappointing. Do not launch an optional job whose estimated completion plus report time exceeds the deadline.
- Check progress by job run ID and heartbeat, with exponential polling up to 120 s and a bounded timeout. Arrange an obvious progress line after every benchmark cell. A lack of progress for 20 minutes triggers a log/runner check, not an automatic rerun. Keep attempt IDs, errors and invalidations. No endless polling, mass resubmission, new infrastructure or silent replacement of a lost run. Protect benchmark isolation. No WSL batch competing with a laptop clock measurement. Only manage jobs started by this round, respecting existing permissions.
- At hour 5½ assess the critical path. Complete the primary measurements, evidence, 25B registration ledger, required controls, and the guarded decision before secondary sensitivities. Avoid a Cartesian grid. Mark missing cells explicitly. Never call an incomplete guard a pass. If all valid 25B work is finished or a real external blocker prevents more, write and freeze its report **before** scheduling 25C.
- If ≥120 minutes remain including the final reserve, do 25C geometry and its conditional trace replay. With 65–119 minutes remaining, do only the geometry and arithmetic audit. With less, skip 25C and finish 25B. No waiting for this time gate. If no 25B per-query traces exist, limit 25C to geometry, necessary capacity bounds and tests. No simulated latency promotion from invented traces.
- Commit registrations before new measurements in each round, using the existing permission and publication rules. A directive is not itself a registration. Keep author settings as configured. Use separate result commits. If a new write or push would exceed current authority, finish local authorized work, state the publication blocker, and do not launch dependent experiments without the required registration.

### Read and preserve the original

The last section begins after the exact standalone marker below, shown here as inline text.

`<!-- BEGIN FROZEN ASTRA 25B ORIGINAL -->`

If this file is available on disk, split on the **standalone line** including its trailing newline and take every byte after it. LF-normalized UTF-8 should give 72,746 bytes and SHA-256 `f2d30e6dccd82072d6ea3b0dec18523bc9923bf1984a4a5ceee17cb69ff567e1`. If handed a paste, verify that the nine numbered sections 0–8, B01–B21, both Python blocks and the closing paragraph are present. Preserve and explain any line-ending or clipboard normalization. Do not claim a verified digest without comparing it. If the input is truncated, recover the complete owner-provided handoff at the absolute path in the launch message. Do not replace lost instructions with guessed gates.

## 2. Execution notes for 25B

These resolve details before observation. Keep them in the 25B registration alongside the unchanged 21 predictions.

1. **Make the expensive run useful even if U is wrong.** Test R and S against exact references independently. Separate any U failure so valid R work can proceed. Keep identical outcomes mandatory for any speed claim. Include the existing 2,615 MiB stress cell for S at first submission. Include the disjoint-cohort confirmation and full 2,906 MiB primary cells before spending time on nonessential combinations. Make a list of planned cells and a machine-readable ledger of emitted versus planned rows.
2. **One W for one bill.** Keep a distinct CPU column, service wall time column and throughput column. Actual wall time includes waiting. Actual CPU includes overlapping work done by multiple threads. If `W` already includes 953 first-wave shard invocations plus sampled repairs, multiply by peak misses/s once. Charge separately measured missing routing or transport work once. Do not apply the old ratio or storage replica count to that same CPU. For active load variation retain both original 25A judge guard and the downstream judge test on arrivals emitted by the actual index simulation.
3. **Keep model and denominator attached.** A budget must use the same K, route, query population, repair rule, precision and cost treatment in each comparison. Use the main 1,000 rows for registered CPU forecasts. Use the joined 980 for pipeline replay if verified. Key joins by ID and verify one-to-one before stripping IDs. Hold source rows and qrels out of public output. Record tagged per-query numeric rows with ordinals and the mapping digest. Preserve any missing cohort as missing.
4. **Protect the critical path.** A 41-point × 5-seed band at 60 misses/s and 1,800 s is roughly 22.1 million parents before trying another count. Precompute the fixed host/turn lists, service vectors and repair draws once per seed up to the largest rate. Keep the same prefixes when varying the rate. For clear failures with an analytically impossible offered mean, publish the arithmetic separately from any registered empirical verdict. Do not claim a tested p99 or count an unrun forecast. The 25B rotation has an explicit domain restriction. Stop its count search at 60. Larger layouts belong to 25C.
5. **Avoid a subtle replay error.** New repairs cannot reserve CPU before the shallow phase actually returns. For simultaneous events, ready repairs enter the host queues before the next arriving parent. Sort simultaneous repair completions by the original parent ordinal. Always retain the last response in the denominator. Do not add independent stage percentiles.
6. **Save the exact traces once.** Include the per-query fixed-Q R and U timing cells required by §3 of 25B and the separate full-domain repair proxy for Q if time permits. Include baseline Q+3 and multiple K references only as originally specified. The 100 q/s estimate uses **Q/160**, not Q+3. Don't substitute Q+3 quality or Q+3 timing. Retain the numeric arrays needed for the 25C replay without publishing content.

### Optional accelerator for 25B and 25C

Here is an implementation of the fixed-policy two-wave loop in the 25B reference. It handles an arbitrary legal precomputed placement schedule and a constant count of repairs per cell, including zero. It avoids rebuilding counters per parent. It does not change the rule for receiving arrivals or resolving a tie. Keep the original `wave_replay` as the oracle for E32 and use the original pipeline after these first-stage completions.

```python
from heapq import heappush, heappop

def fixed_waves(at, first_ms, repair_ms, hosts, counts, repair_ids,
                smt, outside_ms, ready, busy, done, scratch, touched):
    # All arrays supplied by caller. Integer shard IDs and host IDs.
    # Each row in hosts maps all shard IDs to one host for one rotation turn.
    # counts is the matching [turn,host] table. Use a zero-width second
    # dimension for repair_ids if no second wave is requested.
    n=len(at)
    H=len(ready)
    step=1.0/(16000.0*smt)
    dt=outside_ms/1000.0
    events=[(0.0,0)]
    events.pop()
    for j in range(n+1):
        t=at[j] if j<n else float("inf")
        while len(events)>0 and events[0][0]<=t:
            r,i=heappop(events)
            k=i%len(hosts)
            z=0
            for s in repair_ids[i]:
                h=hosts[k][s]
                if scratch[h]==0:
                    touched[z]=h
                    z+=1
                scratch[h]+=1
            end=r
            for x in range(z):
                h=touched[x]
                cost=repair_ms[i]*scratch[h]*step
                scratch[h]=0
                ready[h]=max(ready[h],r)+cost
                busy[h]+=cost
                end=max(end,ready[h])
            done[i]=end+(dt if z>0 else 0.0)
        if j==n:
            break
        end=t
        k=j%len(hosts)
        for h in range(H):
            z=counts[k][h]
            if z==0:
                continue
            cost=first_ms[j]*z*step
            ready[h]=max(ready[h],t)+cost
            busy[h]+=cost
            end=max(end,ready[h])
        heappush(events,(end+dt,j))
    return n

def check_kernel():
    # Run in the same module as wave_replay and repairs from 25B.
    from random import Random
    rng=Random(340001)
    for k in range(120):
        n=1+k%23
        h=1+k%9
        plan=[tuple(rng.randrange(h) for _ in range(n)) for _ in range(6)]
        H=1+max(map(max,plan))
        counts=[[row.count(x) for x in range(H)] for row in plan]
        times=sorted(rng.randrange(200)/1000 for j in range(120))
        ids=[rng.randrange(13) for j in times]
        rr=repairs(k,len(times),n,k%(n+1))
        ms={3:{q:(rng.random()*100,rng.random()*60) for q in range(13)}}
        smt=[1.,1.15,1.31][k%3]
        dt=[0.,5.,20.,0.][k%4]
        gold,eff,_=wave_replay(times,ids,plan,ms,rr,smt,dt)
        d=[0.0]*len(times)
        b=[0.0]*H
        fixed_waves(times,[ms[3][q][0] for q in ids],
                    [ms[3][q][1] for q in ids],plan,counts,rr,smt,dt,
                    [0.0]*H,b,d,[0]*H,[0]*H)
        assert max(abs(x-y) for x,y in zip(gold,d))<1.e-10
        assert max(abs(x-y) for x,y in zip(eff,b))<1.e-10
    print("120 fixed-wave fixtures passed")
```

Implementation notes for `python/e31_fast.py` follow.

- Put this function next to the 25B reference or import the reference inside the test. Run `check_kernel()`. For optional compiled execution on an isolated free runner use an available compatible Numba + NumPy environment, pin recorded versions and wrap the unchanged numeric function with `numba.njit(fastmath=False, cache=False)`. Use a separate venv from all measurement software. No extra dependency for reviewer verification. If no compatible compiler, use the reference, a Rust port, or the same algorithm in the existing accelerated replay.
- For the compiled path pass contiguous float64 vectors for `at, first_ms, repair_ms, ready, busy, done`. The first three are event-ordered, with `first_ms` and `repair_ms` in **per-shard CPU ms**. `hosts[turn,shard]`, `counts[turn,host]`, `repair_ids[parent,repair]` are integer matrices. Use int32 or wider for counters and host indices. A validated, read-only uint16 repair stream suffices for 953 shard IDs. Use zeroed float64 `ready[H], busy[H], done[N]` and int32 `scratch[H], touched[H]` for each cell. No shared mutable state between seeds. Use explicit host count including any dead host whose arrays stay at zero. Verify host IDs, bounds, input shapes, repair uniqueness, positive SMT, nonnegative finite times and monotonic arrivals in the wrapper **before** compiled execution.
- Generate every repair ID row by the original seeded sampler. Keep at most one seed’s arrays per process. Warm the JIT away from measurement. Compare every original and accelerated first-stage completion and busy time on the synthetic suite and first 2,048 real parents before using the faster loop. Maximum error 1e-8 seconds. Verify a 0-repair cell, each registered repair count, and both 0 and 5 ms overhead. A mismatch vetoes the accelerated path. No algorithm speedup is being claimed from the time it takes to simulate the algorithm. The pure Python version was checked on 120 synthetic cases by Astra. The optional JIT and project inputs have not been tested here.

## 3. After 25B only — 25C / E34, a larger-fleet and failed-host experiment

### Why this is worth a second round

The [25A E29 implementation](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e29_fleet.py) assumes at least one shard on every possible pair of opposite-bank hosts. It checks `953 >= half * half`. The 70-host nominal 100 q/s row would require 1,225 distinct pairs under that construction and the 92-host stress row would require 2,116. **These rows have capacity calculations. The old rotation cannot establish their latency.** The [E24 placement](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e24_place.py) can still describe two real eligible lexical destinations per shard when many host pairs share no shard.

Try keeping this placement unchanged. Start with alternating banks and forced redirection for any lost host. Reassign a small number of individual shard occurrences over a cycle using integer flow between surviving replicas. Then place those reassignments on particular turns so several moves can use a host already contacted for that request. A control spreads the **same moves on the same shard IDs** across turns. Its total work count per shard and destination is the same. This separates balancing load from grouping messages.

There is prior art on [assignment with network flows](https://developers.google.com/optimization/flow/assignment_min_cost_flow), [cyclic storage designs and access load](https://arxiv.org/abs/2312.10360), [replica choice for search](https://docs.opensearch.org/latest/search-plugins/searching-data/search-shard-routing/) and [adaptive replica selection](https://mcanini.github.io/papers/c3.nsdi15.pdf). We are proposing and testing a specific offline plan for this two-copy, certified search engine. Flow, cyclic placement and adaptive routing are established concepts. Priority of this combination is uncertain. No claim of optimality or first publication.

### Arithmetic to publish even in the short branch

Use the full-precision [24E measurement file](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/runs/phase24e/depth/sweep/summary.json) and the checked E29 pricing function. Under the old A formula Q/160 costs about `.911*.526*.322*100*((6.49+.512)/9.555+40/953) = 11.9547347371` equivalent core-seconds per miss. Ideal fully balanced mean utilization is `rho = W * peak_misses / (active_hosts * 16 * smt)`. The following values were already derived by Astra. They are not new forecasts.

| Historical scenario | Fleet | Peak misses/s | Healthy center | One host down, center | One down, upper edge at +1 miss/s |
|---|---:|---:|---:|---:|---:|
| Q+3/160 at 50, 40% cache, 1.31 SMT | 46+7 | 60 | 99.92% | 102.14% | 103.84% |
| Q/160 at 75, same assumptions | 52+9 | 90 | 98.72% | 100.65% | 101.77% |
| Q/160 at 100, same assumptions | 70+12 | 120 | 97.78% | 99.19% | **100.02%** |
| Q/160 at 100, 30% cache, 1.15 SMT | 92+15 | 140 | 98.87% | 99.96% | **100.67%** |

At 70 billed and 69 active, the largest W at the 121/s band edge is 11.95240 core-s. At 92 billed and 91 active under stress it is 11.87518 at 141/s. Equality is not a stability pass. These are necessary index-CPU conditions under stated assumptions. The capacity relationship says nothing about tail headroom, judge stability, operating quality, or machine transfer. A second copy cannot create CPU. One judge down remains a separate requirement. Recompute with the honest Q/160 mean if 25B collected it. Keep previous bills frozen.

### Data and constraints

- Add `E34.md`, `python/e34_plan.py`, `python/test_e34.py` and if time permits `python/e34_replay.py`. Use `runs/phase25c/` and a separately versioned registry and ledger update. Do not overwrite any prior round. One small CPU-only free runner for geometry or replay is enough if needed. Use no new index or neural job. Use the 25B CPU and service traces only. If the round is skipped for time, no new ledger results.
- Keep N=953 logical shards, 2 physical lexical replicas and the existing evidence copy plan. For each H in 46,52,54,60,62,70,72,76,80,84,88,92,96,100 call the actual placement code and use its distinct ordered physical lexical endpoints, with the real safety reserve and no offload to coordinators by default. Audit byte counts, RAM, storage, evidence availability and any traffic restrictions independently. Compare the actual endpoints to `ring`. A different valid placement is measured under its actual map. A synthetic ring fixture may check code but cannot rescue an invalid physical layout. Even if the replica sets do not change, the serving host chosen for a shard can change the location of evidence, host-level packet truncation and RPC work. Count those effects explicitly.
- One simulation turn is one cache miss. Record schedule, generation, layout hash, alive mask, cycle and offset. Generate a table once per fleet and failure mask, never solve flows on a request. Use a deterministic global ordinal in the ideal simulation. For a real multi-coordinator service also test local round-robin with three counters, distinct deterministic phase offsets and unequal arrivals. Account for synchronization if proposing a global counter. Do not publish or deploy a new serving service tonight.

### Constructive specification

With P surviving hosts use P consecutive pairs of bank turns. At cycle start each surviving host must end up with exactly 2N first-wave shard tasks over 2P requests to equalize counts. A lost host's entire incident work is fixed on its surviving twins. On each shard with both replicas alive, a nominal P of the 2P occurrences can be moved in either direction. Build an integer residual network over physical hosts. Excess hosts send flow to deficit hosts along paths composed only of real replica edges. Reverse capacity permits cancellation. After cancellation, distribute each net edge transfer across existing logical shards, then choose legal turn positions. No request or data travels along a multi-hop path at serving time. The path is only how the planner finds a batched reassignment of **different** existing tasks.

If a positive-excess set cannot reach any deficit through residual capacity, return a cut and a failed feasibility status. Check the witness by counting the number of shards with all surviving copies in that set. For this cut verify `forced_shards * (2*P) > len(cut) * (2*N)`. Expose a failing layout. Never add imaginary replicas. Success proves equality of **first-wave counts over a whole cycle only**. It cannot prove balanced CPU for varying shard costs, repairs, arbitrary durations, synchronized failovers, or different query sequences.

Reference Python follows. It has no dependencies outside the standard library. Use the unmodified choices for the registered comparison. In production code replace asserts that guard inputs with explicit exceptions so optimized Python cannot strip the checks. Run the verification under normal Python with assertions active.

```python
from collections import Counter, defaultdict, deque
from itertools import product

def ring(n,h):
    if not (n>0 and h>=2):
        raise ValueError("geometry")
    return [(s%h, h+(s%h+s//h)%h) for s in range(n)]

def survivor_plan(pairs,h,lost=None,packed=True):
    """Return (base two turns, scheduled turns, diagnostics).
    The caller supplies actual distinct-host replica pairs, in shard order.
    """
    n=len(pairs)
    if not n or h<2 or (lost is not None and lost not in range(2*h)):
        raise ValueError("bad dimensions")
    if any(not (0<=a<h<=b<2*h) for a,b in pairs):
        raise ValueError("expected two banks")
    alive=tuple(i for i in range(2*h) if i!=lost)
    P=len(alive)                  # number of turns per bank
    orig=[tuple(p[1-b] if p[b]==lost else p[b] for p in pairs)
          for b in (0,1)]
    totals=Counter(orig[0]+orig[1])
    ex={u:totals[u]*P - 2*n for u in alive}
    assert sum(ex.values())==0
    edges=defaultdict(list)
    for s,(a,b) in enumerate(pairs):
        if lost not in (a,b):
            edges[a,b].append(s)
            edges[b,a].append(s)
    rem={e:len(ids)*P for e,ids in edges.items()}
    nbr={u:sorted(v for x,v in edges if x==u) for u in alive}
    # A residual u->v is one currently u-owned occurrence we can
    # reassign to v. A reverse augmentation cancels a previous move.
    while max(ex.values())>0:
        src=sorted((u for u in alive if ex[u]>0),key=lambda u:(-ex[u],u))
        seen={u:None for u in src}
        fifo=deque(src)
        end=None
        while fifo:
            u=fifo.popleft()
            if ex[u]<0:
                end=u
                break
            for v in nbr[u]:
                if v not in seen and rem[u,v]>0:
                    seen[v]=u
                    fifo.append(v)
        if end is None:
            cut=sorted(seen)
            raise ValueError(("infeasible",cut,sum(ex[u] for u in cut)))
        f=-ex[end]
        u=end
        path=[]
        while seen[u] is not None:
            v=seen[u]
            path.append((v,u))
            f=min(f,rem[v,u])
            u=v
        f=min(f,ex[u])
        assert f>0
        for a,b in path:
            rem[a,b]-=f
            rem[b,a]+=f
        ex[u]-=f
        ex[end]+=f
    assert all(e==0 for e in ex.values())
    # Cancel opposite moves. Only changes from the original two turns remain.
    moves=[]
    for (u,v),ids in edges.items():
        k=P*len(ids)-rem[u,v]
        if k>0:
            moves.append((v,u,k))
    rows=[list(orig[j%2]) for j in range(2*P)]
    cnt=[Counter(r) for r in rows]
    fan=[len(c) for c in cnt]
    # Old per-host first-wave peak over either bank, used as a soft cap.
    cap=max(max(c.values()) for c in cnt)
    changed=0
    for v,u,k in sorted(moves):
        ids=edges[u,v]
        for j in range(k):
            # Striping among parallel edges keeps each shard's turns distinct.
            s=ids[j%len(ids)]
            choices=[t for t in range(int(u>=h),2*P,2) if rows[t][s]==u]
            if not choices:
                raise AssertionError("packing")
            if packed:
                def key(t):
                    c=cnt[t]
                    return (max(0,c[v]+1-cap), int(c[v]==0),
                            fan[t], -c[u], c[v], t)
                t=min(choices,key=key)
            else:
                # Spread the SAME net moves evenly per edge, no RPC packing.
                rank=j//len(ids)
                how_many=1+(k-1-j%len(ids))//len(ids)
                turn=((s*37+17*u+v)+(rank*P)//how_many)%P
                t=2*turn+int(u>=h)
                assert t in choices
            rows[t][s]=v
            fan[t]+=int(cnt[t][v]==0)-int(cnt[t][u]==1)
            cnt[t][u]-=1
            cnt[t][v]+=1
            changed+=1
    tall=Counter()
    for t,row in enumerate(rows):
        assert len(row)==n and lost not in row
        assert all(x in pairs[i] for i,x in enumerate(row))
        assert fan[t]==len(set(row))
        tall.update(row)
    assert tall==Counter({u:2*n for u in alive})
    info={"changed":changed,"period":len(rows),
          "fan_mean":sum(fan)/len(fan),"fan_max":max(fan),
          "max_turn_load":max(max(c.values()) for c in cnt),
          "base_turn_cap":cap}
    return orig,[tuple(r) for r in rows],info

def check_small():
    # A brute-force feasibility test independent of the residual algorithm.
    h=2
    for n in range(1,5):
        for pairs in product([(0,2),(0,3),(1,2),(1,3)],repeat=n):
            for lost in (None,0,1,2,3):
                P=4-int(lost is not None)
                # Count a shard's 2P uses assigned to its first replica.
                opts=[([0] if a==lost else [2*P] if b==lost else range(2*P+1))
                      for a,b in pairs]
                def ok(xs):
                    c=[0]*4
                    for x,(a,b) in zip(xs,pairs):
                        c[a]+=x
                        c[b]+=2*P-x
                    return all(c[i]==(0 if i==lost else 2*n) for i in range(4))
                feasible=any(ok(xs) for xs in product(*opts))
                for pack in (False,True):
                    try:
                        survivor_plan(pairs,h,lost,pack)
                    except ValueError as e:
                        assert e.args[0][0]=="infeasible" and not feasible
                    else:
                        assert feasible
    for h,n in ((3,11),(4,15),(5,19),(6,31),(7,51),(8,57)):
        for lost in [None]+list(range(2*h)):
            a=survivor_plan(ring(n,h),h,lost,True)
            b=survivor_plan(ring(n,h),h,lost,False)
            assert a[2]["changed"]==b[2]["changed"]
            for s in range(n):
                assert Counter(r[s] for r in a[1])==Counter(r[s] for r in b[1])
    print("small feasibility and packing tests passed")
```

### Tests before any trace result

1. Call `check_small()`. It uses all 340 ordered 1–4-shard input maps on two hosts per bank, with five health states each, or **1,700 map/state cases**, checking both packers against an independent brute-force solver. Six additional toy layouts check schedule equality of per-edge work. Astra ran these synthetic checks. No production geometry forecasts or trace runs have been evaluated in this handoff.
2. Check every listed H with health states `None` and each one-host loss. Report feasible counts, expelled mass, individual cut witnesses, host-turn contacts, peak per-turn load, distinct turn count, table size, construction time and wall time. For both packers, verify the full ordered set of (turn, logical shard) assignments exactly once, every destination a current replica, no dead-host assignments, equal whole-cycle count, and **identical occurrence counts for every (logical shard, physical host)**. Verify counts even when many different IDs have the same two owners. For the healthy 46,52,54,60 cases reproduce the old valid rotation. Never turn off E29's construction precondition.
3. Time two controls and the candidate. C0 alternates whole banks with immediate redirection. The spread control uses `packed=False`. Call the candidate `flow-pack` with `packed=True`. Keep the existing postings prefetch C2 on for every arm. Keep E29 rotation as a fourth control where legal. Rows with odd surviving counts still use the original physical pair map. Include failure detection and cutover delay only in declared sensitivities, since instantaneous switch is optimistic.
4. The output table need not be large. For H≤100 it takes at most `200*953 = 190,600` bytes as dense u8 host IDs per active layout before headers. Store sorted rows or base-plus-overrides plus a checksum. A request fixes a generation and an owner for each shard. Send all first-wave requests for that host in one envelope. The repair of each shard uses its own surviving owner. Count first wave and repair contacts separately. If a host disappears after acceptance, a strict run fails explicitly or restarts against a current full snapshot. Do not mix generations, deduplicate by external URL, silently drop an unreturned shard or treat a partial answer as success.
5. Use an authorized small fixture to compare direct aggregation and grouped-by-host aggregation under these mappings. Require exact canonical scores, local order, certificate membership, ties, repair witnesses and ordered final top 160 against a flat merge. Grouping can preserve global top K by retaining the local top K of each host's full-scored union under the same total order, provided per-shard certificates and proof information are separately preserved. Validate the actual transport behavior. If packets lack necessary proof metadata, do not claim live compatibility. This exercise covers the certified 160 arm only. Selector reserve availability is a different question.

### Conditional trace branch

Run only if the time gate at the top is met and 25B has valid per-query Q/160 times with the exact same 980-way join to the coordinator and GPU cohort. Use the actual accepted exact path from 25B. If the chosen U or S path has no Q traces, use R as its own clearly labelled control. Do not project the speedup of Q+3 onto Q. Use the separate Q full-domain repair proxy, or the already declared Q+3 full-domain proxy as a sensitivity if Q is missing. The latter cannot support a new price claim. Keep the 40-repair scenario, guard assumptions and existing two-wave code. This is a new simulated study after the 25B report, with different seeds. No eligibility to replace any live or historical row solely by this exercise.

1. **One primary comparison.** H=70, Q/160, 100 average q/s, 120 peak misses/s, 12 GPUs billed and 11 active, 40% cache, historical SMT 1.31. Use raw runner g=1 as the primary conditional estimate, and show the A-reweighted Q reference separately. Use the measured 25B cap for the Q trace as a constant-RAM sensitivity. Larger fleets have more memory per page and a different per-host shard count. Do not impute free acceleration or represent that cap as measured at 70 or 92 hosts. Add no transfer for unmeasured network speed. Use the 25B guard and one paired 5 ms and 20 ms overhead sensitivity. Recompute coordinator workers for each load using the same billing profile, never the 50 q/s count by accident.
2. **Use genuinely fresh seeds.** Screening seeds 34101–34103 and confirmation seeds 34201–34205, 1,800 s with the same H2 process and 10% arrival-index warm-up. Use paired common random numbers across C0, spread and packed. The geometry-only primary loss is the lowest-ID host attaining the maximum physical lexical ownership. Freeze that loss before CPU inspection. Replay healthy and that lost-host case, then the highest-ownership opposite-bank host as a sensitivity. Structural verification includes all losses, latency evidence covers only those sampled.
3. **Measure real comparison quantities.** Count first-wave mean contacts, p99 contacts and reply bytes. Add separate second-wave repair contacts, evidence reads, coordinator preparation, maximum worker utilization, query-level first-stage and through-judge p50/p95/p99, p99 per seed, cumulative work and tail growth. Use the index and full-queue tests in 25B. Use the exact same actual qids, query difficulty, sampled repairs and service times for each policy. No speed credit from fewer messages unless measured, including local envelope overhead. Report contact count × measured bytes per envelope only as a wire estimate when measured per-envelope bytes apply. If per-hit payload dominates, an RPC count reduction need not reduce total network bytes much.
4. **Higher-load scope in priority order.** Test H=70, then nominal H=52 at 75 q/s, 9 billed GPUs and 8 active, 90 peak misses/s, then stress H=92 at 100 q/s, 15 billed GPUs, 14 active, 140 peak misses/s, 30% cache, 1.15 SMT and no transfer of judge speedup. Show how sensitive the answer is to replacing 1.31 with 1.0 on the nominal 70-host row. If a row fails on capacity or tails, screen even counts above its reference up to +8 by twos. Report the first screened feasible configuration and the cheaper neighbor. State if the judge, disk or coordination binds before trying to fix it with more index machines. An unrun cell is unknown.
5. **Guard only high-value rows.** Spend remaining time on the first passing nominal 100 q/s cell and its lower neighbor using 119–121 by .05 and all five confirmation seeds. Recheck the standalone and downstream judge guard, disks, RAM, placement and the same fixed bill. If a previously purchased judge count fails, report that failure. One higher count can be screened as a separate row. Show each additional pair of index hosts at the historical price and recalculate the actual bill through the pricing function. The original 70+12 capacity estimate is $37,012/month. A schedule can save money only relative to a valid equal-service alternative. Never compare its throughput against the wrong route or an unguarded price.
6. **Kill and acceptance rules.** One ownership, ordering, proof, shape or differential mismatch blocks the affected candidate. Any infeasible production assignment blocks that geometry. Use the 70-host healthy case to assess packing. Require ≥10% fewer mean first-wave contacts than the same-flow spread control, ≤5% increase in mean through-judge p99 over spread across confirmation seeds with no new seed failing the latency rule, and no increase in the billed row for the equal service objective. Use the lost-host case to assess the value of flow balance versus redirected banks. Require at least 2% reduction in hottest-host CPU utilization relative to C0, a stable complete candidate and either a ≥5% mean p99 reduction among stable comparable cells or a stable passing candidate where C0 fails on capacity. Do not form p99 ratios against an unstable control. If only spread achieves the benefit, retain spread for study and retire the packing claim. Geometry alone can establish ownership and equal counts, not a latency, QPS or dollar win. A promising replay remains conditional on real network, evidence and service integration.

### Separate 25C forecasts to register only if 25C is eligible

Record whether each forecast is a deterministic analysis of a specified construction or a trace simulation. Do not count repeating Astra's arithmetic, passing synthetic checks or restating a theorem as a new prediction. The following values are guesses to test, not recorded results. Keep them separate from B01–B21. The 25C ledger must not improve the reported 25B hit rate retroactively.

| ID | Frozen 25C quantity | Forecast |
|---|---|---:|
| G01 | 70 healthy, mean packed first-wave host contacts minus 35, over one complete cycle | 0.10–3.50 |
| G02 | 70 healthy, mean first-wave contacts packed / spread with the same flow | 0.72–0.96 |
| G03 | 92 healthy, mean packed first-wave contacts minus 46 | 0.10–4.0 |
| G04 | 70 primary failure, mean packed contacts minus mean redirected-bank contacts | −1.0 to +4.0 |
| T01 | 70 healthy, mean hottest-host utilization of packed / redirected alternating banks over confirmation seeds | 0.955–1.010 |
| T02 | 70 primary failure, same utilization ratio | 0.89–1.00 |
| T03 | 70 healthy, packed / spread ratio of arithmetic mean through-judge p99 across confirmation seeds if both stable and complete | 0.90–1.12 |
| T04 | 70 healthy, relative increase in mean contact count for all repair and first-wave envelopes combined versus the first wave alone, packed, 40 sampled repairs | 0.35–0.90 |

Use the unrounded values. For T01–T04 use the primary g=1 center at 120 misses/s. Count distinct contacted hosts separately in each wave, then add, even if a host appears in both waves. T04 is `mean(repair contacts)/mean(first-wave contacts)`. If operating assumptions or prerequisites differ, publish the alternative as exploratory and mark the affected registered forecast unavailable. No extra synthetic points, fee-for-service resources, per-document encoding or new heavy downloads.

### Finish the night

Preserve 25B as its own answer. If 25C ran, add `DECISION-REPORT-25C.md` and a short link in the combined morning handoff. If it did not run, state the time or data gate that stopped it. Do not let a successful synthetic placement stand in for a measured deadline. Re-run the reviewer checks after any new changes. Give the last verified commit separately from the latest written commit and name any outstanding CI. The final response should fit one screen before links and include the following.

- One sentence on the cheapest supported 50 q/s point, with the historical price retained for comparison.
- The paired CPU result, what work was redundant, and how much extra target CPU time the model can tolerate.
- Which quality/QPS points are measured, simulated, provisional or missing, with nominal and one-host-down cases separated.
- Whether 70+12 at 100 average q/s is supported at the center, at the 41-rate guard, or only as a capacity estimate. Give the cause of any failure.
- Prediction ledger by round with misses, verification status, spend, run IDs, remaining blockers and jobs still active. Give a short reproducible command for the reviewer. End the session. No follow-on work beyond 25C.

---

The complete original 25B follows. Execute 25B first. Return to §3 of this cover only after closing 25B.

<!-- BEGIN FROZEN ASTRA 25B ORIGINAL -->
# ASTRA 25B — What does a search actually cost under load?

## [the implementer], execute this directive from the top

This is a new round after 25A. Treat the historical studies as frozen. Work autonomously on the research below, use the existing permissions for this project, and deliver a decision even when the result is negative. This document gives prospective predictions. They become a preregistration only when you commit the exact tests, metrics and gates before looking at new outcomes. No experiment in this directive has been run on project data by Astra.

### Decisions already made

1. **Keep Q+3/160 as the quality default at 50 queries/s.** Keep $26,697/month for 46 AX102 index hosts and 7 billed judge GPUs plus the other fixed costs as the **historical capacity estimate**. Show **about $29,634/month for 54+7** alongside it as the conservative historical 1 s p99 simulation for healthy index hosts at 60 peak misses/s. Neither price carries a measured 100B latency promise. One lost index host is a separate claim. A 1 s p99 is a service objective to test in this round, not a new owner mandate.
2. **Use the first free production-size measurement for E31.** Measure CPU demand, execution time and waiting separately. In the same build, test reusing the exact range maxima that the router already has. Keep the same routed domain, same certified top 160 and same MiniLM. No retraining or extra per-page model. The immediate opportunity is as much as eight index hosts in the old latency comparison, about $2,937/month. That is the difference between two scenarios, not booked savings.
3. **Replace the false choice between A and B with a third, explicitly conditional estimate.** A and B remain as historical anchors and sensitivities. A free runner can resolve how much work the implementation does on that runner, and how it changes at concurrency. It cannot resolve the AX102 conversion, GEX45 transfer or the physical 953-shard network. Report the break-even transfer factor even if the answer is inconclusive.
4. **If burst latency remains a problem, try E32**, a request-level routing rule with two already measured quality points. It may give up a little quality on requests arriving in a backlog. Compare against the same amount of random or regularly spaced narrowing. No incoming query gets dropped, no partial answer gets credit, and no retriever gets to see the queue's future.
5. **Run the short E33 clock audit independently.** The preselected LambdaRank control is the only candidate for further selector engineering here. Credit stays retired. No spending a night on v2, distillation, E28, E30, extra judging or two-child serving. A six-GPU row would save about $301/month. Give E31 priority.
6. Deliver a decision report, updated verifier and evidence. Stop with a clean accounting of all jobs. Work in contiguous blocks of up to about 8 hours total for this round. If the expensive measurement stalls, finish independent work. Do not fill time with new arms.

### Sources and specific findings to verify

Start at [25A report](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/DECISION-REPORT-25A.md), [25A registry](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/REGISTRY-25A.md), [E23](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/E23.md), [E26](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/E26.md), [E27](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/E27.md) and [E29 code](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e29_fleet.py). The reference is commit `f0c7ea74822a9b2aa22df82e8fa429beafeacb1e`. Check the current tip and work in progress before changing files. If it changed, preserve intervening work, identify the diff and pin your actual parent.

- [E29 work calculation](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e29_fleet.py) and [24E sweep](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/runs/phase24e/depth/sweep/summary.json) use the fixed4 B0 CPU median of 9.555 ms, Q+3 shallow median 9.030 ms, routing allowance 0.512 ms and a count scenario of 40 repairs. E29's end-to-end run uses constant work per request. A separate first-stage sensitivity varies work. Its lost-host arm ends at index completion. Its end-to-end arm covers healthy index hosts with one judge GPU down.
- [V7 inputs](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/runs/phase10-e10/v7/v7-summary.json) give W at 29.44 B/page three different values. They are 8.767 CPU ms, 11.302 elapsed ms and 10.465 **model** ms. The model number reconstructs as 9.219865 + (12.081 − 7.966) × 0.272 + 0.126 using the [Stage 5 conversion](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/stage5.py). This includes a modeled SSD penalty. Treating it as pure CPU and then adding all I/O again would double charge. A uses an older anchor, including the inherited 0.911 ratio. Neither is a direct concurrent Q+3 CPU trace.
- [E26 workflow](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/.github/workflows/e26-depth.yml), [e19b report](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e19b.py) and [Rust CLI](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/crates/se/src/main.rs) show that the benchmark computes domains even in the zero-repetition setup, then subtracts setup. The live path computes domains per request. Its `e17_domain` builds range bounds, then `certified_shallow` builds them again. Setup subtraction also changes the relative weight of JSON and hit-ID materialization. Verify by counters and matched outputs. Do not assume the size or sign of the net difference.
- [Index](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/crates/se/src/index.rs) writes each long-list range maximum from the same `query::range_bounds` used by [query.rs](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/crates/se/src/query.rs). `range_features` reads these maxima and computes missing terms. That makes reuse particularly attractive. An exact reuse test is engineering, with prior art on [precomputed range bounds](https://arxiv.org/abs/2104.08976), [block-max pruning](https://www.antoniomallia.it/uploads/SIGIR24.pdf) and [superblock indexing](https://arxiv.org/abs/2602.02883). Claim a measured result in this engine if it works. Do not claim invention of precomputed maxima.
- [Live 160](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/live160.py) applies the keyed test. I see no explicit `proven_local` and no no-floor retry in that path at this commit. [E23](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e23_repair.py) has both in the hybrid plan. This does not refute the live 4,800/4,800 result. It matters when relying on the ≤40 repaired-shards theorem. Audit the actual paths and make the guarantee true on the one being priced.
- [Gate D](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e27_gated.py) uses `time.process_time()` and passes its deltas into coordinator service. A process clock sums CPU over threads. Python [documents the distinction](https://docs.python.org/3/library/time.html#time.process_time) and [LightGBM exposes thread controls](https://lightgbm.readthedocs.io/en/stable/Parameters.html#num_threads). It is an open question how much the distinction changes this workload. Preserve the registered miss.

## 0. Scope, reproducibility and order

- One writer in the checkout. Check branch, pending changes, remote and active jobs. Do not reset, clean, stash, rewrite history, touch unrelated files or sync over someone else's work. Follow the owner's standing commit and push permissions. Use a separate registration commit before measurement, then named results commits. Do not combine unrelated changes. Only publish to the existing project under standing authorization. No new credentials or paid services.
- $0. Standard free public Linux Actions runners only. Heavy jobs there. No sudo in WSL. Local target ≤8 GB new, hard cap 10 GB, one heavy process group capped at 5 GB, VRAM ≤3.5 GB. No new corpus downloads locally. No GPU needed for E31–E33. No new public corpus mirrors, query text, qrels, page text, token IDs, raw candidate lists, tokens or secrets in logs or artifacts. Use authorized source data in ephemeral runner scratch. Publish narrow allowlisted aggregates, anonymized timing rows keyed by stable benchmark ordinals, digests and reproduction commands.
- The preserved Stage 5 **index** run used in 25A was `51557419962`. Inspect its current metadata first. Require 20 complete `s5idx-*` parts and verify preservation digests and ordering. Use the saved copy if valid. The E13h store run is different, `51557427656`. No E13h stores or deleted query artifact are needed for E31. Ignore older instructions to preserve expiring originals. If the copy is unavailable, check the authorized original and any existing reconstruction script. Do not silently substitute smaller data. A full rebuild is outside this round. Keep small tests and proxy estimates clearly separate.
- Use one big merge for the primary job, then at most one independent host replication if the primary is valid. Check scratch space for download, merge peak, tables and output first using the successful 25A workflow as reference. GitHub's [standard runner specification](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) does not guarantee the extra scratch seen on a previous machine. No other workload on a measurement VM. No global cache eviction on the laptop. Use unique job work directories. Clean only created scratch, after validation. Cap each runner job at 335 min, add per-stage timeouts, a progress log and one infrastructure retry at most. No uncontrolled workflow fan-out.
- Schedule estimate for planning only. First 30 min check data provenance and register. Spend 60–110 min on Rust, counters, fixtures and the workflow. Launch the production job once its treatment and safety checks are frozen. During the run implement E29 replay and the small E33 clocks test. Reserve 90 min for independent verification, reports and stopping. Favor one complete study over fragments. Finish E31 even if the other arms fail.
- Start the ledger from the verified 25A totals, 349 evaluated, 257 held, 92 missed. Reproductions, arithmetic, examples and unit tests below are checks, not additional forecasts. Register the numbered forecasts in §7 once, plus any needed new empirical choices before measurement. Keep unavailable, invalid, gated-off and untested separate. A bug fix gets a dated amendment with the affected prior observations listed.

## 1. E31a — identify the cost before changing the engine

Create `E31.md`, `REGISTRY-25B.md`, `docs/registry-25b.json`, `python/e31_account.py`, `python/test_e31.py`, and `runs/phase25b/`. Add a figure or table that starts with the raw measures and reconciles every adjustment.

### Unit check

At 50 average q/s and 40% cache hits a 2× peak is 60 uncached requests/s. Each visits 953 logical shards once before repairs. Two replicas give a choice of destination. There are 57,180 first-wave shard searches per second across the fleet. The average is 1,243.04 per host at 46 hosts. An average host has 16 physical cores. The old 1.31 throughput multiplier is an assumption about fully occupied physical cores. Linux CPU seconds on four logical runner CPUs do not establish that multiplier.

| Quantity | Formula | Value |
|---|---|---:|
| A, legacy equivalent work per cache miss | .911 × .526 × .322 × 100 × ((9.030 + .512)/9.555 + 40/953) | 16.05643 core-s |
| B, legacy equivalent work | .953 × ((10.465145 − .126) × (9.030/9.555 + 40/953) + .512) | 10.21332 core-s |
| Old raw CPU proxy, before missing and extra paths are resolved | .953 × (9.030 + .512) + .040 × 9.555 | 9.47573 core-s |
| 46-host break-even at 60/s | 46 × 16 × 1.31 / 60 | 16.06933 core-s |
| Spare margin under A, amortized per shard | (16.06933 − 16.05643) / .953 | **0.01354 ms** |
| Same ideal utilization as A on 54 hosts | 16.05643 × 46/54 | 13.67770 core-s |
| Equal-utilization saving required | 1 − 46/54 | **14.81%** |

The last two lines guide engineering. They do not establish latency. At 61 misses/s, even the A mean exceeds 46-host capacity. Avoid presenting a point at 60 as a guarded band. A 54-host simulation at 60 is historical evidence only until the new guard runs.

Reference code for the arithmetic and conversion follows. The first-stage rows are per logical shard. Include the first pass, request-specific setup, any no-floor retry and the actually missing routing CPU exactly once. The per-repair proxy is separate. A `model_ms` value in this helper means *missing CPU for router model inference*, never V7 model elapsed time. Rename that column to `policy_cpu_ms` at the ingest boundary if helpful.

```python
from math import isfinite, ceil
from statistics import fmean

S = 953
def old_units():
    sweep, fixed, router = 9.03, 9.555, .512
    a = .911 * .526 * .322 * 100 * ((sweep+router)/fixed + 40/S)
    b = .953 * ((9.219865246 + (12.081-7.966)*.272)
                * (sweep/fixed + 40/S) + router)
    return a, b

def charge(rows, r=40, repair_factor=1.0):
    # All input times in CPU-ms. One unique measured query per row.
    # first_ms includes any no-floor rerun and routing features.
    # model_ms is missing policy CPU ONLY, zero when truly inline.
    # repair_ms is the per-qid single-shard proxy measured separately.
    assert rows and 0 <= r <= S and repair_factor >= 0
    assert len({x["qid"] for x in rows}) == len(rows)
    out = {}
    for x in rows:
        a,b,c = (float(x[k]) for k in ("first_ms","model_ms","repair_ms"))
        assert all(isfinite(z) and z >= 0 for z in (a,b,c)) and a+b > 0
        out[x["qid"]] = (S*(a+b) + r*repair_factor*c) / 1000
    return out

def capacity(work_s, hosts=46, smt=1.31, misses=60):
    cap = hosts*16*smt
    return dict(rho=work_s*misses/cap, critical_s=cap/misses,
                even_cpu_hosts=2*ceil(work_s*misses/(32*smt)),
                peak_misses=cap/work_s, average_qps_at_40pct=cap/work_s/1.2)

def scale_to_mean(costs, target):
    m = fmean(costs.values())
    return {q:v*target/m for q,v in costs.items()}

def check_units():
    a,b = old_units()
    assert abs(a-16.05642648)<1e-7 and abs(b-10.21332232)<1e-7
    x = charge([dict(qid="q",first_ms=9.03,model_ms=.512,repair_ms=9.555)])
    assert abs(x["q"]-9.475726)<1e-8
    assert capacity(a)["even_cpu_hosts"] == 46
    assert abs(capacity(a)["rho"]-.9991968)<1e-6
    assert abs(fmean(scale_to_mean({"a":1,"b":3},a).values())-a)<1e-10
    assert capacity(a,misses=61)["rho"]>1
check_units()
```

Reproduce E29's actual functions first. Require absolute differences under 1e-5 core-s at the published inputs and reproduce at least one stored healthy p99 cell and one lost-host first-stage cell with the old seeds, inputs, and percentile rule to 0.1 ms. Report any drift before interpreting the new replay. Preserve all old code paths.

### Primary estimand

For each valid machine, measure **process CPU seconds per completed shard search** under four simultaneous worker threads. Include user and system CPU, domain determination, C2 requests, retained hits, certificates, E23 hybrid proof, retries, and conversion of the same reply fields across arms. Also measure the single-worker value, speedup in completed requests/s, wall time per request, and actual read bytes. An open-loop diagnostic tests delay under an offered load. A concurrency throughput test and an arrival latency test answer different questions.

Compute and label three distinct quantities per arm.

- **Resource demand.** Total process CPU in the measured interval divided by issued requests, after requiring all issued requests succeed. Include dispatch and serving helpers inside that process. Do not subtract the startup of a different process or sum process-clock deltas from overlapping calls. Compare against thread CPU sums and cgroup CPU deltas, account for all overhead.
- **Capacity actually achieved.** Measured completions divided by elapsed seconds. A 4-vCPU machine's completion rate divided by four is a runner diagnostic. Do not multiply this by another SMT gain. Show whether the runner was waiting for I/O, running out of runnable threads, or CPU-limited.
- **Service latency.** Arrival to completion, including queue delay for the open-loop runs. Decompose waiting, execution and CPU. A wall-minus-thread-CPU residual includes scheduling, I/O and lock waits. Do not label it SSD time or transfer the runner's SSD to production.

## 2. E31b — reuse exact range bounds and restore comparable serving paths

Change `crates/se/src/{index,query,main}.rs`, add `crates/se/src/e31.rs`, export from `lib.rs` if needed, and add engine tests. Leave old commands and output semantics intact. Use `se e31-bench` to invoke the same helper as an opt-in `se e17-serve` variant.

### Treatments

| Arm | Purpose | What runs per request |
|---|---|---|
| L | Historical accounting bridge only | Replay E26 setup subtraction and fixed4-B0, Q+3, single worker. Keep historical settings. |
| V | Literal live control | Use existing domain and shallow functions, route and budget looked up, no policy CPU or hybrid correction. Instrument proof failures. |
| R | Comparable reference | Compute router inputs once, consume frozen route and budget, call current domain and shallow separately, apply hybrid, materialize identical reply. |
| S | One fresh scan control | As R, but share the direct `range_bounds` computed from postings between domain and shallow. Still compute router features once. |
| U | Router reuse | As R, but share the router's verified upper-bound vector with domain and shallow. No direct range scan for terms already represented. |

R, S and U use the same policy charge and the same exactness standard. Performance claims compare U with R **and S**. V versus R separates what the current demo does from the code needed to price the full plan. If U saves time against R but fails to beat S, credit eliminating redundant work only. Measure the fallback without trading away exactness.

### Implementation

1. Retain `query::certified_shallow` as a reference wrapper. Extract its full implementation into a crate-private function taking `ub: &[u32]` in addition to the same arguments. Remove only the internal `let ub = range_bounds(...)` in the extracted version. The old wrapper builds the direct vector and delegates after preserving the existing empty-input behavior. Keep all thresholds, heap order, tie rules, floor subtraction, candidate order and per-range certificate semantics. Keep E17 exact and repair on their original code paths for this comparison. Never derive bounds from observed hit scores.
2. Create one request-scoped structure with the ordered lists and offsets from `Index::e17_lists`, `nranges`, `ndocs`, the bounds and router mass. Pair it with a single immutable index generation. Preserve term weights and repeats, original term order and range rounding. The easiest first U is `self.range_features(q, nranges)` plus one `self.e17_lists(q)`. This repeats a dictionary lookup, but avoids rewriting feature semantics. Optimize further only in a later registration. For S use the same features, then direct `query::range_bounds` once. During timed runs use the frozen policy output. Consume and checksum the actual features to prevent dead-code removal. Do not benchmark lookup of an offline domain as live domain construction.
3. For U, `write_range_stats` already stores the unweighted upper bound for each term in the existing file. For each r the full sum is `sum_t w_t * ub[t,r]`. Reordering exact nonnegative integer summands gives the same result when no overflow occurs. Lower-frequency terms without table entries follow the existing direct calculation. Verify the index generation, dimensions, postings, weighted term profile and table checksum before enabling U. The legacy small header alone cannot prove the table belongs to those postings. Build a generation manifest at merge/build time, bind it to the opened generation, validate outside per-request timing, and test a swapped table with identical dimensions. Missing or foreign optional table means bypass U, use verified direct bounds, count this and reject the U performance cell. Fail closed if the underlying index itself is invalid.
4. Use checked accumulation or a proven overflow precondition. Guard the standard 8-bit impact path by checking the sum of weights times 255 in u64 before taking the u32 path, and validate multiplication of masses in the actual implementation. Unsupported profiles use the existing correct reference if it is safe, otherwise return a specific error. For empty lists or zero eligible ranges preserve the existing empty reply and router behavior. Validate range count 1–64 for this test, expected `stored = ceil(ndocs / ceil(ndocs / nranges))` for nonempty indexes. Reject malformed route or generation metadata in the benchmark harness. Keep the original zero-budget convention.
5. Keep `SE_POSTINGS_ADVICE=lookahead-heads` and `SE_LOOKAHEAD_KB=32` fixed before process startup. Issue the accepted prefetch exactly once in each ordinary pass. Preserve current `floor_of(m.max(1), ...)`. The core of S/U inside the index module should look like this, with types and error handling adapted to the checkout.

```rust
let (router_ub, mass) = self.range_features(q, nranges);
let (lists, offs) = self.e17_lists(q);
// Return early with the baseline empty result for no lists or no documents.
// Charge feature preparation, including the frozen policy inputs, in both arms.
let direct;
let ub = if reuse_verified_router_ub {
    router_ub.as_slice()
} else {
    direct = query::range_bounds(&lists, self.meta.docs, nranges);
    direct.as_slice()
};
let domain = query::frozen_domain(ub, route, budget);
self.prefetch_heads(&lists, nranges, &domain);
let floor = self.floor_of(m.max(1), offs.into_iter());
let mut stats = query::QueryStats::default();
let (heap, certs) = query::certified_shallow_with_bounds(
    &lists, self.meta.docs, nranges, &domain, m.max(1), k.max(1),
    floor, &mut stats, ub,
);
let hits = heap.into_sorted();
// Record the mass/feature checksum, prove the local witnesses,
// and rerun with floor=0 if required. Keep only the accepted reply.
```

If `TopK` operations are private, put the adapter returning sorted hits in query.rs. S and U differ only by the source of the bound. Extra per-page index bytes should be zero apart from a per-generation validation record. Report the record and per-worker scratch, any build or startup checksum cost and resident bytes.

### Hybrid handling and exactness are gates

Mirror `python/e23_repair.py:proven_local` on the returned score-sorted hit list. No non-null certificate means success. Otherwise require at least m fully scored local hits and the m-th score ≥ the largest non-null certificate. On failure, rerun that same domain with no starting floor, replacing the full reply, including certificates. Charge both passes. Recheck proof. An unresolved witness requires an explicit error or an exhaustive fallback with its cost separately reported. A fallback outside the theorem must not be counted under its 40-shard ceiling. The final merge uses the exact same canonical scaled score, shard ordinal and internal ID order, and original keyed repair floor. Compare old and hybrid **heads**, not their possibly different pre-repair packet reserves.

Before timing, compare R, S, U feature vectors, selected domain in order, initial and accepted hit IDs with integer impacts, every certificate, fallback decision and the certified head. Compare each final head to independent exact retrieval over the **same** domain. No tolerance for discrepancies. Run the previous 70,000-way tie regression, all 10,000 E23 adversarial fixtures, and at least 256 small generated queries covering duplicated terms, absent terms, short and long lists, mixed stats entries, empty hits, ragged last ranges, K > number of hits and floors from outside the domain. Force at least one retry and one swapped-table rejection. Test the opt-in live retrieval on the 400 training-validation requests against their exact Q+1 reference, and a separate Q+3 matched reference if available. No GPU necessary. One mismatch blocks the affected path. Keep measuring the valid R control if U fails.

On the large runner hash both bound vectors and both replies **outside timing** on the entire measured cohort. Compare ordered outputs and canonical score units, not only a commutative hash. Test one logical shard with the planner plus actual repair against its B0 reference. This is an exactness test. It conveys no 953-way repair rate.

## 3. E31c — the concurrent production-shard run

### Build once and replicate independently

Fork `.github/workflows/e26-depth.yml` into `.github/workflows/e31-cpu.yml` with `workflow_dispatch`, read-only permissions, no raw captures uploaded. Use its merge order, hybrid codec, exact index and same kth 10/200 plus 64-range rstats min-df 4096. Verify 104,938,071 pages, build revision, compiler flags, file sizes, score unit, per-file digest and table generation. Record runner CPU model, vCPU topology, cgroup limits, clock source, RAM, kernel, filesystem, device stack and free space. Use the actual machine and kernel records for every session.

Generate queries on the runner as in E26. First 1,000 dev/small queries are the paired measurement cohort. Following 1,000 are warm-up only. No qrels, no relevance-based choices. Use the next 2,000 in the same dataset order as a disjoint confirmation cohort if the core job succeeds, with the next 1,000 as its separate warm-up. This is an engineering test, not a new independent relevance sample. Pin HF/ir_datasets version, query order digest, mapping by query ID and split checks. Pair by qid internally. Check for duplicate normalized text across warm-up and measured sets, report collisions, replace colliding warm-ups with the next unused, disjoint entries in order. Preserve original ordering in L for reproduction. Publish only non-reversible ordinals and aggregate data.

Use `python/e19b.py policies` and `python/e21.py` with the exact stored E21-Q models. Verify routes and increments against the existing pipeline. Range order must use the original stable tie behavior. For unrepresented empty queries, make the explicit reference empty-domain response rather than silently discarding them. Do not default missing nonempty routes to fixed4.

Run in this order, freezing it before the first pilot.

1. **Bridge L.** Reproduce the same-run fixed4-B0/160 and Q+3 shallow/160 historical measurement at 2,946 MiB once each. Compare ratios, CPU, bytes, domain setup and reply generation with the old data. Include a single four-worker fixed4 B0 in the new harness. If same-run Q+3/fixed4 ratio differs by over 20% from 9.03/9.555, investigate build, runner and data. Do not reject a real slower machine just for missing a forecast.
2. **Sanity.** Complete exactness and counter checks, reinitialize the cap after validation, then one V pass at four workers and one R/S/U pass each at one worker. One two-worker R and U pass for the concurrency curve. In all performance pairs use the same effective cap and qid order.
3. **Primary A/B/C measurement.** At 2,906 MiB, run R,S,U with four simultaneous CPU workers. Rounds are R S U, S U R, U R S. The 2,906 MiB cap is the old conservative per-shard proxy on a host holding 42 copies, from 128e9/42/2^20 rounded down. At the historical average 2,946 MiB repeat R,U once each. At 2,615 MiB repeat R,S,U once each for the 90% usable-RAM sensitivity. These caps match the [E26 placement check](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/E26.md). Log actual values. Use fresh groups and identical warm-up each time.
4. **Same-session controls.** At 2,906 MiB and four workers, run R and U once each for Q, Q+1 and Q+2, keeping m=4, K=160, C2. This supplies per-query alternatives for §5. On the exact same Q+3 domain time B0/160 separately. Time `e17_repair` over the entire Q+3 domain at floor zero, recording the tie pass and number of hits. This is a costly repair proxy. It is neither a guaranteed upper bound on elapsed time nor the expected 953-shard cost. Store qid-specific CPU. Repeat the proxies for Q if time permits, otherwise label the use of Q+3 repair prices in both arms. Do not silently substitute fixed4-B0 for an actual repair.
5. **Independent confirmation.** On a fresh runner reusing the preserved inputs, U S R, R U S, S R U at four workers, 2,906 MiB with paired seeds and the original cohort. Then one R/U pass on the disjoint 2,000 and the two repair proxies. Record different CPUs separately. Predeclare a second job only after exactness, caps, capture and primary measurement validity pass, regardless of the direction of the effect. If unavailable keep the result provisional. Never pool vCPU types as identical machines.
6. **Open-loop check** on the first runner if ≥35 min remain. For R and U, use the smaller achieved four-worker throughput across arms, using the three repetitions per arm, `base = min(median(rates_R), median(rates_U))`. Submit at 0.60 and 0.85 times this base, same schedules, complete 2,000 requests per cell on the disjoint confirmation IDs once using H2, seeds 31041 and 31042 respectively. Target arrivals are set at the start, independent of departures. Time scheduled, enqueue, start, leave and observed completion. Verify no dropped or uncounted requests. Keep backlog through drain. If the producer is late report scheduled-to-response latency anyway. If dispatch lag p99 > 5 ms or any completion is missing, flag the cell as invalid for transfer. This is local runner evidence only.

A rough time budget to check feasibility is 40–55 passes including controls × 2,000–3,000 requests per pass. At 20–80 ms wall per request and one to four workers this is approximately 7–220 min before setup and merge. Watch the elapsed estimates. Never drop a slow arm but retain its faster neighbor. Finish complete triples first. Cut optional extras as pairs before a timeout. Record every skipped cell. Do not double-download the shard for unrelated work.

### Capture semantics

- One long-lived process per cap/arm/round, one read-only index, fixed worker count, barrier, all worker-local scratch isolated. Use `std::thread::scope` with an atomic ticket or an explicitly sized Rayon pool. No nested worker pools. Preserve request-tagged outputs in preallocated per-worker vectors. Gather in ordinal order only after timing. Validate concurrency with start/finish overlaps. Do not run four independently warmed replicas. No serial stdout or JSON in the timed core. Materialize equivalent hit tuples and certs in memory, measure serialization separately and add once when pricing a transport. Compare to the real CLI for equivalence.
- Reset cache **only on an isolated, disposable GitHub VM** using the approved E26 method, between cells. Never on a shared system. Start the same process under a new cgroup v2 memory limit before opening files. Set `MemorySwapMax=0`, verify effective `memory.max`, record startup and warm-up, then measure without reopening files. Watch file cache charged outside the group. If an unreset warmed group owns the pages this is not a valid cold-to-warm test. Inspect [Linux memory ownership, cpu.stat and io.stat](https://docs.kernel.org/admin-guide/cgroup-v2.html), `memory.current/peak`, `memory.stat` including anon, file, file_mapped and refaults, swap, pressure, `cpu.max`, throttling, major/minor faults, context switches, run queue and device stack. Count one device layer only and reconcile against process reads. Physical read bytes are a pass-level measure unless independently attributable.
- Use [Linux CPU clocks](https://man7.org/linux/man-pages/man2/clock_gettime.2.html). `Instant` for service wall, `CLOCK_THREAD_CPUTIME_ID` per request, `CLOCK_PROCESS_CPUTIME_ID` once around the whole measured interval, cgroup `cpu.stat` delta as cross-check. Linux-only example follows. Prefer an existing pinned dependency for the clock wrapper.

```rust
#[cfg(target_os = "linux")]
fn cpu_ns(clock: libc::clockid_t) -> std::io::Result<u64> {
    let mut ts = std::mem::MaybeUninit::<libc::timespec>::uninit();
    // SAFETY: clock_gettime initializes the timespec on successful return.
    if unsafe { libc::clock_gettime(clock, ts.as_mut_ptr()) } != 0 {
        return Err(std::io::Error::last_os_error());
    }
    let x = unsafe { ts.assume_init() };
    Ok(x.tv_sec as u64 * 1_000_000_000 + x.tv_nsec as u64)
}
```

- Proposed timing schema per request is `round, arm, cap_bytes, workers, ordinal, scheduled_ns?, start_ns, finish_ns, thread_ns, router_feature_ns, list_domain_ns, score_ns, retry_ns, reply_ns, fallback, budget, nranges, evaluated, proof_ok, n_hits, n_certs, reply_digest`. Phase counters use the same CPU clock and disjoint spans. Keep signed clock differences checked. Add a run header for process CPU, cgroup CPU, elapsed interval, bytes, major faults, queue, pressure, worker occupancy and manifest digests. Include a no-op timed fixture to bound instrumentation and an R pair with coarse clocks only. No subtracting guessed overhead.
- Validate exact counts, no OOM or swap, correct cap, expected warm-up, no duplicate or missing ordinals. If worker sums differ by >5% from process CPU, or group delta by >10% from process CPU, reconcile helper threads and interval edges. If unresolved, preserve diagnostics and gate that cell out of absolute CPU pricing. If quota throttling exceeds 5% of the measured elapsed interval, mark throughput and latency hardware-confounded. Do not erase valid CPU observations. A runner with a different CPU model is a useful sensitivity.
- Cost inference separately in a single-thread process with thread limits set **before imports**, online one query at a time. Use the real 64-row range model from `e15.frozen`, `router.features`, `e15.features_of`, per-query `e15.xrow` for all seven `e21.BUDGETS`, the frozen quality and CPU boosters and exact `e21.choose`. Load models once. Verify stable order and budgets against offline files for every query. Include the time to obtain any df or analysis inputs not already covered by `range_features`. Time CPU and wall, not training or file loading. If native inline processing is unavailable, sum same-qid CPU components for the price, label the run as composed, report missing IPC, and separately report the historical 0.512 sensitivity. Do not add 0.512 on top of measured features and policy. Isolate canonical query parsing and output serialization so they are neither omitted nor charged twice.
- Divide whole-process CPU by completions. For per-query replay, use individual worker demand scaled by the measured process/summed-thread ratio within each pass, then add same-qid separately measured missing components. Average each qid over paired repetitions and take the arithmetic mean across qids for demand. Show both that and the median of pass means, all paired ratios, p50/p95/p99/max, and normalized throughput. Bootstrap 10,000 paired resamples of qids, keeping their full vectors of arms and repetitions together, seed 31050. Report machine-specific results, and the worst across valid machines. A qid interval is not hardware uncertainty.

## 4. E31d — latency, throughput, and cost on the same operating point

Add `python/e31_replay.py` and a runner job reusing `.github/workflows/e29.yml`. Keep E29 intact. [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) explains why fan-out and variability matter, and [TailBench](https://people.csail.mit.edu/sanchez/papers/2016.tailbench.iiswc.pdf) motivates controlled arrival processes. No extrapolation in this section constitutes a live 100B experiment.

### Replays, in order

1. **Bridge.** Reproduce 25A equal-work A/B. Then use E31 R with equal work at its measured mean. Then same-mean per-query demands. Then actual per-query demands, including the hybrid retry and policy. Compare R, S, U. This separates the effect of mean work, dispersion and implementation. Keep the old numbers beside the new ones. Do not claim an engine speedup from choosing a different CPU anchor.
2. **Per-request pairing.** Intersect E31 IDs with the exact 25A captured cohort, reconstituting IDs in `queue25a.cohort` before it strips them. Require a unique exact match of all expected 980 service requests, log a digest of sorted IDs and missing counts. Match each query's CPU, coordinator, transfer, and GPU service by ID. The old web service trace is a proxy from fixed4. Verify it and label the mismatch versus Q+3. Report 1,000-query and 980-query CPU means separately. Never impute missing timings with a median. If exact joining fails, independently sampled and severity-rank-correlated scenarios may be published as sensitivities only. Use the same IDs and parent order across arms and counts.
3. **Two waves.** Reuse `e29_fleet.make_plan` with rotation, two replicas and exactly 953 first-wave tasks. Apply `lost_host_plan` before both waves for a fallen host. For every parent submit repairs only after the first wave completes, with the surviving owner of that shard. All competing jobs already enqueued stay ahead. Use a deterministic repair subset drawn without replacement by seed. Use the separately measured repair CPU at full domain and floor zero, count 40 per miss in the conservative scenario. Repeat with 0, 10 and 2× cost for 40, and a stress placement concentrated on the busiest participating host first. If an unproven reply survives, flag invalid. Forty is a count bound with prerequisites. It is no bound on CPU, elapsed time, evidence I/O or concentration. The 20-partition and resampled E23 numbers are historical context only.
4. **Resource proxies.** In the primary replay each request has a shared per-shard CPU based on its own qid across the 953 shards. This models common query difficulty. It misses distinct shard content and stragglers. Repeat around the selected boundary with one host at 1.25× demand and, separately, a deterministic 5 ms and 20 ms outside-CPU delay per nonempty wave. Keep the primary outside delay at zero. State explicitly that these are sensitivity knobs. A host is a fluid CPU pool under FIFO. Validate with E29's old one-wave replay for zero repairs. A separate discrete-lane sensitivity uses 16 lanes per host and job cost divided by the assumed throughput gain, without dividing jobs by 16 again. Keep the measured four-worker throughput efficiency beside these idealized pools.
5. **Pipeline.** Use E29's `e2e_join` with seconds throughout, per-parent actual coordinator and GPU service, correct readiness ordering and 7 billed, 6 available GPUs. Check total p99 from original arrival to response. Measure the **judge-stage** p99 separately from actual index completion to response and also run the unchanged standalone guarded judge check. Both must be <250 ms for the new combined row. No sums of stage p99s. Maintain a denominator including slow jobs, queue after the last arrival and all errors. The time to return snippets, public HTTP and live cross-machine transit are unmeasured. Call this a modeled search through judge completion.
6. **Loads and gates.** Screen with 25A seeds 7–11 and full 1,800 s H2 c²=4 at 60 peak misses/s. Use the old 25001–25005 seeds for reproduction only. Freeze prospective confirmation seeds **31001–31005**. Pair common streams from `queue25a`, first 10% by arrival count warm up without resetting queues, nearest-rank p99. Use even hosts 46,48,…,60. If no pass, report >60 with only a capacity lower bound. The current rotation requires half² ≤ 953. Do not use it above 60 hosts. Capacity-only pricing at 75 and 100 q/s may still use the old placement checks, with the latency column explicitly unavailable.
7. **Decision band.** For the cheapest screened count and the next lower feasible placement at or above the storage floor, test 59,60,61 and then 59.00 through 61.00 by .05, 41 points on all five new seeds. Reuse the old standalone judge guard and enforce it at the same band. If time is short, publish a center-only estimate and call the guard unverified. For an adjacent cheaper cell, one failing seed is sufficient to disqualify it under the all-seed rule. If the selected count fails, advance upward in the registered even grid without modifying policy, label subsequent use of the seeds as a prespecified search. Do not cherry-pick a passing seed or assume monotonicity near a queue boundary.
8. **Pass.** Every required cell has all completions, no missing parents or errors, finite queues, hottest host, coordinator and GPU offered utilization each strictly <1, existing E29 growth check false, judge tests above satisfied, through-judge p99 ≤1,000 ms on each seed, placement/RAM/storage/disk constraints satisfied. Also report ≤500 ms separately. Report nominal healthy, one index host lost plus one judge down, and combined stress (30% cache, 1.15 SMT, 90% RAM, no judge transfer) separately. At least test the hottest host in each bank and one light host, named before the replay using placement counts and a lowest-ID tie break. A sample of failures does not certify every failure. Fallen-host figures in the original E29 were first-stage only.
9. **Money.** Recompute from the fixed-profile price path with measured inputs replacing the corresponding CPU line once. For a direct same-unit calculation use `ceil(peak_misses * W / (16*smt))` and round up to the next admissible even placement. Do not reapply probe fraction, 2×, .911, .322, .5 utilization, two replicas or SMT a second time. Price the largest binding requirement, including per-host placement, RAM floor, disk bytes, CPU demand, tail and guarded judge. Check read demand from counted bytes per pass, concentrated repairs, retry cost, existing evidence bytes and any omitted network/ID fetches. Never treat 6 GB/s as measured on the target. Preserve the corrected billing profile, 3 builders and all unrelated cost lines. Compare one same-configuration row at 50,75,100 average q/s. For the latter two, report CPU and judge capacity separately if a tail replay is infeasible. Keep the existing 12 billed GPUs at 100 for Q/160 until the identical guarded workload is beaten.
10. **Throughput.** For 46+7 give CPU, disk, standalone judge and integrated limits separately. At 40% cache the conversion is `average q/s = peak miss/s / 1.2`. Start with average 40,45,48,49,50,51,52 and refine the highest contiguous passing bracket by .25 average q/s. If 40 fails, bracket down to 30. A limit only screened at center rates is provisional. For the best point verify its ±1 peak-miss/s band. The historical 7-GPU judge guard limits 160 to about 51.25 average q/s. Avoid claiming higher throughput for an index speedup alone. List 50 q/s cost, cost per million using 30 days, highest **tested** throughput per fleet and next limiting component.

### Hardware interpretation and operating rule

Define g as **target equivalent CPU time divided by runner CPU time**, so g>1 is slower. C is an explicit scenario at g=1. Show g=0.8, 1.0, 1.2, 1.4 and SMT=1,1.15,1.31 around the decision boundary. Include a table at SMT=1 that grants no extra gain to already concurrent virtual CPUs. Also show the paired single-worker version with its own transfer scenario. These are alternative accounting assumptions, never multiplied together. Cross-check the minimum per-host physical capacity with measured runner shard searches/s per vCPU and state why it is not transferable without calibration.

Report `g_capacity = hosts × 16 × smt / (peak_misses × mean_W_runner)`, and a separate empirical g bracket for 1 s through-judge p99 on 46 and 54 hosts using the actual replay. Start at .6 through 1.8 in .1 steps at the center, refine the first failing boundary to .02 and guard the proposed endpoint. If the guard is incomplete say so. Compare each historical view's implied g to that bracket. Reweight the measured R distribution to means 16.05643 and 10.21332 for two historical sensitivities, applying each *same multiplier* to U and S so the paired speedup survives. Report both unconditional runner scenarios and the ratio-based sensitivities.

For each runner compute paired bootstrap intervals for the mean joined CPU including 40 measured repair proxies. Classify R at g=1 as A-like if its full interval is inside ±10% of A on each valid runner, B-like analogously. Otherwise record neither or machine-dependent. This is engineering resemblance only. Do not pick the cheaper view on the basis of threshold proximity. If the measured CPU and achieved throughput disagree due to stalls, expose that discrepancy, keep disk/stall sensitivity separate and retain conditional language.

Call a configuration **supported in the tested model** only with complete guard, placement, billing and accuracy. Claim a conditional 46-host opportunity if it passes at g=1 and the disclosed assumptions. Call a result robust to a listed grid only when the grid passed in full. If hardware uncertainty straddles the decision, lead with the bracket, not a universal sub-second claim. Keep the historical $26,697 scope caveat regardless.

### Execution priorities for the grid

The minimum useful output is the joined trace, paired optimization test, 60/s healthy full screen, a guarded 46 or first feasible row and a conditional transfer bracket. Run these first. Avoid a full Cartesian product. Apply each secondary sensitivity one factor at a time at 46 and at the first feasible count at the center rate. Apply the all-seed guard to actual headline candidates only. Mark any uncovered stress, failure or capacity row unverified. Freeze the decision grid and skip rules before timing. Reuse the same service arrays for computations with identical inputs.

For each load use the full offered rate to generate the queue, including requests during warm-up. The original E29 growth check compares post-warm-up latency means in the middle and final thirds and flags growth if the last exceeds twice the middle and exceeds 50 ms. Recompute it in original parent order. Compute hottest-host utilization with all busy seconds over the 1,800 s offered horizon, not the drained interval. At larger fleets hold per-shard measured CPU fixed at the 46-host cap as a labelled proxy unless a matched cap was measured. Use that same rule in comparisons. Define read price with `MB per miss = 953 * MB_first + repairs * MB_repair` plus evidence, then multiply by peak misses/s and inspect both the fleet average and the hottest host's assignment. For combined stress use 70/s and the one-down count passing its own guard, or mark it missing.

### Reference replay implementation

Use this as a correctness oracle, then vectorize or port the hot loop in Rust for the large grid. The Python version is intentionally simple. Precompute the repeated host counts for each rotation slot, stream the sampled repair offsets from a deterministic compact array, cache service inputs by qid, reuse arrivals across arms, and compare every completion time to this oracle on 2,048 parents to 1e-8 s. A custom sampler may change a sensitivity only if it is identical across competing arms and declared before running. Limit runner CPU pools to the detected quota. The primary stand-alone guarded queue has the original worker budget. Never count a process-CPU sum as wall service for simultaneous workers.

```python
from collections import Counter, deque
from heapq import heappop, heappush
from math import isfinite
from random import Random

def wave_replay(times, ids, plan, ms, repair_sets, smt=1.31,
                reply_ms=0., policy="fixed3", feedback_ms=0.):
    # ms[arm][qid] = (shallow incl routing and fallback, proxy per repair)
    # unit ms per shard. Seconds on the event timeline. reply_ms for each
    # submitted wave's outside-CPU overhead. Same hosts for both phases.
    assert len(times)==len(ids)==len(repair_sets) and times and plan
    assert all(0<=a<=b for a,b in zip(times,times[1:]))
    assert times[0]>=0 and reply_ms>=0 and feedback_ms>=0 and smt>0
    n=len(plan[0])
    assert n and all(len(p)==n for p in plan)
    counts=[tuple(Counter(p).items()) for p in plan]
    nh=1+max(max(p) for p in plan)
    ready=[0.]*nh
    effort=[0.]*nh
    diag=[None]*len(times)
    done=[None]*len(times)
    notices=[None]*len(times)
    live=deque()
    events=[]
    dt=reply_ms/1000
    scale=1/(16000*smt)
    def issue(t, jobs, cpu):
        assert isfinite(cpu) and cpu>=0
        end=t
        for h,njobs in jobs:
            assert h>=0 and njobs>0
            need=cpu*njobs*scale
            ready[h]=max(t,ready[h])+need
            effort[h]+=need
            end=max(end,ready[h])
        return end+dt
    def advance(t):
        while events and events[0][0]<=t:
            now,j,arm=heappop(events)
            rr=repair_sets[j]
            if rr:
                assert len(set(rr))==len(rr) and min(rr)>=0 and max(rr)<n
                row=plan[j%len(plan)]
                jobs=Counter(row[s] for s in rr)
                end=issue(now,jobs.items(),ms[arm][ids[j]][1])
            else:
                end=now
            done[j]=end
            notices[j]=end+feedback_ms/1000
    mode=3
    for j,t in enumerate(times):
        advance(t)  # ready repairs at t go before new parents at t
        while live and notices[live[0]] is not None and notices[live[0]]<=t:
            live.popleft()
        age=0 if not live else t-times[live[0]]
        if policy=="age":
            if age>=.200: mode=0
            elif age<=.075: mode=3
        elif policy=="age1":
            mode=0 if age>=.200 else 3
        elif isinstance(policy, str) and policy in {"fixed0","fixed1","fixed2","fixed3"}:
            mode=int(policy[-1])
        else:
            mode=policy[j]  # a predetermined matched control, no qid access
        assert mode in (0,1,2,3)
        diag[j]=(mode,age)
        live.append(j)
        end=issue(t,counts[j%len(plan)],ms[mode][ids[j]][0])
        heappush(events,(end,j,mode))
    advance(float("inf"))
    assert all(isfinite(x) and x>=t for x,t in zip(done,times))
    return done,effort,diag

def repairs(seed, count, n=953, r=40):
    rng=Random(3190000+seed)
    return [rng.sample(range(n),r) for _ in range(count)]

def check_waves():
    # First wave 0 arrives before parent 1. Its repair is ready after 1
    # already queued. Reserving future repairs early would reverse this.
    m={a:{"x":(160.,160.),"y":(320.,0.)} for a in range(4)}
    d,w,_=wave_replay([0.,.005],["x","y"],[(0,)],m,[[0],[]],smt=1.)
    assert all(abs(a-b)<1e-9 for a,b in zip(d,[.04,.03]))
    assert abs(sum(w)-.04)<1e-9
    # No repairs, simultaneous jobs, two hosts.
    d,w,_=wave_replay([0.,0.],["x","x"],[(0,1,0)],m,[[],[]],smt=1.)
    assert abs(d[1]-.04)<1e-9 and abs(sum(w)-.06)<1e-9
    # Causal controller cannot use a future completion. Force a burst.
    ids=["x"]*5
    t=[0.,.21,.38,.99,1.]
    m={a:{"x":(4800.,0.)} for a in range(4)}
    d,w,z=wave_replay(t,ids,[(0,)],m,[[]]*5,smt=1.,policy="age")
    assert [a for a,_ in z]==[3,0,0,3,3]
    # Changing current service leaves action at the current arrival intact.
    m2={a:{"x":(4800.,0.),"z":(16000.,0.)} for a in range(4)}
    _,_,z2=wave_replay(t,["x","x","z","x","x"],[(0,)],m2,[[]]*5,
                       smt=1.,policy="age")
    assert z[:3]==z2[:3] and z[3]!=z2[3]
check_waves()
```

The first-wave and repair job costs account for CPU only. For a constant 40-shard scenario, the mean of `sum(effort) * 16*smt / number_of_parents` must match the mean of `(953*first_ms + 40*repair_ms)/1000` over the **actual arrival sample and chosen actions** to floating precision. Ensure per-host effort, no host double assignment and no use of a dead replica. When passing an arbitrary action vector for a control, supply a plain Python list. The 1 s and 500 ms thresholds refer to arrival-to-final-response, not the `done` array before the judge.

## 5. E32 — conditional burst experiment with an exact comparison

**Trigger.** If Q+3 at 46 hosts fails the new 1 s gate in either the raw C scenario or the A-anchored paired scenario, and both Q and Q+3 have valid per-query traces, run this limited simulation. Otherwise record E32 as gated off. Use the best exact eligible E31 path or R if neither optimization qualifies. Do not delay the E31 report for this.

**Question.** With the same fraction of narrower searches, does doing them only when old requests are still waiting improve tail latency? The design combines the certified E17 route, measured per-query work, and a delayed, query-independent routing decision. [Zeta](https://www.microsoft.com/en-us/research/blog/zeta-scheduling-interactive-services-with-partial-execution/) already studies quality under load, and [selective search load balancing](https://www.cs.cmu.edu/~callan/Papers/sigir16-yubink.pdf) studies unbalanced resources. Any novelty here is the particular integration and matched scheduling test. Make no broad novelty or priority claim.

**One rule.** Choose the increment before reading the incoming query or its predicted utility. On the coordinator, track age of the oldest admitted first-stage parent with no completion notice. Make the primary feedback delay 10 ms, with 0 and 50 ms sensitivities. Start in Q+3. At age ≥200 ms switch new requests to Q. Stay in Q until age ≤75 ms. Between thresholds keep the previous mode. This is `policy="age"` above. The mode never changes within a request. A fixed route, a certified 160, the same 160-row judge and exactly one reply are required in both modes. Do not apply a timeout, partial domain, retry with a wider route or smaller judge. Never use the future service time of any unfinished request to choose a mode.

The full state above is a **global** view. For a realistic three-coordinator sensitivity, assign parents round-robin and track outstanding requests locally on each coordinator, with no free cross-machine state. Include feedback delay. Record the actual mode of each parent before lookup of that parent's qid. A positive central result alone is a simulation result.

**Controls, in this order.**

1. Static Q, Q+1, Q+2, Q+3 at the same m, K, placement, service, trace and judge.
2. A simpler single threshold, `policy="age1"`, using Q iff age ≥200 ms.
3. Take the two-threshold arm's **exact count** of Q choices after warm-up for each seed. Keep the warm-up sequence fixed. Uniformly shuffle post-warm-up labels with `Random(seed + 321000 + 100*rep)` for reps 0 through 4. Also space that count evenly by using Q on index i when `floor((i+1)*count/n) > floor(i*count/n)`. These are descriptive matched controls with advance knowledge of a total count. No access to query identities or future service. Exclude them from deployable bills.
4. Compare actual total CPU, judger load and read proxies. A matched fraction is not necessarily matched work. Require absolute mean work mismatch ≤2% against each control before making the scheduling claim. Replay the control with a small common multiplier to match work exactly only as a labelled sensitivity.

**Quality.** Use the existing per-qid 14-shard Q/160 and Q+3/160 results for dev, DL19, DL20, DL21 and DL22, matching result definitions and document IDs. For independent query order the expected aggregate is `(1-p)*metric_Q3 + p*metric_Q`, p being the share narrowed to Q. Using the rounded historical observations, p=.20 implies dev about .34968 and DL21 about .62668. These are calculations from known results, not new relevance forecasts. Report per-query replay for the joined dev subset and show disagreement with the formula. For all five sets show paired qid bootstrap intervals plus variation across controller seeds. For v2 use the same p only as a transfer assumption. Do not invent timings for DL queries lacking matched traces. Report per-mode quality, worst-window fraction narrowed, 60 s rolling quality proxies, 10th/50th/90th routing-budget strata and effects of clustering expensive queries. In the clustering stress sort each consecutive 128 arrivals by fixed-Q+3 CPU, alternating ascending and descending blocks, preserving arrival timestamps and one whole paired request per ID. The controller cannot read any future cost.

**Decision.** Retain only as a research candidate if all held-out seeds at the 60/s center in the failing scenario pass the 1 s and judge gates, narrow ≤25% of scored requests, and lose ≤.003 dev and ≤.007 on each DL metric in the mixture estimate versus Q+3. Require mean p99 at least 10% lower than the better of the median shuffled and even-spacing controls, and ≥3% below the single-threshold controller, with the matched-work check. Require a real trade-off advantage over all fixed arms. A fixed arm dominates if it passes the same service gates at no greater bill and is no worse on all five quality point estimates. If simple scheduling ties, retire the extra logic. No automatic promotion. A promising policy still needs a guarded, delayed multi-coordinator test and a live validation at the chosen route.

## 6. E33 — short LambdaRank engineering audit

Run while E31 is remote. Cap this arm at 60–90 min of engineering, 0 GPU-hours. Use existing authorized local cached inputs. If missing, skip the test instead of fetching or re-encoding a corpus. The historical Q+1 LambdaRank control had dev .3493, DL19 .7071, DL20 .6656 against Q+1/160 .3455/.7027/.6573. The stronger incumbent Q+3/160 is .3520/.7129/.6660. All those results are already observed. A selector within one route can gain while still trailing the incumbent.

1. Use [e27_v1.py](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e27_v1.py) to reconstruct the already frozen Ranker from the original 1,600 only. Gate C SHA-256 prefix `b5476b10aa05a66d`. Require the exact saved hash and canonical feature schema. Use [the same feature function](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e27_features.py), 48 pinned and 80 optional, as implemented by [choose](https://github.com/NishitVSP/searchEngine/blob/f0c7ea74822a9b2aa22df82e8fa429beafeacb1e/python/e27_pool.py). Keep scores in canonical BM order, tie-break by original ordinal. No tuning. No Teacher choice based on dev. No new Credit relevance test.
2. Reuse the exact Gate D 1,000-query web **calibration** trace if available, with the same row keys, BM scores and aligned assembled inputs. Report whether fixed4-B0 or an actual Q+1 packet. Separately test the 400 existing Q+1 validation packets. If only those exist, mark web-specific forecasts unavailable. Run equivalent frozen Credit as a historical clock-control only if the original cached model and trace are available. Keep its quality verdict frozen.
3. Measure once with unchanged defaults, then fresh processes with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE` before importing libraries and `predict(X, num_threads=1)`. Record actual thread counts. Warm on 50 other training requests. Interleave five rounds in alternating order in the same session. Use one request at a time. Phase times include features, array materialization, predict, stable choose and total. Capture `perf_counter_ns`, `process_time_ns` and `thread_time_ns`. Use **elapsed service** per worker for queues, **aggregate CPU** for server capacity, and account for concurrency limits explicitly. Reconcile any overlapping worker CPU and post-call OpenMP activity with whole-run CPU. A lower elapsed time alone does not buy a GPU.
4. If Python single-thread median wall exceeds 5 ms, compile one native feature helper inside the existing Rust code or a local test library, with one call per query. Keep LightGBM single-thread. Avoid JSON in the timed integration. Use the following design.

```text
Inputs per request: flat u16 token array, u32 boundaries[n+1], qids[0..29),
f64 scores[n] in canonical order. Assert monotone boundaries, n <= 320,
assembled doc length <= 192. Keep every position, including separator IDs.
Compress the distinct non-special query tokens into slots sorted by ID.
Use a reusable u16-token -> small slot map with sentinel and touched-key reset.
Deduplicate ordered adjacent query pairs in a <=29 by 29 lookup.
For every document, one scan:
    track hit positions and slot, counts per slot, active u32 mask,
    prefix-32 and suffix-from-96 masks, first hit, matched ordered pairs.
    a non-query word breaks document adjacency.
    count document frequency once per active slot, including all pinned rows.
    two pointers on hit positions give shortest inclusive span covering
    every matched slot, not the whole query. No hit => first=span=193.
After scanning, compute weights using all n rows and sorted query-token order.
BM tie frequency covers the whole equal-score run. Derive features 0..21
in precisely the Python order. Use f64 intermediates, one cast to f32.
Fill the optional rows [48,n) only, making one contiguous float32 matrix.
Call the frozen booster once. choose() breaks ties by ascending pool position,
then restores pool order for the selected rows. If n<=128 retain all.
```

Test empty and repeated tokens, stop signs, repeated pairs, intervening words, tied scores, 0/1/48/128/129/160/320 rows and positions 31/32/95/96/191. Match all finite f32 features within 1e-6 absolute, frozen leaves exactly and the admitted list in order **for every request**. A tolerance on floats never excuses a different decision. If the ABI or model changes the ordering, stop and publish the first mismatch. No more than one bug-fix cycle before returning to E31.

5. Pass the engineering gate only at p50 ≤5 ms wall, p95 ≤10 ms wall, mean extra CPU ≤7 ms, no changed selection, and no missing trace rows. Report clock results even on failure. Do not reuse Credit's GPU service array as a measured Ranker array or the old prefix128 table. Do not use the hardcoded historical 63.27 misses/s denominator in Gate D. The current 160 guard is 61.5. No new billed selector this round. A later registration must collect actual selected sequence service, 320-row evidence reads, joint coordinator and GPU queues, under-load worker counts, live certification, and v2 transfer under the Ranker name.

## 7. Numeric forecasts and decisions to freeze

These are prospective judgments, not calculations of new results. Freeze the first valid production runner as primary, the first independent valid host as replication. Report machines in launch order including invalid ones with reasons. All interval endpoints below are inclusive. Use the unrounded measurements. No post-result rounding or widening.

Unless specified, E31 primary is Q+3, C2, m4, K160, 2,906 MiB, four workers, 1,000 measurement IDs, arithmetic mean over qids and paired repetitions. R/S/U **shard CPU** means the measured process cost in the Rust harness including replies, features and any fallback but excluding second-wave repairs and separately composed external policy inference. **Joined work** includes the measured policy CPU and uses the same-query full-domain zero-floor repair ×40. Disclose the absence of real 953-shard repair timing. All numeric CPU forecasts have a conservative allowance for variation versus the legacy 9.03 ms setup-subtracted baseline.

| ID | New measurement | Prediction |
|---|---|---:|
| B01 | R shard CPU per request | 8.5–18.0 ms |
| B02 | R ratio of 4-worker CPU per request to single-worker CPU | 0.92–1.40 |
| B03 | R throughput at 4 versus 1 worker at the same cap | 1.65–3.85× |
| B04 | R share requiring a no-floor retry, before successful retry | 0–3.0% |
| B05 | S/R shard CPU | 0.76–0.99 |
| B06 | U/R shard CPU | 0.60–0.93 |
| B07 | U/S shard CPU | 0.73–1.00 |
| B08 | U/R total physical read bytes per completed request, ratio of pass means | 0.70–1.08 |
| B09 | U/R service p99 at fixed four-worker concurrency, median of paired round ratios | 0.65–1.12 |
| B10 | U/R shard CPU on independent runner at the primary cap | 0.60–0.96 |
| B11 | R joined work, primary 1,000, g=1 | 9.0–18.5 core-s/miss |
| B12 | U joined work, primary 1,000, g=1 | 7.0–14.5 core-s/miss |
| B13 | U/R joined work, primary 1,000, g=1 | 0.66–0.96 |
| B14 | U measured 2,615 / 2,906 MiB physical read bytes per request | 0.97–1.35 |
| B15 | Smallest center-only host count passing the new pipeline tests for R at g=1, ideal pool, 1.31, 60/s, screening seeds, no index host lost | 46–56 |
| B16 | Same for U under the A-anchored paired scenario | 46–56 |
| B17 | E32 share of post-warm-up requests switched to Q at 46 hosts, 60/s | 0.01–0.35 |
| B18 | E32 p99 divided by that of the better matched timing control, at that same primary point | 0.58–1.03 |
| B19 | E33 frozen Ranker, default Python p50 aggregate process CPU / p50 elapsed, same 1,000 web calibration requests | 0.90–6.0 |
| B20 | E33 frozen Ranker, single-thread Python p50 elapsed wall time on those requests | 6–45 ms |
| B21 | E33 native features plus one-thread prediction and choose, p50 elapsed wall, same requests if triggered | 0.35–5.0 ms |

B15/B16 refer to healthy, rotation, primary R and U traces joined to the 980 IDs, CPU plus coordinator plus judge tests, not a bill. If all counts through 56 fail, that forecast misses even if a larger count is untested. For E32 choose the A-anchored failing scenario first, otherwise C, with the exact implementation chosen by the rules below. Use the mean of five confirmation-seed fractions for B17 and the ratio of mean p99s for B18. Prior work did not measure held-out web relevance for any changed ranker here. Do not create a fresh forecast for a known v1 number, a deterministic equality or a conclusion already visible in 25A.

### E31 promotion rule

- Correctness first. Same frozen ranker and verified generation. No changed domain, accepted reply, certificate or final head between R, S, U. A mismatch vetoes the affected optimization even if CPU halves. Any failed proof is loud. A genuine difference against the historical demo must be explained separately.
- S qualifies as an engineering improvement if both valid primary and replication have S/R CPU ≤.95 with paired bootstrap upper 95% endpoint <1.00 on each. U qualifies for the additional reuse claim only if U/R ≤.90 and U/S ≤.97 with both corresponding upper 95% endpoints <1.00 on each. Use the 97.5th percentile for the two-sided intervals. For either promotion require physical bytes ≤1.05× R and p99 ≤1.10× R at the primary cap on both runners, and no throughput reduction >3%. U must also pass those resource limits at the 90% cap on the first runner. Require the same 90% resource check for S. Repeated complete triples were mandatory for primary and replication. A missing second host leaves a prototype.
- Prefer U when it qualifies, otherwise S if it qualifies, otherwise R. A faster U that fails U/S can be described as a combined effect, without a component claim. Keep the reference switch for rollback. The causal result comes from the same-run ratios. Do not claim a saving if storage, RAM, judge or latency still sets the same host count.
- For the historical conservative case, 14.81% less joined work is a useful target. Only a qualifying guarded replay can say whether it is sufficient. Report a miss even if the implementation still improves raw CPU. The historical Q+3 precision carries forward only on identical certified heads and the same judge arithmetic. Do not transfer the small fp16/fp32 difference on the 400 Q+1 requests to other cohorts as proof of identical relevance.

### If blocked

- Missing full shard or insufficient runner scratch → finish E31 controls and differential tests on the existing v1 shards, E29 equal-work reproduction and a **break-even-only** sensitivity sweep over common work values 8–20 core-s in .5 increments. Mark production forecasts unavailable. No new hardware verdict.
- Invalid current R path → diagnose before optimization, run independent E33, deliver audit plus reproducer. Missing E31 per-qid times → no E32 quality or scheduling claim. Missing one validation machine → no promotion. Invalid causal controller → keep static Q+3, show the best validated static smaller budget as a separate trade-off.
- VM quota, insufficient time or result uncertainty → publish the last complete stage, exactly which claims remain conditional and reproducible commands. Avoid repeatedly rerunning noisy cells to obtain a pass. Do not wait for another directive merely to finish documentation, tests and the completed evidence.

## 8. Deliverables and stop

1. `DECISION-REPORT-25B.md`, `docs/MORNING-25B.md`, ledger and registry with forecast IDs, actual numbers, verdicts, omissions, command lines, commit IDs, run IDs, duration, machine and artifact manifests. Keep the previous report immutable. Correct its stale statement about whether the live loop exists in a dated erratum. Distinguish Q+1 live 14-shard results from modeled Q+3 at 100B.
2. `runs/phase25b/` with approved aggregate and numeric trace outputs, per-round overhead, hardware manifest, qid intersection count/digest, exactness reports, placement, CPU/queue and cost tables. Include a table of R, S and U with 1/2/4 workers, physical bytes, p99, retries, real throughput, new integrated p99 at 46/54 and two dominant uncertainties.
3. Give two small plots with source data and scripts. Show guarded through-judge p99 versus fleet size with A/B/C labelled and the 1 s line. Show quality against monthly cost and guarded throughput for comparable configurations with unavailable cases clearly indicated. No interpolated fake observations.
4. Extend `python3 scripts/verify.py` to retain the previous 40 checks and exercise the new arithmetic, observed evidence paths, manifest rejection, swapped/stale rstats, ties, hybrid fallback, CPU versus elapsed example, zero-repair equivalence, reordering across repairs, CPU conservation, no duplicate shard, failed-host remap and cause-before-effect controller. No data, credentials, GPU or sudo needed for the offline reviewer path. Run on a clean runner and give the final verified SHA, including whether the public report commit passed CI.
5. Lead the morning response with the **cheapest same-quality row supported by the new assumptions**, what the free runner actually measured, what remains conditional and the next binding constraint. Show historical 46+7 versus 54+7, a price for the selected fleet or a bound, the 46-host g interval, peak guard and failure mode. Separate monthly spend forecasts from dollars actually spent, which must be zero. Give the number of jobs still live and list any live job explicitly. Finish or account for every job you own. Do not queue unrelated new research.

### Final answers I want

- How many CPU milliseconds were outside E26's timed region, and how much of that was necessary after valid reuse?
- Can the same certified ranking be produced with less CPU and no worse I/O or tail? Which component survived its strongest control?
- At what target/runner transfer factor does each fleet cease meeting 1 s? Are 46 and 54 honest points, or is a different bracket required?
- Does 46+7 serve 50 average q/s with the declared cache, headroom, measured variation, guarded judge and explicit assumptions? How many q/s before the bottleneck changes, and how does one index host lost change it?
- Did the conditional scheduling rule beat equal-work controls? How much relevance did it exchange for latency? Did the feature audit justify a later Ranker study?
- What can a reviewer reproduce in five minutes, and which single assumption would most change the conclusion?

Stop after this round. Keep a clean distinction between measured code, simulated infrastructure, projected machine transfer and a public service actually carrying user traffic.
