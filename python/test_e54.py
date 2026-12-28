"""27C E54 fixtures: the registered pair gate (directive reference) and the cell validator's refusals."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e54_account as A  # noqa: E402


def test_cost27c():
    z = {s: [dict(id=i + 1, valid=True, paid=.89, rust=.88, io=.95, p99=1.0) for i in range(n)] for s, n in (("measure", 5), ("load", 2))}
    assert A.cost27c("I0", z)
    z["measure"][0]["rust"] = 1.01
    assert A.cost27c("I0", z)
    z["measure"][1]["rust"] = 1.01
    assert not A.cost27c("I0", z)
    assert A.cost27c("I3", z)
    z["load"][0]["io"] = 0
    assert not A.cost27c("I3", z)
    z["load"].pop()
    assert not A.cost27c("I3", z)


def test_pair_gate_refuses_malformed():
    base = {s: [dict(id=i + 1, valid=True, paid=1.0, rust=1.0, io=1.0, p99=1.0) for i in range(n)] for s, n in (("measure", 5), ("load", 2))}
    assert A.cost27c("I3", base)
    for mut in (lambda z: z["measure"].append(dict(z["measure"][0])), lambda z: z["measure"][2].__setitem__("valid", False),
                lambda z: z["measure"][3].__setitem__("id", 9), lambda z: z["load"][1].__setitem__("p99", float("nan"))):
        z = json.loads(json.dumps(base))
        mut(z)
        assert not A.cost27c("I3", z)
    try:
        A.cost27c("I9", base)
        raise AssertionError("accepted")
    except ValueError:
        pass


def test_validate_refuses_missing_cell():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "cells").mkdir()
        class Args:
            root, name, cohort, kind, budget, model_fnv = d, "I3-primary-p1-I", "measure", "I", "Q3", "0"
        try:
            A.validate(Args)
        except SystemExit as e:
            assert e.code == 5
            assert not json.loads((Path(d) / "cells/I3-primary-p1-I.valid.json").read_text())["ok"]
            return
        raise AssertionError("a missing cell validated")


if __name__ == "__main__":
    test_cost27c()
    test_pair_gate_refuses_malformed()
    test_validate_refuses_missing_cell()
    print("ok")
