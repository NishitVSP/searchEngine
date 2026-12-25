# Decision report 25C (E34): routing two-replica shards in larger fleets and through a failed host

Round 25C ran on 25 Dec 2026 from 18:26 to 18:35 UTC, after the 25B report was frozen (f710c71). It was registered at
e1dad2c, before any production geometry or trace ([E34.md](E34.md), [docs/registry-25c.json](docs/registry-25c.json)).
The directive is the cover §3 of [docs/astra-directive-2026-12-25b.md](docs/astra-directive-2026-12-25b.md). It was a
trace-only study on the laptop: no runner, no index, no neural work, $0.

## Answer

**Keep C0: alternate whole banks and redirect a lost host's shards to their twins.**

- **Flow-pack's packing is retired.** At 70 hosts it saves 1.0% of first-wave contacts against the same-flow spread
  control. The gate was 10%.
- **Flow balance is not accepted.** Under the primary loss at 70 hosts it lowers the hottest host's utilization by 4.6%
  against C0. But mean p99 rises 1.6%, and C0 already passes, so neither latency condition holds.
- **The trace rows pass on every schedule.** These use 25B's measured Q/160 traces on the promoted exact path (U-Q):
  - 70 hosts at 120 misses/s, healthy and with the primary loss, mean p99 240-254 ms;
  - 52 hosts at 90;
  - 92 hosts at 140 under combined stress.

  At these sizes the schedule is not what limits latency. The judge and disk are, as 25B found.

## Geometry (deterministic, `runs/phase25c/geometry.json.gz`)

For every H in 46, 52, 54, 60, 62, 70, 72, 76, 80, 84, 88, 92, 96, 100:

- E24's actual placement (planning sizes, 10 GB reserve, no coordinator offload) equals `ring`.
- Healthy and every one-host loss, both packers, are feasible: no cut witness was needed.
- Every (turn, shard) is assigned exactly once to a current owner, with no dead host. Whole-cycle counts are equal.
- Both packers give identical (shard, host) occurrence counts.
- The E29 rotation is legal and balanced at 46, 52, 54 and 60. The larger fleets need the new construction.
- A schedule table is at most 200 × 953 bytes (133,420 at 70 hosts, period 140). The largest construction took
  0.45 s.

**Why packing cannot work here.** In a healthy fleet, equalization moves occurrences from the 28-shard hosts to the
27-shard hosts of the other bank. In an alternating-bank turn, the other bank is never contacted, so every move adds a
contact whatever turn it lands on. Packed versus spread first-wave contacts:

| Hosts | Packed | Spread | C0 | Packed vs C0 |
|---|---:|---:|---:|---:|
| 70 | 41.17 | 41.59 | 35 | |
| 92 | 53.82 | 57.51 | 46 | |
| 70, primary loss | 53.49 | 55.70 | 48.5 | +4.99 |

## Trace replay at 70 hosts

Settings: U-Q and REP-Q traces, 120 misses/s, 12 billed / 11 active GPUs, 40% cache, SMT 1.31, g = 1, confirmation seeds
34201-34205, paired common random numbers.

| Case | Schedule | Seeds passing | Mean p99 | Hottest-host utilization | First-wave contacts | Repair contacts |
|---|---|---:|---:|---:|---:|---:|
| Healthy | C0 | 5/5 | 239.5 ms | .5420 | 35.00 | 24.29 |
| | spread | 5/5 | 243.8 | .5272 | 41.59 | 24.48 |
| | packed | 5/5 | 245.0 | .5272 | 41.17 | 24.48 |
| Primary loss (host 0) | C0 | 5/5 | 249.9 | .5603 | 48.50 | 24.53 |
| | spread | 5/5 | 251.5 | .5348 | 55.70 | 24.80 |
| | packed | 5/5 | 253.9 | .5348 | 53.49 | 24.80 |

- **Screening seeds.** Results are the same: the A-anchored Q reference (p99 396-421 ms, all pass) and the sensitivity
  loss (host 62) agree.
- **Sensitivities** (confirmation seeds, all pass):
  - 5 ms outside delay: p99 249-254 ms;
  - 20 ms outside delay: 278-282 ms;
  - SMT 1.0: 410-416 ms, hottest host .70.
- **Higher loads.** 52 hosts at 90 misses/s (9 GPUs) and 92 at 140 (stress: 30% cache, SMT 1.15, no judge transfer, 15
  GPUs) pass on every schedule, healthy and lost. C0 has the lowest mean p99 in each. The rotation control at 52 sits
  between C0 and packed.
- **Deviation.** The 92-host stress row used the 2,906 MiB Q trace; no Q trace exists at 2,615 MiB.

## Forecasts (25C ledger, rows 371-378)

| ID | Forecast | Measured | Verdict |
|---|---|---:|---|
| G01 | 0.10-3.50 | 6.171 | **missed** |
| G02 | 0.72-0.96 | 0.990 | **missed** |
| G03 | 0.10-4.0 | 7.815 | **missed** |
| G04 | −1.0 to +4.0 | 4.986 | **missed** |
| T01 | 0.955-1.010 | 0.973 | held |
| T02 | 0.89-1.00 | 0.954 | held |
| T03 | 0.90-1.12 | 1.005 | held |
| T04 | 0.35-0.90 | 0.595 | held |

All four geometry forecasts expected packing to group the moves; the opposite-bank structure prevents that. The ledger
goes from 370 / 277 / 93 to **378 evaluated / 281 held / 97 missed**. 25B's hit rate is unchanged.

## What this does and does not establish

- **Established:** the flow construction always succeeds on the real placement and equalizes whole-cycle first-wave
  counts for every fleet size and single loss tested.
- **Not established:** latency, q/s or dollar gains from it. It gives none in the replay.
- **Model limits:** the replay assumes instant failover, a fluid per-host CPU pool, no network and the 25B cap held
  constant at larger fleets (a constant-RAM proxy).
- **Not done:** grouped-by-host aggregation was not exercised on a fixture. No packing claim survives that would need
  it.

## Jobs and reproduction

No runner was used, and no job is live.

```
python -B python/e34_plan.py checks
python -B python/e34_plan.py geometry OUT.json [H,...]
python -B python/e34_replay.py run TRACES OUT.json primary|screen|sens|loads 0 62
python -B python/test_e34.py 46 70
```

TRACES is `runs/phase25b/replay/traces.json.gz`, uncompressed.
