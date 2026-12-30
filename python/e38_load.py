"""E38 (26A): drive `se e38-serve` (the live multi-worker request handler) with a closed or open loop.

  e38_load.py run --server "CMD ..." --requests REQ.jsonl --mode closed:4|open:ARRIVALS.txt --out ROWS.tsv --summary S.json

REQ.jsonl lines: {"ord", "q", "route", "budget"} in ordinal order (kept on the runner; never uploaded). ARRIVALS.txt: one
intended offset (s) per request, fixed before the pair. Latency is counted from the intended arrival (open loop) even
when dispatch is late. Every request must get a reply; timeouts and error replies are counted, never dropped.
Timestamps are CLOCK_MONOTONIC on both sides (time.monotonic_ns and the server's clock_gettime).
27B E50: --c-shard S drives engine c (every request carries the logical shard and the generation from the ready
line; each stored parent is released as soon as its reply is consumed, warm-up included; release replies are read
and counted but never released as closed-loop permits).
"""
import argparse
import json
import math
import os
import shlex
import subprocess
import sys
import threading
import time


def pct(xs, p):
    s = sorted(xs)
    return s[max(0, math.ceil(len(s) * p) - 1)] if s else float("nan")


def run(a):
    diag, diag_disks = None, []
    if os.environ.get("SE_E69_DIAG"):          # 28F E69: diagnostic snapshots outside the timed window (opt-in)
        global E69
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import e69_io as E69
        topo = json.load(open(os.environ["SE_E69_TOPOLOGY"]))
        diag_disks = topo["layers"]["leaf"]
        diag = {"version": 1}
    reqs = [json.loads(l) for l in open(a.requests, encoding="utf-8")]
    n = len(reqs)
    mode, arg = a.mode.split(":", 1)
    proc = subprocess.Popen(shlex.split(a.server), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
    ready = proc.stderr.readline().decode()
    assert '"ready":true' in ready.replace(" ", ""), ready
    gen = json.loads(ready).get("generation")
    cshard = a.c_shard
    wlock = threading.Lock()
    rel = {"sent": 0, "recv": 0, "released": 0}

    def write(obj):
        with wlock:
            proc.stdin.write((json.dumps(obj) + "\n").encode())

    def req(i, r):
        o = {"id": i, "op": "shallow", "q": r["q"], "route": r["route"], "budget": r["budget"], "m": 4, "k": 160}
        if cshard is not None:
            o |= {"shard": cshard, "gen": gen}
        return o

    def maybe_release(r, q):
        if cshard is not None and r.get("completion_stored"):
            rel["sent"] += 1
            write({"id": 50_000_000 + r["id"], "op": "release", "q": q, "parent": r["id"], "shard": cshard, "gen": gen})
    recv = [None] * n
    reply = [None] * n
    unexpected = []
    sem = threading.Semaphore(int(arg)) if mode == "closed" else None
    done = threading.Event()

    def reader():
        got = 0
        for line in proc.stdout:
            t = time.monotonic_ns()
            r = json.loads(line)
            i = r.get("id")
            if isinstance(i, int) and i >= 50_000_000:
                rel["recv"] += 1
                rel["released"] += bool(r.get("released"))
            else:
                if isinstance(i, int) and 0 <= i < n and recv[i] is None:
                    recv[i] = t
                    reply[i] = r
                    got += 1
                    maybe_release(r, reqs[i]["q"])
                else:
                    unexpected.append(i)
                if sem:
                    sem.release()
            if got == n and rel["recv"] == rel["sent"]:
                break
        done.set()
    if a.warm:                                 # warm-up through the same process, then a counter mark
        warm = [json.loads(l) for l in open(a.warm, encoding="utf-8")]
        wsem = threading.Semaphore(4)
        wleft = [len(warm)]
        wdone = threading.Event()

        wpend = {"sent": 0, "recv": 0}

        def wreader():
            for line in proc.stdout:
                r = json.loads(line)
                i = r.get("id")
                if isinstance(i, int) and i >= 50_000_000:
                    wpend["recv"] += 1
                else:
                    wsem.release()
                    wleft[0] -= 1
                    if cshard is not None and r.get("completion_stored"):
                        wpend["sent"] += 1
                        write({"id": 50_000_000 + r["id"], "op": "release", "q": warm[r["id"] - 1_000_000]["q"],
                               "parent": r["id"], "shard": cshard, "gen": gen})
                if wleft[0] == 0 and wpend["recv"] == wpend["sent"]:
                    break
            wdone.set()
        wt = threading.Thread(target=wreader, daemon=True)
        wt.start()
        for j, r in enumerate(warm):
            wsem.acquire()
            write(req(1_000_000 + j, r))
        assert wdone.wait(timeout=a.timeout), "warm-up did not finish"
        wt.join()
        if diag is not None:                   # 28F E69 (opt-in): immediate and settled snapshots before the mark
            diag["pre_immediate"] = E69.snap()
            diag["pre_settled"], diag["pre_ok"], diag["pre_wait_s"] = E69.settle(diag_disks)
            diag["mark_sent_ns"] = time.monotonic_ns()
        write({"op": "mark"})
    th = threading.Thread(target=reader, daemon=True)
    th.start()
    intended = [-1] * n
    send = [0] * n
    sched = [float(x) for x in open(arg).read().split()] if mode == "open" else None
    if sched is not None:
        assert len(sched) == n and all(b >= x for x, b in zip(sched, sched[1:]))
    t0 = time.monotonic_ns() + 300_000_000
    for i, r in enumerate(reqs):
        assert r["ord"] == i
        line = req(i, r)
        if sched is not None:
            target = t0 + int(sched[i] * 1e9)
            intended[i] = target
            while True:
                left = target - time.monotonic_ns()
                if left <= 0:
                    break
                time.sleep(min(left, 2_000_000) / 1e9 if left > 300_000 else 0)
        else:
            sem.acquire()
        send[i] = time.monotonic_ns()
        write(line)
    finished = done.wait(timeout=a.timeout)
    if diag is not None:                       # after the last reply and release: immediate snapshot (server still up)
        diag["post_immediate"] = E69.snap()
    proc.stdin.close()
    rc = proc.wait(timeout=300)
    if diag is not None:                       # after the server wrote its own counters and exited: settle in the scope
        diag["post_exit"] = E69.snap()
        diag["post_settled"], diag["post_ok"], diag["post_wait_s"] = E69.settle(diag_disks)
        diag["first_send_ns"] = min(send) if n else None
        diag["last_recv_ns"] = max(x for x in recv if x is not None) if any(x is not None for x in recv) else None
        json.dump(diag, open(os.environ["SE_E69_DIAG"], "w"))
    err = proc.stderr.read().decode()[-500:]
    S = json.load(open(a.summary_in))
    if a.capture:
        # Private E58 evidence only, after server exit. Compare every semantic
        # field across repeats, excluding just the two elapsed clocks.
        import hashlib
        if unexpected or not finished or rc or any(r is None or "error" in r for r in reply):
            raise RuntimeError("invalid E58 response stream")
        if sorted(x[0] for x in S["rows"] if x[0] < 1_000_000) != list(range(n)):
            raise RuntimeError("invalid server ordinals")
        h = hashlib.sha256()
        with open(a.capture, "wb") as private:
            for r in reply:
                row = {k: v for k, v in r.items() if k not in ("us", "cpu_ns")}
                data = (json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode()
                h.update(data)
                private.write(data)
    rows = {r[0]: r for r in S["rows"] if r[0] < n}   # id -> [id, read, start, done, written, cpu]
    out = open(a.out, "w")
    out.write("ord\tintended_ns\tsend_ns\trecv_ns\tread_ns\tstart_ns\tdone_ns\twritten_ns\tcpu_ns\tok\tretried\tdigest\n")
    lat_srv, lat_cli, errors, missing = [], [], 0, 0
    for i in range(n):
        r = reply[i]
        sr = rows.get(i)
        ok = r is not None and "error" not in r
        errors += int(r is not None and "error" in r)
        missing += int(r is None)
        base = intended[i] if intended[i] >= 0 else send[i]
        if sr and r is not None:
            lat_srv.append((sr[4] - base) / 1e6)
            lat_cli.append((recv[i] - base) / 1e6)
        out.write("\t".join(str(x) for x in (i, intended[i], send[i], recv[i] or -1, *(sr[1:6] if sr else [-1] * 5), int(ok),
                                             int(bool(r and r.get("retried"))), (r or {}).get("digest", ""))) + "\n")
    out.close()
    b, e = (S["marks"][-1]["counters"] if S.get("marks") else S["before"]), S["after"]
    S["rows"] = [r for r in S["rows"] if r[0] < n]
    span = (max(r[4] for r in S["rows"]) - min(r[1] for r in S["rows"])) / 1e9 if S["rows"] else float("nan")
    res = {"requests": n, "errors": errors, "missing": missing, "finished": finished, "rc": rc,
           "process_cpu_ms_per_req": (e["process_cpu_ns"] - b["process_cpu_ns"]) / n / 1e6,
           "worker_cpu_ms_per_req": sum(r[5] for r in S["rows"]) / max(1, len(S["rows"])) / 1e6,
           "req_per_s": n / span if span == span and span > 0 else None, "span_s": span,
           "server_latency_ms": {"p50": pct(lat_srv, .5), "p95": pct(lat_srv, .95), "p99": pct(lat_srv, .99), "max": max(lat_srv) if lat_srv else None},
           "client_latency_ms": {"p50": pct(lat_cli, .5), "p95": pct(lat_cli, .95), "p99": pct(lat_cli, .99)},
           "retried": sum(int(bool(r and r.get("retried"))) for r in reply), "stderr_tail": err,
           "c_shard": cshard, "releases": rel, "ready": json.loads(ready),
           "before": b, "after": e, "generation": S.get("generation")}
    if a.capture:
        res.update(wire_sha256=h.hexdigest(), marks=len(S["marks"]),
                   unproven=sum(r["proof_ok"] is not True for r in reply),
                   bypass=sum(r["bypass"] is not False for r in reply),
                   fallback=sum(r["fallback"] != 0 for r in reply))
        res.pop("stderr_tail")
    json.dump(res, open(a.summary, "w"))
    print(json.dumps({k: v for k, v in res.items() if k not in ("before", "after", "stderr_tail")}))
    if missing or errors or not finished:
        sys.exit(2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--server", required=True)
    ap.add_argument("--requests", required=True)
    ap.add_argument("--mode", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--summary-in", required=True, help="the server's --summary path")
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--warm", help="warm-up requests (same format), sent closed-loop before a counter mark")
    ap.add_argument("--c-shard", type=int, default=None, help="27B E50: drive engine c for this logical shard")
    ap.add_argument("--capture", help="E58 only: private normalized post-clock replies")
    run(ap.parse_args())
