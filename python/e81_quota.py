"""Round 29 E81 (REGISTRY-29.md): replica tables whose every window of consecutive turns is as even as integers allow.

For a fixed member list (healthy or one lost host) with m survivors sorted by host id, the host at position j serves
  d[t, j] = ((t+1) N + j) // m - (t N + j) // m      first-wave calls at turn t,
so any k consecutive turns give each host floor(kN/m) or ceil(kN/m) calls. Each turn is realized on the actual E24
lexical pairs by an integral max flow (Dinic); the period is L = 2m; lookup is by original parent ordinal mod L.
Builder only: the independent checker is python/e81_check.py (written separately, shares no code with this file).

  e81_quota.py build OUTDIR            all 149 states for H in {46, 48, 52} (+ digests, fairness, fallbacks)
"""
import hashlib
import json
import random
import struct
import sys
from collections import defaultdict, deque
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
N = 953
MAGIC = b"SE29QUOTA\x00"
VERSION = 1


def quota_row(t, m, n=N):
    return [((t + 1) * n + j) // m - (t * n + j) // m for j in range(m)]


class Dinic:
    """Integral Dinic max flow with deterministic adjacency order (arcs kept in insertion order)."""

    def __init__(self, n):
        self.g = [[] for _ in range(n)]           # arc ids
        self.to, self.cap = [], []

    def arc(self, u, v, c):
        if c < 0:
            raise ValueError("negative capacity")
        self.g[u].append(len(self.to))
        self.to.append(v)
        self.cap.append(c)
        self.g[v].append(len(self.to))
        self.to.append(u)
        self.cap.append(0)
        return len(self.to) - 2

    def flow(self, s, t):
        total = 0
        while True:
            lvl = [-1] * len(self.g)
            lvl[s] = 0
            q = deque([s])
            while q:
                u = q.popleft()
                for e in self.g[u]:
                    if self.cap[e] > 0 and lvl[self.to[e]] < 0:
                        lvl[self.to[e]] = lvl[u] + 1
                        q.append(self.to[e])
            if lvl[t] < 0:
                return total, {u for u in range(len(self.g)) if lvl[u] >= 0}
            it = [0] * len(self.g)

            def dfs(u, f):
                if u == t:
                    return f
                while it[u] < len(self.g[u]):
                    e = self.g[u][it[u]]
                    v = self.to[e]
                    if self.cap[e] > 0 and lvl[v] == lvl[u] + 1:
                        k = dfs(v, min(f, self.cap[e]))
                        if k:
                            self.cap[e] -= k
                            self.cap[e ^ 1] += k
                            return k
                    it[u] += 1
                return 0

            while True:
                k = dfs(s, 1 << 62)
                if not k:
                    break
                total += k


def pairs_for(H):
    import e34_plan as P
    import e49_capacity as C
    pairs, _ = P.e24_pairs(H)
    pl = C.placement(H)
    if pairs is None or pl is None or len(pairs) != N:
        raise ValueError(f"no placement for H={H}")
    if [(r[1], r[2]) for r in pl] != list(pairs):
        raise ValueError("e24_pairs and e49 placement disagree")
    half = H // 2
    for a, b in pairs:
        if not (0 <= a < half <= b < H):
            raise ValueError("pair banks")
    return [tuple(p) for p in pairs]


def turn(pairs, H, lost, t, a_count, split):
    """One turn. Returns (owners, None) or (None, infeasibility record with a cut witness)."""
    half = H // 2
    alive = [h for h in range(H) if h != lost]
    m = len(alive)
    n = len(pairs)
    dq = quota_row(t, m, n)
    target = {h: dq[j] for j, h in enumerate(alive)}
    rem = dict(target)
    owner = [-1] * n
    groups = defaultdict(list)
    for s, (a, b) in enumerate(pairs):
        if lost in (a, b):
            h = b if lost == a else a
            owner[s] = h
            rem[h] -= 1
        else:
            groups[(a, b)].append(s)
    keys = sorted(groups)
    pre, free, degree = {}, {}, defaultdict(int)
    for k in keys:
        p = len(groups[k]) // 2 if split else 0
        pre[k] = p
        rem[k[0]] -= p
        rem[k[1]] -= p
        free[k] = len(groups[k]) - 2 * p
        degree[k[1]] += free[k]
    A = [h for h in alive if h < half]
    Z = [h for h in alive if h >= half]
    rot = t % len(A)
    A = A[rot:] + A[:rot]
    col = {b: degree[b] - rem[b] for b in Z}
    if min(rem.values()) < 0 or min(col.values()) < 0:
        return None, {"kind": "quota conflict", "negative_rem": sorted(h for h in rem if rem[h] < 0), "negative_col": sorted(b for b in col if col[b] < 0)}
    need = sum(rem[a] for a in A)
    if need != sum(col.values()):
        return None, {"kind": "capacity mismatch", "source": need, "sink": sum(col.values())}
    src, dst = H, H + 1
    F = Dinic(H + 2)
    for a in A:
        F.arc(src, a, rem[a])
    for b in Z:
        F.arc(b, dst, col[b])
    arcs = {}
    for a in A:
        nb = [b for b in Z if (a, b) in groups]

        def prio(b, a=a):
            ids = groups[(a, b)]
            return (Fr(sum(a_count[s] for s in ids), len(ids)), (b - half - t) % half, b)   # exact fraction order
        for b in sorted(nb, key=prio):
            arcs[(a, b)] = F.arc(a, b, free[(a, b)])
    got, reach = F.flow(src, dst)
    if got != need:
        cut = [[u, F.to[e]] for u in sorted(reach) for e in F.g[u] if e % 2 == 0 and F.to[e] not in reach]
        return None, {"kind": "cut", "need": need, "flow": got, "source_side": sorted(reach), "cut_arcs": cut}
    for k in keys:
        a, b = k
        x = pre[k] + F.cap[arcs[k] ^ 1]
        ids = groups[k]
        rk = sorted(range(len(ids)), key=lambda i: (a_count[ids[i]], (i - t) % len(ids)))
        for j, i in enumerate(rk):
            owner[ids[i]] = a if j < x else b
    hist = defaultdict(int)
    for s, h in enumerate(owner):
        if h == lost or h not in pairs[s]:
            raise ValueError("builder produced an illegal owner")
        hist[h] += 1
    if any(hist[h] != target[h] for h in alive):
        raise ValueError("builder histogram")
    return owner, None


def table(pairs, H, lost):
    m = H - (lost is not None)
    a_count, rows, fallbacks = [0] * len(pairs), [], []
    for t in range(2 * m):
        row, why = turn(pairs, H, lost, t, a_count, True)
        if row is None:
            fallbacks.append({"t": t, "split_failure": why})
            row, why = turn(pairs, H, lost, t, a_count, False)
        if row is None:
            return None, {"t": t, "infeasible": why, "fallbacks": fallbacks}
        rows.append(row)
        for s, h in enumerate(row):
            a_count[s] += h == pairs[s][0]
    return rows, {"fallbacks": fallbacks}


def generation_digest(pairs, H, lost):
    return hashlib.sha256(json.dumps({"H": H, "lost": lost, "pairs": pairs}, separators=(",", ":")).encode()).hexdigest()


def encode(rows, pairs, H, lost):
    L = len(rows)
    bitmap = sum(1 << h for h in range(H) if h != lost)
    body = bytes(h for row in rows for h in row)
    gen = bytes.fromhex(generation_digest(pairs, H, lost))
    tdig = hashlib.sha256(body).digest()
    hdr = MAGIC + struct.pack("<HHHHQ", VERSION, N, H, L, bitmap) + gen + tdig
    return hdr + body


def decode(blob):
    if blob[:len(MAGIC)] != MAGIC:
        raise ValueError("magic")
    o = len(MAGIC)
    ver, n, H, L, bitmap = struct.unpack_from("<HHHHQ", blob, o)
    o += struct.calcsize("<HHHHQ")
    gen, tdig = blob[o:o + 32].hex(), blob[o + 32:o + 64]
    body = blob[o + 64:]
    if ver != VERSION or n != N or len(body) != L * N or hashlib.sha256(body).digest() != tdig:
        raise ValueError("header or digest")
    rows = [list(body[t * N:(t + 1) * N]) for t in range(L)]
    return {"H": H, "L": L, "bitmap": bitmap, "generation": gen, "rows": rows, "table_sha256": tdig.hex()}


def fairness(rows, pairs, lost):
    """Cache-transfer risk on two-copy shards: share on the hotter copy, never-used copies, longest single-copy run."""
    L = len(rows)
    share, never, runs = [], 0, []
    for s, (a, b) in enumerate(pairs):
        if lost in (a, b):
            continue
        seq = [rows[t][s] == a for t in range(L)]
        ka = sum(seq)
        share.append(max(ka, L - ka) / L)
        never += ka in (0, L)
        best = cur = 0
        for x in seq + seq:                       # cyclic
            cur = cur + 1 if (cur and x == prev) else 1
            prev = x
            best = max(best, cur)
        runs.append(min(best, L))
    sh = sorted(share)
    q = lambda p: sh[max(0, -(-len(sh) * p // 100) - 1)]  # noqa: E731
    return {"two_copy_shards": len(sh), "hot_share_min": sh[0], "hot_share_median": sh[len(sh) // 2], "hot_share_p99": q(99), "hot_share_max": sh[-1],
            "never_sent_to_one_copy": never, "longest_single_copy_run": max(runs)}


def shuffle_rows(rows, H, lost):
    rng = random.Random(81029 + 1000 * H + (0 if lost is None else lost + 1))
    order = list(range(len(rows)))
    rng.shuffle(order)
    return [list(rows[i]) for i in order], order


def build(outdir, hs=(46, 48, 52)):
    import time
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    res = {"states": {}, "valid": 0, "expected_states": sum(H + 1 for H in hs)}
    for H in hs:
        pairs = pairs_for(H)
        for lost in [None] + list(range(H)):
            t0 = time.time()
            rows, info = table(pairs, H, lost)
            key = f"{H} {'healthy' if lost is None else lost}"
            if rows is None:
                res["states"][key] = {"feasible": False, "info": info}
                continue
            blob = encode(rows, pairs, H, lost)
            p = out / f"quota-{H}-{'h' if lost is None else lost}.bin"
            p.write_bytes(blob)
            sh, order = shuffle_rows(rows, H, lost)
            (out / f"shuffle-{H}-{'h' if lost is None else lost}.bin").write_bytes(encode(sh, pairs, H, lost))
            contacts = sum(len(set(r)) for r in rows) / len(rows)
            res["states"][key] = {"feasible": True, "L": len(rows), "file_sha256": hashlib.sha256(blob).hexdigest(), "table_sha256": decode(blob)["table_sha256"],
                                  "fallback_turns": [f["t"] for f in info["fallbacks"]], "mean_contacts": contacts, "fairness": fairness(rows, pairs, lost),
                                  "shuffle_order_sha256": hashlib.sha256(json.dumps(order).encode()).hexdigest(), "build_s": time.time() - t0}
        print(H, sum(1 for k, v in res["states"].items() if k.startswith(f"{H} ") and v["feasible"]), "feasible", flush=True)
    (out / "build.json").write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    return res


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(sys.argv[2])
    else:
        raise SystemExit(__doc__)
