"""E44 §6.2 (27A): hottest-owner read demand on the real E24 placement, first wave plus measured second-wave reads.

decimal MB; λ = 2 q (1 - cache); first-wave f from E38 (direct bench 3.8315 Q+3, 3.0148 Q); repair per contact r from runner
B (keyed probe, true local plan, old proxy); C completions as 8 batches of 8 or 64 singles over distinct shards (measured
per-batch MB); evidence Z is unmeasured (reported as the headroom left for it). Background reserve 0 or 10%.
  e44_capacity.py SUMMARY.json OUT.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from e27a_ref import disk_row  # noqa: E402
import e34_plan as P  # noqa: E402


def main(summary, out):
    S = json.loads(Path(summary).read_text())
    r = lambda k: S[k]["median_mb_per_nonempty"]
    rows = {}
    for label, q, hosts, f, rk, loss_all in (("50 Q+3 46+8", 50, 46, 3.8315, "Q3", True), ("75 Q 46+9", 75, 46, 3.0148, "Q", True),
                                             ("100 Q 60+12", 100, 60, 3.0148, "Q", True)):
        pairs, _ = P.e24_pairs(hosts)
        lam = 2 * q * 0.6
        n = len(pairs)
        for loss in ("healthy", "worst single loss"):
            losses = [None] if loss == "healthy" else list(range(hosts))
            for rname, rv in (("keyed probe", r(f"probe_{rk}")), ("true local", r(f"local_{rk}")), ("old proxy", r(f"proxy_{rk}"))):
                for cname, other_fn in (("no C", lambda a: 0.0), ("C 8x8", lambda a: a * 8 / n * r("complete8_Q3")),
                                        ("C 64x1", lambda a: a * 64 / n * r("complete1_Q3"))):
                    worst = max((disk_row(pairs, l, lam, f, rv, 40, 0.0) for l in losses), key=lambda o: o["a"])
                    a = worst["a"]
                    other = other_fn(a)
                    o = disk_row(pairs, losses[0] if loss == "healthy" else [l for l in losses if disk_row(pairs, l, lam, f, rv)["a"] == a][0], lam, f, rv, 40, other)
                    need = o["need"]
                    rows[f"{label} | {loss} | {rname} | {cname}"] = {
                        "a": a, "need_GB_s": need, "fits_6": need <= 6.0, "fits_6_reserve10": need <= 5.4,
                        "evidence_headroom_MB_per_miss_at_6": (6000 - need * 1000) / lam, "fits": {g: need <= g for g in (3, 4.5, 6, 7.5)}}
    Path(out).write_text(json.dumps(rows, indent=1), newline="\n")
    for k, v in rows.items():
        if "old proxy" in k and "C 8x8" not in k and "C 64x1" not in k or "keyed probe | C 8x8" in k:
            print(f"{k:60s} a {v['a']:5.1f} need {v['need_GB_s']:.3f} GB/s  fits6 {v['fits_6']}  reserve10 {v['fits_6_reserve10']}  Z-headroom {v['evidence_headroom_MB_per_miss_at_6']:.2f} MB/miss")


if __name__ == "__main__":
    main(*sys.argv[1:])
