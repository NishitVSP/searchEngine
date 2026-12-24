# Reproducing the 24 Dec round

All commands run from the repository root. Python commands need numpy, plus lightgbm for the policies. Runner workflows are `workflow_dispatch` on the public repository.

**Pricing (seconds, no data):**

```bash
python -B -m unittest python/test_costs.py      # the bill: legacy $29,825.67 (46+7), fixed = legacy - $3,128.64, zero-pass rules
python -B python/e22_audit.py reconcile          # runs/phase24-dec/audit/reconcile.json
python -B python/e22_audit.py manifest           # code facts and missing functionality
python -B python/e24_place.py solve              # placement at 46/44/42/40 hosts, size inflation, all single-host failures
python -B python/frontier_24d.py runs/phase24-dec/frontier   # the full frontier (both views, profiles, loads, stresses)
```

**Queue screen (minutes):**

```bash
python -B python/e20b.py screen runs/phase20-e20/run/seq-capped.jsonl runs/phase24-dec/judge/e20b-screen.json
python -B python/e20b.py rates  runs/phase20-e20/run/seq-capped.jsonl runs/phase24-dec/judge/e20b-rates.json
```

**From public run artifacts** (download with `gh run download RUN -D DIR`):

| Result | Run | Command |
|---|---|---|
| E23a Tier A table | 51415028475 | `summary.json` in `e19b-results` (tabulated in E23.md) |
| E23a repair capture | 51415558061 | `final-*.json`; `python -B python/e23_sim.py run DIR/r1 DIR OUT.json` (953-shard stress) |
| E23b offline plan | 51416246192 + 51415558061 | `python -B python/e23_plan.py offline TRACE_DIR R1_DIR OUT.json` |
| E22 build | 51417216869 | `stages.log` (tabulated in E22.md) |
| DL22 decomposition | 51359687625 + 51368879797 | arrange as described in `python/e25_diag.py`, then `python -B python/e25_diag.py run ROOT` |
| D6 depth judge | the same | `e25_diag.py depth_prepare ROOT OUT`, then `e19v2.py judge OUT OUT/texts.jsonl 0 1`, then `e25_diag.py depth_report ROOT OUT` |

**Re-running the captures:**

```bash
gh workflow run e19b            # Tier A configs (see E23.md for the config list and caps)
gh workflow run e23-repair
gh workflow run e23-trace
gh workflow run e22-build
gh workflow run e23b-replay     # needs Stage 5's s5idx artifacts (until 25 Dec 11:48 UTC)
gh workflow run e24-store       # needs E13h's e13prefix artifacts (until 26 Dec 08:57 UTC)
```

**Added after the first draft** (laptop: WSL with ~/se-data/msmarco and the frozen router):

```bash
bash scripts/e23b-v1-pilot.sh            # 14 v1 shards, 400 train2k screening queries: offline plan, replay, train-relevant hits
bash scripts/e23b-v1-trial.sh            # judged trial: dev1k, DL19, DL20 (Q vs Q + expansion), MiniLM on CPU
bash scripts/e23b-v1-control.sh          # control C-prefix (the same extra-range count in route order)
bash scripts/e23b-v1-control-q3.sh       # control Q+3
bash scripts/e23b-v1-control-q12.sh      # Q+1, Q+2
bash scripts/e23b-v1-control-lambda.sh   # E21 penalties x0.5, x0.75
cargo test --release -p se --test engine e17_huge_ties   # the 70,000-tie test
```

**Runner workflows:**

```bash
gh workflow run e23v2                    # v2 at 138M with Q3 = E21-Q + 3 (23 minutes)
gh workflow run e19b -f configs="fixed4-b0 E21-Q-m4@lookahead-heads E21-Q1-m4@lookahead-heads E21-Q2-m4@lookahead-heads E21-Q3-m4@lookahead-heads"
```

**Depth judging on the v2 artifacts:** `e25_diag.py depth_prepare ROOT OUT POLICY` and `depth_report ROOT OUT POLICY`, with POLICY H (D6), Q (D7) or Q3 (D8, using the e23v2 artifacts).
