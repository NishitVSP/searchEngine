"""28K: append the scored 28J forecasts to LEDGER.md (rows from 583) and recompute the totals paragraph's numbers.
Unscored rows (untriggered, blocked, interrupted) are listed in the paragraph and never counted."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fmt(v):
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)


def main(reg_commit, res_commit):
    s = json.loads((ROOT / "runs/phase28j/summary.json").read_text())
    led = (ROOT / "LEDGER.md").read_text()
    m = re.search(r"\*\*Totals of evaluated predictions: (\d+), of which (\d+) held and (\d+) missed\.\*\*", led)
    tot, held, missed = (int(x) for x in m.groups())
    if "| 583 |" in led:
        raise SystemExit("28J rows already present")
    rows, k = [], tot
    for f in s["forecasts"]:
        if f["status"] == "unscored":
            continue
        k += 1
        eid = {"J01": "E74", "J02": "E74", "J03": "E74", "J04": "E74", "J05": "E74", "J06": "E74", "J07": "E75", "J08": "E75", "J09": "E75",
               "J10": "E75", "J11": "E76"}.get(f["id"], "E77" if f["id"] in ("J25", "J26", "J27", "J28", "J29") else "E76")
        rows.append(f"| {k} | {eid} | {f['id']} {f['path']} | {fmt(f['lo'])} to {fmt(f['hi'])} | {fmt(f['value'])} |  | {f['status']} | Review | {reg_commit} / {res_commit} |")
        held += f["status"] == "held"
        missed += f["status"] == "missed"
    new_tot = k
    table_end = led.index("| 582 |")
    line_end = led.index("\n", table_end)
    led = led[:line_end + 1] + "\n".join(rows) + "\n" + led[line_end + 1:]
    sc = [f for f in s["forecasts"] if f["status"] != "unscored"]
    nh, nm = sum(f["status"] == "held" for f in sc), sum(f["status"] == "missed" for f in sc)
    un = [f["id"] for f in s["forecasts"] if f["status"] == "unscored"]
    misses = ", ".join(f"{f['id']} ({fmt(f['value'])} vs {fmt(f['lo'])}–{fmt(f['hi'])})" for f in sc if f["status"] == "missed") or "none"
    para = (f"**Totals of evaluated predictions: {new_tot}, of which {held} held and {missed} missed.** Rows {tot + 1}–{new_tot} are 28J/28K "
            f"(J01–J30, registered at {reg_commit} before any E74–E77 endpoint, category Review): {nh} held, {nm} missed; misses: {misses}. "
            f"Unscored (untriggered or without their full denominator): {', '.join(un) if un else 'none'}.")
    led = led.replace(m.group(0), para, 1)
    (ROOT / "LEDGER.md").write_text(led, newline="\n")
    print(new_tot, held, missed, nh, nm, un)


if __name__ == "__main__":
    import sys
    main(sys.argv[1], sys.argv[2])
