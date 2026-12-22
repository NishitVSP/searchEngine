"""Synthetic tests for the preregistration. No data files, network or model loads."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_cost import limit, quote  # noqa: E402
from e10_gates import REG, scorecard, slope  # noqa: E402
from e10_oracle import self_test  # noqa: E402


def test_point_gates():
    m = {"e_usd": 29000, "final_usd": 32000}
    for i, name in enumerate(["dl19", "dl20", "dev", "dl21", "dl22"]):
        sizes = REG["v1"]["n"] if i < 3 else REG["v2"]["n_nominal"]
        h, r = [REG["reference_floors_v1"][k][i] if i < 3 else .4 for k in ("full", "routed")]
        m[name] = [dict(
            n=n, rep_full=h, rep_routed=r, bm=[.506, .477, .184, .43, .26][i],
            e_full=h+.02, e_routed=h+.018, final_full=h, final_routed=r,
            r160_e=.604, r160_l=.6, r1000_e=.8, r1000_l=.79, r160_xeq=.602, w_full=h+.01
        ) for n in sizes]
    a = scorecard(m)
    gates = ["improvement", "first_stage_scale", "scale", "positive_endpoints", "contribution", "under_budget"]
    assert all(a[k] for k in gates + ["replication", "absolute_own", "noninferior_bm"]), a
    assert not a["absolute_bm"]
    m["e_usd"] = 35000
    m["dl21"][-1]["r160_e"] = .4
    m["dl22"][-1]["e_full"] = .2
    a = scorecard(m)
    assert not any(a[k] for k in gates), a
    assert abs(slope([10, 100, 1000], [.30, .33, .36])-.03) < 1e-10
    assert slope(REG["v1"]["n"], [.02]*4) == 0.0


def test_cost():
    for q, usd in [(50, 29657), (100, 47144)]:
        assert round(quote(q, .95)["total"]) == usd
        r = limit(q)
        assert quote(q, r-.000001)["total"] < 30000 <= quote(q, r+.000001)["total"]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O to enable assertions")
    self_test()
    test_point_gates()
    test_cost()
    print("OK: synthetic pass and fail decisions, flat and rising slopes, costs and budget cliffs")
