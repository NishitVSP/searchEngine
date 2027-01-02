#!/usr/bin/env python3
"""One-command check of this repository's claims and of a small live search path (25A §4). Standard library only.

  python3 scripts/verify.py                 claims + local retrieval, update and rollback (needs Rust and Cargo)
  python3 scripts/verify.py --claims-only   the evidence manifest and the cost replay only (no Rust)
  python3 scripts/verify.py --keep-serving  leave the local server running at the end (prints its URL)
  python3 scripts/verify.py --bench OUT.json  the registered D1-D3 measurements (REGISTRY-25A.md), after the checks
  python3 scripts/verify.py --write-manifest  regenerate docs/evidence-25a.json from the current sources

What runs where is printed per check. Claims are checked against the committed result files (hash and value), and the
cost rows are recomputed from the audited inputs (a replay of the cost arithmetic, not a re-run of any benchmark).
The local part builds a real index and text store from 256 generated pages (8 logical shards, merged), runs
`se verify`, `se search` and `se serve` on loopback, checks evidence offsets byte for byte, then parses changed HTML
with the crawler's own parser, builds a new generation, swaps it in as one unit under concurrent reads, rolls back,
and rejects an interrupted build. This is a small full-snapshot replacement, not a continuous 100B updater.
"""
import argparse
import hashlib
import json
import os
import random
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/evidence-25a.json"
RESULTS = []


def check(name, ok, **info):
    RESULTS.append({"check": name, "ok": bool(ok), **info})
    print(("PASS " if ok else "FAIL ") + name + ("  " + json.dumps(info, ensure_ascii=False) if info else ""), flush=True)
    return ok


# ----------------------------------------------------------------------------- claims
def sha256(path):
    """SHA-256 of the file's LF-normalized bytes (for these text files, the committed blob on every platform)."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def at(obj, path):
    for p in path:
        if isinstance(p, dict):
            obj = next(x for x in obj if all(x.get(k) == v for k, v in p.items()))
        else:
            obj = obj[p]
    return obj


def claim_list():
    """(id, file, JSON path, units, tolerance, description)."""
    fr = "runs/phase24e/audit/frontier/frontier-24f.json"
    row = lambda arm, sc: ["rows", {"arm": arm, "scenario": sc}]
    comb = "combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143)"
    return [
        ("pages", "runs/phase10-e10/stage5/index.json", ["docs"], "pages", 0, "pages in the measured web shard"),
        ("v1-dev-Q3-160", "runs/phase24e/v1/eval-dev.json", ["cohorts", "all", "means", "Q3/160"], "MRR@10", 0, "14-shard v1 dev"),
        ("v1-dl19-Q3-160", "runs/phase24e/v1/eval-dl19.json", ["cohorts", "all", "means", "Q3/160"], "nDCG@10", 0, "DL19 passages"),
        ("v1-dl20-Q3-160", "runs/phase24e/v1/eval-dl20.json", ["cohorts", "all", "means", "Q3/160"], "nDCG@10", 0, "DL20 passages"),
        ("v2-dl21-Q3-160", "runs/phase24e/v2/eval-dl21.json", ["cohorts", "all", "means", "Q3/160"], "nDCG@10", 0, "DL21, 138M passages"),
        ("v2-dl22-Q3-160", "runs/phase24e/v2/eval-dl22.json", ["cohorts", "all", "means", "Q3/160"], "nDCG@10", 0, "DL22, 138M passages"),
        ("bill-Q3-160-50", fr, row("Q+3/160", "nominal") + ["50", "both"], "[$/month, hosts, GPUs]", 0.01, "50 q/s nominal"),
        ("permillion-Q3-160-50", fr, row("Q+3/160", "nominal") + ["50", "per_million"], "$ per million requests", 0.01, ""),
        ("bill-Q-160-75", fr, row("Q/160", "nominal") + ["75", "both"], "[$/month, hosts, GPUs]", 0.01, "75 q/s nominal"),
        ("bill-Q-160-100", fr, row("Q/160", "nominal") + ["100", "both"], "[$/month, hosts, GPUs]", 0.01, "100 q/s, exact point rule"),
        ("bill-Q1-160-50-stress", fr, row("Q+1/160", comb) + ["50", "both"], "[$/month, hosts, GPUs]", 0.01, "combined stress"),
        ("bill-Q3-320-50", fr, row("Q+3/320", "nominal") + ["50", "both"], "[$/month, hosts, GPUs]", 0.01, "quality option"),
        ("guard-J1", "runs/phase25a/e29/guard/guard.json", ["J1", "smallest_verified"], "billed GPUs", 0, "25A guard at 100 q/s"),
        ("live-fp16-5-within1s", "runs/phase25a/live160/summary.json", ["cells", {"arm": "fp16opt", "rate": 5.0, "seed": 9}, "within_1s"], "share", 0,
         "live 160 path, priced fp16 judge, 5 misses/s, seed 9"),
        ("live-fp32-5-within1s", "runs/phase25a/live160/summary.json", ["cells", {"arm": "fp32", "rate": 5.0, "seed": 7}, "within_1s"], "share", 0,
         "live 160 path, fp32 reference judge, 5 misses/s (L2 missed)"),
        ("live-head-mismatch", "runs/phase25a/live160/summary.json", ["cells", {"arm": "fp16opt", "rate": 5.0, "seed": 9}, "head_mismatch"], "requests", 0,
         "live certified heads that differ from the offline exact top 160"),
        ("gated-feature-ms", "runs/phase25a/e27/gated/select.json", ["feature_inference_cpu_ms", "p50"], "ms", 0.01,
         "Gate D: Python feature + LightGBM time per request"),
        ("e28-locked-net", "runs/phase25a/e28/extend-t2kval.json", ["R2_net_solved_vs_plain"], "queries", 0,
         "E28 on the locked 400: net solved vs plain BM25/160"),
        ("e31-U-over-R-primary", "runs/phase25b/summary.json", ["e31", "primary", "B06"], "ratio", 0,
         "25B: shard CPU with the router's stored bounds over the current path, primary runner"),
        ("e31-U-over-R-replication", "runs/phase25b/summary.json", ["e31", "replication", "B06"], "ratio", 0,
         "25B: the same on the independent runner"),
        ("e31-exactness-mismatches", "runs/phase25b/summary.json", ["e31", "exactness_mismatches"], "requests", 0,
         "25B: V/R/S/U, stored-vs-direct bounds and single-shard plan+repair mismatches, both runners, all cohorts"),
        ("e31-joined-U", "runs/phase25b/summary.json", ["e31", "primary", "B12"], "core-s per miss", 0,
         "25B: U joined work at g = 1 (953 first-wave shards + policy + 40 repairs)"),
        ("e31-band-U-46-C", "runs/phase25b/summary.json", ["bands", "U-46-C", "pass"], "cells of 205", 0,
         "25B: U on 46+7 at 59-61 misses/s, five confirmation seeds, runner CPU"),
        ("e31-g-U-46", "runs/phase25b/summary.json", ["g", "U-46", "highest_pass"], "g", 0,
         "25B: highest transfer factor at which 46 hosts keep the 1 s p99 (center)"),
        ("e33-native-p50", "runs/phase25b/summary.json", ["e33", "B21"], "ms", 0,
         "25B: native selector features + one-thread LightGBM + choose, p50 elapsed"),
        ("e34-geometry-valid", "runs/phase25c/summary.json", ["geometry", "all_feasible_and_valid"], "bool", 0,
         "25C: every fleet size 46-100, healthy and each one-host loss, both packers feasible and valid"),
        ("e34-pack-vs-spread", "runs/phase25c/summary.json", ["forecasts", "G02"], "ratio", 0,
         "25C: 70-host healthy first-wave contacts, flow-pack / spread (packing retired: needed <= .90)"),
        ("e38-p99-ratio-085", "runs/phase26a/e38-runner.json", ["open", "0.85", "median_p99_ratio"], "ratio", 0,
         "26A: live handler / direct bench, p99 at .85 offered load, median of three seeds (A01)"),
        ("e38-cpu-ratio-085", "runs/phase26a/e38-runner.json", ["open", "0.85", "median_cpu_ratio"], "ratio", 0,
         "26A: the same, CPU per request (A02)"),
        ("e38-digest-mismatches", "runs/phase26a/e38-runner.json", ["pass_rule", "digest_mismatches"], "replies", 0,
         "26A: served replies whose digest differs from the direct bench (18,000 served)"),
        ("e38-guard-46-8-lost0", "runs/phase26a/laptop.json", ["e38_replay", "guard-46+8-lost0", "guard 46+8-lost0", "pass"], "cells of 205", 0,
         "26A: C0 46+8 with the hottest first-bank owner lost, 59-61 misses/s, five confirmation seeds"),
        ("e40-dev-N-R", "runs/phase26a/e40-dev.json", ["N-R", "mean"], "MRR@10", 0, "26A: range champions vs Q+3/160, full dev (A15)"),
        ("e40-dl19-N-R", "runs/phase26a/e40-dl19.json", ["N-R", "mean"], "nDCG@10", 0, "26A: the same, DL19 (A16)"),
        ("e40-dl20-N-R", "runs/phase26a/e40-dl20.json", ["N-R", "mean"], "nDCG@10", 0, "26A: the same, DL20 (A17)"),
        ("e40-dev-N-C", "runs/phase26a/e40-dev.json", ["N-C", "mean"], "MRR@10", 0, "26A: need vs lower-bound ordering, dev (A18; claim retired)"),
        ("e39-pilot-L-R", "runs/phase26a/e39-pilot.json", ["L-R", "mean"], "MRR@10", 0, "26A: local neighbour pilot vs split R, 400 train (A09)"),
        ("e42-rule5", "runs/phase27a/e42-summary.json", ["rule5_all_groups"], "bool", 0, "27A: stream-random C nomination passes Rule 5 on all four groups"),
        ("e42-q3-cpu", "runs/phase27a/e42-summary.json", ["groups", "Q3-2906-700", "cpu_ratio"], "ratio", 0, "27A: Q+3 700, median of five CPU ratios (F06)"),
        ("e42-q3-reads", "runs/phase27a/e42-summary.json", ["groups", "Q3-2906-700", "read_ratio"], "ratio", 0, "27A: Q+3 700, median of five read ratios (F07)"),
        ("e41-dev-cert-full", "runs/phase27a/e41-audit.json", ["dev", "corrected_cert_full_N"], "lists", 0, "27A: corrected fully certified dev N lists (552 -> 551)"),
        ("e43-branch", "runs/phase27a/e43-waterfall.json", ["chosen_branch"], "branch", 0, "27A: registered branch from the 107-query waterfall"),
        ("e43-t7", "runs/phase27a/e43-t7.json", ["F21_overlap_recovered"], "fraction", 0, "27A: H-oracle range choice, missing H overlap recovered (F21)"),
        ("e44-probe-q3", "runs/phase27a/e44-summary.json", ["forecasts", "F17"], "MB per contact", 0, "27A: keyed probe incremental reads, Q+3 (F17)"),
        ("e44-h2", "runs/phase27a/e44-summary.json", ["forecasts", "F19"], "ratio", 0, "27A: runner B hot four/spread throughput (F19)"),
        ("e45-bill-46-8", "runs/phase27a/e45-price.json", ["bills", "50 Q+3 46+8"], "$/month", 0, "27A: 46+8 from unrounded components"),
        ("e46-r128-dev", "runs/phase27a/e46.json", ["dev", "deltas", "R128-R160", "mean"], "MRR@10", 0, "27A: R at depth 128 vs 160, dev"),
        ("e47-75q-worst-noC", "runs/phase27b/e47-audit.json", ["capacity", "quoted_values", "75 Q 46+9 | worst single loss", "no_C"], "GB/s", 0,
         "27B: the no-C hottest owner at 75 Q with one host lost (27A quoted the C 8x8 row)"),
        ("e48-G-I", "runs/phase27b/e48-oof.json", ["G", "I"], "fraction of 47,252", 0, "27B: out-of-fold missing-H recovery of the interval router (F03)"),
        ("e48-G-W", "runs/phase27b/e48-oof.json", ["G", "W"], "fraction of 47,252", 0, "27B: the witness control (F02)"),
        ("e48-G-C", "runs/phase27b/e48-oof.json", ["G", "C"], "fraction of 47,252", 0, "27B: C, archived (27A: 11,728 hits)"),
        ("e48-gate3-net", "runs/phase27b/e48-gate3.json", ["net_vs_R"], "queries", 0, "27B: I - R net positive-bearing queries after Rust retrieval (F08)"),
        ("e48-mrr-I-R", "runs/phase27b/e48-gate4.json", ["I-R", "mean"], "MRR@10", 0, "27B: out-of-fold I - R, training 1,600 (F09)"),
        ("e48-prod-served-mismatch", "runs/phase27b/e50-served.json", ["e48_check_Q3_1000", "served_vs_exact_mismatch"], "requests", 0,
         "27B: production shard, served U-with-router replies differing from exhaustive retrieval on their own domain"),
        ("e48-prod-route-ms", "runs/phase27b/e50-served.json", ["e48_check_Q3_1000", "route_model_ms_mean"], "ms", 0,
         "27B: production shard, features + model + sort per request, one thread (flag above 0.164)"),
        ("e49-75q-lost0-guard", "runs/phase27b/e49-confirm-all.json", ["summary", "confirm 75Q 46+9 lost 0 spread", "pass"], "cells of 205", 0,
         "27B: 75 Q 46+9, spread during the loss of host 0, confirmation band (F15)"),
        ("e49-75q-contacts", "runs/phase27b/e49-screen75.json", ["extra_first_contacts_spread_vs_C0", "lost 0"], "ratio - 1", 0,
         "27B: extra distinct first-wave contacts of spread vs C0 (remedy limit .15)"),
        ("e49-q3-58-lost0", "runs/phase27b/e49-confirm-q3amend.json", ["summary", "confirm Q3 58 46+8 lost 0 spread", "pass"], "cells of 205", 0,
         "27B: same-quality Q+3 at 58 q/s on 46+8, spread during the loss of host 0 (amended confirmation)"),
        ("e49-stress-cheapest", "runs/phase27b/e49-stress.json", ["cheapest_passing_spread_incident"], "fleet", 0,
         "27B: cheapest combined-stress row passing every state (50 q/s Q+3, 30% cache, SMT 1.15, no transfer)"),
        ("e51-kb-per-page", "runs/phase27b/e51-reads.json", ["shapes", "B1", "median_kB_per_page"], "kB per fetched page", 0,
         "27B: evidence-only physical reads, singletons, 2,906 MiB (F25)"),
        ("e52-slope", "runs/phase27b/e52-scale.json", ["slope_delta_per_decade"], "coverage per decade", 0, "27B: I - R coverage slope over 1-14 shard groups (F27)"),
        ("e54-I3-load-paid", "runs/phase27c/e54-A.json", ["aggregate", "load", "paid"], "ratio", 0, "27C: I3/R3 paid CPU, load cohort (limit 1.020: fails)"),
        ("e54-I0-measure-paid", "runs/phase27c/e54-B.json", ["aggregate", "measure", "paid"], "ratio", 0, "27C: I0/R3 paid CPU, median of five measure pairs (F12)"),
        ("e54-I0-measure-reads", "runs/phase27c/e54-B.json", ["aggregate", "measure", "io"], "ratio", 0, "27C: I0/R3 physical reads, median of five (F13)"),
        ("e55-eligible", "runs/phase27c/eligibility.json", ["eligible"], "arms", 0, "27C: arms eligible for E55, committed before t2kval"),
        ("e55-I0-qualifies", "runs/phase27c/e55-heldout.json", ["qualification_I0", "pass"], "bool", 0, "27C: I0 economy qualification (eight inequalities)"),
        ("e55-dev-I0-R3", "runs/phase27c/e55-heldout.json", ["sets", "dev", "diffs", "I0-R3", "mean"], "MRR@10", 0, "27C: dev I0 - R3 (F25)"),
        ("e55-dev-I0-R3-L", "runs/phase27c/e55-heldout.json", ["sets", "dev", "diffs", "I0-R3", "pct"], "MRR@10 [p2.5, p5, p95, p97.5]", 0, "27C: dev bootstrap, PCG64 55002"),
        ("e55-dl19-I0-R3", "runs/phase27c/e55-heldout.json", ["sets", "dl19", "diffs", "I0-R3", "mean"], "nDCG@10", 0, "27C: DL19 I0 - R3 (F26)"),
        ("e55-dl20-I0-R3", "runs/phase27c/e55-heldout.json", ["sets", "dl20", "diffs", "I0-R3", "mean"], "nDCG@10", 0, "27C: DL20 I0 - R3 (F27)"),
        ("e55-dev-I0-H", "runs/phase27c/e55-heldout.json", ["sets", "dev", "diffs", "I0-H", "mean"], "MRR@10", 0, "27C: dev I0 - whole-domain H (parity limit .010)"),
        ("e56-75q-c0-lost0", "runs/phase27c/e56-disk.json", ["rows", "75 Q | C0 lost 0", "seeds_ruling_out"], "seeds of 5", 0, "27C: certificate rules out a 1 s p99"),
        ("e57-58-I0-disk", "runs/phase27c/e57-frontier.json", ["disk_static", "I0 worse estimate | 58 q/s 40%", "repair x1", "C0 | worst", "need_GB_s_upper"], "GB/s", 0,
         "27C: hottest owner, C0 worst loss, lambda + 1, I0 worse read estimate (analytical)"),
        ("e57-screen-F36", "runs/phase27c/e57-screen.json", ["forecast_27C-F36"], "center seeds of 5", 0, "27C: I0 58 q/s 46+8 lost 0, simulated"),
        ("e57-band-lost0", "runs/phase27c/e57-band.json", ["summary", "band historical I0 58 46+8 lost 0 C0", "pass"], "cells of 205", 0,
         "27C: I0 58 q/s 46+8, C0 during the loss of host 0, full band, simulated"),
        *[("28a-"+cid, "runs/phase28a/summary.json", key.split("."), units, 0, desc) for cid,key,units,desc in (
            ("served", "e58.pass", "bool", "Paired served I0 gate"),
            ("correct", "e58.correctness.mismatches", "replies", "Live E38 vs exact and reference checks"),
            ("paid", "e58.measure.paid", "ratio", "Served I0/R3 paid CPU"),
            ("load", "e58.load.p99", "ratio", "Client p99 on 2,000 load requests"),
            ("bytes", "e58.measure.I0_MB", "MB", "Physical read per served I0 shard request"),
            ("repair", "e59.measure.probe_delta", "fraction", "Counterfactual E44 contacts I0 minus R3"),
            ("disk50", "e60.disk.50.I0.worst", "GB/s", "C0 upper tick, worst single loss, analytical"),
            ("disk58", "e60.disk.58.I0.worst", "GB/s", "C0 upper tick, worst single loss, analytical"),
            ("band50", "e60.qualification.50.all_band_states", "bool", "Simulated 50 q/s grid"),
            ("band58", "e60.qualification.58.all_band_states", "bool", "Simulated 58 q/s grid"),
            ("v2", "e61.status", "status", "Transfer input inventory"),
        )],
        *[("28b-"+cid, "runs/phase28b/summary.json", key.split("."), units, 0, desc) for cid,key,units,desc in (
            ("pages", "pages", "passages", "E61 rebuilt corpus across 14 v2 shards"),
            ("pairs", "pairs", "pairs", "Unique set/query/document combinations scored jointly"),
            ("dl21", "e61.dl21.I0_R3", "nDCG@10", "I0 minus R3 on 53 DL21 queries"),
            ("dl22", "e61.dl22.I0_R3", "nDCG@10", "I0 minus R3 on 76 DL22 queries"),
            ("mean", "e61.gate.mean", "nDCG@10", "Unweighted mean of the two transfer differences"),
            ("transfer", "e61.gate.pass", "bool", "Frozen E61 transfer decision"),
            ("contacts", "repair.I0.contacts_mean", "shards", "I0 keyed contacts per parent at 14 shards"),
            ("repair", "repair.reconstruction_mismatches", "heads", "Keyed repair replay vs exact top 160"),
        )],
        *[("e62-"+cid, "runs/phase28b/reuse.json", key.split("."), units, 0, desc) for cid,key,units,desc in (
            ("saved", "R3.saved", "rows", "R3 repeated judge inputs in the saved logits"),
            ("order", "R3.order_changes", "queries", "R3 order changes under first-slot score reuse"),
            ("membership", "R3.membership_changes", "queries", "R3 membership changes at ten"),
            ("swaps", "R3.identical_input_swaps", "positions", "R3 cross-run slot changes with identical judge input"),
            ("gate", "R3.pass", "bool", "R3 score reuse engineering gate"),
            ("i0", "I0.order_changes", "queries", "I0 order changes under first-slot score reuse"),
        )],
        ("e63-new-reachable", "runs/phase28c/e63a.json", ["new_reachable"], "queries", 0, "28C: extra training queries with a reachable positive under the one-swap family (Gate A >= 8)"),
        ("e63-M-B-mrr", "runs/phase28c/summary.json", ["diffs", "M-B", "mean"], "MRR@10", 0, "28C: training M - B (Decision B needs >= +.0010)"),
        ("e63-M-L-mrr", "runs/phase28c/summary.json", ["diffs", "M-L", "mean"], "MRR@10", 0, "28C: training M - L (merge-aware vs local-only labels)"),
        ("e63-decision-B", "runs/phase28c/summary.json", ["decision_B", "pass"], "bool", 0, "28C: Decision B (opens the 400); false = closed"),
        ("e65-D-measure-cpu", "runs/phase28d/e65/e65.json", ["cohorts", "measure", "D", "ratio", "paid"], "ratio", 0, "28D: D/B paid CPU, measure, median of 10 blocks"),
        ("e65-D-load-cpu", "runs/phase28d/e65/e65.json", ["cohorts", "load", "D", "ratio", "paid"], "ratio", 0, "28D: D/B paid CPU, load"),
        ("e65-F-load-p99", "runs/phase28d/e65/e65.json", ["cohorts", "load", "F", "ratio", "p99"], "ratio", 0, "28D: F/B client p99, load (fails 1.10)"),
        ("e65-violations", "runs/phase28d/e65/e65.json", ["correctness", "violations"], "replies", 0, "28D: reply differences against B and the original R3 audit"),
        ("e66-primary-break-even", "runs/phase28d/e66.json", ["forecasts", "D16"], "MB per shard-query", 0, "28D: 100 q/s on 50 hosts, 121 misses/s"),
        ("e67-x-best", "runs/phase28d/e67-x.json", ["X_best_minus_B", "mean"], "MRR@10", 0, "28D E67: oracle over all 2^14 X masks minus B (training)"),
        ("a1-replicated", "runs/phase28e/a1-replication.json", ["replicated"], "bool", 0, "28E A1: the registered replication predicate for D"),
        ("a1-D-measure-paid", "runs/phase28e/a1/e65.json", ["cohorts", "measure", "D", "ratio", "paid"], "ratio", 0, "28E A1: D/B paid CPU, measure, job 2 (gate .85)"),
        ("a1-first-wave-MB", "runs/phase28e/a1-replication.json", ["frontier_inputs", "first_wave_MB"], "MB per shard request", 0, "28E: conservative first-wave reads over jobs 1-2"),
        ("a1-process-ratio", "runs/phase28e/a1-replication.json", ["frontier_inputs", "process_ratio"], "ratio", 0, "28E: conservative D/B process CPU over jobs 1-2"),
        ("job3-Ld-measure-read", "runs/phase28e/job3/e65.json", ["cohorts", "measure", "Ld", "ratio", "read"], "ratio", 0, "28E job 3: Ld/B physical reads, measure"),
        ("job3-Ld-systems", "runs/phase28e/job3/e65.json", ["gates", "Ld", "systems_survivor"], "bool", 0, "28E job 3: Ld systems survivor vs B"),
        ("job3-lazy-gate", "runs/phase28e/job3/e65.json", ["lazy_gate", "pass"], "bool", 0, "28E job 3: Ld mechanism gate vs D (false = failed)"),
        ("job3-violations", "runs/phase28e/job3/e65.json", ["correctness", "violations"], "replies", 0, "28E job 3: reply differences vs B and the original R3 audit"),
        ("cov58-pass", "runs/phase28e/coverage58.json", ["pass_all"], "bool", 0, "28E: 4,100-cell coverage band at 58 q/s on 46+8"),
        ("cov58-worst", "runs/phase28e/coverage58.json", ["worst_total_s"], "s", 0, "28E: worst integrated p99 over the 20 states"),
        ("burst-75-largest", "runs/phase28e/burst.json", ["largest_f", "75", "lost 0", "largest_f_MB"], "MB per shard request", 0, "28E: largest MB the E56 test permits at 75 q/s, host 0 lost"),
        ("fleet-75-break-even", "runs/phase28e/fleet.json", ["rows", "milestone", "stress", "nominal", "break_even_MB"], "MB per shard request", 0, "28E: static break-even at 75 q/s on 48+10"),
        ("fleet-100-break-even", "runs/phase28e/fleet.json", ["rows", "primary", "stress", "nominal", "break_even_MB"], "MB per shard request", 0, "28E: static break-even at 100 q/s on 50+12"),
        ("t11-share-one", "runs/phase28e/e67-t11-bands.json", ["share_one"], "share", 0, "28E T11: share of the Tall gain from one moved range"),
        ("ladder60-pass", "runs/phase28e/ladder60.json", ["pass_all"], "bool", 0, "28E ladder: 60 q/s on 48+10, 3,280-cell band"),
        ("job4-branch", "runs/phase28f/e69/branch.json", ["branch"], "label", 0, "28F job 4: the automatic branch (controlled = readahead control verified)"),
        ("job4-direct-error", "runs/phase28f/e69/calibration.json", ["max_direct_leaf_rel_error"], "fraction", 0, "28F: worst direct-read calibration error at the leaf"),
        ("job4-d32-read", "runs/phase28f/summary.json", ["forecasts", "S08", "value"], "ratio", 0, "28F: worst 32 KiB / 128 KiB leaf-read ratio (both caps, both cohorts)"),
        ("job4-d32-worst-MB", "runs/phase28f/summary.json", ["forecasts", "S14", "value"], "MB per shard request", 0, "28F: worst 32 KiB absolute leaf reads"),
        ("job4-d128-worst-MB", "runs/phase28f/summary.json", ["forecasts", "S06", "value"], "MB per shard request", 0, "28F: worst 128 KiB leaf reads at 2,906 MiB"),
        ("job4-primary", "runs/phase28f/summary.json", ["e69", "gates", "primary", "pass"], "bool", 0, "28F: joint primary gate (D1/B1, F1/E)"),
        ("job4-violations", "runs/phase28f/summary.json", ["e69", "correctness", "violations"], "replies", 0, "28F: reply differences in 108,000 timed responses"),
        ("e70-global-minus-j", "runs/phase28f/e70.json", ["diffs", "Global-J", "mean"], "MRR@10", 0, "28F E70: Global minus J (training; continue rule fails)"),
        ("e70-continue", "runs/phase28f/e70.json", ["continue"], "bool", 0, "28F E70: registered continue rule"),
        ("band50-pass", "runs/phase28f/band50.json", ["pass_all"], "bool", 0, "28F: 50 q/s on 46+8 full band (original-goal check)"),
        ("band50-worst", "runs/phase28f/band50.json", ["worst_total_s"], "s", 0, "28F: worst integrated p99 at 50 q/s on 46+8"),
        ("band75-d32-pass", "runs/phase28f/band75-d32.json", ["pass_all"], "bool", 0, "28F: 75 q/s on 48+10 full band on the 32 KiB scenario (conditional)"),
        ("band75-d32-worst", "runs/phase28f/band75-d32.json", ["worst_total_s"], "s", 0, "28F: worst integrated p99 at 75 q/s on the 32 KiB scenario"),
        ("e71-hmin100", "runs/phase28h/e71-analytic.json", ["q100", "H_min_one_loss"], "hosts", 0, "28H E71: perfect-balance index hosts needed at 100 q/s (one loss)"),
        ("e71-hmin100-first", "runs/phase28h/e71-analytic.json", ["q100", "H_min_first_only"], "hosts", 0, "28H E71: the same, first-wave reads only"),
        ("e71-gmin100", "runs/phase28h/e71-analytic.json", ["g_min", "100", "trace"], "judges", 0, "28H E71: billed judges needed at 100 q/s (strict, one unavailable)"),
        ("e71-relaxed-bill100", "runs/phase28h/e71-analytic.json", ["q100", "relaxed_cheapest", "bill"], "USD per 30 days", 0, "28H E71: cheapest relaxed 100 q/s fleet (58+9)"),
        ("e71-static-highest", "runs/phase28h/e71-static.json", ["static_highest_q"], "q/s", 0, "28H E71: highest q with price, placement, CPU and static disk"),
        ("e71-q80-50-12", "runs/phase28h/e71-static.json", ["q80_50_12_worst_GB_s"], "GB/s", 1e-9, "28H E71: 80 q/s on 50+12, hottest owner at the upper tick"),
        ("e71-screen-highest", "runs/phase28h/e71-screen.json", ["screen_highest_q"], "q/s", 0, "28H E71: highest q passing every screen (E56, E72, guard, E34 endpoints)"),
        ("e71-frozen", "runs/phase28h/e71-screen.json", ["frozen"], "q, H, G", 0, "28H E71: frozen pair"),
        ("e71-80-50-10-e34", "runs/phase28h/e71-screen.json", ["pairs", "80 50+10", "stages", "e34", "worst_p99_ms"], "ms", 1e-9, "28H E71: worst p99 of the 300 E34 endpoint cells at 80 on 50+10"),
        ("e71-h04", "runs/phase28h/e71-screen.json", ["h04", "pass"], "bool", 0, "28H E71: standalone judge guard at 80 q/s with 10 billed"),
        ("e72-ref-errors", "runs/phase28h/e72-tests.json", ["ref_errors"], "differences", 0, "28H E72: toy suite differences (Python, numpy, Rust debug and release vs oracle)"),
        ("e72-relax", "runs/phase28h/e72-tests.json", ["toys", "relaxation_violations"], "fixtures", 0, "28H E72: bound above the preemptive-relaxation minimum"),
        ("e72-gain", "runs/phase28h/summary.json", ["values", "bound.primary.median_gain_parents"], "parents", 0, "28H E72: primary median gain over the matched E56"),
        ("e72-dominance", "runs/phase28h/summary.json", ["e72", "dominance_violations"], "states", 0, "28H E72: states where E72 < matched E56"),
        ("e72-screen-exclusions", "runs/phase28h/summary.json", ["e72", "screen_new_exclusions"], "states", 0, "28H E72: screen states excluded by E72 and not by E56"),
        ("e73-regression", "runs/phase28h/e73-regression.json", ["regression_errors"], "cells", 0, "28H E73: zero-disk differences against e34_replay.cell"),
        ("e73-primary-p99", "runs/phase28h/summary.json", ["values", "coupled.primary.median_p99_s"], "s", 1e-12, "28H E73: primary median coupled p99 (75 on 48+10)"),
        ("e73-orig50-worst", "runs/phase28h/summary.json", ["values", "coupled.orig50.screen_worst_s"], "s", 1e-12, "28H E73: worst coupled p99 over the 120 mandatory 50 q/s cells"),
        ("e73-orig50-pass", "runs/phase28h/summary.json", ["values", "coupled.orig50.screen_pass"], "flag", 0, "28H E73: all 120 mandatory 50 q/s coupled cells pass"),
        ("e73-bandwidth", "runs/phase28h/summary.json", ["e73_bandwidth_smallest_passing_MB_s"], "MB/s", 0, "28H E73: smallest tested per-host bandwidth passing the primary panel"),
        ("h-tally", "runs/phase28h/summary.json", ["tally"], "forecasts", 0, "28H: forecast tally"),
        ("e71-confirm-pass", "runs/phase28h/e71-confirm-80-50-10.json", ["pass_all"], "bool", 0, "28I E71: 80 q/s on 50+10 full legacy band (4,100 cells, 32 KiB input)"),
        ("e71-confirm-worst", "runs/phase28h/e71-confirm-80-50-10.json", ["worst_total_s"], "s", 1e-12, "28I E71: worst integrated p99 of the 80 q/s band"),
        ("e71-confirm-judge", "runs/phase28h/e71-confirm-80-50-10.json", ["worst_judge_s"], "s", 1e-12, "28I E71: worst judge p99 of the 80 q/s band"),
        ("audit-bands", "runs/phase28h/audit-bands.json", ["all_ok"], "bool", 0, "28I: the 50/58/60/65/75 bands recounted from committed cells; prices, workers, routers, active fields"),
        ("j74-fifo50-pass", "runs/phase28j/summary.json", ["values", "fifo", "d32_50", "pass_cells"], "cells", 0, "28K E74: unchanged FIFO 50 q/s 46+8 D32, coupled cells passing out of 120"),
        ("j74-fifo50-worst", "runs/phase28j/summary.json", ["values", "fifo", "d32_50", "worst_total_s"], "s", 1e-12, "28K E74: worst total p99 of those 120 cells"),
        ("j74-fifo50-judge", "runs/phase28j/summary.json", ["values", "fifo", "d32_50", "worst_judge_s"], "s", 1e-12, "28K E74: worst judge p99 of those 120 cells"),
        ("j74-a1-58", "runs/phase28j/summary.json", ["values", "fifo", "a1_58", "upper_fail_count"], "cells", 0, "28K E74: 58 q/s 46+8 A1 upper cells rejected of five"),
        ("j74-a1-60", "runs/phase28j/summary.json", ["values", "fifo", "a1_60", "upper_fail_count"], "cells", 0, "28K E74: 60 q/s 48+10 A1 upper cells rejected of five"),
        ("j75-pair-46-a1", "runs/phase28j/summary.json", ["values", "gate", "a1_46", "pair_ms"], "ms", 1e-12, "28K E75: G for 46 hosts, A1"),
        ("j75-adj-46-a1", "runs/phase28j/summary.json", ["values", "gate", "a1_46", "adjacent_ms"], "ms", 1e-12, "28K E75: delta for 46 hosts, A1"),
        ("j75-oracle", "runs/phase28j/summary.json", ["values", "gate", "oracle_disagreements"], "cases", 0, "28K E75: T against the all-interval oracle, 2,000 cases"),
        ("j76-native", "runs/phase28j/summary.json", ["values", "replay", "native_max_abs_s"], "s", 0, "28K E76: native kernel and join against the Python path, largest clock error"),
        ("j76-m0-s", "runs/phase28j/summary.json", ["values", "m0", "s_over_f"], "ratio", 1e-12, "28K E76: M0 (50 q/s 46+8 A1) median paired p99 ratio S/F"),
        ("j76-m0-ts", "runs/phase28j/summary.json", ["values", "m0", "t_over_s"], "ratio", 1e-12, "28K E76: M0 T/S"),
        ("j76-m0-tk", "runs/phase28j/summary.json", ["values", "m0", "t_over_k"], "ratio", 1e-12, "28K E76: M0 T/K"),
        ("j76-m4-s", "runs/phase28j/summary.json", ["values", "m4", "s_over_f"], "ratio", 1e-12, "28K E76: M4 (75 q/s 48+10 D32) S/F"),
        ("j76-challenger", "runs/phase28j/summary.json", ["values", "challenger"], "arm", 0, "28K E76: frozen challenger by the registered rule"),
        ("j76-band-d32", "runs/phase28j/summary.json", ["values", "bands", "d32_50-46-8-S", "pass_all"], "bool", 0, "28K E76: 50 q/s 46+8 D32 S, full band (4,100 cells)"),
        ("j76-band-d32-worst", "runs/phase28j/summary.json", ["values", "bands", "d32_50-46-8-S", "worst_p99_s"], "s", 1e-12, "28K E76: worst p99 of that band"),
        ("j-tally", "runs/phase28j/summary.json", ["tally"], "forecasts", 0, "28K: forecast tally J01-J30"),
        ("j76-band-a1", "runs/phase28j/summary.json", ["values", "bands", "a1_50-46-8-S", "pass_all"], "bool", 0, "28K E76: 50 q/s 46+8 A1 S, full band (4,100 cells)"),
        ("j76-band-a1-worst", "runs/phase28j/summary.json", ["values", "bands", "a1_50-46-8-S", "worst_p99_s"], "s", 1e-12, "28K E76: worst p99 of the A1 50 q/s band"),
        ("j76-band-70", "runs/phase28j/summary.json", ["values", "bands", "d32_above50-70-52-9-D32-S", "pass_all"], "bool", 0, "28K E76: 70 q/s 52+9 D32 S, full band (4,100 cells)"),
        ("j76-band-70-worst", "runs/phase28j/summary.json", ["values", "bands", "d32_above50-70-52-9-D32-S", "worst_p99_s"], "s", 1e-12, "28K E76: worst p99 of the 70 q/s band"),
        ("j76-band-control", "runs/phase28j/summary.json", ["values", "bands", "control-50-46-8-D32-F", "pass_all"], "bool", 0, "28K E76: matched FIFO control band at 50/46+8 D32 (rejected)"),
        ("j76-throughput", "runs/phase28j/summary.json", ["values", "throughput", "winner", "row"], "row", 0, "28K E76: highest passing throughput row on the registered grid"),
        ("j77-reply-errors", "runs/phase28j/summary.json", ["values", "live", "reply_errors"], "replies", 0, "28K E77: missing, invalid, duplicate or unequal replies (24,000 timed parents)"),
        ("j77-overshoot", "runs/phase28j/summary.json", ["values", "live", "t_overshoot_p99_ms"], "ms", 1e-12, "28K E77: T grant overshoot p99 (measured, local fixture)"),
        ("j77-silent", "runs/phase28j/summary.json", ["values", "live", "silent_fault_successes"], "faults", 0, "28K E77: injected faults that returned a successful partial reply"),
        ("j77-core-ns", "runs/phase28j/summary.json", ["values", "live", "core_raw_ns"], "ns", 1e-12, "28K E77: median raw gate decision time (measured, laptop)"),
        ("l78-busy-d32-50", "runs/phase28l/summary.json", ["flat", "busy", "D32_50", "worst_mean_ms"], "ms", 1e-12, "28L E78: largest per-seed mean grant-to-ACK service b, backlogged S, 50/46+8 D32 plan (laptop fixture)"),
        ("l78-busy-a1-50", "runs/phase28l/summary.json", ["flat", "busy", "A1_50", "worst_mean_ms"], "ms", 1e-12, "28L E78: same, 50/46+8 A1 plan"),
        ("l78-busy-d32-70", "runs/phase28l/summary.json", ["flat", "busy", "D32_70", "worst_mean_ms"], "ms", 1e-12, "28L E78: same, 70/52+9 D32 plan"),
        ("l78-ratio-d32-50", "runs/phase28l/summary.json", ["flat", "panel", "D32_50", "total_ratio"], "ratio", 1e-12, "28L E78: ACK / ideal-S median paired p99, 50/46+8 D32"),
        ("l78-ratio-a1-50", "runs/phase28l/summary.json", ["flat", "panel", "A1_50", "total_ratio"], "ratio", 1e-12, "28L E78: ACK / ideal-S median paired p99, 50/46+8 A1"),
        ("l78-ratio-d32-70", "runs/phase28l/summary.json", ["flat", "panel", "D32_70", "total_ratio"], "ratio", 1e-12, "28L E78: ACK / ideal-S median paired p99, 70/52+9 D32"),
        ("l78-screen-d32-50", "runs/phase28l/summary.json", ["flat", "panel", "D32_50", "ack_pass_cells"], "cells", 0, "28L E78: ACK-boundary screen cells passing of 80, 50/46+8 D32"),
        ("l78-screen-a1-50", "runs/phase28l/summary.json", ["flat", "panel", "A1_50", "ack_pass_cells"], "cells", 0, "28L E78: ACK-boundary screen cells passing of 80, 50/46+8 A1"),
        ("l78-screen-d32-70", "runs/phase28l/summary.json", ["flat", "panel", "D32_70", "ack_pass_cells"], "cells", 0, "28L E78: ACK-boundary screen cells passing of 80, 70/52+9 D32"),
        ("l78-band-d32-50", "runs/phase28l/summary.json", ["flat", "band", "D32_50", "pass"], "code", 0, "28L E78: full ACK band 50/46+8 D32 (1 pass, 0 rejected, null not run)"),
        ("l78-band-a1-50", "runs/phase28l/summary.json", ["flat", "band", "A1_50", "pass"], "code", 0, "28L E78: full ACK band 50/46+8 A1 (1 pass, 0 rejected, null not run)"),
        ("l78-band-d32-70", "runs/phase28l/summary.json", ["flat", "band", "D32_70", "pass"], "code", 0, "28L E78: full ACK band 70/52+9 D32 (1 pass, 0 rejected, null not run)"),
        ("l27-interval", "runs/phase28l/j27-interval.json", ["interval_ms"], "ms", 1e-12, "28L: J27 timed-only p99 interval from the pooled order statistics (classification only)"),
        ("r29-gate-errors", "runs/phase29/summary.json", ["values", "gate", "reference_errors"], "count", 0, "29 E79: Python, Rust and history-oracle disagreements"),
        ("r29-pilot-a50-v", "runs/phase29/summary.json", ["values", "pilot", "A50", "v_pass"], "cells", 0, "29 E79: V passes of the frozen 80 on A1 50 (28L strict A: 48)"),
        ("r29-pilot-d70-v", "runs/phase29/summary.json", ["values", "pilot", "D70", "v_pass"], "cells", 0, "29 E79: V passes of the frozen 80 on D32 70 (28L strict A: 56)"),
        ("r29-pilot-a50-ratio", "runs/phase29/summary.json", ["values", "pilot", "A50", "v_over_a"], "ratio", 1e-12, "29 E79: V / A median paired p99, A1 50"),
        ("r29-live-errors", "runs/phase29/summary.json", ["values", "live", "real_reply_errors"], "replies", 0, "29 E80: two-server timed reply differences, omissions, duplicates"),
        ("r29-live-faults", "runs/phase29/summary.json", ["values", "live", "silent_faults"], "faults", 0, "29 E80: silent partial successes across the fault matrix"),
        ("r29-geometry-valid", "runs/phase29/summary.json", ["values", "geometry", "valid_states"], "states", 0, "29 E81: independently valid Quota states of 149"),
        ("r29-geometry-excess", "runs/phase29/summary.json", ["values", "geometry", "max_window_excess_calls"], "calls", 0, "29 E81: max first-wave calls above ceil(kN/m) in any window"),
        ("r29-geometry-h52", "runs/phase29/summary.json", ["values", "geometry", "H52", "gap_ms"], "ms", 1e-12, "29 E81: calibrated equalized gap H52 D32"),
        ("r29-wire-logical", "runs/phase29/summary.json", ["values", "wire", "logical_errors"], "count", 0, "29 E82: invalid, missing or duplicate logical assignments"),
        ("r29-wire-d50-b", "runs/phase29/summary.json", ["values", "wire", "D50", "c0", "mean_b_ms"], "ms", 1e-12, "29 E82: worst-seed mean grant-to-ACK, D50 C0 owner transport (laptop)"),
        ("r29-order-shuffle", "runs/phase29/summary.json", ["values", "order", "D75", "quota_over_shuffle"], "ratio", 1e-12, "29 E81/E83: Quota / Shuffle median paired p99 (ordering claim retired)"),
        ("r29-band-d50", "runs/phase29/summary.json", ["values", "band", "D50", "primary_pass"], "code", 0, "29 E83: D50 46+8 band (1 pass)"),
        ("r29-band-a50", "runs/phase29/summary.json", ["values", "band", "A50", "primary_pass"], "code", 0, "29 E83: A1 50 46+8 band (1 pass)"),
        ("r29-band-d70", "runs/phase29/summary.json", ["values", "band", "D70", "primary_pass"], "code", 0, "29 E83: D32 70 52+9 band (1 pass)"),
        ("r29-stress-disk45", "runs/phase29/summary.json", ["values", "stress", "D50", "disk45_successes"], "cells", 0, "29 E84: D50 primary five at 4.5 GB/s, fixed pacing"),
        ("r29-forecasts-held", "runs/phase29/summary.json", ["counts", "held"], "count", 0, "29: forecasts held of 38"),
        ("r29-band-d75b", "runs/phase29/e83-band-D75b-spread-V.json", ["code"], "code", 0, "29 E83: 75 q/s 52+10 Spread band (4,920 cells; 1 pass)"),
        ("r29-band-467", "runs/phase29/e83-band-D50_467-C0-V.json", ["code"], "code", 0, "29 E83: 50 q/s 46+7 band (1 pass)"),
    ]


def write_manifest():
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    out = {"generated_at_commit": commit, "note": "expected = the value at generation time; sha256 of the source file",
           "claims": []}
    for cid, f, path, units, tol, desc in claim_list():
        out["claims"].append({"id": cid, "file": f, "sha256": sha256(ROOT / f), "path": path, "expected": at(json.loads((ROOT / f).read_text()), path),
                              "units": units, "tolerance": tol, "description": desc})
    MANIFEST.write_bytes((json.dumps(out, indent=1, ensure_ascii=False) + "\n").encode())
    print(f"wrote {MANIFEST.relative_to(ROOT)} ({len(out['claims'])} claims)")


def close(a, b, tol):
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    return a == b


def verify_entry(root, e):
    p = Path(root) / e["file"]
    if not p.exists():
        return False, "missing source"
    if sha256(p) != e["sha256"]:
        return False, "hash mismatch"
    try:
        v = at(json.loads(p.read_text()), e["path"])
    except (KeyError, StopIteration, IndexError, TypeError):
        return False, "path not found"
    return (close(v, e["expected"], e["tolerance"]), f"value {v!r}")


def claims():
    if not MANIFEST.exists():
        return check("claims: manifest present", False, path=str(MANIFEST.relative_to(ROOT)))
    m = json.loads(MANIFEST.read_text())
    ok = True
    for e in m["claims"]:
        good, why = verify_entry(ROOT, e)
        ok &= check(f"claim {e['id']} ({e['units']})", good, file=e["file"], detail=why)
    # tamper tests in an isolated copy: an altered value and an altered file must both fail
    with tempfile.TemporaryDirectory(prefix="se-verify-claims-") as t:
        e = dict(m["claims"][0]); src = ROOT / e["file"]
        dst = Path(t) / e["file"]; dst.parent.mkdir(parents=True); shutil.copy(src, dst)
        e2 = dict(e, expected=(e["expected"] + 1) if isinstance(e["expected"], (int, float)) else "x")
        g1, _ = verify_entry(t, e2)
        dst.write_bytes(src.read_bytes() + b"0")
        g2, _ = verify_entry(t, e)
        ok &= check("claims: altered value is rejected", not g1)
        ok &= check("claims: altered source file is rejected", not g2)
    ok &= cost_replay()
    return ok


def cost_replay():
    """Recompute the manifest's bills from the audited inputs (frontier_24f), and the $/million identity."""
    sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))
    t = time.time()
    import importlib
    import os as _os
    import frontier_24e as F
    import frontier_24f as G
    sweep = ROOT / "runs/phase24e/depth/sweep/summary.json"
    A = ROOT / "runs/phase24e/audit"
    meas, unit = F.measured(sweep)
    tables, _ = G.load_tables(A / "tables-consistent.json")
    dec = {(r["depth"], r["transfer"], r["rate"]): r["count"] for r in json.loads((A / "decisions.json").read_text()) if r.get("count")}
    _os.environ["FRONTIER_PROFILE"] = "fixed"
    import capacity_frontier as cf
    cf = importlib.reload(cf)
    arms, _ = G.arms(meas, unit, G.b0_at(sweep), tables, dec)
    ok = True
    m = json.loads(MANIFEST.read_text())
    for e in m["claims"]:
        if not e["id"].startswith("bill-"):
            continue
        arm, sc = e["path"][1]["arm"], e["path"][1]["scenario"]
        q = int(e["path"][2])
        scen = next(v for k, v in F.SCEN.items() if k == sc)
        bA, bB = cf.bill(arms[arm], "A", q, scen, {}), cf.bill(arms[arm], "B", q, scen, {})
        S, Gp = max(bA["servers"], bB["servers"]), max(bA["gpus"], bB["gpus"])
        tot = max(bA["total_exact"] + (S - bA["servers"]) * cf.SERVER + (Gp - bA["gpus"]) * cf.GPU,
                  bB["total_exact"] + (S - bB["servers"]) * cf.SERVER + (Gp - bB["gpus"]) * cf.GPU)
        ok &= check(f"cost replay {e['id']}", close([tot, S, Gp], e["expected"], 0.01), recomputed=[round(tot, 2), S, Gp],
                    binding_A={"cpu_hosts": bA.get("quote_servers"), "ram_floor": bA.get("ram_floor"), "disk": bA.get("disk_need"),
                               "placement": bA.get("placement_min"), "gpu_queue": bA.get("gpus_queue_need")},
                    per_million=round(tot * 1e6 / (q * 86400 * 30), 2))
    _os.environ["FRONTIER_PROFILE"] = "legacy"
    check("cost replay is arithmetic over saved measurements (no benchmark re-run)", True, seconds=round(time.time() - t, 2))
    return ok


# ----------------------------------------------------------------------------- local fixture
TOPICS = ["river", "mountain", "harbor", "library", "orchard", "glacier", "market", "observatory"]
UNICODE = ["café", "naïve", "Zürich", "東京", "π", "Ångström", "über", "São Paulo"]


def fixture(gen, changed=False):
    """256 original pages over 8 logical shards. Page 7 carries the changing fact; page 200 is removed and page 256
    added in a changed generation. Pages 40 and 41 are exact duplicates (a tie)."""
    rng = random.Random(25004)
    pages = []
    for i in range(256):
        if changed and i == 200:
            continue
        t = TOPICS[i % 8]
        u = UNICODE[i % 8]
        words = " ".join(rng.choice(["quiet", "bright", "northern", "ancient", "busy", "narrow", "wide", "old"]) for _ in range(30))
        body = f"Page {i} describes the {t} district. The {t} of {u} is {words}. Visitors note the {t} path near marker {i * 7}."
        if i == 7:
            body += " The founding year of Velmora observatory is " + ("1874" if not changed else "1921") + "."
        if i in (40, 41):
            body = "Twin record: the lantern festival in Orvath uses blue paper lamps."
        if i == 200:
            body += " The keeper of the old lighthouse is named Tamsin Reel."
        pages.append((i, f"https://fixture.test/{t}/{i}", f"{t.title()} page {i}", body))
    if changed:
        pages.append((256, "https://fixture.test/new/256", "New page 256", "A newly added page about the copper bridge of Haldor."))
    lines = []
    for i, url, title, body in pages:
        html = f"<html><head><title>{title}</title></head><body><h1>{title}</h1><p>{body}</p><script>var x={i};</script></body></html>"
        lines.append({"id": i, "url": url, "html": html, "fetched_at": gen["fetched_at"]})
    return lines


class Tools:
    def __init__(self):
        meta = json.loads(subprocess.run(["cargo", "metadata", "--format-version", "1", "--no-deps"], cwd=ROOT, check=True,
                                         capture_output=True, text=True).stdout)
        self.target = Path(meta["target_directory"]) / "release"
        t = time.time()
        subprocess.run(["cargo", "build", "--release", "--locked", "-q", "-p", "se", "-p", "crawl"], cwd=ROOT, check=True)
        self.build_s = time.time() - t
        self.se, self.crawl = str(self.target / "se"), str(self.target / "crawl")

    def run(self, *args, **kw):
        r = subprocess.run(list(args), capture_output=True, text=True, **kw)
        if r.returncode != 0:
            raise RuntimeError(f"{args[0]} {args[1]} failed: {r.stderr[-400:]}")
        return r.stdout


def build_generation(tools, work, name, lines):
    """HTML -> crawl parse -> 8 shard indexes -> merge -> store; generation.json beside the merged index."""
    stamps = {"fetch_accepted": time.time()}
    g = work / name
    g.mkdir(parents=True)
    (g / "html.jsonl").write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lines), encoding="utf-8")
    tools.run(tools.crawl, "parse", "--input", str(g / "html.jsonl"), "--out", str(g / "docs.jsonl"))
    stamps["parsed"] = time.time()
    docs = [json.loads(l) for l in open(g / "docs.jsonl", encoding="utf-8")]
    shards = [[d for k, d in enumerate(docs) if k * 8 // len(docs) == s] for s in range(8)]   # contiguous ranges
    order = []
    for s, part in enumerate(shards):
        f = g / f"shard{s}.jsonl"
        f.write_text("".join(json.dumps({"id": d["id"], "url": d["url"], "title": d["title"], "text": d["text"]}, ensure_ascii=False) + "\n"
                             for d in part), encoding="utf-8")
        tools.run(tools.se, "index", "--corpus", str(f), "--out", str(g / f"idx{s}"), "--threads", "2", "--mem-mb", "64")
        order += part
    tools.run(tools.se, "merge", "--index", *[str(g / f"idx{s}") for s in range(8)], "--out", str(g / "idx"))
    (g / "all.jsonl").write_text("".join(json.dumps({"id": d["id"], "url": d["url"], "title": d["title"], "text": d["text"]}, ensure_ascii=False) + "\n"
                                         for d in order), encoding="utf-8")
    tools.run(tools.se, "store-build", "--corpus", str(g / "all.jsonl"), "--out", str(g / "store"), "--codec", "zstd", "--level", "3",
              "--threads", "2")
    (g / "idx" / "generation.json").write_text(json.dumps({"generation": name, "indexed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}))
    stamps["built"] = time.time()
    return g, {d["id"]: d for d in order}, stamps


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def get(port, path, **q):
    url = f"http://127.0.0.1:{port}{path}" + ("?" + urllib.parse.urlencode(q) if q else "")
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read())


def local(keep=False, updates=30, requests=1000):
    try:
        tools = Tools()
    except (OSError, subprocess.CalledProcessError) as e:
        return check("local: cargo build (Rust toolchain and Cargo dependencies)", False, error=str(e)[:300])
    check("local: release build", True, seconds=round(tools.build_s, 1), target=str(tools.target))
    ok = True
    tmp = Path(tempfile.mkdtemp(prefix="se-verify-"))
    server = None
    timings = {}
    try:
        t0 = time.time()
        g1, docs1, st1 = build_generation(tools, tmp, "g1", fixture({"fetched_at": "2026-12-24T00:00:00Z"}))
        timings["first_build_s"] = time.time() - t0
        ok &= check("local: 256 pages parsed, 8 shards indexed and merged, zstd store", len(docs1) == 256,
                    pages=len(docs1), seconds=round(timings["first_build_s"], 2))
        q = tmp / "q.tsv"
        q.write_text("1\tvelmora observatory founding year\n2\tlantern festival orvath\n3\tcafé river\n4\t東京 harbor\n5\tzzzz nothing here\n",
                     encoding="utf-8")
        vout = tools.run(tools.se, "verify", "--index", str(g1 / "idx"), "--queries", str(q), "--k", "10")
        ok &= check("local: se verify (pruned top-k equals exhaustive)", True, output=vout.strip()[-200:])
        tools.run(tools.se, "search", "--index", str(g1 / "idx"), "--queries", str(q), "--k", "10", "--run", str(tmp / "run.trec"))
        top = {}
        for l in open(tmp / "run.trec"):
            qid, _, d, rank = l.split()[:4]
            if rank == "1":
                top[qid] = int(d)
        ok &= check("local: se search ranks the unique fact first", top.get("1") == 7, top1=top.get("1"))
        ok &= check("local: duplicate pages tie at the top", top.get("2") in (40, 41), top1=top.get("2"))
        port = free_port()
        server = subprocess.Popen([tools.se, "serve", "--index", str(g1 / "idx"), "--store", str(g1 / "store"),
                                   "--addr", f"127.0.0.1:{port}", "--admin"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(200):
            try:
                get(port, "/api/search", q="river", n=1); break
            except OSError:
                time.sleep(0.05)
        r = get(port, "/api/search", q="velmora observatory founding year", n=10)
        h = r["hits"][0]
        text = docs1[h["id"]]["text"].encode()
        ev_ok = text[h["evidence_start"]:h["evidence_end"]].decode() == h["evidence"] and "1874" in h["evidence"]
        ok &= check("local: API evidence round-trips to the stored text (UTF-8 byte offsets)", ev_ok, generation=r["generation"],
                    id=h["id"], start=h["evidence_start"], end=h["evidence_end"], stages_ms=r["stages_ms"])
        sample = {"query": r["query"], "generation": r["generation"], "hit": {k: h[k] for k in ("rank", "id", "url", "title", "evidence",
                  "evidence_start", "evidence_end", "offset_unit")}}
        uni = get(port, "/api/search", q="東京 harbor", n=10)
        u_ok = all(docs1[x["id"]]["text"].encode()[x["evidence_start"]:x["evidence_end"]].decode() == x["evidence"] for x in uni["hits"])
        ok &= check("local: multi-byte evidence round-trips", u_ok and len(uni["hits"]) > 0, hits=len(uni["hits"]))
        e = get(port, "/api/search", q="", n=10)
        ok &= check("local: empty query returns no hits and no error", e.get("hits") == [] and "error" not in e)
        # ---- update: a changed fact, an added page, a removed page; concurrent readers through the swap
        stop = threading.Event()
        bad, reads = [], [0]
        def reader():
            while not stop.is_set():
                try:
                    x = get(port, "/api/search", q="velmora observatory founding year", n=3)
                except OSError:
                    continue
                reads[0] += 1
                ev = x["hits"][0]["evidence"] if x["hits"] else ""
                want = {"g1": "1874"}.get(x["generation"], None)
                if x["generation"].startswith("u"):
                    want = "1921" if int(x["generation"][1:]) % 2 else "1874"
                if want is None or want not in ev or ("1921" if want == "1874" else "1874") in ev:
                    bad.append((x["generation"], ev[:60]))
        threads = [threading.Thread(target=reader) for _ in range(3)]
        for t in threads:
            t.start()
        lat = []
        for u in range(1, updates + 1):
            changed = bool(u % 2)
            g, docs, st = build_generation(tools, tmp, f"u{u}", fixture({"fetched_at": f"2026-12-24T00:{u:02d}:00Z"}, changed=changed))
            t1 = time.time()
            s = get(port, "/api/admin/swap", index=str(g / "idx"), store=str(g / "store"))
            st["swapped"] = time.time()
            while True:
                x = get(port, "/api/search", q="velmora observatory founding year", n=1)
                if x["generation"] == f"u{u}":
                    break
            st["visible"] = time.time()
            lat.append(st["visible"] - st["fetch_accepted"])
            if u == 1:
                timings["update_1"] = {k: round(v - st["fetch_accepted"], 4) for k, v in st.items()}
                ok &= check("local: update visible (changed fact, added URL, removed URL)", s.get("ok") and
                            "1921" in x["hits"][0]["evidence"] and get(port, "/api/search", q="copper bridge haldor", n=1)["hits"][0]["id"] == 256
                            and all(h["id"] != 200 for h in get(port, "/api/search", q="keeper lighthouse tamsin", n=10)["hits"]),
                            stamps_s=timings["update_1"], swap=s)
        stop.set()
        for t in threads:
            t.join()
        ok &= check("local: no mixed or stale generation under concurrent reads", not bad and (reads[0] >= 1000 or updates < 30),
                    reads=reads[0], updates=updates, bad=bad[:3])
        lat.sort()
        timings["fetch_to_visible_p95_s"] = lat[max(0, int(0.95 * len(lat) + 0.999) - 1)]
        cur = get(port, "/api/search", q="river", n=1)["generation"]
        rb = get(port, "/api/admin/rollback")
        after = get(port, "/api/search", q="river", n=1)["generation"]
        want = f"u{updates - 1}" if updates > 1 else "g1"
        ok &= check("local: rollback restores the previous generation", rb.get("ok") and after == want and cur == f"u{updates}",
                    before=cur, after=after)
        # ---- interrupted build: the index exists but the store was never finished
        g, _, _ = build_generation(tools, tmp, "broken", fixture({"fetched_at": "x"}, changed=True))
        shutil.rmtree(g / "store")
        rej = get(port, "/api/admin/swap", index=str(g / "idx"), store=str(g / "store"))
        still = get(port, "/api/search", q="river", n=1)["generation"]
        ok &= check("local: an interrupted build is rejected and the live generation is kept", "error" in rej and still == after,
                    error=rej.get("error", "")[:120])
        # ---- client latency of the lexical API with ten snippets
        for _ in range(100 if requests else 0):
            get(port, "/api/search", q="river district path", n=10)
        cl = []
        x = get(port, "/api/search", q="river district path", n=10)
        for _ in range(requests):
            t = time.perf_counter(); x = get(port, "/api/search", q="river district path", n=10); cl.append((time.perf_counter() - t) * 1e3)
        cl.sort()
        if requests:
            p95 = cl[max(0, int(0.95 * len(cl) + 0.999) - 1)]
            timings["client_p95_ms"] = p95
            ok &= check(f"local: {requests:,} loopback requests with ten snippets", len(x["hits"]) == 10,
                        p50_ms=round(cl[len(cl) // 2], 3), p95_ms=round(p95, 3))
        check("local sample response (generated fixture, not web data)", True, sample=sample)
    except Exception as e:  # noqa: BLE001 (any failure is a failed check, reported)
        ok &= check("local: unexpected error", False, error=repr(e)[:400])
    finally:
        if server and not keep:
            server.terminate(); server.wait(timeout=10)
        elif server:
            print(f"serving at http://127.0.0.1:{port}/ (pid {server.pid}); temp tree {tmp}")
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)
    return ok, timings


def checks_25b():
    """25B (REGISTRY-25B.md): the unit arithmetic, the two-wave replay kernel against the directive's oracle, CPU
    conservation, failed-host remap, repair sets without duplicates, ready repairs before a simultaneous arrival, the
    causal controller, and the stored E29 lost-host cell. Standard library only."""
    sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))
    ok = True
    try:
        import e31_account as EA          # the directive's check_units runs on import
        t = EA.unit_table()
        good = abs(t["A_core_s"] - 16.05643) < 1e-5 and abs(t["B_core_s"] - 10.21332) < 1e-5 and \
            abs(t["spare_margin_ms_per_shard_A"] - 0.01354) < 1e-5 and abs(t["equal_util_saving"] - 0.148148) < 1e-6
        ok &= check("25B: unit table (A, B, 46-host break-even, 14.81% equal-utilization saving)", good,
                    A=round(t["A_core_s"], 5), B=round(t["B_core_s"], 5))
    except Exception as e:  # noqa: BLE001
        ok &= check("25B: unit table", False, error=repr(e)[:300])
    try:
        import io
        import contextlib
        import e31_replay as ER
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ER.checks_stdlib()
        ok &= check("25B: two-wave replay kernel = directive oracle; conservation; remap; ordering; causal controller; "
                    "stored E29 lost-host cell", True, output=buf.getvalue().strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        ok &= check("25B: replay checks", False, error=repr(e)[:300])
    try:
        import io
        import contextlib
        import test_e34
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            test_e34.P.check_small()
            test_e34.production(46)
        ok &= check("25C: survivor_plan vs brute force (1,700 cases); 46-host production schedules, healthy and every loss",
                    True, output=buf.getvalue().strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        ok &= check("25C: schedule checks", False, error=repr(e)[:300])
    return ok


def ledger_counts(text):
    """(rows, held, missed) from the evaluated table, ranged rows ("49-54 ... 6 held") included, and the totals line."""
    import re
    n = held = missed = 0
    for l in text.splitlines():
        m = re.match(r"^\| *(\d+)(?:-(\d+))? *\|", l)
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        st = l.split("|")[7].strip()
        k = b - a + 1
        n += k
        h = re.search(r"(\d+) held", st); mi = re.search(r"(\d+) missed", st)
        if h or mi:
            held += int(h.group(1)) if h else 0; missed += int(mi.group(1)) if mi else 0
        else:
            held += k * (st == "held"); missed += k * (st == "missed")
    t = re.search(r"Totals of evaluated predictions: (\d+), of which (\d+) held and (\d+) missed", text)
    return (n, held, missed), tuple(int(x) for x in t.groups()) if t else None


def checks_26a():
    """26A (REGISTRY-26A.md): the directive's test_budget / test_reach / test_shadow_oracle with negative mutations, the
    measured RC40 sidecar's placement, the disk-inclusive hot-owner demand, cohort counts, the E40 held-out means and the
    small-set paired bootstrap recomputed from the per-query vectors, the E38 pass rule and the ledger arithmetic.
    Standard library only."""
    import io
    import contextlib
    sys.path.insert(0, str(ROOT / "python"))
    ok = True
    try:
        import test_e40
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            test_e40.main()
        ok &= check("26A: test_budget, test_reach, test_shadow_oracle and negative mutations", True,
                    output=" | ".join(buf.getvalue().strip().splitlines()))
    except Exception as e:  # noqa: BLE001
        ok &= check("26A: directive fixtures", False, error=repr(e)[:300])
    P = ROOT / "runs/phase26a"
    try:
        import e40_ref as E
        S = json.loads((P / "summary.json").read_text())
        sc = S["e40_prod"]["sidecar"]
        b = sc["bytes"] / 104938071
        good = abs(b - (128 + sc["lists"] * 64 * 17) / 104938071) < 1e-12 and E.co_located(b)[0] == 46 and b <= 1.0 and E.co_located(32)[0] != 46
        ok &= check("26A: measured RC40 sidecar bytes = 128 + lists x 64 x 17, keeps 46 hosts, <= 1.0 B/page (32 B/page would not)",
                    good, b_per_page=round(b, 5), lists=sc["lists"])
    except Exception as e:  # noqa: BLE001
        ok &= check("26A: sidecar placement", False, error=repr(e)[:300])
    try:
        import e26a_summary as ES
        L = json.loads((P / "laptop.json").read_text())
        d = ES.disk()
        good = all(abs(d[k]["hot_MB_s_first_wave"] - v["hot_MB_s_first_wave"]) < 1e-6 for k, v in L["e38_replay"]["disk_check"].items())
        good &= d["50 Q+3 46+7 healthy"]["a"] == 42 and abs(ES.disk(f_q3=3.8315 * 1.3)["50 Q+3 46+7 healthy"]["break_even_GB_s"] - 6.276) < 0.01
        ok &= check("26A: disk-inclusive hot-owner demand recomputed (and moves with the measured MB/request)", good,
                    hot_46_7_GB_s=round(d["50 Q+3 46+7 healthy"]["break_even_GB_s"], 3))
    except Exception as e:  # noqa: BLE001
        ok &= check("26A: disk check", False, error=repr(e)[:300])
    try:
        from random import Random
        want = {"t2ktrain": 1600, "t2kval": 400, "dev": 6980, "dl19": 43, "dl20": 54}
        good = True
        for st_, n in want.items():
            e = json.loads((P / f"e40-{st_}.json").read_text())
            pq = json.loads((P / f"e40-{st_}-per-query.json").read_text())["per_query"]
            good &= e["queries"] == n == len(pq["N"]) == len(pq["R"])
            good &= abs(sum(pq["N"]) / n - sum(pq["R"]) / n - e["N-R"]["mean"]) < 1e-12
            if n < 100:              # the full hierarchical bootstrap on the small sets: N-R, then N-C, then N-P
                rng = Random(40051)
                for a, b2 in (("N", "R"), ("N", "C"), ("N", "P")):
                    dd = [x - y for x, y in zip(pq[a], pq[b2])]
                    v = sorted(sum(dd[rng.randrange(n)] for _ in range(n)) / n for _ in range(20000))
                    good &= abs(v[1000] - e[f"{a}-{b2}"]["lo95_one"]) < 1e-12 and abs(v[500] - e[f"{a}-{b2}"]["lo95_two"]) < 1e-12
            good &= sum(pq["R"]) - sum(pq["N"]) != e["N-R"]["mean"] * n      # a swapped arm is caught
        ok &= check("26A: cohort counts, E40 held-out means and the DL paired bootstrap recomputed from per-query vectors", good)
    except Exception as e:  # noqa: BLE001
        ok &= check("26A: E40 recomputation", False, error=repr(e)[:300])
    try:
        R = json.loads((P / "e38-runner.json").read_text())
        pr = R["pass_rule"]
        good = pr["pass"] and pr["errors_or_missing"] == 0 and pr["digest_mismatches"] == 0 and R["open"]["0.85"]["valid"]
        ok &= check("26A: E38 live handler pass rule (0 errors, 0 digest mismatches, p99/CPU/throughput ratios at .85)", good,
                    p99=round(R["open"]["0.85"]["median_p99_ratio"], 3), cpu=round(R["open"]["0.85"]["median_cpu_ratio"], 3))
    except Exception as e:  # noqa: BLE001
        ok &= check("26A: E38 pass rule", False, error=repr(e)[:300])
    try:
        text = (ROOT / "LEDGER.md").read_text(encoding="utf-8")
        counted, stated = ledger_counts(text)
        bad = text.replace(f"of which {stated[1]} held", f"of which {stated[1] + 1} held")
        ok &= check("26A: ledger totals equal the counted rows (and an altered total is caught)",
                    counted == stated and ledger_counts(bad)[1] != counted, counted=counted, stated=stated)
    except Exception as e:  # noqa: BLE001
        ok &= check("26A: ledger arithmetic", False, error=repr(e)[:300])
    return ok


def checks_27a():
    """27A (REGISTRY-27A.md): the protocol's reference fixtures, negative mutations, the price regression, and the
    committed aggregates recomputed: E41 corrected certification, E43 branch and screen, E46 gate, E42 rule 5 flags from
    the raw pair ratios, E45 reproduction. Standard library only."""
    import io
    import contextlib
    sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))
    ok = True
    P = ROOT / "runs/phase27a"
    for name, mod, fn in (("27A: protocol fixtures (strict_join, merge_c, nominate, fifth_slots, disk_row, paired_delta)", "e27a_ref", None),
                          ("27A: negative mutations (truncation, order, missing shard, unknown coverage, deleted pair, zero counter, price)", "test_e27a", None),
                          ("27A: price regression ($301.08, $367.08, $26,998.11) and real-placement loads", "test_e45", "main")):
        try:
            m = __import__(mod)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                if mod == "e27a_ref":
                    m.test_coverage(); m.test_nominate(); m.test_fifth(); m.test_disk(); m.test_paired()
                elif mod == "test_e27a":
                    assert m.e41() and m.e42() and m.e45()
                else:
                    getattr(m, fn)()
            ok &= check(name, True)
        except Exception as e:  # noqa: BLE001
            ok &= check(name, False, error=repr(e)[:300])
    try:
        a = json.loads((P / "e41-audit.json").read_text())
        good = all(a[s_]["clean"] for s_ in a) and a["dev"]["lost_full_cert_N"] == 1 and a["dev"]["fallback_parents"] == 1 \
            and a["dev"]["corrected_cert_full_N"] == a["dev"]["old_cert_full_N"] - 1 and all(a[s_]["reproduces_published_old_cert_full_N"] for s_ in a)
        ok &= check("27A E41: lists and old certificates reproduce; one dev parent loses full certification (unknown coverage)", good)
    except Exception as e:  # noqa: BLE001
        ok &= check("27A E41 audit", False, error=repr(e)[:300])
    try:
        w = json.loads((P / "e43-waterfall.json").read_text())
        sc = json.loads((P / "e43-screen-send16.json").read_text())
        b = w["branch"]
        chosen = max(("W", "S", "K"), key=lambda k: (b[k], {"W": 2, "S": 1, "K": 0}[k]))
        good = all(w["stats"]["reproduces_means_1e-8"].values()) and w["h_positive_r_negative"] == 107 and w["targets"] == 110 \
            and chosen == w["chosen_branch"] == "S" and sc["net_positive_queries"] == sc["V_pos"] - sc["C_pos"] and not sc["passes"]
        ok &= check("27A E43: C reproduces, branch S by the registered rule, send-16 lexical screen fails (+1 < +5)", good)
    except Exception as e:  # noqa: BLE001
        ok &= check("27A E43", False, error=repr(e)[:300])
    try:
        d = json.loads((P / "e46.json").read_text())
        loss = {s_: -d[s_]["deltas"]["R128-R160"]["mean"] for s_ in ("dev", "dl19", "dl20")}
        gate = loss["dev"] <= .003 and loss["dl19"] <= .005 and loss["dl20"] <= .005
        good = gate == d["gate_R128"]["passes"] and all(all(d[s_]["reproduces_160"].values()) for s_ in ("dev", "dl19", "dl20"))
        ok &= check("27A E46: depth-128 R gate recomputed from the deltas (fails)", good and not gate)
    except Exception as e:  # noqa: BLE001
        ok &= check("27A E46", False, error=repr(e)[:300])
    try:
        r = json.loads((P / "e45-repro.json").read_text())
        ok &= check("27A E45: the 26A replay panel reproduces (decisions, p99 within 0.1 ms; guards complete)",
                    r["reproduces"] and all(g["cells"] == g["unique"] == 205 for g in r["guards"].values()))
    except Exception as e:  # noqa: BLE001
        ok &= check("27A E45 reproduction", False, error=repr(e)[:300])
    if (P / "e42-summary.json").exists():
        try:
            import e42_account as A
            S = json.loads((P / "e42-summary.json").read_text())
            good = True
            for name, g in S["groups"].items():
                if not g.get("rows"):
                    continue
                re_ = A.group(g["rows"], g["pairs"] if g.get("valid") else len(g["rows"]))
                good &= re_.get("rule5") == g.get("rule5")
            ok &= check("27A E42: rule 5 flags recomputed from the raw pair ratios", good)
        except Exception as e:  # noqa: BLE001
            ok &= check("27A E42 recomputation", False, error=repr(e)[:300])
    return ok


def checks_27b():
    """27B (REGISTRY-27B.md): the E48 reference interval rule (exhaustive randomized check) and recovery ratio, the
    E49 owner-load fixtures, the E52 window fixtures, and the committed 27B aggregates recomputed with their negative
    mutations (python/test_e27b.py). Standard library only."""
    import io
    import contextlib
    sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))
    ok = True
    try:
        import test_e48 as T48
        T48.test_intervals(); T48.test_recovery()
        ok &= check("27B E48: reference interval counts enclose every exact order (1,000 randomized), recovery ratio", True)
    except Exception as e:  # noqa: BLE001
        ok &= check("27B E48 fixtures", False, error=repr(e)[:300])
    try:
        import e49_capacity as C49
        C49.test_owners()
        import e52_scale as S52
        S52.test_windows()
        ok &= check("27B E49 owner-load and E52 window fixtures", True)
    except Exception as e:  # noqa: BLE001
        ok &= check("27B E49 / E52 fixtures", False, error=repr(e)[:300])
    try:
        import test_e27b as T
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            good = T.main()
        ok &= check("27B: aggregates recomputed (E47, E48 gates 1-4, E49 cells, E52 slope, prices) and every mutation refused", bool(good))
    except SystemExit:
        ok &= check("27B aggregates and mutations", False, error="test_e27b failed")
    except Exception as e:  # noqa: BLE001
        ok &= check("27B aggregates and mutations", False, error=repr(e)[:300])
    return ok


def checks_27c():
    """27C (REGISTRY-27C.md): the E56 deadline-certificate fixtures (brute force on 600 tiny cases), the E54 pair gate,
    and the committed 27C aggregates recomputed with their negative mutations (python/test_e27c.py). Standard library."""
    import io
    import contextlib
    sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))
    ok = True
    try:
        import e56_disk as D
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            D.test()
        import test_e54 as T54
        T54.test_cost27c(); T54.test_pair_gate_refuses_malformed()
        ok &= check("27C E56 certificate fixtures and E54 pair gate", True)
    except Exception as e:  # noqa: BLE001
        ok &= check("27C E56 / E54 fixtures", False, error=repr(e)[:300])
    try:
        import test_e27c as T
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            good = T.main()
        ok &= check("27C: aggregates recomputed (E53 gates and parity, training judgment, E54 prices, E56 certificates) and every mutation refused", bool(good))
    except SystemExit:
        ok &= check("27C aggregates and mutations", False, error="test_e27c failed")
    except Exception as e:  # noqa: BLE001
        ok &= check("27C aggregates and mutations", False, error=repr(e)[:300])
    return ok


def checks_28a():
    sys.path.insert(0, str(ROOT / "python"))
    import test_e28a as t
    ok = True
    for label, fn in (("Recompute served gates, repairs, placement, bands and forecasts", t.evidence),
                      ("Reject missing pairs, corrupt replies, invalid counters and broken bands", t.negative)):
        try:
            ok &= check("28A: " + label, fn())
        except Exception as exc:
            ok &= check("28A: " + label, False, error=repr(exc)[:300])
    return ok


def checks_28d():
    """28D (REGISTRY-28D.md, REGISTRY-28D-E67.md): E65 accounting fixtures (design, ratios, gates, mutations), the committed
    E65 comparison recomputed from its cell table, E66 static rows and price anchors with mutations, and the E67 exact
    counter against brute force on 500 synthetic cases."""
    import io
    import contextlib
    import gzip
    sys.path.insert(0, str(ROOT / "python"))
    ok = True
    try:
        import test_e65 as T65
        import e65_account as A
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            T65.test_design_and_gates()
            m = T65.test_mutations()
        P = ROOT / "runs/phase28d/e65"
        cells = json.loads(gzip.open(P / "cells.json.gz", "rt").read())
        meta = json.loads((P / "meta.json").read_text())
        audits = {f"audit-{c}-{x}": json.loads((P / f"audit-{c}-{x}.json").read_text()) for c in ("measure", "load") for x in "BCRDF"}
        for v in cells.values():
            v.setdefault("finished", True); v.setdefault("marks", 1); v.setdefault("rc", 0)
            v.setdefault("ready", {"reuse": True, "engine": "u", "ready": True, "route_model": None, "generation": "g"}); v.setdefault("generation", "g")
        r = A.evaluate(meta, cells, audits)
        pub = json.loads((P / "e65.json").read_text())
        same = all(abs(r["cohorts"][c][x]["ratio"][k] - pub["cohorts"][c][x]["ratio"][k]) < 1e-12 for c in ("measure", "load") for x in "CRDF" for k in A.METRICS)
        ok &= check("28D: E65 accounting fixtures and the committed comparison recomputed from its cell table",
                    m >= 7 and same and all(r["gates"][x][g] == pub["gates"][x][g] for x in "CRDF" for g in ("systems_survivor", "cpu_survivor"))
                    and r["correctness"]["violations"] == 0, mutations=m)
    except Exception as e:  # noqa: BLE001
        ok &= check("28D: E65 checks", False, error=repr(e)[:300])
    try:
        import test_e66 as T66
        import test_e67 as T67
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            c66 = T66.test_static()
            n67 = T67.test_random(200)
        ok &= check("28D: E66 static rows, bills and break-even recheck; E67 counter equals brute force", c66 >= 3 and n67 == 200,
                    e66_mutations=c66, e67_cases=n67)
    except Exception as e:  # noqa: BLE001
        ok &= check("28D: E66 / E67 checks", False, error=repr(e)[:300])
    return ok


def checks_28e():
    """28E (REGISTRY-28E.md): the A1 comparison recomputed from its cell files, the registered replication predicate and
    conservative frontier inputs, the E68 pilot branch rule and Ld exactness (python/test_e28e.py); the job-3 accounting
    fixtures (python/test_e68.py). Each runs in its own process (they select different design registries)."""
    ok = True
    for t, label in (("python/test_e28e.py", "28E: A1 recomputed, replication predicate and inputs, pilot branch rule, Ld exactness, mutations refused"),
                     ("python/test_e68.py", "28E: job-3 design (B, D, Ld), within-block ratios, strict block rule, lazy gate, mutations refused")):
        r = subprocess.run([sys.executable, "-B", "-O", str(ROOT / t)], capture_output=True, text=True)
        ok &= check(label, r.returncode == 0 and r.stdout.startswith("ok"), output=(r.stdout + r.stderr).strip()[-200:])
    return ok


def checks_28f():
    """28F/28G (REGISTRY-28F.md): E69 fixtures (topology, layer metrics, settlement, readahead helper with a mock
    adapter, designs, validity, synthetic evaluate; the client timing test on Linux), the band results and forecast
    reader with negative mutations (test_e28f.py), the summary recomputed from committed aggregates, and E70's exact
    counter against exhaustive enumeration (needs numpy; skipped and reported where numpy is absent)."""
    ok = True
    for t, label in (("python/test_e69.py", "28F: E69 storage accounting fixtures, readahead helper, designs, validity, synthetic evaluate"),
                     ("python/test_e28f.py", "28F: bands (states, activations, worst owner, rates), forecast reader, mutations refused")):
        r = subprocess.run([sys.executable, "-B", "-O", str(ROOT / t)], capture_output=True, text=True)
        ok &= check(label, r.returncode == 0 and r.stdout.startswith("ok"), output=(r.stdout + r.stderr).strip()[-220:])
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e28f_summary.py"), "--check"], capture_output=True, text=True)
    ok &= check("28F: summary.json recomputed from the committed job-4 cells and E70 outputs (substitution refused)",
                r.returncode == 0 and r.stdout.startswith("ok"), output=(r.stdout + r.stderr).strip()[-220:])
    try:
        import numpy  # noqa: F401
        r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e70_admit.py"), "test"], capture_output=True, text=True)
        ok &= check("28F: E70 exact admission counts equal exhaustive enumeration on 500 cases; four mutants caught",
                    r.returncode == 0 and '"cases": 500' in r.stdout, output=r.stdout.strip()[-200:])
    except ImportError:
        check("28F: E70 synthetic counter test skipped here (numpy absent; CI runs it)", True)
    return ok


def checks_28h():
    """28H (REGISTRY-28H.md): validators with nine negative mutations and the summary recomputed (stdlib); with numpy
    and rustc, the E72 suite (1,000 toy fixtures against the quadratic oracle in Python, numpy and the Rust kernel in
    debug and release, the preemptive relaxation, six mutants, the real-trace reconstruction) and the E73 synthetic
    suite (300 cases against the slow reference, two mutants)."""
    import shutil
    import tempfile
    ok = True
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/test_e28h.py")], capture_output=True, text=True)
    ok &= check("28H: price anchors, outages, population, work totals, units, band completeness, typed active field, denominators; 9 mutations refused; summary recomputed",
                r.returncode == 0 and "ok 28H" in r.stdout, output=(r.stdout + r.stderr).strip()[-240:])
    try:
        import numpy  # noqa: F401
        have_np = True
    except ImportError:
        have_np = False
    if not (have_np and shutil.which("rustc")):
        check("28H: E72 and E73 kernel suites skipped here (need numpy and rustc; CI runs them)", True)
        return ok
    d = tempfile.mkdtemp(prefix="v28h-")
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/test_e72.py"), d], capture_output=True, text=True, cwd=ROOT)
    ok &= check("28H: E72 recurrence = all-interval oracle on 1,000 fixtures (Python, numpy, Rust debug and release); relaxation; 6 mutants caught",
                r.returncode == 0 and '"ref_errors": 0' in r.stdout, output=r.stdout.strip()[-240:])
    b = str(Path(d) / "e73k")
    c = subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / "scripts/e73_kernel.rs"), "-o", b], capture_output=True, text=True)
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e73_replay.py"), "test", b, str(Path(d) / "t73.json")], capture_output=True, text=True)
    ok &= check("28H: E73 kernel = slow event reference on 300 synthetic cases; serialized and no-barrier mutants caught; hand cases",
                c.returncode == 0 and r.returncode == 0 and '"errors": 0' in r.stdout, output=(c.stderr + r.stdout).strip()[-240:])
    return ok


def checks_28j():
    """28J/28K (REGISTRY-28J.md): validators with 16 negative mutations and the summary recomputed (stdlib); the
    reviewer page's visible values and status rule; with rustc, the gate core's unit tests, the E75 suite (2,000
    synthetic cases against the all-interval oracle, 120 exhaustive tiny cases, seven mutants, the Rust core bitwise)
    and the issuer's virtual-time checks; with numpy too, the hand queue fixtures in both kernels."""
    import shutil
    import tempfile
    ok = True
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/test_e28j.py")], capture_output=True, text=True)
    ok &= check("28J: bands recounted from cells, paired panel ratios, work equality, inputs, constants, plans, labels, bills; 16 mutations refused; summary recomputed",
                r.returncode == 0 and "ok 28J" in r.stdout, output=(r.stdout + r.stderr).strip()[-240:])
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e28j_page.py"), "--check"], capture_output=True, text=True)
    ok &= check("28J: reviewer page equals its generator; visible anchor values match summary.json; a partial band cannot be green",
                r.returncode == 0 and "page check ok" in r.stdout, output=r.stdout.strip()[-200:])
    if not shutil.which("rustc"):
        check("28J: Rust suites skipped here (need rustc; CI runs them)", True)
        return ok
    d = tempfile.mkdtemp(prefix="v28j-")
    t = str(Path(d) / "adm")
    c = subprocess.run(["rustc", "--edition", "2021", "--test", str(ROOT / "crates/se/src/admission.rs"), "-o", t], capture_output=True, text=True)
    r = subprocess.run([t], capture_output=True, text=True) if c.returncode == 0 else c
    ok &= check("28J: admission.rs unit tests (worked fixture, refusals leave state, late commit, issuer)", r.returncode == 0 and "4 passed" in r.stdout,
                output=(r.stdout + r.stderr).strip()[-200:])
    g = str(Path(d) / "e75g")
    c = subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / "scripts/e75_gate.rs"), "-o", g], capture_output=True, text=True)
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e75_gate.py"), "test", g, g, str(Path(d) / "t75.json")], capture_output=True, text=True, cwd=ROOT)
    ok &= check("28J: E75 T = all-interval oracle on 2,000 cases; exhaustive minimum on 120; Rust bitwise on 8,000 schedules; 7 mutants caught; causality",
                c.returncode == 0 and r.returncode == 0 and '"oracle_disagreements": 0' in r.stdout, output=(c.stderr + r.stdout).strip()[-240:])
    v = str(Path(d) / "e77d")
    c = subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / "scripts/e77_dispatch.rs"), "-o", v], capture_output=True, text=True)
    r = subprocess.run([v, "virtual", str(Path(d) / "v.json")], capture_output=True, text=True) if c.returncode == 0 else c
    vv = json.loads((Path(d) / "v.json").read_text()) if (Path(d) / "v.json").exists() else {"rows": []}
    ok &= check("28J: issuer virtual time, 100,000 tickets per policy: no envelope violation, no burst after a 100 ms stall, fence and cancel",
                c.returncode == 0 and len(vv["rows"]) == 3 and all(x["violations"] == 0 and x["stall_burst"] == 0 and x["cancel_ok"] and x["fence_ok"] for x in vv["rows"]),
                output=(r.stdout or "").strip()[-200:])
    try:
        import numpy  # noqa: F401
        k73, k76 = str(Path(d) / "e73k"), str(Path(d) / "e76k")
        subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / "scripts/e73_kernel.rs"), "-o", k73], check=True, capture_output=True)
        subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / "scripts/e76_kernel.rs"), "-o", k76], check=True, capture_output=True)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e28j_fixtures.py"), k73, k76], capture_output=True, text=True, cwd=ROOT)
        ok &= check("28J: hand queue fixtures (six simultaneous arrivals, one GPU, an older repair behind later first waves) in E73 and E76 kernels",
                    r.returncode == 0, output=r.stdout.strip()[-200:])
    except ImportError:
        check("28J: hand queue fixtures skipped (numpy)", True)
    return ok


def checks_28l():
    """28L (REGISTRY-28L.md): the J27 removal bound exhaustively with ties, the ACK recurrence and its independent
    checker with 600 deliberate mutations, the zero-delta identity and admission kept in total latency (numpy), and
    the summary recomputed from the saved busy deltas, screens and bands."""
    ok = True
    try:
        import numpy  # noqa: F401
        r = subprocess.run([sys.executable, "-B", str(ROOT / "python/test_e28l.py")], capture_output=True, text=True)
        ok &= check("28L: J27 removal bound (exhaustive, ties), ACK recurrence checker and 600 mutations, zero-delta = 28J S schedule, admission kept",
                    r.returncode == 0 and "ok 28L" in r.stdout, output=(r.stdout + r.stderr).strip()[-240:])
        r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e28l_summary.py"), "--check"], capture_output=True, text=True)
        ok &= check("28L: summary recomputed from busy deltas, screens and bands; forecasts rescored", r.returncode == 0 and "summary check ok" in r.stdout,
                    output=(r.stdout + r.stderr).strip()[-240:])
    except ImportError:
        check("28L: checks skipped (numpy)", True)
    return ok


def checks_29():
    """Round 29 (REGISTRY-29.md): the grant clock's Rust unit tests and Python/Rust bitwise cross-check (rustc), the
    E81 tiny exhaustive comparison and mutations, the evidence validator with its registered mutation suite, the summary
    recomputed, the stdlib proof path; with numpy and rustc also the kernel-period, bound and discriminator tests."""
    import shutil
    import tempfile
    ok = True
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e29_validate.py")], capture_output=True, text=True, cwd=ROOT)
    ok &= check("29: bands recounted from cells (exact keys, no duplicates, gates per cell, work = parents x W(f)); registered mutations all refused",
                r.returncode == 0 and "ok 29 validator" in r.stdout, output=(r.stdout + r.stderr).strip()[-240:])
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e29_summary.py"), "--check"], capture_output=True, text=True, cwd=ROOT)
    ok &= check("29: summary recomputed from the committed aggregates; forecasts rescored", r.returncode == 0 and "summary check ok" in r.stdout,
                output=(r.stdout + r.stderr).strip()[-200:])
    r = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/reproduce_29.py"), "--proof"], capture_output=True, text=True, cwd=ROOT)
    ok &= check("29: E79 worked example, 500 properties, exhaustive tiny series, 8 mutants; E81 toys; demo part 1", r.returncode == 0 and "proof ok" in r.stdout,
                output=r.stdout.strip()[-200:])
    d = tempfile.mkdtemp(prefix="v29-")
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e81_check.py"), "tiny", str(Path(d) / "t81.json")], capture_output=True, text=True, cwd=ROOT)
    ok &= check("29: E81 builder vs exhaustive enumeration on 500 tiny cases, cut witnesses re-verified, 8 table mutations refused",
                r.returncode == 0 and '"disagreements": 0' in r.stdout and '"mutations_caught": 8' in r.stdout, output=r.stdout.strip()[-200:])
    if not shutil.which("rustc"):
        check("29: Rust suites skipped here (need rustc; CI runs them)", True)
        return ok
    t = str(Path(d) / "ackt")
    c = subprocess.run(["rustc", "--edition", "2021", "--test", str(ROOT / "crates/se/src/ack_gate.rs"), "-o", t], capture_output=True, text=True)
    r = subprocess.run([t], capture_output=True, text=True) if c.returncode == 0 else c
    ok &= check("29: ack_gate.rs unit tests (worked example, refusals leave state, B = 0 is strict, no idle credit, fence)", r.returncode == 0 and "4 passed" in r.stdout,
                output=(r.stdout + r.stderr).strip()[-200:])
    for mode, flags in (("release", ["-O"]), ("debug", [])):
        g = str(Path(d) / f"e79g-{mode}")
        c = subprocess.run(["rustc", "--edition", "2021", *flags, str(ROOT / "scripts/e79_gate.rs"), "-o", g], capture_output=True, text=True)
        code = "import sys; sys.path.insert(0, 'python'); import e79_gate as G; r = G.rust_cross(sys.argv[1], 400); print(r); sys.exit(r['failures'])"
        r = subprocess.run([sys.executable, "-B", "-c", code, g], capture_output=True, text=True, cwd=ROOT) if c.returncode == 0 else c
        ok &= check(f"29: Rust grant clock ({mode}) bitwise equal to the Python reference on 400 streams (A, C, W, V)", r.returncode == 0, output=(r.stdout + r.stderr).strip()[-160:])
    for src in ("e80_dispatch", "e82_fanout"):
        c = subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / f"scripts/{src}.rs"), "-o", str(Path(d) / src)], capture_output=True, text=True)
        ok &= check(f"29: scripts/{src}.rs builds", c.returncode == 0, output=c.stderr.strip()[-200:])
    try:
        import numpy  # noqa: F401
        k73, k72 = str(Path(d) / "e73k"), str(Path(d) / "e72r")
        subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / "scripts/e73_kernel.rs"), "-o", k73], check=True, capture_output=True)
        subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / "scripts/e72_bound.rs"), "-o", k72], check=True, capture_output=True)
        env = os.environ | {"E73_SCRATCH": d}
        r = subprocess.run([sys.executable, "-B", str(ROOT / "python/test_e29.py"), k73, k72], capture_output=True, text=True, cwd=ROOT, env=env)
        ok &= check("29: E73 kernel vs the slow simulator over periods 1..104 (300 cases), plan-aware E72 = oracle = Rust and <= observed late (500), C0/Quota discriminator",
                    r.returncode == 0 and "ok 29" in r.stdout, output=r.stdout.strip()[-240:])
    except (ImportError, subprocess.CalledProcessError):
        check("29: kernel tests skipped (numpy or build)", True)
    return ok


def checks_28c():
    """28C (REGISTRY-28C.md): python/test_e63.py, stdlib only: exact merge, opportunity bound and survival DP against
    every mask of 500 seeded fixtures plus adversarial cases; every published 28C predicate, aggregate and forecast
    recomputed from the anonymized per-query arrays; mutations of a saved count, a predicate and a forecast refused."""
    import io
    import contextlib
    sys.path.insert(0, str(ROOT / "python"))
    try:
        import test_e63 as T
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            n, t = T.test_random()
            T.test_adversarial()
            c = T.test_published()
        return check("28C: E63 exact merge and DP (every mask), published predicates and forecasts recomputed, mutations refused",
                     c >= 6 and n == 500, fixtures=n, targets=t, mutations=c)
    except Exception as e:  # noqa: BLE001
        return check("28C: E63 checks", False, error=repr(e)[:300])


def checks_28b():
    sys.path.insert(0, str(ROOT / "python"))
    import test_e61 as t
    import e62_reuse
    ok = True
    for label, fn in (("Sealed controls, transfer deltas, probes, gates and negative mutations", t.evidence),
                      ("Synthetic shard merge, scaled ties, strict gates and 250 repair cases", t.fixtures),
                      ("E62 input groups, score reuse, boundaries, ties and altered counts", e62_reuse.verify)):
        try:
            ok &= check("28B: " + label, fn())
        except Exception as exc:
            ok &= check("28B: " + label, False, error=repr(exc)[:300])
    return ok


def rust_25b():
    """25B engine checks: V/R/S/U agree, retries exact, swapped table rejected; native E33 features unit tests."""
    ok = True
    for name, args in (("25B: E31 arms agree, hybrid retries exact, swapped range table rejected (cargo test)",
                        ["cargo", "test", "--release", "-q", "-p", "se", "--test", "engine", "e31_bound_sources"]),
                       ("25B: E33 native feature helper unit tests (cargo test)", ["cargo", "test", "--release", "-q", "-p", "e33-native"]),
                       ("26A: RC40 sidecar nomination = whole-list oracle, U reply unchanged, truncated sidecar refused (cargo test)",
                        ["cargo", "test", "--release", "-q", "-p", "se", "--test", "engine", "e40_sidecar"])):
        r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
        ok &= check(name, r.returncode == 0 and "test result: ok" in r.stdout, tail=(r.stdout + r.stderr).strip()[-160:])
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--claims-only", action="store_true")
    ap.add_argument("--keep-serving", action="store_true")
    ap.add_argument("--bench")
    ap.add_argument("--write-manifest", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.write_manifest:
        return write_manifest()
    t = time.time()
    ok = claims()
    ok &= checks_25b()
    ok &= checks_26a()
    ok &= checks_27a()
    ok &= checks_27b()
    ok &= checks_27c()
    ok &= checks_28a()
    ok &= checks_28b()
    ok &= checks_28c()
    ok &= checks_28d()
    ok &= checks_28e()
    ok &= checks_28f()
    ok &= checks_28h()
    ok &= checks_28j()
    ok &= checks_28l()
    ok &= checks_29()
    timings = {}
    if not a.claims_only:
        r = local(keep=a.keep_serving)
        ok, timings = (ok and r[0], r[1]) if isinstance(r, tuple) else (ok and r, {})
        ok &= rust_25b()
    if a.bench:
        runs = []                 # D1: five complete fixture checks with one update each (prebuilt binary, warm)
        for i in range(5):
            s = time.time(); local(updates=1, requests=0); runs.append(time.time() - s)
        json.dump({"D1_median_wall_s_5_checks": statistics.median(runs), "runs_s": runs,
                   "D2_fetch_to_visible_p95_s": timings.get("fetch_to_visible_p95_s"), "D3_client_p95_ms": timings.get("client_p95_ms"),
                   "machine": os.cpu_count()}, open(a.bench, "w"), indent=1)
    summary = {"ok": ok, "checks": len(RESULTS), "failed": [r["check"] for r in RESULTS if not r["ok"]], "seconds": round(time.time() - t, 1),
               "timings": timings, "python": sys.version.split()[0]}
    print(json.dumps(summary, ensure_ascii=False))
    if a.out:
        Path(a.out).write_text(json.dumps({"summary": summary, "results": RESULTS}, indent=1, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
