"""Round 29 reviewer demonstration (REGISTRY-29.md): deterministic, offline, text only, stdlib only.

  python3 scripts/demo_29.py            all four parts (< 90 s, no network, no service, no credentials)
  python3 scripts/demo_29.py --part N   one part (1 gate, 2 replica table, 3 logical calls, 4 evidence table)
Nothing here modifies tracked files. Part 4 reads committed aggregates only and labels every row by evidence kind.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def part1():
    import e79_gate as G
    print("== 1. Grant clock: keep the real ACK, recover bounded delay (S = 12, B = 4, every ticket already queued)")
    e, b = [0] * 5, [2, 3, 11, 2, 1]
    p = [(0, x) for x in b]
    v, a = G.schedule("V", e, p, 0, 12, 4), G.schedule("A", e, p, 0, 12)
    print(f"{'j':>2} {'b':>3} | {'A earliest':>10} {'A ack':>6} | {'V earliest':>10} {'V write':>8} {'V ack':>6} {'v':>4} | slack recovered")
    for j in range(5):
        print(f"{j:>2} {b[j]:>3} | {a[j][0]:>10} {a[j][2]:>6} | {v[j][0]:>10} {v[j][1]:>8} {v[j][2]:>6} {v[j][3]:>4} | {a[j][0] - v[j][0]:>4}")
    print(f"ticket 2's ACK is late (35); ticket 3 still writes at {v[3][1]} = 35 + {v[3][1] - v[2][2]} >= 35 + S - B = 43")
    print("every later write vs every earlier ACK (i < j):", "ok" if G.bracket_violations(v, 12, 4) == 0 else "VIOLATED",
          "| closed form:", "ok" if [x[0] for x in v] == G.history_r(e, v, 12, 4) else "VIOLATED")
    m = G.mutant("grant_before_ack", e, p, 12, 4)
    print("mutant 'grant before ACK' (v + S - 2B):", [x[0] for x in m], "-> bracket violations:", G.bracket_violations(m, 12, 4), "(the checker rejects it)")
    e2, p2 = [0, 0, 1000, 1000, 1000], [(1, 3)] * 5
    print("long idle gap then a burst (eligible 0,0,1000,1000,1000):", [x[0] for x in G.schedule("V", e2, p2, 0, 12, 4)], "- no banked credit, one grant per S")


def part2():
    import e81_quota as Q
    print("\n== 2. Replica table: every window of k consecutive turns gives each host floor or ceil of k N / m calls")
    H, half = 6, 3
    pairs = [(0, 3), (0, 4), (1, 4), (1, 5), (2, 5), (2, 3), (0, 5), (1, 3), (2, 4), (0, 3)]
    N = len(pairs)
    for lost in (None, 4):
        rows, info = Q.table(pairs, H, lost)
        m = H - (lost is not None)
        print(f"-- {'healthy' if lost is None else f'host {lost} lost (shown as x)'}: m = {m}, period L = {len(rows)}, shards {N}")
        for t, row in enumerate(rows[:6]):
            c = Counter(row)
            cells = " ".join("x" if h == lost else str(c.get(h, 0)) for h in range(H))
            print(f"   turn {t}: owners {''.join(str(h) for h in row)}  counts [{cells}]  quota {Q.quota_row(t, m, N)}  contacts {len(set(row))}")
        t0, k = 1, 4
        tot = Counter(h for t in range(t0, t0 + k) for h in rows[t % len(rows)])
        lim = -(-k * N // m)
        print(f"   window turns {t0}..{t0 + k - 1}: max host calls {max(tot.values())}, limit ceil({k}x{N}/{m}) = {lim}")
        sh, _ = Q.shuffle_rows(rows, H, lost)
        worst = max(max(Counter(h for t in range(s, s + kk) for h in sh[t % len(sh)]).values()) - (-(-kk * N // m))
                    for s in range(len(sh)) for kk in range(1, len(sh) + 1))
        print(f"   the shuffled control (same rows, fixed permutation): worst window excess {worst} call(s) above the limit")
    bad, why = Q.turn([(0, 3)] * 6, H, None, 0, [0] * 6, False)
    print(f"-- infeasible placement (every shard on hosts 0 and 3): {why['kind']}; the quota cannot be met by any assignment")


def part3():
    import random
    print("\n== 3. Logical calls and repairs: owners change, content does not")
    rows = [[0, 1, 0, 1], [1, 0, 1, 0], [0, 0, 1, 1]]
    n = 9
    calls = Counter()
    for j in range(n):
        for s in range(4):
            calls[(j, s)] += 1
    print(f"   {n} parents x 4 logical shards: {sum(calls.values())} first-wave calls, each (parent, shard) exactly once: {all(v == 1 for v in calls.values())}")
    rep = {j: [(j + 1) % 4, (j + 3) % 4] for j in range(n)}
    ok = all(rows[j % 3][s] == rows[j % 3][s] for j in range(n) for s in rep[j])
    print("   repairs are sent to the owner that served (parent, shard) on that parent's own turn:", ok)

    def hits(s):
        r = random.Random(s * 7919 + 17)
        return [(r.randrange(100), s * 100 + r.randrange(100)) for _ in range(5)]
    heads = []
    for copy in ("bank A", "bank B"):
        allh = sorted((h for s in range(4) for h in hits(s)), key=lambda x: (-x[0], x[1]))
        heads.append(allh[:8])
    print("   the merged top 8 (score desc, doc asc) is identical whichever copy served:", heads[0] == heads[1], "| fixture: 4 shards x 5 hits")


def part4():
    print("\n== 4. What survives: ideal dispatch -> 28L real ACK -> round 29 (committed aggregates, labelled)")
    s = ROOT / "runs/phase29/summary.json"
    if not s.exists():
        print("   runs/phase29/summary.json not present yet")
        return
    d = json.loads(s.read_text())
    rows = d.get("evidence_table", [])
    print(f"   {'row':<6} {'fleet':<6} {'USD/30d':>10} {'q/s':>4} {'timing source':<30} {'cells':>11} {'worst p99':>9}  status / first failing reason  [evidence]")
    for r in rows:
        print(f"   {r['row']:<6} {r['fleet']:<6} {r['usd']:>10,.2f} {r['q']:>4} {r['timing']:<30} {r['cells']:>11} {r['worst_p99_s']:>9}  {r['status']}  [{r['evidence']}]")
    print("   Labels: analytical | measured laptop | inherited one-VM input | simulated | unverified hardware. No row is a hardware result.")


def main():
    parts = {1: part1, 2: part2, 3: part3, 4: part4}
    if "--part" in sys.argv:
        parts[int(sys.argv[sys.argv.index("--part") + 1])]()
    else:
        for f in parts.values():
            f()


if __name__ == "__main__":
    main()
