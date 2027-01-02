"""28L: append the scored L01-L12 forecasts to LEDGER.md (rows from 613) and update the totals sentence.
Untriggered forecasts (a band never run) are listed and never counted; J27's row is left unchanged."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fmt(v):
    return f"{v:.6g}" if isinstance(v, float) else str(v)


def main(reg_commit, res_label):
    s = json.loads((ROOT / "runs/phase28l/summary.json").read_text())
    led = (ROOT / "LEDGER.md").read_text()
    m = re.search(r"\*\*Totals of evaluated predictions: (\d+), of which (\d+) held and (\d+) missed\.\*\*", led)
    tot, held, missed = (int(x) for x in m.groups())
    if tot != 612 or "| 613 |" in led:
        raise SystemExit("ledger not at the 28K state")
    rows, k = [], tot
    sc = [f for f in s["forecasts"] if f["status"] in ("held", "missed")]
    for f in sc:
        k += 1
        rows.append(f"| {k} | E78 | {f['id']} {f['path']} | {fmt(f['lo'])} to {fmt(f['hi'])} | {fmt(f['value'])} |  | {f['status']} | Review | {reg_commit} / {res_label} |")
        held += f["status"] == "held"
        missed += f["status"] == "missed"
    end = led.index("\n", led.index("| 612 |"))
    led = led[:end + 1] + "\n".join(rows) + "\n" + led[end + 1:]
    nh, nm = sum(f["status"] == "held" for f in sc), sum(f["status"] == "missed" for f in sc)
    un = [f["id"] for f in s["forecasts"] if f["status"] == "untriggered"]
    misses = ", ".join(f"{f['id']} ({fmt(f['value'])} vs {fmt(f['lo'])}–{fmt(f['hi'])})" for f in sc if f["status"] == "missed") or "none"
    para = (f"**Totals of evaluated predictions: {k}, of which {held} held and {missed} missed.** Rows {tot + 1}–{k} are 28L "
            f"(L01–L12, registered at {reg_commit} before any E78 capture, category Review): {nh} held, {nm} missed; misses: {misses}. "
            f"Untriggered (band not run because its screen failed): {', '.join(un) if un else 'none'}. J27 (row 609) is interval-certified by the "
            f"28L removal bound (docs/CORRECTIONS-28L.md); its row is unchanged and no row was added for the proof.")
    led = led.replace(m.group(0), para, 1)
    (ROOT / "LEDGER.md").write_text(led, newline="\n")
    print(k, held, missed, nh, nm, un)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
