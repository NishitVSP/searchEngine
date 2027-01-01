"""28K reviewer page: docs/reviewer/dispatch-replay.html from committed aggregates (no network, no fonts, no libraries).

  e28j_page.py            write the page
  e28j_page.py --check    the visible anchor values equal runs/phase28j/summary.json and a partial record cannot be green
Every number is a simulation of the coupled E76 replay unless the row says measured (the E77 local fixture only).
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase28j"
OUT = ROOT / "docs/reviewer/dispatch-replay.html"
BLUE, ORANGE, TEXT, TEXT2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def status(band, screen):
    """Green only for a complete band with every cell passing."""
    if band is None:
        return ("screen passed only", "amber") if screen else ("unrun", "grey")
    if band["complete"] and band["pass_all"]:
        return "full simulated pass", "green"
    if band["first_fail"] is not None:
        return "band rejected", "red"
    return "partial", "amber"


def bill(H, G):
    return (770379 + 36708 * H + 30108 * G) / 100


def timeline():
    """The six-parent worked example: owners (9, 1) and (4, 4), G = 10, delta = 4, all eligible at 0."""
    rows = {"T (two-gap)": [0, 4, 10, 14, 20, 24], "S (uniform)": [0, 5, 10, 15, 20, 25], "K (two credits)": [0, 0, 10, 10, 20, 20], "F (immediate)": [0] * 6}
    w, h, x0, sc = 560, 150, 110, 17
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="six-parent release timeline" style="max-width:100%;height:auto">']
    for k, (name, u) in enumerate(rows.items()):
        y = 22 + 30 * k
        out.append(f'<text x="4" y="{y + 4}" font-size="11" fill="{TEXT}">{html.escape(name)}</text>')
        out.append(f'<line x1="{x0}" y1="{y}" x2="{x0 + 26 * sc}" y2="{y}" stroke="{GRID}"/>')
        for j, t in enumerate(u):
            bad = name.startswith("K") and j == 1 or name.startswith("F") and j >= 1
            col = ORANGE if bad else BLUE
            out.append(f'<circle cx="{x0 + t * sc + (3 * j if name.startswith("F") else 0)}" cy="{y}" r="5" fill="{col}" stroke="#fff" stroke-width="2"><title>parent {j}: release {t}</title></circle>')
    out.append(f'<text x="{x0}" y="{h - 4}" font-size="10" fill="{TEXT2}">time units 0 … 26 (orange: a release that breaks the two-owner envelope)</text></svg>')
    return "\n".join(out)


def build():
    s = json.loads((P / "summary.json").read_text())
    v = s["values"]
    pan = json.loads((P / "e76-panel.json").read_text())["summary"]
    order = json.loads((P / "e76-band-order.json").read_text()) if (P / "e76-band-order.json").exists() else {}
    bands = v.get("bands", {})
    sel = bands.get(order.get("d32_50"))
    st_txt, st_col = status(sel, v.get("screen", {}).get("d32_50_46_8", {}).get("any_pass"))
    colors = {"green": "#1e8e3e", "amber": "#b06000", "red": "#c5221f", "grey": "#5f6368"}
    rows_html = []
    for m, lab in (("M0", "50 q/s, 46+8, A1"), ("M1", "50 q/s, 46+8, D32"), ("M2", "50 q/s, 46+8, D128"), ("M3", "60 q/s, 48+10, D32"), ("M4", "75 q/s, 48+10, D32")):
        x = pan[m]
        cells = []
        for a in ("F", "O", "S", "K", "T"):
            if a in x["arms"]:
                med = sorted(x[a]["p99_s"])[2]
                cells.append(f"<td>{med:.3f}</td><td>{x[a]['passes_e76']}/5</td>")
            else:
                cells.append('<td colspan="2" class="na">not run (overtaken only on M0, M1)</td>' if a == "O" else '<td colspan="2" class="na">unstable</td>')
        rows_html.append(f'<tr data-row="{m}"><th>{m}</th><td>{lab}</td>{"".join(cells)}<td>{x["S"]["vs_F"]["median"]:.3f}</td></tr>')
    band_rows = []
    for key, b in sorted(bands.items()):
        t, c = status(b, True)
        band_rows.append(f'<tr><td>{html.escape(b["row"])}</td><td>{b["arm"]}</td><td>{b["cells_run"]}/{b["required"]}</td><td>{b["worst_p99_s"]:.3f}</td>'
                         f'<td>{b["worst_judge_s"]:.3f}</td><td><span class="badge" style="background:{colors[c]}">{t}</span></td></tr>')
    anchor_sel = "50 46+8 D32"
    H, G = 46, 8
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>28K dispatch replay: delayed fan-out at 100B pages</title>
<style>
body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:{TEXT};max-width:980px;margin:24px auto;padding:0 16px;line-height:1.45}}
h1{{font-size:1.35rem;margin:.2em 0}} h2{{font-size:1.05rem;margin-top:1.6em}} .sub{{color:{TEXT2}}}
table{{border-collapse:collapse;width:100%;font-size:.9rem;margin:.6em 0}} th,td{{border-bottom:1px solid {GRID};padding:5px 6px;text-align:left;vertical-align:top}}
td.na{{color:{TEXT2};font-style:italic}} .badge{{color:#fff;border-radius:4px;padding:2px 8px;font-size:.85rem;white-space:nowrap}}
.hero{{display:flex;flex-wrap:wrap;gap:18px;align-items:baseline;border:1px solid {GRID};border-radius:8px;padding:12px 14px}}
.hero div b{{font-size:1.15rem}} code{{background:#f4f4f4;padding:1px 4px;border-radius:3px}} .note{{color:{TEXT2};font-size:.88rem}} .wrap{{overflow-x:auto;max-width:100%}} svg{{max-width:100%}}
</style></head><body>
<h1>Delayed fan-out for a replicated search index</h1>
<p class="sub">28J/28K follow-up. Every capacity number is a <b>simulation</b> of the coupled CPU, disk and judge replay; 6,000 MB/s per surviving host is an assumption, not a measurement.</p>
<div class="hero" id="selected" data-row="{anchor_sel}" data-status="{st_txt}">
<div>fleet<br><b>{H} index hosts + {G} judge GPUs</b></div>
<div>bill per 30 days<br><b id="bill">${bill(H, G):,.2f}</b></div>
<div>offered searches<br><b>50 average / 100 peak q/s</b></div>
<div>schedule<br><b>S (uniform spacing)</b></div>
<div>status<br><span class="badge" style="background:{colors[st_col]}" id="status">{st_txt}</span></div>
</div>
<p class="note">Storage input D32: 2.937204736 MB per shard-query (job 4, 32 KiB readahead, one VM, unreplicated). Cache 40%. Failure states: healthy, losses 0, 10, 23 and the static worst. Judges: 8 paid; one unavailable in half of the cells (7 active).</p>

<h2>1. The rule on six parents (explanation, not a measurement)</h2>
<p>Owner A reserves (9, 1) and owner B (4, 4) time units on the two replica turns, so G = 10 and δ = 4. All six parents are eligible at 0.</p>
{timeline()}
<p class="note">K releases two parents at 0: 4 + 4 = 8 units on owner B against an allowance of 4. T is the earliest schedule that never does this; S spaces every grant by ⌈G/2⌉ = 5.</p>

<h2>2. Paired mechanism panel (simulated; upper tick, static worst loss, one judge down, five seeds)</h2>
<div class="wrap"><table id="panel"><thead><tr><th>ID</th><th>row</th><th colspan="2">F p99 s · pass</th><th colspan="2">O</th><th colspan="2">S</th><th colspan="2">K</th><th colspan="2">T</th><th>S/F</th></tr></thead>
<tbody>{"".join(rows_html)}</tbody></table></div>
<p class="note">Median of five within-seed p99 values; pass counts use the registered E76 rule. T/S on M0 = {v["m0"]["t_over_s"]:.4f}, T/K = {v["m0"]["t_over_k"]:.4f}: the two-gap rule is no better than the simple controls, so its extra-performance claim is retired.</p>

<h2>3. Full bands (simulated)</h2>
<div class="wrap"><table id="bands"><thead><tr><th>row</th><th>arm</th><th>cells</th><th>worst p99 s</th><th>worst judge p99 s</th><th>status</th></tr></thead><tbody>{"".join(band_rows)}</tbody></table></div>

<h2>4. What is measured, simulated and assumed</h2>
<table><tbody>
<tr><th>measured</th><td>first-wave bytes (jobs 1–4, one VM each), the trace's CPU and judge service times, the E77 local dispatcher on a generated 2 × 8,192-row fixture</td></tr>
<tr><th>simulated</th><td>every queue, p99, band and fleet row on this page</td></tr>
<tr><th>assumed</th><td>6,000 MB/s per host, 40% cache, the price quote, 50 µs issuer service and 0.5 ms hop per miss</td></tr>
</tbody></table>
<p>Evidence: <code>runs/phase28j/</code>, registry <code>REGISTRY-28J.md</code>, reproduction <code>python3 scripts/reproduce_28j.py --check</code>, target-host protocol <code>docs/TARGET-HOST-REPLICATION.md</code>.</p>
<script>
document.querySelectorAll('#panel tbody tr').forEach(function(r){{r.addEventListener('click',function(){{document.querySelectorAll('#panel tbody tr').forEach(function(x){{x.style.background=''}});r.style.background='#eef4fd'}})}});
</script>
</body></html>
"""
    return page, {"status": st_txt, "bill": f"${bill(H, G):,.2f}", "t_over_s": f"{v['m0']['t_over_s']:.4f}", "t_over_k": f"{v['m0']['t_over_k']:.4f}"}


def check():
    page = OUT.read_text()
    want_page, want = build()
    ok = page == want_page
    for k, x in want.items():
        ok &= x in page
    s = json.loads((P / "summary.json").read_text())["values"]
    order = json.loads((P / "e76-band-order.json").read_text())
    b = s["bands"].get(order.get("d32_50"))
    green = re.search(r'id="status">full simulated pass<', page) is not None
    ok &= green == bool(b and b["complete"] and b["pass_all"])
    bad = dict(b or {}, complete=False, first_fail=None, pass_all=True)
    ok &= status(bad, True)[1] != "green"
    print("page check", "ok" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    page, _ = build()
    OUT.write_text(page, newline="\n")
    print("page written", len(page))
