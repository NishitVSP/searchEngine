# Bounded recovery from acknowledgement delay, and all-window replica tables, for a paced fan-out search service

Round 29 research note. Registry: [REGISTRY-29.md](../REGISTRY-29.md), frozen at `ef52ddd` before any measured output.
The results, counts and misses are in [DECISION-REPORT-29.md](../DECISION-REPORT-29.md) and `runs/phase29/summary.json`.
Search outputs are held fixed throughout: this is a study of when work is issued and where it goes, not of ranking.

## 1. Setting

- **The search path:**
  - one parent query fans out a first wave to 953 logical shards (one per shard, to one of two replica owners);
  - then 40 keyed repairs on the same owners;
  - then 160 evidence reads on an independent copy map;
  - then a GPU judge.
- **The admission problem:** 28J showed that an ordinary uniform first-wave pacer (one grant every S) removes
  disk-queue tails in a coupled CPU, disk and judge simulation. 28L showed that the real issuer commits its clock
  only when the client's ACK arrives, after the last first-wave write. A continuously backlogged issuer therefore
  spends S + o + h per grant, where:
  - o is the timer overshoot;
  - h is the grant-to-ACK round trip.
- **The effect in 28L:** charging that measured 0.7–0.8 ms broke the 28J passes at 50 q/s on the A1 input and at
  70 q/s.

## 2. E79: a virtual clock with bounded tolerance

Notation for ticket j, all in integer ns on the issuer clock:
- e_j is the eligible time;
- r_j is the earliest allowed write;
- w_j is the GRANT write, a_j the ACK receipt;
- o_j = w_j − r_j and h_j = a_j − w_j, with b_j = o_j + h_j.

Policy V keeps one outstanding grant and one virtual timestamp v, with B = ⌊S/3⌋ fixed once:

```text
r_j = max(e_j, v_(j-1) + S)          (r_0 = e_0)
v_j = max(r_j, a_j - B)              committed only on a validated ACK
```

**Theorem 1 (sender envelope).** For every i < j and every instant u_i ∈ [w_i, a_i], u_j ∈ [w_j, a_j],
u_j − u_i ≥ (j − i)S − B. In particular, consecutive physical dispatches are at least S − B apart.

*Proof.* v_i ≥ a_i − B by definition, and every later virtual step adds at least S: v_(k+1) ≥ r_(k+1) ≥ v_k + S.
Hence w_j ≥ r_j ≥ v_(j−1) + S ≥ v_i + (j − i)S ≥ a_i + (j − i)S − B. Taking the latest endpoint of bracket i and the
earliest of bracket j gives the bound. ∎

The statement concerns the sender. Remote packets may still be delayed, reordered across sockets or coalesced.

**Proposition 2 (closed form; earliest under the chosen constraints).** Expanding the recurrence gives:

```text
r_j = max( max_{i<=j} e_i + (j - i)S ,  max_{i<j} a_i + (j - i)S - B )
```

V is the earliest schedule that respects eligibility, banks no idle credit and satisfies Theorem 1's inequalities. It
is not claimed to minimize end-to-end latency.

**Proposition 3 (telescoping and service).**
- On a backlogged step (r_j = v_(j−1) + S), v_j − v_(j−1) = S + max(0, b_j − B).
- Over a busy run the residual a − v lies in [0, B].
- B = 0 gives the 28L strict rule A exactly.
- Zero timing noise gives the 28J ideal uniform schedule.
- For a repeated trace the saturated virtual service interval is S + mean(max(0, b − B)): the mean of positive
  parts, not max(0, mean b − B).
- The necessary stability condition is λ_upper × interval < 1. It is not sufficient for a passing p99.

**Worked example** (S = 12, B = 4, all eligible at 0, b = 2, 3, 11, 2, 1 with o = 0):

| | ticket 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| V earliest | 0 | 12 | 24 | 43 | 55 |
| V ACK | 2 | 15 | 35 | 45 | 56 |
| A earliest | 0 | 14 | 29 | 52 | 66 |

The late ACK at 35 still leaves 8 ≥ S − B before the next write. After a long idle gap V issues one grant at once and
then one per S: no stored credit. The mutants were checked one by one and each was rejected with a minimal
counterexample:
- committing the target after a stall;
- omitting eligibility;
- granting before the ACK;
- crediting idle time;
- double-counting b;
- using the wrong inequality;
- forgetting the warm-up ACK;
- running two unguarded issuers.

**Controls** (same offered streams and measured pairs):
- **I:** ideal S, no overhead.
- **A:** previous ACK + S.
- **C:** previous ACK + max(1, S − 700 µs), a fixed compensation chosen once from the 28L mean. It keeps no interval
  guarantee and can speed up persistently.
- **W:** max(e, previous ACK, previous write + S). It gives a wall-clock gap between GRANT writes only.

V's novelty is not claimed. Virtual scheduling with a tolerance is the generic cell rate algorithm family (ITU-T
I.371 Annex A), and minimal regulators are treated generally by Le Boudec. What is specific here is the
acknowledgement bracket: the endpoint that is certain is the ACK receipt after the last first-wave write, and the
guarantee is stated between brackets, not packets.

## 3. E81: replica tables with every window as even as integers allow

- **Setup:** N = 953 shards, each with two fixed lexical owners (the E24 placement). In a fixed member state with m
  survivors, sorted by id, the host at position j serves this many first-wave calls at turn t:

  ```text
  d[t, j] = ((t+1)N + j) // m - (tN + j) // m
  ```

- **Period and lookup:** L = 2m; lookup is by original parent ordinal mod L.

**Lemma 4 (balanced counts).** Σ_j d[t, j] = N. Each d[t, j] ∈ {⌊N/m⌋, ⌈N/m⌉}. For any k consecutive turns (with
wrap), a host's sum telescopes to ⌊(t+k)N/m + j/m⌋ − ⌊tN/m + j/m⌋ ∈ {⌊kN/m⌋, ⌈kN/m⌉}. This is the familiar
balanced-word and two-way rounding construction (Knuth); no novelty is claimed for it.

**Lemma 5 (optimality of the count bound).** Any legal assignment of kN indivisible first-wave calls to m hosts gives
some host at least ⌈kN/m⌉. A realized d table meets this minimum simultaneously for every start and window length.
The statement is about counts of first-wave calls, conditional on feasibility on the actual replica graph. It says
nothing about bytes, CPU, query difficulty, return times or cache behaviour.

**Corollary 6 (with E79).** For k parents dispatched inside their brackets, k ≤ 1 + (u_j − u_i + B)/S. For equal
per-call bytes f, a host's first-wave bytes over the block are at most f⌈kN/m⌉, including the burst term at k = 1.
Keyed repairs and evidence return later and are not covered by this inequality.

**Realization.**
- Each turn is an integral max flow on the bipartite owner graph: source → bank-A owner (remaining quota), A → B
  (free shards of the pair), B → sink (free shards that must go to A).
- The lost host's shards are forced to their partner.
- Integrality follows from total unimodularity. Infeasibility is certified by a min-cut witness that is re-verified
  independently.
- A deterministic tie policy is used: an even pre-split, then the rotations registered in the registry. It gives no
  per-copy fairness guarantee; the observed hot-copy shares are reported as a cache-transfer risk.
- The table is 2m × 953 one-byte owner ids per state, with a versioned header (membership bitmap, generation
  digest, table digest).

**Controls.**
- C0 (28L).
- E34 Spread, which equalizes whole cycles but not windows.
- Packed.
- Shuffle: Quota's rows permuted once by a fixed seed, so it has the same multiset of work and loses the window
  property.

The ordering claim needs Quota to beat both Spread and Shuffle by the registered paired rule. A smaller static
window peak is not a latency prediction.

## 4. Where the extra fan-out is paid

- **The cost:** an all-window table contacts every surviving owner on every turn. At 52 hosts that doubles mean
  first-wave owners (26 → 52).
- **How it is measured:** E82 serializes every parent's 953 assignments into one framed message per contacted owner
  over pre-opened local sockets. Each receiver validates every record against the plan, and the ACK follows the
  last local write.
- **What this is:** a real local serialization and control experiment. It is not a network, index-service or SSD
  measurement.

## 5. Results

The numbers are simulations driven by measured laptop timing, with 6 GB/s per host assumed. Full tables are in the
decision report.

**5.1 Bounded recovery works, and V is not specially faster.**
- **Frozen 28L pairs.** V passes all 80 screen cells on D50, A50 and D70, where the strict rule A passed 80, 48 and
  56. The median paired p99 ratio against A is .888, .720 and .688.
- **Against the simple controls.** Against C and W on A50, V is .958 and .921. The registered attribution bar (≤ .95
  against both) fails, so V's speed is the ideal schedule's, not V's own.
- **Why the comparison comes out this way.** With measured b ≈ 1 ms and B = S/3 ≈ 3.3–4.5 ms, V's saturated interval
  equals S. C and W also recover most of the loss, with weaker guarantees. V is kept for its envelope theorem, an
  engineering choice. The live two-server and owner-transport runs confirm that the envelope holds at real send
  boundaries, with 0 violations over 36,000+ timed grants.

**5.2 The transport cost is real and small.**
- One process frames 953 assignments per parent into 23–52 owner messages (79–83 KB, synthetic 80-byte records),
  validated by receivers against the plan.
- b = o + h is 1.10–1.27 ms per grant. Fan-out CPU is 0.8–1.1 ms per parent, about 0.07–0.13 coordinator cores at the
  guarded peak. The all-additive coordinator sensitivity passes.
- Under strict A, this larger b breaks A50 and D70 (8/80 each). Under V it costs nothing measurable.

**5.3 The all-window table is valid; ordering is not the mechanism.**
- Quota is feasible and independently verified in all 149 states, with 0 window excess.
- On the D75 panel Quota ties its own shuffled rows (.999) and beats Spread by .911. Shuffle equalizes no windows and
  does as well, so the registered ordering claim fails.
- What matters is the cycle-level equalization that E34 Spread already provides: it lets the calibrated gap drop from
  9.876 to 9.464 ms (−4.2%), and a window-level order adds nothing measurable.
- The theorem (Lemma 5) remains a certified bound on first-wave call counts. It is useful for capacity reasoning, but
  not a latency predictor.

**5.4 The frontier, with every row under its stated assumptions.**

| Rate | Fleet | USD / 30 d | Band |
|---|---|---:|---|
| 50 | 46+7 | 26,697.03 | 4,100/4,100 |
| 50 (D32 and A1) | 46+8 | 26,998.11 | 4,100/4,100 each |
| 70 | 52+9 | 29,501.67 | 4,100/4,100 |
| 75 (Spread) | 52+10 | 29,802.75 | 4,920/4,920 |
| 77.5 | 52+10 | — | fails its screen |

100 q/s is excluded by conservation at any price under $30k.

## 6. Margins

- **D50 (D32)** passes from 5.25 GB/s up, at +10% bytes, at 30% cache, at SCV 7, at +3 ms per grant and with 25% lost
  overlap.
- **A50 and D75b** both need the full 6.0 GB/s. Each fails at +5% bytes, at 30–35% cache, at SCV 7 and with 25% lost
  overlap; D75b also fails +3 ms per grant.
- **Reading:** the 50 q/s D32 result is robust within this model; the A1 and 75 q/s results are knife-edge.

## 7. What the evidence does not show

- It does not show real NVMe throughput with 37–42 distinct shard copies per host, cache behaviour under the new
  replica choices, or real network latency.
- It does not show the production wire format. E38 shares only route, budget, m and k with the synthetic frame.
- It does not show any hardware or production measurement. Search quality is held fixed and was not re-evaluated.
- Prior art covers the pieces: generic cell rate algorithms and virtual scheduling (ITU-T I.371 Annex A), minimal
  regulators (Le Boudec), software shaping (Carousel), balanced integer sequences (Knuth's two-way rounding), adaptive
  replica selection (C3) and hedging (Primorac et al.).
- The combination studied here is not shown to be unpublished, and no priority is claimed.

## 8. Reproduce

- `python3 scripts/demo_29.py` runs offline in under 1 s.
- `python3 scripts/reproduce_29.py --check`, `--proof`, `--cell BAND I` and `--screen-cell NAME GRID I` (exact
  recomputation).
- `python3 scripts/verify.py --claims-only`.
- The registry is frozen at `ef52ddd`.
