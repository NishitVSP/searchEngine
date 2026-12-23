"""E20 judge worker (E20.md): a separate process serving the coordinator's binary frames (crates/se/src/frame.rs).

Per frame: read and validate the 32-byte header and the payload (magic, version, bounds, lengths, CRC-32, vocabulary),
unpack it with numpy (parse), then assemble the judge's input rows exactly as E16's optimized configuration does
(CLS + query + SEP + document + SEP, rows padded to a multiple of 8, one batch of up to 160) (assembly). Then:
  --gpu none    reply at once (sequential timing of framing and transport);
  --gpu sleep   hold the worker for the request's GPU service time from SERVICE.json (the GEX45 projection of E16's
                measured per-request distribution, by trace index), less the 0.79 ms of host assembly it already
                contains, to emulate a GPU in a live load test;
  --gpu real    run E16's optimized judge on CUDA (the laptop integration test) and return its logits.
  python e20_worker.py PORT [--gpu none|sleep|real] [--service SERVICE.json] [--key NAME]
"""
import argparse
import json
import socket
import struct
import sys
import time
import zlib
from pathlib import Path

import numpy as np

HEADER, MAX_N, MAX_Q, MAX_DOC, VOCAB = 32, 160, 32, 192, 30522
CLS, SEP = 101, 102
ASSEMBLY_IN_SERVICE_MS = 0.7926984800121772       # E16: assembly + sort inside each measured service time


def recv_exact(s, n, buf=None):
    b = bytearray(n) if buf is None else buf
    mv, got = memoryview(b), 0
    while got < n:
        k = s.recv_into(mv[got:n])
        if k == 0:
            raise ConnectionError("closed")
        got += k
    return b


def parse(header, payload):
    if header[:4] != b"E20Q":
        raise ValueError("bad magic")
    ver, n, rid, seq, qlen, _, total, crc = struct.unpack_from("<HHQIHHII", header, 4)
    if ver != 1 or n > MAX_N or qlen > MAX_Q or total > n * MAX_DOC:
        raise ValueError("header out of bounds")
    if len(payload) != n * 8 + n * 2 + qlen * 2 + total * 2:
        raise ValueError("payload length")
    if zlib.crc32(payload) != crc:
        raise ValueError("CRC mismatch")
    ids = np.frombuffer(payload, dtype="<u8", count=n)
    lens = np.frombuffer(payload, dtype="<u2", count=n, offset=n * 8).astype(np.int64)
    q = np.frombuffer(payload, dtype="<u2", count=qlen, offset=n * 10).astype(np.int64)
    toks = np.frombuffer(payload, dtype="<u2", count=total, offset=n * 10 + qlen * 2).astype(np.int64)
    if (lens > MAX_DOC).any() or int(lens.sum()) != total:
        raise ValueError("document lengths")
    if (q >= VOCAB).any() or (toks >= VOCAB).any():
        raise ValueError("token outside the vocabulary")
    return rid, seq, crc, ids, lens, q, toks


def assemble(lens, q, toks):
    """E16 opt: rows [CLS] q [SEP] d [SEP], width = the longest row rounded up to a multiple of 8."""
    n, lq = len(lens), len(q)
    rlen = lq + 3 + lens
    w = int(-(-rlen.max() // 8) * 8) if n else 8
    ids = np.zeros((n, w), dtype=np.int64)
    ids[:, 0] = CLS
    ids[:, 1:1 + lq] = q
    ids[:, 1 + lq] = SEP
    starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
    col = np.arange(w)
    # document tokens: row r, columns 2 + lq .. 2 + lq + len_r - 1
    rows = np.repeat(np.arange(n), lens)
    within = np.arange(len(toks)) - np.repeat(starts, lens)
    ids[rows, 2 + lq + within] = toks
    ids[np.arange(n), 2 + lq + lens] = SEP
    mask = (col[None, :] < rlen[:, None]).astype(np.int64)
    types = ((col[None, :] >= lq + 2) & (col[None, :] < rlen[:, None])).astype(np.int64)
    return ids, mask, types


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port", type=int)
    ap.add_argument("--gpu", default="none", choices=("none", "sleep", "real"))
    ap.add_argument("--service")
    ap.add_argument("--key", default="GEX45, full transfer")
    a = ap.parse_args()
    service = None
    if a.gpu == "sleep":
        service = np.asarray(json.loads(Path(a.service).read_text())[a.key], dtype=np.float64)
    judge = None
    if a.gpu == "real":
        import torch
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import e16
        judge = e16.Judge("vec+pad=len8+b=160", e16.models_for(["vec+pad=len8+b=160"]))
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", a.port))
    srv.listen(1)
    print(f"worker listening on {a.port} ({a.gpu})", flush=True)
    conn, _ = srv.accept()
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    hbuf = bytearray(HEADER)
    served = 0
    try:
        while True:
            try:
                recv_exact(conn, HEADER, hbuf)
            except ConnectionError:
                break
            t0 = time.perf_counter()
            _, n, _, _, qlen, _, total, _ = struct.unpack_from("<HHQIHHII", hbuf, 4)
            payload = bytes(recv_exact(conn, n * 10 + qlen * 2 + total * 2))
            t1 = time.perf_counter()
            rid, seq, crc, ids, lens, q, toks = parse(bytes(hbuf), payload)
            t2 = time.perf_counter()
            x, m, ty = assemble(lens, q, toks)
            t3 = time.perf_counter()
            if a.gpu == "sleep":
                hold = service[seq % len(service)] - ASSEMBLY_IN_SERVICE_MS
                if hold > 0:
                    time.sleep(hold / 1e3)
                scores = lens.astype(np.float32)
            elif a.gpu == "real":
                import torch
                with torch.inference_mode():
                    t = lambda v: torch.from_numpy(v).cuda()
                    scores = judge.model(input_ids=t(x), attention_mask=t(m), token_type_ids=t(ty)).logits.float().squeeze(-1).cpu().numpy()
            else:
                scores = lens.astype(np.float32)
            parse_us = int((t2 - t1) * 1e6 + (t1 - t0) * 0)     # validation + unpacking (receipt excluded: it is transport)
            asm_us = int((t3 - t2) * 1e6)
            rep = b"E20R" + struct.pack("<HHQIIII", 1, n, rid, crc, parse_us, asm_us, 0) + np.asarray(scores, dtype="<f4").tobytes()
            conn.sendall(rep)
            served += 1
    finally:
        print(f"served {served}", flush=True)


if __name__ == "__main__":
    main()
