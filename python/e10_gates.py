"""Point-estimate E10 scorecard. Usage: python -I python/e10_gates.py measurements.json

See E10.md D3 for the schema. No imputations, tolerances only on replication.
The script does not decide engineering validity, uncertainty or transfer.
"""
import json
import math
import sys
from pathlib import Path
from statistics import fmean

REG = json.loads((Path(__file__).resolve().parents[1] / "docs/e10.json").read_text(encoding="utf-8"))
G = REG["gates"]


def slope(ns, ys):
    xs = [math.log10(n) for n in ns]
    center = fmean(xs)
    if len(xs) != len(ys) or len(xs) < 2 or len(set(xs)) < 2:
        raise ValueError("a paired slope needs at least two distinct sizes")
    if min(ys) == max(ys):
        return 0.0
    y_mean = fmean(ys)
    return math.fsum((x-center)*(y-y_mean) for x, y in zip(xs, ys, strict=True)) / math.fsum(
        (x-center)**2 for x in xs
    )


def checked(value, upper=1):
    if type(value) not in (float, int) or not math.isfinite(value) or not 0 <= value <= upper:
        raise ValueError(f"out of range: {value!r}")
    return value


def delta(row, a, b):
    return checked(row[a]) - checked(row[b])


def scorecard(data):
    diffs, own, bm, r1, r2, deep, equiv = [], [], [], [], [], [], []
    scales, first_scales, endpoint, replicate = [], [], [], []
    details = {}
    for version in ("v1", "v2"):
        spec = REG[version]
        for i, dataset in enumerate(spec["sets"]):
            rows = data[dataset]
            ns = [r["n"] for r in rows]
            if any(type(n) is not int or n <= 0 for n in ns) or sorted(set(ns)) != ns:
                raise ValueError(f"invalid sizes: {dataset}")
            if version == "v1" and ns != spec["n"]:
                raise ValueError(f"wrong v1 ladder: {dataset}")
            if version == "v2" and (len(ns) != 3 or ns[-1] != spec["n_nominal"][-1] or
                                    any(abs(n/m-1) > .01 for n, m in zip(ns, spec["n_nominal"]))):
                raise ValueError(f"wrong v2 ladder: {dataset}")
            out = details[dataset] = {}
            end = rows[-1]
            for mode in ("full", "routed"):
                e, f = "e_"+mode, "final_"+mode
                advantage = [delta(row, e, f) for row in rows]
                gain = [delta(row, e, "bm") for row in rows]
                b_gain = slope(ns, gain)
                b_adv = slope(ns, advantage)
                scales.append(b_gain >= 0 or b_adv >= 0)
                endpoint.append(advantage[-1] > 0)
                out[mode] = dict(slope_gain=b_gain, slope_advantage=b_adv,
                                 slope_final_gain=slope(ns, [delta(r, f, "bm") for r in rows]),
                                 endpoint_advantage=advantage[-1])
                if version == "v1":
                    floor = REG["reference_floors_v1"][mode][i]
                    rerun = checked(end["rep_"+mode])
                    replicate.append(abs(rerun-floor) <= G["replication_tolerance"])
                    diffs.append(end[e] - max(floor, rerun))
            d = [delta(r, "r160_e", "r160_l") for r in rows]
            out["slope_r160"] = slope(ns, d)
            out["slope_r1000"] = slope(ns, [delta(r, "r1000_e", "r1000_l") for r in rows])
            if version == "v1":
                replicate.append(abs(end["bm"] - (.506, .477, .184)[i]) <= G["replication_tolerance"])
                own.append(delta(end, "e_routed", "e_full"))
                bm.append(delta(end, "e_routed", "bm"))
                r1.append(d[-1])
            else:
                first_scales.append(out["slope_r160"] >= 0)
                r2.append(d[-1])
                deep.append(delta(end, "r1000_e", "r1000_l"))
                equiv.append(delta(end, "r160_e", "r160_xeq"))
    if [r["n"] for r in data["dl21"]] != [r["n"] for r in data["dl22"]]:
        raise ValueError("v2 sets require identical membership")
    price, old = (checked(data[k], math.inf) for k in ("e_usd", "final_usd"))
    if not price or not old:
        raise ValueError("unpriced methods do not pass")
    cap = min(old, G["historical_routed_usd"])
    dev = data["dev"][-1]
    parity = G["absolute_gap"]
    budget = price < G["budget_usd_strictly_below"]
    return dict(
        details=details, replication=all(replicate),
        six_deltas=diffs, improvement=min(diffs) > 0 and price <= cap,
        match=min(diffs) >= -G["match_max_loss"] and price <= cap*(1-G["clear_saving_fraction"]) and budget,
        under_budget=budget, absolute_own=max(map(abs, own)) <= parity,
        absolute_bm=max(map(abs, bm)) <= parity, noninferior_bm=min(bm) >= -parity,
        noninferior_own=min(own) >= -parity,
        contribution=(min(r2) >= G["minimum_v2_full_recall160_gain_each"] and
                      fmean(r2) >= G["minimum_v2_mean_recall160_gain"] and
                      fmean(deep) > G["minimum_v2_full_mean_recall1000_gain_exclusive"] and
                      fmean(equiv) > G["minimum_v2_full_mean_recall160_gain_vs_equal_count_X_exclusive"] and
                      min(r1) >= G["minimum_v1_full_recall160_gain_each"] and
                      delta(dev, "e_full", "w_full") >= G["minimum_v1_full_dev_mrr_gain_vs_W"]),
        scale=all(scales), positive_endpoints=all(endpoint), first_stage_scale=all(first_scales),
    )


if __name__ == "__main__":
    print(json.dumps(scorecard(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))), indent=2))
