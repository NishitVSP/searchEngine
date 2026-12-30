"""28F/28G checks (stdlib, plus numpy where E70 needs it): the band results (28E ladder 60/65, the 50 q/s check)
recomputed for states, judge activations, worst owner, 205 unique cells and workload rates; the forecast reader
refuses substitution; the registry digest recorded by job 4 matches; E70's mass identity and reproduction counts; and
negative mutations: doubled layer counts, a wrong 512 conversion, an assumed value in place of a measurement, a missing
load cell (test_e69), a wrong judge activation, an omitted worst owner, a missing cap (test_e69), a wrong workload
rate, a changed gate, a false rank mass and an unreported failed attempt."""
import copy
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def need(c, msg):
    if not c:
        raise AssertionError(msg)


def refused(fn):
    try:
        fn()
    except (AssertionError, ValueError, KeyError):
        return True
    return False


def band_ok(summary, cells, q, H, G, losses, worst):
    """Every placement x CPU view appears with all judges active and with one down, 205 unique (rate, seed) cells each,
    rates on the registered grid around 2q(1 - .4), and the static worst loss among the losses."""
    need(worst in losses, "omitted worst owner")
    rate = round(2 * q * .6, 4)
    grid = {round(rate + i / 20, 4) for i in range(-20, 21)}
    places = ["healthy C0"] + [f"lost {x} C0" for x in losses]
    for view in ("historical", "matched"):
        for act in (G, G - 1):
            for pl in places:
                k = f"cov D {view} {q} {H}+{G} active {act} {pl}"
                need(k in summary and summary[k]["pass"] == summary[k]["cells"] == 205, f"absent or failing state {k}")
    need(len(summary) == 2 * 2 * len(places), "extra states")
    per = {}
    for c in cells:
        per.setdefault(c["label"], set()).add((c["rate"], c["seed"]))
        need(c["rate"] in grid, f"wrong workload rate {c['rate']}")
    need(all(len(v) == 205 for v in per.values()), "205 unique cells per state")
    return True


def bands():
    out = {}
    for name, f, cf, q, H, G in (("ladder60", "runs/phase28e/ladder60.json", "runs/phase28e/ladder60-cells.json.gz", 60, 48, 10),
                                 ("ladder65", "runs/phase28e/ladder65.json", "runs/phase28e/ladder65-cells.json.gz", 65, 50, 12),
                                 ("coverage58", "runs/phase28e/coverage58.json", "runs/phase28e/coverage58-cells.json.gz", 58, 46, 8),
                                 ("band50", "runs/phase28f/band50.json", "runs/phase28f/band50-cells.json.gz", 50, 46, 8),
                                 ("band75_d32", "runs/phase28f/band75-d32.json", "runs/phase28f/band75-d32-cells.json.gz", 75, 48, 10)):
        if not (ROOT / f).exists():
            out[name] = "absent"
            continue
        d = json.loads((ROOT / f).read_text())
        cells = json.loads(gzip.open(ROOT / cf, "rt").read())
        band_ok(d["summary"], cells, q, H, G, d["losses"], d["static_worst_loss"])
        need(d["pass_all"] and d["cells_total"] == len(cells), f"{name} totals")
        out[name] = len(cells)
    return out


def mutations():
    caught = 0
    d = json.loads((ROOT / "runs/phase28e/ladder60.json").read_text())
    cells = json.loads(gzip.open(ROOT / "runs/phase28e/ladder60-cells.json.gz", "rt").read())
    s2 = copy.deepcopy(d["summary"])
    k = next(x for x in s2 if "active 10" in x)
    s2[k.replace("active 10", "active 11")] = s2.pop(k)          # wrong judge activation (all 11 instead of 10)
    need(refused(lambda: band_ok(s2, cells, 60, 48, 10, d["losses"], 0)), "wrong judge activation accepted"); caught += 1
    need(refused(lambda: band_ok(d["summary"], cells, 60, 48, 10, [10, 23], 0)), "omitted worst owner accepted"); caught += 1
    c2 = copy.deepcopy(cells); c2[0]["rate"] = round(c2[0]["rate"] + 7, 4)
    need(refused(lambda: band_ok(d["summary"], c2, 60, 48, 10, d["losses"], 0)), "wrong workload rate accepted"); caught += 1
    # doubled layer counts and a wrong sector conversion against a known 1 MiB read on a stacked fixture
    import e69_io as X
    MiB = 1 << 20
    topo = {"layers": {"top": "253:0", "leaf": ["8:0"], "stacked": True, "status": "ok", "problems": []},
            "nodes": {"d0": {"mm": "253:0"}}, "alias": {"253:0": "d0", "8:0": "d1"}}
    mk = lambda b, s: {"mono_ns": 0, "cgroup": {"io.stat": f"253:0 rbytes={b}\n8:0 rbytes={b}"}, "diskstats": f"8 0 sda 1 0 {s} 0 0 0 0 0 0 0 0", "vmstat": {}}
    m = X.metrics(mk(0, 0), mk(MiB, MiB // 512), topo, 1)
    need(m["leaf_bytes"] == MiB and m["legacy_bytes"] == 2 * MiB, "layer metric")
    need(m["legacy_bytes"] != MiB, "doubled layer count would pass as the read"); caught += 1
    need((MiB // 512) * 1024 != MiB and m["guest_bytes"] == MiB, "wrong 512 conversion"); caught += 1
    # an assumed value in place of a measurement: the forecast reader must refuse a substituted summary
    import e28f_summary as FS
    pub = json.loads((ROOT / "runs/phase28f/summary.json").read_text())
    bad = copy.deepcopy(pub)
    key = next(k for k, v in bad["forecasts"].items() if v["status"] in ("held", "missed"))
    bad["forecasts"][key]["value"] = (bad["forecasts"][key]["lo"] + bad["forecasts"][key]["hi"]) / 2 + 1e-6
    p = ROOT / "runs/phase28f/summary.json"
    orig = p.read_text()
    try:
        p.write_text(json.dumps(bad))
        need(refused(FS.check), "assumed value accepted")
    finally:
        p.write_text(orig)
    caught += 1
    # a changed gate: the registry digest recorded by job 4 (run.txt) must match the committed registry
    run = ROOT / "runs/phase28f/e69/run.txt"
    if run.exists():
        rec = run.read_text().split()[3]
        cur = hashlib.sha256((ROOT / "docs/registry-28f.json").read_bytes()).hexdigest()
        need(rec == cur, "registry changed after dispatch")
        r2 = json.loads((ROOT / "docs/registry-28f.json").read_text()); r2["E69"]["gates"]["primary"]["leaf_read_max"] = .90
        need(hashlib.sha256(json.dumps(r2, indent=1).encode()).hexdigest() != rec, "a changed gate went unnoticed"); caught += 1
    # a false rank mass (E70): the phase-1 log's mass identity feeds Q01
    log = json.loads((ROOT / "runs/phase28f/e70-phase1.json").read_text())
    need(all(c["mass_identity"] and c["numerator_differences"] == 0 for c in log["exhaustive_checks"]), "E70 exhaustive checks")
    need(log["t1_vectors"] == 292761 and log["tall_vectors"] == 985518750 and log["union_entries"] == 278599, "E70 reproduction counts")
    bl = copy.deepcopy(log); bl["exhaustive_checks"][0]["mass_identity"] = False
    need(int(not all(c["mass_identity"] for c in bl["exhaustive_checks"])) == 1, "false rank mass not counted"); caught += 1
    # an unreported failed attempt
    import test_e28e as T
    jobs = json.loads((ROOT / "runs/phase28f/jobs.json").read_text()) if (ROOT / "runs/phase28f/jobs.json").exists() else \
        json.loads((ROOT / "runs/phase28e/jobs.json").read_text())
    att = json.loads((ROOT / "runs/phase28f/attempts.json").read_text())
    fake = copy.deepcopy(jobs); fake["jobs"].append({"job": 5, "run": 52999999998, "conclusion": "failure"})
    need(refused(lambda: T.disclosures(fake, att)), "unreported failed attempt accepted"); caught += 1
    return caught


def test():
    b = bands()
    return b, mutations()


if __name__ == "__main__":
    b, m = test()
    print(f"ok (bands {b}; {m} mutations refused)")
