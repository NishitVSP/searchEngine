"""28F E69 readahead control (REGISTRY-28F.md). Run with sudo on an ephemeral GitHub-hosted Linux runner only.

Exactly one device is ever touched: the gendisk that carries the readahead of the filesystem holding the index,
resolved by e69_io.topology from the mapped files (never from the registry, never every slave). Only the registered
values (64, 128, 256 sectors of 512 bytes = 32, 64, 128 KiB) and the saved native value are ever written, through a
fixed executable with an argument list (no shell). Every write is read back in both units (blockdev --getra sectors and
sysfs read_ahead_kb); any mismatch is a failure and triggers restoration of the native value.

  e69_ra.py init TOPOLOGY.json      verify the device and save the native value to a root-owned state file
  e69_ra.py set SECTORS             64 | 128 | 256 (read back; restore native and exit 3 on any mismatch)
  e69_ra.py restore                 write the saved native value and verify it (exit 4 on failure)
  e69_ra.py show                    print the current value in both units as JSON
"""
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

STATE = Path(os.environ.get("E69_RA_STATE", "/run/e69-ra.json"))
ALLOWED = (64, 128, 256)
BLOCKDEV = ("/usr/sbin/blockdev", "/sbin/blockdev")


class Fail(RuntimeError):
    pass


class Real:
    """The live adapter: a block-device node, its sysfs queue directory, and the fixed blockdev executable."""

    def __init__(self, mm, sysfs="/sys", dev="/dev"):
        self.mm = mm
        self.node = os.path.realpath(Path(dev) / "block" / mm)
        self.ra_kb = Path(sysfs) / "dev/block" / mm / "queue/read_ahead_kb"
        self.exe = next((b for b in BLOCKDEV if os.access(b, os.X_OK)), None)

    def check(self):
        if self.exe is None:
            raise Fail("blockdev not found at a fixed path")
        st = os.stat(self.node)
        if not stat.S_ISBLK(st.st_mode):
            raise Fail("not a block device node")
        if f"{os.major(st.st_rdev)}:{os.minor(st.st_rdev)}" != self.mm:
            raise Fail("node major:minor mismatch")
        if not self.ra_kb.exists():
            raise Fail("no queue/read_ahead_kb for this gendisk")

    def get(self):
        r = subprocess.run([self.exe, "--getra", self.node], capture_output=True, text=True)
        if r.returncode:
            raise Fail("getra failed")
        return int(r.stdout.strip()), int(self.ra_kb.read_text().strip())

    def setra(self, sectors):
        r = subprocess.run([self.exe, "--setra", str(int(sectors)), self.node], capture_output=True, text=True)
        if r.returncode:
            raise Fail("setra failed")


def environment_ok(env=os.environ):
    return (env.get("GITHUB_ACTIONS") == "true" and env.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and env.get("RUNNER_OS") == "Linux" and sys.platform.startswith("linux"))


def init(topology, adapter=None, env=os.environ, state=STATE):
    if not environment_ok(env):
        raise Fail("not an ephemeral GitHub-hosted Linux runner")
    t = json.loads(Path(topology).read_text())
    mm = t["readahead_gendisk_mm"]
    a = adapter or Real(mm)
    a.check()
    sectors, kb = a.get()
    if sectors != 2 * kb:
        raise Fail("native units disagree")
    state.write_text(json.dumps({"mm": mm, "native_sectors": sectors, "native_kb": kb}))
    os.chmod(state, 0o600)
    return {"native_sectors": sectors, "native_kb": kb}


def _load(state):
    s = json.loads(Path(state).read_text())
    if not isinstance(s.get("native_sectors"), int) or s["native_sectors"] <= 0:
        raise Fail("bad state file")
    return s


def write_verify(a, sectors):
    a.setra(sectors)
    got = a.get()
    if got != (sectors, sectors // 2):
        raise Fail(f"readback {got} != {(sectors, sectors // 2)}")
    return got


def restore(adapter=None, state=STATE):
    s = _load(state)
    a = adapter or Real(s["mm"])
    return write_verify(a, s["native_sectors"])


def set_value(sectors, adapter=None, state=STATE):
    """Write a registered value; on any failure restore native before raising."""
    if sectors not in ALLOWED:
        raise Fail("value not registered")
    s = _load(state)
    a = adapter or Real(s["mm"])
    try:
        return write_verify(a, sectors)
    except Exception:
        write_verify(a, s["native_sectors"])
        raise


def main(argv):
    try:
        if argv[0] == "init":
            print(json.dumps(init(argv[1])))
        elif argv[0] == "set":
            if not argv[1].isdigit():
                raise Fail("numeric value required")
            print(json.dumps(set_value(int(argv[1]))))
        elif argv[0] == "restore":
            print(json.dumps(restore()))
        elif argv[0] == "show":
            s = _load(STATE)
            print(json.dumps({"sectors_kb": Real(s["mm"]).get(), "native": s["native_sectors"]}))
        else:
            raise Fail("unknown command")
    except Fail as e:
        print(json.dumps({"error": str(e)}))
        return {"set": 3, "restore": 4}.get(argv[0], 2)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
