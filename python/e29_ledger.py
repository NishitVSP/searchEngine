"""Round 29: append the scored P01-P38 forecasts to LEDGER.md (rows from 623) and update the totals sentence.
Untriggered forecasts are listed and never counted; validation IDs are labelled as such in the row."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = {"gate": "E79", "pilot": "E79", "live": "E80", "geometry": "E81", "wire": "E82", "order": "E81/E83", "screen": "E83", "band": "E83", "stress": "E84"}


def fmt(v):
    return f"{v:.6g}" if isinstance(v, float) else str(v)


def main(reg_commit, res_label):
    s = json.loads((ROOT / "runs/phase29/summary.json").read_text())
    led = (ROOT / "LEDGER.md").read_text()
    m = re.search(r"\*\*Totals of evaluated predictions: (\d+), of which (\d+) held and (\d+) missed\.\*\*", led)
    tot, held, missed = (int(x) for x in m.groups())
    if tot != 622 or "| 623 |" in led:
        raise SystemExit("ledger not at the 28L state")
    rows, k = [], tot
    sc = [f for f in s["forecasts"] if f["status"] in ("held", "missed")]
    for f in sc:
        k += 1
        tag = " (validation)" if f["kind"] == "validation" else (" (analytical)" if f["kind"] == "analytical" else "")
        rows.append(f"| {k} | {EXP[f['path'].split('.')[0]]} | {f['id']} {f['path']}{tag} | {fmt(f['lo'])} to {fmt(f['hi'])} | {fmt(f['value'])} |  | {f['status']} | Review | {reg_commit} / {res_label} |")
        held += f["status"] == "held"
        missed += f["status"] == "missed"
    end = led.index("\n", led.index("| 622 |"))
    led = led[:end + 1] + "\n".join(rows) + "\n" + led[end + 1:]
    nh, nm = sum(f["status"] == "held" for f in sc), sum(f["status"] == "missed" for f in sc)
    un = [f["id"] for f in s["forecasts"] if f["status"] == "untriggered"]
    misses = ", ".join(f"{f['id']} ({fmt(f['value'])} vs {fmt(f['lo'])}–{fmt(f['hi'])})" for f in sc if f["status"] == "missed") or "none"
    para = (f"**Totals of evaluated predictions: {k}, of which {held} held and {missed} missed.** Rows {tot + 1}–{k} are round 29 "
            f"(P01–P38, registered at {reg_commit} before any new measured output, category Review; validation and analytical IDs labelled): {nh} held, {nm} missed; "
            f"misses: {misses}. Untriggered (a band or panel that was never run): {', '.join(un) if un else 'none'}.")
    led = led.replace(m.group(0), para, 1)
    (ROOT / "LEDGER.md").write_text(led, newline="\n")
    print(k, held, missed, nh, nm, un)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
