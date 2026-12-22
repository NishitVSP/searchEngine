"""Concept terms (CONCEPTS.md): a top-k sparse autoencoder over bge-small page vectors turns each page into
a few weighted concept ids. Concepts are written as a `concepts` field (each token repeated by its quantized
activation) and indexed next to the words as a separate BM25 field, so one inverted index scores both.

usage:
  concepts.py train E7A OUT [--m 16384] [--k 32] [--epochs 2] [--balance 0]
      train on every page vector in E7A (bge-<chunk>.npy); OUT/sae.pt. With --balance B > 0, a per-concept
      bias pushes each concept's firing rate toward k/m (MoE-style load balancing), so posting lists come
      out about equal in length instead of Zipfian
  concepts.py stats E7A OUT              firing rate per concept over the corpus (posting-list lengths)
  concepts.py corpus E7A OUT SRC DST [--q 8] [--df-cap F]   DST.jsonl.zst = SRC passages plus their concepts
  concepts.py queries E7A OUT SET TSV_IN TSV_OUT [--kq 32] [--q 4] [--df-cap F]   queries plus concept tokens
      (--df-cap: leave out concepts that fire on more than F of the pages)
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off the path
import e7  # noqa: E402


def load(out):
    import torch
    ck = torch.load(Path(out) / "sae.pt", map_location="cuda" if torch.cuda.is_available() else "cpu")
    return ck


class SAE:
    """x (unit-length, 384) -> z = top-k(relu(W_e (x - b_d) + b_e - bias)); x_hat = W_d z + b_d.
    `bias` is the load-balancing offset: used to choose which concepts fire, not in their values."""

    def __init__(self, d, m, k, dev):
        import torch
        g = torch.Generator().manual_seed(5)
        self.k, self.dev = k, dev
        self.W_d = (torch.randn(m, d, generator=g) / d ** 0.5).to(dev)
        self.W_d /= self.W_d.norm(dim=1, keepdim=True)
        self.W_e = self.W_d.T.clone().contiguous()
        self.b_e = torch.zeros(m, device=dev)
        self.b_d = torch.zeros(d, device=dev)
        self.bias = torch.zeros(m, device=dev)
        for t in (self.W_d, self.W_e, self.b_e, self.b_d):
            t.requires_grad_(True)

    def params(self):
        return [self.W_d, self.W_e, self.b_e, self.b_d]

    def encode(self, x, k=None):
        import torch
        pre = torch.relu((x - self.b_d) @ self.W_e + self.b_e)
        idx = torch.topk(pre - self.bias, k or self.k, dim=1).indices
        val = torch.gather(pre, 1, idx)
        return idx, val

    def decode(self, idx, val):
        return (val.unsqueeze(-1) * self.W_d[idx]).sum(1) + self.b_d

    def state(self):
        return {"W_d": self.W_d.detach(), "W_e": self.W_e.detach(), "b_e": self.b_e.detach(),
                "b_d": self.b_d.detach(), "bias": self.bias.detach(), "k": self.k}

    @staticmethod
    def from_state(s, dev):
        m, d = s["W_d"].shape
        x = SAE(d, m, s["k"], dev)
        for name in ("W_d", "W_e", "b_e", "b_d", "bias"):
            setattr(x, name, s[name].to(dev))
        return x


def train(e7a, out, m, k, epochs, balance):
    import torch
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    sae = SAE(384, m, k, dev)
    opt = torch.optim.Adam(sae.params(), lr=4e-4)
    cs = e7.chunks("bge", e7a)
    rng = np.random.default_rng(9)
    target = k / m
    rate = torch.full((m,), target, device=dev)
    step, log = 0, open(out / "train.jsonl", "w")
    for ep in range(epochs):
        for c in rng.permutation(len(cs)):
            v = np.asarray(cs[c], dtype=np.float32)
            order = rng.permutation(len(v))
            for i in range(0, len(v) - 4095, 4096):
                x = torch.from_numpy(v[order[i:i + 4096]]).to(dev)
                idx, val = sae.encode(x)
                loss = ((sae.decode(idx, val) - x) ** 2).sum(1).mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
                with torch.no_grad():
                    sae.W_d /= sae.W_d.norm(dim=1, keepdim=True)
                    fired = torch.zeros(m, device=dev).index_add_(0, idx.flatten(), torch.ones(idx.numel(), device=dev)) / len(x)
                    rate.mul_(0.99).add_(0.01 * fired)
                    if balance > 0:  # raise the bar for concepts that fire too often, lower it for rare ones
                        sae.bias += balance * (rate - target) / target * 1e-3
                if step % 200 == 0:
                    dead = int((rate < target / 100).sum())
                    rec = {"step": step, "epoch": ep, "loss": float(loss), "dead": dead,
                           "max_rate_x": float(rate.max() / target)}
                    log.write(json.dumps(rec) + "\n")
                    log.flush()
                    print(rec, flush=True)
                step += 1
    torch.save(sae.state(), out / "sae.pt")


def encode_all(e7a, out, batch=65536):
    """(idx, val) of every page, chunk by chunk."""
    import torch
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    sae = SAE.from_state(load(out), dev)
    for v in e7.chunks("bge", e7a):
        for i in range(0, len(v), batch):
            x = torch.from_numpy(np.asarray(v[i:i + batch], dtype=np.float32)).to(dev)
            with torch.no_grad():
                idx, val = sae.encode(x)
            yield idx.cpu().numpy(), val.cpu().numpy()


def stats(e7a, out):
    st = load(out)
    m, k = st["W_d"].shape[0], st["k"]
    df, vals = np.zeros(m, dtype=np.int64), []
    for idx, val in encode_all(e7a, out):
        df += np.bincount(idx.ravel(), minlength=m)
        vals.append(val[::50].ravel())
    vals = np.concatenate(vals)
    q99 = float(np.quantile(vals, 0.99))
    s = np.sort(df)[::-1]
    rep = {"pages": int(df.sum() // k), "concepts": m, "dead": int((df == 0).sum()),
           "df_max": int(s[0]), "df_p50": int(np.median(df)), "top1pct_share": float(s[: len(s) // 100].sum() / s.sum()),
           "act_q99": q99}
    (Path(out) / "stats.json").write_text(json.dumps(rep, indent=1))
    np.save(Path(out) / "df.npy", df)
    print(rep, flush=True)


def tokens(idx, val, ref, q, drop=None):
    """Concept tokens, each repeated by its activation quantized to 1..q (relative to `ref`); concepts in
    `drop` (a boolean mask: too common to index) are left out."""
    reps = np.clip(np.rint(val / ref * q), 1, q).astype(int)
    return " ".join(" ".join([f"zc{c}"] * r) for c, r in zip(idx, reps) if drop is None or not drop[c])


def dropped(out, cap):
    """Concepts firing on more than `cap` of the pages (0: keep all)."""
    if not cap:
        return None
    st = json.loads((Path(out) / "stats.json").read_text())
    return np.load(Path(out) / "df.npy") > cap * st["pages"]


def corpus(e7a, out, src, dst, q, cap):
    ref = json.loads((Path(out) / "stats.json").read_text())["act_q99"]
    drop = dropped(out, cap)
    gen = encode_all(e7a, out)
    idx = val = None
    j = 0
    p = subprocess.Popen(["zstd", "-dc", str(src)], stdout=subprocess.PIPE)
    f = open(dst, "wb")
    z = subprocess.Popen(["zstd", "-q", "-3", "-T4", "-c"], stdin=subprocess.PIPE, stdout=f)
    for line in p.stdout:
        if idx is None or j == len(idx):
            idx, val = next(gen)
            j = 0
        d = json.loads(line)
        d["concepts"] = tokens(idx[j], val[j], ref, q, drop)
        z.stdin.write((json.dumps(d, ensure_ascii=False) + "\n").encode())
        j += 1
    z.stdin.close()
    z.wait()
    f.close()


def queries(e7a, out, s, tsv_in, tsv_out, kq, q, cap):
    import torch
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    sae = SAE.from_state(load(out), dev)
    ref = json.loads((Path(out) / "stats.json").read_text())["act_q99"]
    drop = dropped(out, cap)
    qs = e7.queries(s) if tsv_in == "-" else [l.rstrip("\n").split("\t", 1) for l in open(tsv_in, encoding="utf-8")]
    vec = np.load(Path(e7a) / f"bge-q-{s}.npy").astype(np.float32)
    with torch.no_grad():
        idx, val = sae.encode(torch.from_numpy(vec).to(dev), k=kq)
    idx, val = idx.cpu().numpy(), val.cpu().numpy()
    with open(tsv_out, "w", encoding="utf-8") as f:
        for i, (qid, text) in enumerate(qs):
            f.write(f"{qid}\t{text} {tokens(idx[i], val[i], ref, q, drop)}\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--m", type=int, default=16384)
    ap.add_argument("--k", type=int, default=32)
    ap.add_argument("--kq", type=int, default=32)
    ap.add_argument("--q", type=int, default=8)
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--balance", type=float, default=0.0)
    ap.add_argument("--df-cap", type=float, default=0.0, help="leave out concepts on more than this share of pages")
    a = ap.parse_args()
    if a.cmd == "train":
        train(a.args[0], a.args[1], a.m, a.k, a.epochs, a.balance)
    elif a.cmd == "stats":
        stats(a.args[0], a.args[1])
    elif a.cmd == "corpus":
        corpus(a.args[0], a.args[1], a.args[2], a.args[3], a.q, a.df_cap)
    elif a.cmd == "queries":
        queries(a.args[0], a.args[1], a.args[2], a.args[3], a.args[4], a.kq, a.q, a.df_cap)
    else:
        sys.exit(__doc__)
