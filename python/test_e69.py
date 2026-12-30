"""28F E69 fixtures (stdlib only, no device writes): exact parsers, sysfs topology walks (plain partition, dm over a
partition, two dm layers sharing a leaf, split reads over two disks, partition + parent, loop, cycle), layer metrics
that tell a doubled count from doubled real traffic, counter resets and disappearing devices, first-seen devices,
settlement, the readahead helper with a mock adapter (registered values only, restore after an injected fault, readback
in both units, environment refusal), both frozen designs and the arm-to-code map, the cell validity rules (cap, plan,
settings, window), and, on Linux only, the load client's diagnostic hook against a fake server: no settlement delay
inside the timed window."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e69_io as X  # noqa: E402
import e69_ra as RA  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def need(c, msg):
    if not c:
        raise AssertionError(msg)


def raises(fn, exc=Exception):
    try:
        fn()
    except exc:
        return True
    return False


# ---------------------------------------------------------------- sysfs fixtures

class Sys:
    """A fake sysfs: devices as plain directories, /sys/dev/block entries resolved through a dict (no symlinks)."""

    def __init__(self, root):
        self.root = Path(root)
        self.map = {}

    def disk(self, name, mm, parent=None, kind=None, slaves=(), part=False):
        d = (self.map[parent] if parent else self.root / "devices") / name
        d = Path(d)
        d.mkdir(parents=True, exist_ok=True)
        (d / "dev").write_text(mm)
        if part:
            (d / "partition").write_text("1")
        if kind == "dm":
            (d / "dm").mkdir(exist_ok=True)
        if kind == "loop":
            (d / "loop").mkdir(exist_ok=True)
            (d / "loop" / "backing_file").write_text("/x")
        (d / "queue").mkdir(exist_ok=True)
        (d / "queue" / "read_ahead_kb").write_text("128")
        if slaves:
            (d / "slaves").mkdir(exist_ok=True)
            for s in slaves:
                (d / "slaves" / s).mkdir(exist_ok=True)
                (d / "slaves" / s / "dev").write_text(self.mm_of(s))
        self.map[mm] = d
        return d

    def mm_of(self, name):
        for mm, d in self.map.items():
            if d.name == name:
                return mm
        raise KeyError(name)

    def resolve(self, p):
        mm = p.replace("\\", "/").split("/")[-1]
        return str(self.map.get(mm, self.root / "missing"))


def topo_of(S, mm):
    mnt = lambda p: {"maj:min": mm, "fstype": "ext4", "options": "rw,relatime", "target": "/"}
    return X.topology(["/i"], sysfs=str(S.root), mnt=mnt, resolve=S.resolve, dev=lambda p: mm)


def fixtures():
    t = Path(tempfile.mkdtemp(prefix="e69-"))
    try:
        # plain: ext4 on sda1
        S = Sys(t / "plain"); S.disk("sda", "8:0"); S.disk("sda1", "8:1", parent="8:0", part=True)
        T = topo_of(S, "8:1")
        L = T["layers"]
        need(L["top"] == "8:0" and L["leaf"] == ["8:0"] and not L["stacked"] and L["status"] == "ok", f"plain {L}")
        need(T["readahead_gendisk_mm"] == "8:0", "plain readahead gendisk")
        # dm over a partition
        S = Sys(t / "dm"); S.disk("sda", "8:0"); S.disk("sda1", "8:1", parent="8:0", part=True)
        S.disk("dm-0", "253:0", kind="dm", slaves=["sda1"])
        T = topo_of(S, "253:0"); L = T["layers"]
        need(L["top"] == "253:0" and L["leaf"] == ["8:0"] and L["stacked"] and L["status"] == "ok", f"dm {L}")
        dm_topo = T
        # two dm layers sharing a leaf (snapshot: origin and cow on the same disk)
        S = Sys(t / "snap"); S.disk("sda", "8:0"); S.disk("sda1", "8:1", parent="8:0", part=True)
        S.disk("sda2", "8:2", parent="8:0", part=True)
        S.disk("dm-0", "253:0", kind="dm", slaves=["sda1"]); S.disk("dm-1", "253:1", kind="dm", slaves=["sda2"])
        S.disk("dm-2", "253:2", kind="dm", slaves=["dm-0", "dm-1"])
        T = topo_of(S, "253:2"); L = T["layers"]
        need(L["leaf"] == ["8:0"] and L["top"] == "253:2" and L["status"] == "ok", f"snapshot {L}")
        snap_topo = T
        # split over two disks
        S = Sys(t / "split"); S.disk("sda", "8:0"); S.disk("sdb", "8:16")
        S.disk("sda1", "8:1", parent="8:0", part=True); S.disk("sdb1", "8:17", parent="8:16", part=True)
        S.disk("dm-0", "253:0", kind="dm", slaves=["sda1", "sdb1"])
        split_topo = topo_of(S, "253:0")
        need(split_topo["layers"]["leaf"] == ["8:0", "8:16"], "split leaf")
        # partition plus its parent as separate slaves: mixed layers -> unresolved
        S = Sys(t / "mixed"); S.disk("sda", "8:0"); S.disk("sda1", "8:1", parent="8:0", part=True)
        S.disk("dm-0", "253:0", kind="dm", slaves=["sda1", "sda"])
        need(topo_of(S, "253:0")["layers"]["status"] == "unresolved", "mixed parent/partition must be unresolved")
        # loop terminal -> unresolved
        S = Sys(t / "loop"); S.disk("loop0", "7:0", kind="loop"); S.disk("dm-0", "253:0", kind="dm", slaves=["loop0"])
        need("unresolved loop mapping" in topo_of(S, "253:0")["layers"]["problems"], "loop must be unresolved")
        # cycle -> refused
        S = Sys(t / "cycle"); S.disk("sda", "8:0"); S.disk("dm-0", "253:0", kind="dm")
        S.disk("dm-1", "253:1", kind="dm", slaves=["dm-0"])
        (S.map["253:0"] / "slaves").mkdir(); (S.map["253:0"] / "slaves" / "dm-1").mkdir(); (S.map["253:0"] / "slaves" / "dm-1" / "dev").write_text("253:1")
        need(raises(lambda: topo_of(S, "253:0"), X.Bad), "cycle must be refused")
        # cross-filesystem
        need(raises(lambda: X.topology(["/a", "/b"], sysfs=str(t), mnt=lambda p: {"maj:min": "8:1" if p == "/a" else "8:2"},
                                       dev=lambda p: "8:1" if p == "/a" else "8:2"), X.Bad),
             "two filesystems must be refused")
        return dm_topo, snap_topo, split_topo
    finally:
        shutil.rmtree(t, ignore_errors=True)


# ---------------------------------------------------------------- snapshots and metrics

def S_(io, disks):
    ds = "\n".join(f"{int(mm.split(':')[0])} {int(mm.split(':')[1])} d{i} {r} 0 {sec} 0 0 0 0 0 0 0 0" for i, (mm, (r, sec)) in enumerate(disks.items()))
    return {"mono_ns": 0, "cgroup": {"io.stat": "\n".join(f"{mm} " + " ".join(f"{k}={v}" for k, v in rec.items()) for mm, rec in io.items())},
            "diskstats": ds, "vmstat": {}}


def metric_cases(dm_topo, split_topo):
    MB = 1 << 20          # whole sectors
    z = lambda: {"rbytes": 0, "wbytes": 0, "rios": 0, "wios": 0, "dbytes": 0, "dios": 0}
    # doubled count: dm and its disk both report the same 1 MB read; the disk really read 1 MB
    b = S_({"253:0": z(), "8:0": z()}, {"8:0": (0, 0)})
    a = S_({"253:0": dict(z(), rbytes=MB, rios=8), "8:0": dict(z(), rbytes=MB, rios=8)}, {"8:0": (8, MB // 512)})
    m = X.metrics(b, a, dm_topo, 1)
    need(m["legacy_bytes"] == 2 * MB and m["leaf_bytes"] == MB and m["top_bytes"] == MB and m["guest_bytes"] == MB
         and m["amplification"] == 2.0 and m["crosscheck"] == 0.0, f"doubled count {m}")
    # true 2x traffic on a plain stack: no double count, twice the bytes at the disk
    plain = {"layers": {"top": "8:0", "leaf": ["8:0"], "stacked": False, "status": "ok", "problems": []}, "nodes": {"d0": {"mm": "8:1"}},
             "alias": {"8:1": "d0", "8:0": "d1"}}
    b = S_({"8:0": z()}, {"8:0": (0, 0)})
    a = S_({"8:0": dict(z(), rbytes=2 * MB, rios=16)}, {"8:0": (16, 2 * MB // 512)})
    m2 = X.metrics(b, a, plain, 1)
    need(m2["legacy_bytes"] == 2 * MB and m2["leaf_bytes"] == 2 * MB and m2["amplification"] == 1.0, f"true traffic {m2}")
    need(m["amplification"] != m2["amplification"], "the two cases must be distinguished")
    # wrong 512 conversion would break the guest check
    need(abs(m2["guest_bytes"] - 2 * MB) < 1 and m2["crosscheck"] == 0.0, "sector conversion")
    # split reads over two disks
    b = S_({"253:0": z(), "8:0": z(), "8:16": z()}, {"8:0": (0, 0), "8:16": (0, 0)})
    a = S_({"253:0": dict(z(), rbytes=3 * MB), "8:0": dict(z(), rbytes=MB), "8:16": dict(z(), rbytes=2 * MB)},
           {"8:0": (4, MB // 512), "8:16": (8, 2 * MB // 512)})
    m3 = X.metrics(b, a, split_topo, 1)
    need(m3["leaf_bytes"] == 3 * MB and m3["legacy_bytes"] == 6 * MB, f"split {m3}")
    # counter reset, disappearing device, unknown first-seen device, known first-seen device
    need(raises(lambda: X.metrics(a, b, split_topo, 1), X.Bad), "negative delta must be refused")
    need(raises(lambda: X.metrics(S_({"8:0": z(), "8:16": z(), "253:0": z(), "9:9": z()}, {"8:0": (0, 0), "8:16": (0, 0)}), a, split_topo, 1), X.Bad),
         "disappearing device must be refused")
    need(raises(lambda: X.metrics(b, S_({**{k: dict(z()) for k in ("253:0", "8:0", "8:16")}, "9:9": z()}, {"8:0": (0, 0), "8:16": (0, 0)}),
                                  split_topo, 1), X.Bad), "unknown first-seen device must be refused")
    m4 = X.metrics(S_({"253:0": z()}, {"8:0": (0, 0), "8:16": (0, 0)}), a, split_topo, 1)
    need(m4["leaf_bytes"] == 3 * MB, "known first-seen devices start from zero")
    need(raises(lambda: X.metrics(b, S_({"253:0": z(), "8:0": z(), "8:16": z()}, {"8:0": (0, 0)}), split_topo, 1), X.Bad),
         "a leaf disk missing from diskstats must be refused")
    # parser: duplicate record and malformed value
    need(raises(lambda: X.parse_iostat("8:0 rbytes=1\n8:0 rbytes=2"), X.Bad) and raises(lambda: X.parse_iostat("8:0 rbytes=x"), X.Bad), "parser")
    need(X.parse_iostat("8:0 wbytes=1 rbytes=5") == X.parse_iostat("8:0 rbytes=5 wbytes=1"), "order independence")
    return 10


def settle_cases():
    seq = iter([1, 2, 3, 3])
    take = lambda: S_({"8:0": {"rbytes": next(seq)}}, {})
    _, ok, _ = X.settle([], interval=0, max_s=5, take=take, sleep=lambda s: None)
    need(ok, "should settle on two equal snapshots")
    cnt = [0]

    def moving():
        cnt[0] += 1
        return S_({"8:0": {"rbytes": cnt[0]}}, {})
    import time
    _, ok, _ = X.settle([], interval=0.01, max_s=0.05, take=moving, sleep=time.sleep)
    need(not ok, "a moving counter must time out, not settle")
    return 2


# ---------------------------------------------------------------- readahead helper

class Mock:
    def __init__(self, native=256, fail_on=None, drift=False):
        self.v, self.fail_on, self.drift, self.calls = native, fail_on, drift, []

    def check(self):
        pass

    def get(self):
        return (self.v + (2 if self.drift and self.v != 256 else 0), self.v // 2)

    def setra(self, n):
        self.calls.append(n)
        if self.fail_on is not None and n == self.fail_on:
            raise RA.Fail("injected")
        self.v = n


def ra_cases():
    t = Path(tempfile.mkdtemp(prefix="e69ra-"))
    try:
        topo = t / "topo.json"; topo.write_text(json.dumps({"readahead_gendisk_mm": "8:0"}))
        st = t / "state.json"
        env = {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted", "RUNNER_OS": "Linux"}
        need(raises(lambda: RA.init(topo, Mock(), env={}, state=st), RA.Fail), "must refuse outside a hosted runner")
        if not sys.platform.startswith("linux"):
            env = None
        m = Mock()
        if env is not None:
            RA.init(topo, m, env=env, state=st)
        else:
            st.write_text(json.dumps({"mm": "8:0", "native_sectors": 256, "native_kb": 128}))
        need(RA.set_value(64, m, st) == (64, 32) and m.v == 64, "set 64")
        need(RA.restore(m, st) == (256, 128), "restore")
        need(raises(lambda: RA.set_value(100, m, st), RA.Fail), "unregistered value must be refused")
        f = Mock(fail_on=64)
        need(raises(lambda: RA.set_value(64, f, st), RA.Fail) and f.v == 256, "native restored after an injected fault")
        d = Mock(drift=True)
        need(raises(lambda: RA.set_value(128, d, st), RA.Fail) and d.calls[-1] == 256, "readback drift restores native")
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            rc = RA.main(["set", "64;rm"])
        need(rc == 3, "non-numeric value refused by the CLI")
        return 6
    finally:
        shutil.rmtree(t, ignore_errors=True)


# ---------------------------------------------------------------- designs and validity

def design_cases():
    reg = json.loads((ROOT / "docs/registry-28f.json").read_text())
    E = reg["E69"]
    need(E["arms"]["F1"]["code"] == "D" and E["arms"]["D1"]["code"] == "D" and E["arms"]["A"]["code"] == "B", "arm codes (F1 is mode D)")
    need({a: (E["arms"][a]["ra_sectors"], E["arms"][a]["cap_mib"]) for a in ("A", "B1", "C", "D1", "E", "F1")} ==
         {"A": (256, 2906), "B1": (256, 2906), "C": (128, 2906), "D1": (64, 2906), "E": (256, 2615), "F1": (64, 2615)}, "arm settings")
    for b, cells, resp in (("controlled", 72, 108000), ("native", 64, 96000)):
        B = E["branches"][b]
        n = len(B["arms"])
        for co, size in (("measure", 1000), ("load", 2000)):
            R = B["design"][co]
            k = len(R) // n
            need(all(sorted(r) == sorted(B["arms"]) for r in R), f"{b} {co} rows")
            need(set(Counter((i, r[i]) for r in R for i in range(n)).values()) == {k}, f"{b} {co} position balance")
            car = Counter((r[i], r[i + 1]) for r in R for i in range(n - 1))
            need(len(car) == n * (n - 1) and len(set(car.values())) == 1, f"{b} {co} carryover balance")
        need(B["cells"] == cells and sum(len(B["design"][c]) * n for c in ("measure", "load")) == cells, f"{b} cells")
        need(sum(len(B["design"][c]) * n * s for c, s in (("measure", 1000), ("load", 2000))) == resp, f"{b} responses")
        need(B["design"]["load"] == [list(reversed(r)) for r in reversed(B["design"]["measure"])], f"{b} load reversal")
    import e69_account as A
    ref = {"generation": "g"}
    good = {"cohort": "measure", "arm": "E", "block": 1, "requests": 1000, "finished": True, "marks": 1, "cap": 2615 << 20,
            "cap_expected": 2615 << 20, "rc": 0, "unproven": 0, "bypass": 0, "errors": 0, "missing": 0, "oom": 0, "swap": 0, "fallback": 0,
            "ready": {"reuse": True, "engine": "u", "ready": True, "route_model": None, "generation": "g"}, "generation": "g",
            "plan_ok": True, "code": "D", "ra_ok": True, "window_ok": True, "cpu_ns": 1.0, "p99_ms": 1.0, "req_per_s": 1.0}
    need(A.valid(good, "measure", "E", 1, 1000, ref, E["arms"]["E"]), "valid cell")
    for k, v in (("cap", 2906 << 20), ("code", "B"), ("ra_ok", False), ("window_ok", False), ("swap", 1), ("marks", 2)):
        need(not A.valid(dict(good, **{k: v}), "measure", "E", 1, 1000, ref, E["arms"]["E"]), f"invalid {k} accepted")
    return 7


def client_timing():
    """Linux only: the load client against a fake server; the settlement waits fall outside the timed window."""
    if not sys.platform.startswith("linux") or not Path("/proc/diskstats").exists():
        return "skipped (not Linux)"
    t = Path(tempfile.mkdtemp(prefix="e69cli-"))
    try:
        srv = t / "srv.py"
        srv.write_text("""import json, sys, time
rows, marks = [], []
for n, line in enumerate(sys.stdin):
    v = json.loads(line); t = time.monotonic_ns()
    if v.get("op") == "mark":
        marks.append({"at_ns": t, "counters": {"process_cpu_ns": 0, "cgroup": {}}}); continue
    i = v["id"]; time.sleep(0.001)
    print(json.dumps({"id": i, "digest": "x", "proof_ok": True, "bypass": False, "fallback": 0}), flush=True)
    rows.append([i, t, t, t, time.monotonic_ns(), 0])
json.dump({"rows": rows, "marks": marks, "before": {"process_cpu_ns": 0, "cgroup": {}}, "after": {"process_cpu_ns": 0, "cgroup": {}},
           "generation": "g"}, open(sys.argv[1], "w"))
""")
        req = t / "req.jsonl"; req.write_text("".join(json.dumps({"ord": i, "q": "a", "route": [], "budget": 1}) + "\n" for i in range(20)))
        warm = t / "warm.jsonl"; warm.write_text("".join(json.dumps({"q": "a", "route": [], "budget": 1}) + "\n" for _ in range(4)))
        topo = t / "topo.json"; topo.write_text(json.dumps({"layers": {"leaf": []}}))
        wrapper = t / "srvwrap.sh"
        wrapper.write_text(f"#!/bin/sh\necho '{{\"ready\":true,\"generation\":\"g\"}}' 1>&2\nexec {sys.executable} {srv} {t / 'sum.json'}\n")
        wrapper.chmod(0o755)
        env = dict(os.environ, SE_E69_DIAG=str(t / "diag.json"), SE_E69_TOPOLOGY=str(topo))
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "e38_load.py"), "run", "--server", str(wrapper), "--mode", "closed:2",
                            "--requests", str(req), "--warm", str(warm), "--out", str(t / "out.tsv"), "--summary", str(t / "s.json"),
                            "--summary-in", str(t / "sum.json")], env=env, capture_output=True, text=True, timeout=120)
        need(r.returncode == 0, f"client failed: {r.stderr[-400:]}")
        d = json.loads((t / "diag.json").read_text())
        rows = [l.split("\t") for l in (t / "out.tsv").read_text().splitlines()[1:]]
        sends = [int(x[2]) for x in rows]; recvs = [int(x[3]) for x in rows]
        need(d["pre_settled"]["mono_ns"] <= d["mark_sent_ns"] < min(sends), "pre-mark settlement inside the timed window")
        need(max(recvs) <= d["post_immediate"]["mono_ns"] <= d["post_exit"]["mono_ns"] <= d["post_settled"]["mono_ns"], "post settlement order")
        need(d["pre_ok"] in (True, False) and d["pre_wait_s"] >= 0.25, "settlement recorded")
        return "ok"
    finally:
        shutil.rmtree(t, ignore_errors=True)


def test():
    dm, snap, split = fixtures()
    n = metric_cases(dm, split) + settle_cases() + ra_cases() + design_cases()
    return n, client_timing()




def synth_evaluate():
    """All 72 controlled cells through e69_account.evaluate: gates computed, a missing load cell, a wrong cap and a
    contaminated denominator are caught, and the duplicated-accounting verdict follows the layer evidence."""
    import copy
    import e69_account as A
    reg = json.loads((ROOT / "docs/registry-28f.json").read_text())
    E = reg["E69"]
    des = E["branches"]["controlled"]["design"]
    leaf = {"A": 4.0, "B1": 3.6, "C": 3.3, "D1": 3.0, "E": 3.7, "F1": 3.1}
    cpu = {"A": 9.0, "B1": 7.5, "C": 7.5, "D1": 7.6, "E": 7.6, "F1": 7.7}

    def mk(co, j, arm, dup):
        n = 1000 if co == "measure" else 2000
        sp = E["arms"][arm]
        lf = leaf[arm] * (1 + .01 * (j % 3))
        S = {"leaf_MB": lf, "legacy_MB": lf * (2 if dup else 1), "top_MB": lf, "guest_MB": lf * 1.01, "crosscheck": .01, "leaf_rios": 30 * n}
        return {"cohort": co, "arm": arm, "block": j, "requests": n, "finished": True, "marks": 1, "cap": sp["cap_bytes"], "cap_expected": sp["cap_bytes"],
                "rc": 0, "unproven": 0, "bypass": 0, "errors": 0, "missing": 0, "oom": 0, "swap": 0, "fallback": 0, "retried": 5,
                "ready": {"reuse": True, "engine": "u", "ready": True, "route_model": None, "generation": "g"}, "generation": "g",
                "plan_ok": True, "code": sp["code"], "ra_ok": True, "window_ok": True, "cpu_ns": cpu[arm] * n * 1e6,
                "legacy_server_bytes": lf * 1e6 * n, "p99_ms": 100.0, "server_p99_ms": 95.0, "req_per_s": 120.0, "wire_sha256": "w",
                "settled": S, "immediate": dict(S), "pre_ok": True, "post_ok": True}
    meta = {"common": {"measure": {"common_ms": .4}, "load": {"common_ms": .4}}}
    audits = {f"audit-{co}-{a}": {"requests": 1000 if co == "measure" else 2000, "hits": 150000, "prefix": 10, "mismatches": 0, "retries": 5, "fallback": 0}
              for co in ("measure", "load") for a in E["branches"]["controlled"]["arms"]}
    br = {"branch": "controlled"}
    for dup, stacked in ((True, True), (False, False)):
        cal = {"probe_valid": True, "stacked": stacked, "direct": [{"legacy_over_leaf": 2.0 if dup else 1.0}] * 3}
        cells = {f"{co}-{j}-{a}": mk(co, j, a, dup) for co in ("measure", "load") for j, row in enumerate(des[co], 1) for a in row}
        r = A.evaluate(meta, cells, audits, cal, br)
        need(r["complete"] and not r["invalid"] and r["correctness"]["violations"] == 0 and r["accounting"]["primary_valid"], "synthetic clean")
        need(r["correctness"]["rescored_responses"] == 6 * 3000 and r["correctness"]["digest_checked_responses"] == 108000 - 18000, "rescore counts")
        p = r["cohorts"]["measure"]["pairs"]["D1/B1"]
        need(abs(p["leaf"] - 3.0 / 3.6) < 1e-9 and p["lower_leaf_blocks"] == 6, "D1/B1 ratio")
        need(r["gates"]["primary"]["pass"] is True, "primary gate on a clean synthetic win")
        need(r["gates"]["accounting_layers"]["verdict"] == ("duplicated accounting on this VM" if dup else "single-layer reporting on this VM"),
             f"layer verdict {r['gates']['accounting_layers']}")
    caught = 0
    bad = copy.deepcopy(cells); bad.pop("load-4-E")
    need(not A.evaluate(meta, bad, audits, cal, br)["complete"], "missing load cell"); caught += 1
    bad = copy.deepcopy(cells); bad["measure-2-F1"]["cap"] = 2906 << 20
    need("measure-2-F1" in A.evaluate(meta, bad, audits, cal, br)["invalid"], "wrong cap"); caught += 1
    bad = copy.deepcopy(cells); bad["measure-3-B1"]["settled"]["leaf_MB"] = 1e-9
    rb = A.evaluate(meta, bad, audits, cal, br)
    need(rb["cohorts"]["measure"]["pairs"]["D1/B1"]["leaf"] > 1.0 or not rb["gates"]["primary"]["pass"], "contaminated denominator"); caught += 1
    bad = copy.deepcopy(cells); bad["load-5-D1"]["pre_ok"] = False
    need(not A.evaluate(meta, bad, audits, cal, br)["accounting"]["primary_valid"], "warm-up bleed (unsettled mark)"); caught += 1
    return caught


def _test_all():
    n, c = test()
    return n + synth_evaluate(), c


if __name__ == "__main__":
    n, c = _test_all()
    print(f"ok (topology fixtures, layer metrics, settlement, readahead helper, designs, validity, synthetic evaluate; {n} cases; client timing {c})")
