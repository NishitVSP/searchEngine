# Morning summary, 25A (24-25 Dec 2026)

Full answers: [DECISION-REPORT-25A.md](../DECISION-REPORT-25A.md). Registry: [REGISTRY-25A.md](../REGISTRY-25A.md), [E27.md](../E27.md), [docs/registry-25a.json](registry-25a.json). **Nothing changes at 50 q/s:** Q+3/160 stays the default at $26,697/month (46 + 7).

1. **24F (E27) ran and stopped at its mechanism gate.** Gates A, B and C passed.
   - On v1 dev, the new Credit selector loses to the preselected LambdaRank control: −.0027 [−.0051, −.0005].
   - Credit is retired, with no v2.
   - Reusing the packet reserve does help: every selector that reads it beats H160, and judging all 320 adds +.0095.
2. **Gate D** (descriptive) **fails.** The Python feature step costs 127 ms per request, so no GPU count meets the p99 rule.
   - With a 0 ms feature step, the selection would save one GPU at 50 q/s ($26,396).
   - That is an engineering bound, not a result.
3. **E28** (a deeper-candidate reserve with an exact bound): training passed (+7 net solved, R2 held), but the locked 400 tied plain BM25 exactly (245 = 245). Not promoted.
   - The bound proves the reserve complete by rank 320 on 55-57% of queries.
4. **Prefix128** loses .0045 dev against its 160 arm (P1-P4 held), so it replaces nothing.
5. **E29 latency** (the most important caveat).
   - Under cost view A, 46 index hosts have no burst headroom: the end-to-end p99 is multi-second, and a 1 s p99 needs 54 hosts (+$2,937).
   - Under view B, 46 hosts give 0.23-0.26 s.
   - With a host lost, view A at 46 goes unstable, while view B holds.
6. **E30:** the new two-span evidence selector lost to plain BM25 windows (.674 vs .709) and is retired.
7. **The queue guard** makes 100 q/s need 12 GPUs, not 11: Q/160 at 100 q/s is $37,012.
8. **Reviewer path:** `python3 scripts/verify.py` passes 40/40 checks (manifest claims, cost replay, local fixture).
9. **Live 160 path, new tonight.** Fourteen Rust shard servers, a Python coordinator and the real MiniLM judge ran end to end on the laptop.
   - Heads were exact on 4,800 of 4,800 validation requests, with no errors.
   - A stalled or killed shard gives an explicit error.
   - L1 held (p99/median 3.2-4.5×). **L2 missed:** the registered fp32 judge (310 ms) cannot keep up at 5 requests/s.
   - The priced fp16 judge (82-93 ms) answers every request within 1 s at 5 requests/s (p99 0.29-0.51 s), at −.0004 MRR@10 against fp32.

**Ledger:** 349 evaluated predictions, 257 held and 92 missed. This round added 39: 30 held and 9 missed. Every miss is listed in the report.

**Next question:** which CPU view is right? View A and view B decide 46 or 54 hosts, and whether the 50 q/s headline keeps a sub-second p99. Settle it with a measured per-miss shard CPU under concurrent load, then rerun E29 on that number.
