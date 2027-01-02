"""Round 29 E82 cost audit (REGISTRY-29.md §6.3): CPU per offered miss at the sender, issuer and receivers, added
demand at each selected row's guarded peak, and bytes/s and frames/s at the coordinator and the busiest recipient,
all from the measured local captures (synthetic frames). A local pipe is not a datacenter network.

  e82_cost.py OUT.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

ROWS = {  # row: (capture row, plan, S, upper misses/s, fleet H)
    "D50": ("D50", "C0", 11141758, 61, 46), "A50": ("A50", "C0", 13611053, 61, 46), "D70": ("D70", "C0", 9875697, 85, 52),
    "D75b-spread": ("D75", "spread", 9463668, 91, 52), "D75b-quota": ("D75", "quota", 9463668, 91, 52), "D50_467": ("D50", "C0", 11141758, 61, 46),
}


def main(out):
    import e83_replay as E
    tr = json.loads((ROOT / "runs/phase29/e82-transport.json").read_text())["captures"]
    res = {"rows": {}, "note": "measured on one laptop with local UnixStream owners and synthetic 80-byte records; sender and receivers share one process and thread"}
    for name, (crow, plan, S, lam, H) in ROWS.items():
        caps = {k: x for k, x in tr.items() if len(k.split()) == 7 and k.split()[0] == crow and k.split()[1] == plan and k.split()[3] == "V"
                and k.split()[5] == "busy" and int(k.split()[6]) == S and x.get("valid")}
        if not caps:
            continue
        worst = max(caps.values(), key=lambda x: x["cpu_total_us_per_parent"])
        issuer_us = max(x["issuer_cpu_s"] / (x["timed"] + 100) * 1e6 for x in caps.values())
        p = E.make_plan(plan, H, None)
        per_owner = max(sum(1 for h in r if h == o) for r in p.rows for o in set(r))
        biggest_frame = 40 + 96 + per_owner * 80
        r = {"captures": len(caps), "sender_cpu_us_per_miss": worst["cpu_send_us_per_parent"], "receiver_cpu_us_per_miss_all_owners": worst["cpu_recv_us_per_parent"],
             "fanout_process_cpu_us_per_miss": worst["cpu_total_us_per_parent"], "issuer_cpu_us_per_miss": issuer_us,
             "guarded_peak_misses_s": lam, "added_coordinator_cores_at_peak": lam * (worst["cpu_send_us_per_parent"] + issuer_us) / 1e6,
             "added_coordinator_cores_all_additive": lam * (worst["cpu_total_us_per_parent"] + issuer_us) / 1e6,
             "busiest_owner_decode_cores_at_peak": lam * worst["cpu_recv_us_per_parent"] * per_owner / 953 / 1e6,
             "coordinator_egress_MB_s": lam * worst["mean_bytes"] / 1e6, "coordinator_frames_s": lam * worst["mean_owners"],
             "busiest_recipient_MB_s": lam * biggest_frame / 1e6, "biggest_frame_bytes": biggest_frame, "mean_owners": worst["mean_owners"],
             "mean_bytes_per_parent": worst["mean_bytes"]}
        res["rows"][name] = r
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: {kk: round(v, 4) if isinstance(v, float) else v for kk, v in x.items() if kk in ("added_coordinator_cores_all_additive", "coordinator_egress_MB_s", "busiest_recipient_MB_s")}
                      for k, x in res["rows"].items()}))


if __name__ == "__main__":
    main(sys.argv[1])
