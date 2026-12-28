"""27C E55 fixtures: the joins and scorers refuse the failure modes the directive lists (synthetic data only)."""
import gzip
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e55_heads as H  # noqa: E402
import e55_score as S  # noqa: E402


def _write(d, name, rows):
    with gzip.open(Path(d) / name, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def test_missing_final_row_and_order():
    with tempfile.TemporaryDirectory() as d:
        _write(d, "a.gz", [{"qid": "1"}, {"qid": "2"}])
        _write(d, "b.gz", [{"qid": "1"}])
        try:
            list(H.stream([Path(d) / "a.gz", Path(d) / "b.gz"], ["1", "2"]))
            raise AssertionError("a truncated shard file passed")
        except ValueError:
            pass
        _write(d, "c.gz", [{"qid": "2"}, {"qid": "1"}])
        try:
            list(H.stream([Path(d) / "a.gz", Path(d) / "c.gz"], ["1", "2"]))
            raise AssertionError("a reordered shard file passed")
        except ValueError:
            pass
        _write(d, "e.gz", [{"qid": "1"}, {"qid": "2"}, {"qid": "3"}])
        try:
            list(H.stream([Path(d) / "a.gz", Path(d) / "e.gz"], ["1", "2"]))
            raise AssertionError("an extra row passed")
        except ValueError:
            pass


def test_string_integer_ids():
    # the 27B all-zero bug: a string document ID never matches an integer qrels ID; the scorer converts explicitly
    order = [int(x) for x in ["7", "3", "9"]]
    assert S.mrr10(order, {3}) == .5
    assert S.mrr10(["7", "3"], {3}) == 0.0          # the bug: strings against integers
    assert abs(S.ndcg10([3, 7], {3: 2, 7: 1}) - ((2 ** 2 - 1) + (2 ** 1 - 1) / 1.5849625007211562) / ((2 ** 2 - 1) + (2 ** 1 - 1) / 1.5849625007211562)) < 1e-12
    assert S.ndcg10([7, 3], {3: 2, 7: 1}) < 1.0


def test_counts_and_merge():
    assert S.COUNTS == {"t2ktrain": 1600, "t2kval": 400, "dev": 6980, "dl19": 43, "dl20": 54}
    units = [0.5, 1.0]
    recs = [{"b0": [[10, 4, 100], [8, 2, 101]]}, {"b0": [[5, 1, 200]]}]
    m = H.merge(recs, units, "b0")
    assert [x[3] for x in m] == ["100", "200", "101"]      # -5.0, -5.0 (shard 0 first), -4.0


if __name__ == "__main__":
    test_missing_final_row_and_order()
    test_string_integer_ids()
    test_counts_and_merge()
    print("ok")
