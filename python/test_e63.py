"""28C E63 fixtures (standard library only): the exact mixed merge, the opportunity bound and the survival DP against
brute-force enumeration of every mask, plus the adversarial cases the registration names. Raises (never assert)."""
import itertools
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e63_merge as M  # noqa: E402


def need(c, msg):
    if not c:
        raise AssertionError(msg)


def topk(rows, shard, unit, k):
    return sorted(rows, key=lambda r: M.key(r, shard, unit))[:k]


def fixture(rng, S, k):
    """Each shard: docs in ranges 0..5; B covers a range set, A swaps one range (sometimes identical, sometimes empty)."""
    local, units, ext = [], [], 1000
    for s in range(S):
        unit = rng.choice([0.5, 1.0, 0.25, 0.75])
        units.append(unit)
        docs = []
        for i in range(rng.randint(0, 3 * k)):
            docs.append((rng.randint(0, 8), i, ext, rng.randint(0, 5)))   # small scores: many ties
            ext += 1
        rb = set(rng.sample(range(6), rng.randint(0, 4)))
        ra = set(rb) if rng.random() < .2 else (set(rb) - {max(rb, default=0)}) | {rng.randint(0, 5)}
        b = topk([d[:3] for d in docs if d[3] in rb], s, unit, k)
        a = topk([d[:3] for d in docs if d[3] in ra], s, unit, k)
        local.append([b, a])
    return local, units


def brute(local, units, k):
    """For every mask: the full merge order of all listed rows (untruncated) and the global top k."""
    S = len(local)
    out = {}
    for bits in itertools.product((0, 1), repeat=S):
        full = sorted((M.key(r, s, units[s]), int(r[2])) for s in range(S) for r in local[s][bits[s]])
        out[bits] = ([e for _, e in full], [e for _, e in full[:k]])
    return out


def check_fixture(local, units, k):
    S = len(local)
    L = [[M.Local(local[s][a], s, units[s], k) for a in (0, 1)] for s in range(S)]
    bf = brute(local, units, k)
    for bits, (_, head) in bf.items():
        need([e for _, e in M.mixed_head(local, units, list(bits), k)] == head, "mixed head")
        need(M.head_ext(L, list(bits), k) == head, "head_ext")
    exts = {int(r[2]) for s in range(S) for a in (0, 1) for r in local[s][a]}
    for e in sorted(exts):
        br, wit = M.best_rank(L, e)
        ranks = [full.index(e) + 1 for full, _ in bf.values() if e in full]
        need(br == min(ranks), f"best rank {br} vs {min(ranks)}")
        need(bf[tuple(wit)][0].index(e) + 1 == br, "witness mask")
        c = M.survival_counts(L, e, k)
        w = M.marginal(c, k)
        for i in range(S):
            for a in (0, 1):
                n = sum(1 for bits, (_, head) in bf.items() if bits[i] == a and e in head)
                need(w[i][a] == n, f"DP ways shard {i} action {a}: {w[i][a]} vs {n}")
    return len(exts)


def test_random():
    rng = random.Random(63001)
    n = targets = 0
    while n < 500:
        S, k = rng.randint(1, 7), rng.choice([1, 2, 3, 5, 8])
        local, units = fixture(rng, S, k)
        targets += check_fixture(local, units, k)
        n += 1
    need(targets > 2000, "too few targets exercised")
    return n, targets


def test_adversarial():
    k = 3
    # tie after unit conversion: shard 0 score 2 x .5 equals shard 1 score 1 x 1.0; shard 0 wins on shard ID
    local = [[[(2, 0, 10)], [(2, 0, 10)]], [[(1, 0, 20)], [(1, 0, 20)]]]
    need([e for _, e in M.mixed_head(local, [.5, 1.0], [0, 0], 2)] == [10, 20], "tie order after units")
    # a positive present only in A; a benefit caused entirely on a non-owner shard (A removes competitors there)
    local = [[[(5, 0, 1), (4, 1, 2), (3, 2, 3)], [(5, 0, 1), (4, 1, 2), (3, 2, 3)]],
             [[(9, 0, 4), (8, 1, 5), (7, 2, 6)], [(2, 9, 7)]],
             [[], [(6, 0, 8)]]]
    L = [[M.Local(local[s][a], s, 1.0, k) for a in (0, 1)] for s in range(3)]
    need(M.best_rank(L, 8)[1][2] == 1, "A-only positive needs A on its owner")
    c = M.survival_counts(L, 1, k)
    w = M.marginal(c, k)
    need(w[0][0] == w[0][1] and w[1][1] > w[1][0], "benefit on a non-owner shard")
    # an absent positive on an empty shard contributes nothing; rank 160 vs 161
    need(M.best_rank(L, 999) == (None, None), "absent document")
    rows = [(1000 - i, i, 5000 + i) for i in range(160)]
    L1 = [[M.Local(rows, 0, 1.0), M.Local(rows, 0, 1.0)], [[M.Local([(2000, 0, 1)], 1, 1.0)][0], M.Local([], 1, 1.0)]]
    need(M.best_rank(L1, 5159)[0] == 160, "rank 160 reachable")
    c = M.survival_counts(L1, 5159)
    need(M.survives(c, [0, 1]) and not M.survives(c, [0, 0]), "rank 160 vs 161 at the cutoff")
    # contradictory ownership refuses; a masked no-op (identical actions) has equal ways
    bad = [[M.Local([(5, 0, 1)], 0, 1.0), M.Local([], 0, 1.0)], [M.Local([(4, 0, 1)], 1, 1.0), M.Local([], 1, 1.0)]]
    try:
        M.best_rank(bad, 1)
        raise AssertionError("contradictory ownership accepted")
    except ValueError:
        pass
    same = [[M.Local([(5, 0, 1)], 0, 1.0)] * 2, [M.Local([(4, 0, 2)], 1, 1.0)] * 2]
    w = M.marginal(M.survival_counts(same, 2, 1), 1)
    need(w[0][0] == w[0][1] and w[1][0] == w[1][1], "masked no-op")
    # a mixed winner absent from both pure global heads
    local = [[[(9, 0, 1), (8, 1, 2)], [(3, 5, 3)]], [[(1, 0, 4)], [(9, 0, 5), (8, 1, 6)]]]
    pure0 = [e for _, e in M.mixed_head(local, [1, 1], [0, 0], 2)]
    pure1 = [e for _, e in M.mixed_head(local, [1, 1], [1, 1], 2)]
    mixed = [e for _, e in M.mixed_head(local, [1, 1], [1, 0], 2)]
    need(3 in mixed and 3 not in pure0 + pure1, "mixed winner absent from both pure heads")
    # an unordered local list refuses
    try:
        M.Local([(1, 0, 1), (2, 1, 2)], 0, 1.0)
        raise AssertionError("unordered list accepted")
    except ValueError:
        pass


# ---------------------------------------------------------------- published-result validators (stdlib, run under -O)

ROOT = Path(__file__).resolve().parents[1]
P28 = ROOT / "runs/phase28c"


def validate(S, A, rows, reg):
    """Recompute every published predicate and aggregate of 28C from the committed files; raise on any disagreement."""
    import json as _j  # noqa: F401
    arms = ["B", "A", "L", "M", "R3", "H"]
    n = len(rows["mrr_B"])
    need(n == 1600 and all(len(rows[f"mrr_{x}"]) == n and len(rows[f"hit_{x}"]) == n for x in arms), "per-query arrays")
    mean = lambda v: sum(v) / len(v)
    for x in arms:
        need(abs(mean(rows[f"mrr_{x}"]) - S["arms"][x]["mrr10"]) < 1e-9, f"MRR {x}")
        need(sum(rows[f"hit_{x}"]) == S["arms"][x]["positive_bearing"], f"positive-bearing {x}")
        need(abs(mean(rows[f"U_{x}"]) - S["arms"][x]["proxy_U"]) < 1e-9, f"proxy {x}")
    for k, v in S["diffs"].items():
        x, y = k.split("-")
        d = [a - b for a, b in zip(rows[f"mrr_{x}"], rows[f"mrr_{y}"])]
        need(abs(mean(d) - v["mean"]) < 1e-9, f"difference {k}")
        need((sum(t > 0 for t in d), sum(t == 0 for t in d), sum(t < 0 for t in d)) == (v["wins"], v["ties"], v["losses"]), f"w/t/l {k}")
        need(sum(rows[f"hit_{x}"]) - sum(rows[f"hit_{y}"]) == v["net_hits"], f"net hits {k}")
        for f in range(5):
            df = [t for t, g in zip(d, rows["fold"]) if g == f]
            need(abs(mean(df) - v["folds"][f]) < 1e-9, f"fold {k} {f}")
    gA = {"identity_and_exactness": A["controls_ok"], "new_reachable_ge_8": A["new_reachable"] >= 8,
          "lexical_top10_changes_ge_40": A["lexical_top10_changes"] >= 40}
    need(all(A["gate_A"][k] == v for k, v in gA.items()) and A["gate_A"]["pass"] == all(gA.values()), "gate A")
    need(A["controls_ok"] == (A["visits_B"] == 255792 and A["domain_mismatch"] == 0 and A["B_head_vs_27C"] == 0 and A["R3_head_vs_27C"] == 0
                              and A["ext_conflicts"] == 0 and A["witness_fail"] == 0 and A["pos_bearing_B"] == 1090 and A["pos_bearing_R3"] == 1060),
         "gate A controls")
    D, U = S["diffs"], {x: S["arms"][x]["proxy_U"] for x in arms}
    tr = S["train"]
    gB = {"M-B_mrr_ge_.0010": D["M-B"]["mean"] >= .0010, "M-B_net_hits_ge_0": D["M-B"]["net_hits"] >= 0,
          "folds_nonneg_ge_3": sum(f >= 0 for f in D["M-B"]["folds"]) >= 3, "M-B_p5_ge_-.0015": D["M-B"]["pct"][1] >= -.0015,
          "M-A_mrr_ge_.0005": D["M-A"]["mean"] >= .0005, "M-L_mrr_ge_.0005": D["M-L"]["mean"] >= .0005, "M-L_proxy_gt_0": U["M"] - U["L"] > 0,
          "swap_fraction_in_[.02,.60]": .02 <= tr["M_swap_fraction"] <= .60, "controls_ok": S["controls"]["ok"]}
    need(S["decision_B"]["checks"] == gB and S["decision_B"]["pass"] == all(gB.values()), "decision B")
    need(tr["new_reachable"] == A["new_reachable"] and tr["lexical_top10_changes"] == A["lexical_top10_changes"], "train vs audit")
    need(tr["M_minus_B_mrr"] == D["M-B"]["mean"] and tr["A_minus_B_hits"] == D["A-B"]["net_hits"], "train endpoints")
    for f in reg["forecasts"]:
        got = S["forecasts"][f["id"]]
        grp, k = f["path"].split(".")
        if grp == "train":
            v = tr[k]
            need(got.get("value") == v and got["status"] == ("held" if f["lo"] <= v <= f["hi"] else "missed"), f"forecast {f['id']}")
        else:
            need(got["status"] == "not_triggered" and not S["decision_B"]["pass"], f"forecast {f['id']}")
    t = S["forecast_tally"]
    need(t["held"] == sum(v["status"] == "held" for v in S["forecasts"].values()) and t["held"] + t["missed"] + t["not_triggered"] == 17, "tally")
    return True


def load_published():
    import gzip
    import json as j
    S = j.loads((P28 / "summary.json").read_text())
    A = j.loads((P28 / "e63a.json").read_text())
    rows = j.load(gzip.open(P28 / "e63-per-query-train.json.gz", "rt"))
    reg = j.loads((ROOT / "docs/registry-28c.json").read_text())
    return S, A, rows, reg


def test_published():
    import copy
    S, A, rows, reg = load_published()
    validate(S, A, rows, reg)
    muts = {"saved count": lambda S, A, r: A.__setitem__("new_reachable", 7),
            "predicate": lambda S, A, r: S["decision_B"].__setitem__("pass", True),
            "forecast": lambda S, A, r: S["forecasts"]["28C-F08"].__setitem__("status", "missed"),
            "per-query score": lambda S, A, r: r["mrr_M"].__setitem__(0, r["mrr_M"][0] + .5),
            "fold swap": lambda S, A, r: r.__setitem__("fold", r["fold"][1:] + r["fold"][:1]),
            "boundary": lambda S, A, r: S["train"].__setitem__("new_reachable", 66)}
    caught = 0
    for name, m in muts.items():
        s2, a2, r2 = copy.deepcopy(S), copy.deepcopy(A), copy.deepcopy(rows)
        m(s2, a2, r2)
        try:
            validate(s2, a2, r2, reg)
        except AssertionError:
            caught += 1
            continue
        raise AssertionError(f"mutation not caught: {name}")
    return caught


if __name__ == "__main__":
    n, t = test_random()
    test_adversarial()
    c = test_published() if (P28 / "summary.json").exists() else 0
    print(f"ok ({n} random fixtures, {t} targets, every mask enumerated; published 28C results recomputed, {c} mutations refused)")
