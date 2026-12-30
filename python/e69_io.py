"""28F E69 (REGISTRY-28F.md): storage accounting for the served shard benchmark.

Device topology of the filesystem that holds the index, exact parsers for cgroup v2 io.stat and /proc/diskstats keyed
by major:minor, per-layer read metrics, I/O settlement, and the calibration probes. Pure stdlib. Opt-in: nothing here
runs unless a runner or the load client asks for it.

Layers (decimal MB per successful timed request, n = cohort size):
  legacy = sum of rbytes deltas over every io.stat record (the E54/E65 metric)
  top    = io.stat rbytes at the gendisk of the mounted (filesystem-facing) device
  leaf   = io.stat rbytes summed over one disjoint backing boundary: the distinct whole disks at the bottom of the stack
  guest  = /proc/diskstats sectors read x 512 summed over the same distinct whole disks (includes unrelated guest I/O)

  e69_io.py topology --paths P [P ...] --out FILE          (sysfs walk; sanitized aliases, no paths or serials)
  e69_io.py snap --out FILE                                  (this process's cgroup + diskstats + vmstat)
  e69_io.py probe --kind direct|mmap|idle --file F --topology T --out FILE [--seconds S]
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

SECTOR = 512
IOSTAT_KEYS = ("rbytes", "wbytes", "rios", "wios", "dbytes", "dios")


class Bad(ValueError):
    pass


def need(c, msg):
    if not c:
        raise Bad(msg)


# ---------------------------------------------------------------- parsers (exact, keyed, order-independent)

def parse_iostat(text):
    """cgroup v2 io.stat: 'MAJ:MIN rbytes=.. wbytes=.. rios=.. ...' -> {mm: {key: int}}; unknown keys are kept."""
    out = {}
    for line in (text or "").splitlines():
        f = line.split()
        if not f:
            continue
        mm = f[0]
        need(":" in mm and all(x.isdigit() for x in mm.split(":")), f"io.stat device field {mm!r}")
        need(mm not in out, f"duplicate io.stat record {mm}")
        rec = {}
        for kv in f[1:]:
            k, _, v = kv.partition("=")
            need(v.isdigit(), f"io.stat value {kv!r}")
            rec[k] = int(v)
        out[mm] = rec
    return out


def parse_diskstats(text):
    """/proc/diskstats -> {mm: {name, reads, sectors_read, ms_reading, writes, sectors_written}} (fields 4, 6, 7, 8, 10)."""
    out = {}
    for line in (text or "").splitlines():
        f = line.split()
        if len(f) < 14:
            continue
        mm = f"{int(f[0])}:{int(f[1])}"
        need(mm not in out, f"duplicate diskstats record {mm}")
        out[mm] = {"name": f[2], "reads": int(f[3]), "sectors_read": int(f[5]), "ms_reading": int(f[6]),
                   "writes": int(f[7]), "sectors_written": int(f[9])}
    return out


# ---------------------------------------------------------------- topology

def _read(p):
    return Path(p).read_text().strip()


def node(mm, sysfs="/sys", resolve=os.path.realpath):
    """One block device by major:minor: name, kind, whole-disk gendisk, slaves. `resolve` maps the /sys/dev/block entry
    to its device directory (os.path.realpath on a live system; a dict lookup in the fixtures)."""
    real = Path(resolve(f"{sysfs}/dev/block/{mm}"))      # a string: "M:m" must never be read as a drive letter
    need(real.exists(), f"no sysfs node for {mm}")
    name = real.name
    part = (real / "partition").exists()
    whole = real.parent.name if part else name
    whole_mm = _read(real.parent / "dev") if part else mm
    kind = "partition" if part else ("dm" if (real / "dm").exists() else ("loop" if name.startswith("loop") else
                                     ("md" if (real / "md").exists() else "disk")))
    sl = real / "slaves"
    slaves = sorted(_read(sl / s / "dev") for s in os.listdir(sl)) if sl.is_dir() else []
    return {"mm": mm, "name": name, "kind": kind, "gendisk": whole, "gendisk_mm": whole_mm, "slaves": slaves,
            "loop_backing": (real / "loop" / "backing_file").exists()}


def walk(mm, sysfs="/sys", resolve=os.path.realpath):
    """Recursive walk through slaves from the mounted device; partitions map to their gendisk. Rejects cycles."""
    nodes, edges = {}, []

    def go(x, stack):
        need(x not in stack, f"topology cycle at {x}")
        if x in nodes:
            return
        n = node(x, sysfs, resolve)
        nodes[x] = n
        for s in n["slaves"]:
            edges.append([x, s])
            go(s, stack | {x})
    go(mm, frozenset())
    return nodes, edges


def layers(top_mm, nodes, edges):
    """top = gendisk of the mounted device; leaf = distinct gendisks of the terminal devices; status of the boundary."""
    top = nodes[top_mm]
    terminals = [n for n in nodes.values() if not n["slaves"]]
    leaf = sorted({n["gendisk_mm"] for n in terminals})
    problems = []
    for n in terminals:
        if n["kind"] == "loop" or n["loop_backing"]:
            problems.append("unresolved loop mapping")
    if not leaf:
        problems.append("no terminal device")
    if any(n["kind"] == "partition" for n in terminals) and any(n["kind"] != "partition" and n["mm"] in leaf for n in terminals):
        problems.append("mixed parent/partition accounting")
    # a leaf gendisk that is also an intermediate (parent) of another leaf would mix layers
    parents = {a for a, _ in edges}
    if any(x in parents for x in leaf):
        problems.append("leaf gendisk is also a stacked parent")
    stacked = top["gendisk_mm"] not in leaf
    return {"top": top["gendisk_mm"], "leaf": leaf, "stacked": stacked, "status": "ok" if not problems else "unresolved",
            "problems": sorted(set(problems))}


def findmnt(path):
    r = subprocess.run(["findmnt", "-J", "-T", str(path), "-o", "SOURCE,TARGET,FSTYPE,OPTIONS,MAJ:MIN"], capture_output=True, text=True)
    need(r.returncode == 0, f"findmnt failed for a mapped file ({r.stderr.strip()[:80]})")
    fs = json.loads(r.stdout)["filesystems"]
    need(len(fs) == 1, "findmnt: not exactly one filesystem")
    return fs[0]


def devof(p):
    st = os.stat(p)
    return f"{os.major(st.st_dev)}:{os.minor(st.st_dev)}"


def topology(paths, sysfs="/sys", mnt=findmnt, resolve=os.path.realpath, dev=devof):
    """The single filesystem holding every given file, its device stack, layers and the readahead-bearing gendisk.
    Output is sanitized: devices become aliases d0 (the mounted device), d1, ...; no paths, serials or UUIDs."""
    devs = set()
    mounts = []
    for p in paths:
        mm = dev(p)
        m = mnt(p)
        need(m.get("maj:min") == mm, f"st_dev {mm} differs from findmnt {m.get('maj:min')} (overlay or bind?)")
        devs.add(mm)
        mounts.append(m)
    need(len(devs) == 1, "index files span more than one filesystem")
    mm = devs.pop()
    nodes, edges = walk(mm, sysfs, resolve)
    lay = layers(mm, nodes, edges)
    top_node = nodes[mm]
    ra = Path(resolve(f"{sysfs}/dev/block/{top_node['gendisk_mm']}")) / "queue/read_ahead_kb"
    order = [mm] + sorted(x for x in nodes if x != mm)
    alias = {x: f"d{i}" for i, x in enumerate(order)}
    for x in (lay["top"], *lay["leaf"]):
        alias.setdefault(x, f"d{len(alias)}")
    m = mounts[0]
    opts = [o for o in m.get("options", "").split(",") if o.split("=")[0] in ("ro", "rw", "relatime", "noatime", "discard", "data", "commit")]
    return {"mounted": mm, "fstype": m.get("fstype"), "options": opts, "mount_is_root": m.get("target") == "/",
            "nodes": {alias[x]: {"mm": x, "kind": n["kind"], "gendisk": alias.setdefault(n["gendisk_mm"], f"d{len(alias)}"),
                                 "slaves": [alias[s] for s in n["slaves"]]} for x, n in nodes.items()},
            "edges": [[alias[a], alias[b]] for a, b in edges], "alias": alias, "layers": lay,
            "readahead_gendisk_mm": top_node["gendisk_mm"], "read_ahead_kb": int(_read(ra)) if ra.exists() else None,
            "page_size": os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else None}


# ---------------------------------------------------------------- snapshots, settlement and metrics

def cgroup_dir():
    for line in Path("/proc/self/cgroup").read_text().splitlines():
        if line.startswith("0::"):
            return Path("/sys/fs/cgroup") / line[3:].lstrip("/")
    raise Bad("no cgroup v2 entry")


def snap(cg=None):
    cg = cg or cgroup_dir()
    out = {"mono_ns": time.monotonic_ns(), "cgroup": {}}
    for f in ("io.stat", "memory.current", "memory.peak", "memory.max", "memory.swap.max", "memory.stat", "memory.events",
              "memory.pressure", "io.pressure", "cpu.stat"):
        try:
            out["cgroup"][f] = (cg / f).read_text()
        except OSError:
            pass
    out["diskstats"] = Path("/proc/diskstats").read_text()
    vm = {}
    for line in Path("/proc/vmstat").read_text().splitlines():
        k, v = line.split()
        if k in ("pgmajfault", "pgpgin", "workingset_refault_file", "pgfault"):
            vm[k] = int(v)
    out["vmstat"] = vm
    return out


def relevant(s, disks):
    io = parse_iostat(s["cgroup"].get("io.stat", ""))
    ds = parse_diskstats(s["diskstats"])
    return ({k: (v.get("rbytes", 0), v.get("rios", 0)) for k, v in io.items()},
            {k: (ds[k]["reads"], ds[k]["sectors_read"]) for k in disks if k in ds})


def settle(disks, interval=.25, max_s=5.0, take=snap, sleep=time.sleep):
    """Poll until two consecutive relevant I/O snapshots `interval` apart are equal, up to max_s. Returns the last
    snapshot, whether it settled, and the time waited. A stable last sample at the deadline is not a settlement."""
    t0 = time.monotonic()
    prev = take()
    while True:
        sleep(interval)
        cur = take()
        if relevant(cur, disks) == relevant(prev, disks):
            return cur, True, time.monotonic() - t0
        if time.monotonic() - t0 >= max_s:
            return cur, False, time.monotonic() - t0
        prev = cur


def deltas(before, after, known):
    """Per-device io.stat deltas. A device absent before is allowed only if it is in `known` (enumerated topology
    devices start from zero in a fresh cgroup); one that disappears, or any negative delta, invalidates."""
    b, a = parse_iostat(before), parse_iostat(after)
    out = {}
    for mm in sorted(set(a) | set(b)):
        need(mm in a, f"device {mm} disappeared")
        if mm not in b:
            need(mm in known, f"unknown first-seen device {mm}")
        d = {k: a[mm].get(k, 0) - b.get(mm, {}).get(k, 0) for k in IOSTAT_KEYS}
        need(all(v >= 0 for v in d.values()), f"negative delta on {mm}")
        out[mm] = d
    return out


def disk_deltas(before, after, disks):
    b, a = parse_diskstats(before), parse_diskstats(after)
    out = {}
    for mm in disks:
        need(mm in a and mm in b, f"whole disk {mm} missing from diskstats")
        d = {k: a[mm][k] - b[mm][k] for k in ("reads", "sectors_read", "ms_reading")}
        need(all(v >= 0 for v in d.values()), f"diskstats reset on {mm}")
        out[mm] = d
    return out


def metrics(before, after, topo, n):
    """legacy / top / leaf / guest bytes per request (decimal MB), with operation counts and the cross-checks."""
    lay = topo["layers"]
    known = {v["mm"] for v in topo["nodes"].values()} | {lay["top"], *lay["leaf"]}
    io = deltas(before["cgroup"].get("io.stat", ""), after["cgroup"].get("io.stat", ""), known)
    ds = disk_deltas(before["diskstats"], after["diskstats"], lay["leaf"])
    legacy = sum(d["rbytes"] for d in io.values())
    top = io.get(lay["top"], {}).get("rbytes", 0)
    leaf = sum(io.get(x, {}).get("rbytes", 0) for x in lay["leaf"])
    guest = sum(d["sectors_read"] for d in ds.values()) * SECTOR
    out = {"n": n, "legacy_MB": legacy / n / 1e6, "top_MB": top / n / 1e6, "leaf_MB": leaf / n / 1e6, "guest_MB": guest / n / 1e6,
           "legacy_bytes": legacy, "top_bytes": top, "leaf_bytes": leaf, "guest_bytes": guest,
           "leaf_rios": sum(io.get(x, {}).get("rios", 0) for x in lay["leaf"]), "guest_reads": sum(d["reads"] for d in ds.values()),
           "devices_with_reads": sorted(topo["alias"].get(mm, "other") for mm, d in io.items() if d["rbytes"] > 0),
           "other_device_bytes": sum(d["rbytes"] for mm, d in io.items() if mm not in known)}
    out["amplification"] = legacy / leaf if leaf > 0 else None
    out["crosscheck"] = abs(guest - leaf) / leaf if leaf > 0 else None
    out["top_over_leaf"] = top / leaf if leaf > 0 else None
    return out


# ---------------------------------------------------------------- calibration probes (run inside a fresh scope)

def probe(kind, file, topo, seconds=2.0, size=268435456):
    t = json.loads(Path(topo).read_text())
    disks = t["layers"]["leaf"]
    b = snap()
    info = {"kind": kind}
    if kind == "direct":
        r = subprocess.run(["dd", f"if={file}", "of=/dev/null", "bs=1M", f"count={size >> 20}", "iflag=direct,fullblock"],
                           capture_output=True, text=True)
        need(r.returncode == 0, "dd failed")
        info["dd_bytes"] = next((int(x.split()[0]) for x in r.stderr.splitlines() if " bytes " in x), None)
        need(info["dd_bytes"] == size, f"dd read {info['dd_bytes']} bytes, expected {size}")
    elif kind == "mmap":
        import mmap
        with open(file, "rb") as fh:
            m = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
            ps = mmap.PAGESIZE
            acc = 0
            for off in range(0, len(m), ps):
                acc ^= m[off]
            info["pages"] = len(m) // ps
            m.close()
    elif kind == "idle":
        time.sleep(seconds)
    else:
        raise Bad(kind)
    a, ok, waited = settle(disks)
    m = metrics(b, a, t, 1)
    return {**info, "settled": ok, "settle_s": waited, "expected_bytes": size if kind != "idle" else 0, **m}


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["topology", "snap", "probe"])
    ap.add_argument("--paths", nargs="*")
    ap.add_argument("--out", required=True)
    ap.add_argument("--kind")
    ap.add_argument("--file")
    ap.add_argument("--topology")
    ap.add_argument("--seconds", type=float, default=2.0)
    a = ap.parse_args(argv)
    if a.cmd == "topology":
        res = topology(a.paths)
    elif a.cmd == "snap":
        res = snap()
    else:
        res = probe(a.kind, a.file, a.topology, a.seconds)
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k not in ("nodes", "edges", "cgroup", "diskstats", "alias")})[:600])


if __name__ == "__main__":
    main(sys.argv[1:])
