"""E27 (24F §5, §13): fixed-budget exchange credit under a frozen pointwise judge order. Reference code from the 24F
directive (docs/ASTRA-24F-Which-128-Should-MiniLM-Read.md), unchanged."""
from math import comb


def admission_labels(forced, positive, k, ref_rr, lam=0.5, beta=0.05):
    """Inputs in frozen judge order. Outputs mean utility and centered coefficients.
    Entries for forced rows are zero placeholders. All ranks in the math start at 1.
    """
    m = len(forced)
    if len(positive) != m or not 0.0 <= ref_rr <= 1.0:
        raise ValueError("shape or reference")
    f = [bool(x) for x in forced]
    y = [bool(x) for x in positive]
    n = m - sum(f)
    if not 0 <= k <= n:
        raise ValueError("invalid budget")
    p = k / n if n else 0.0
    den = comb(n, k)
    # Prefix range additions cover nonpositive optional rows only.
    # Suffix range additions cover every optional row.
    left = [0.0] * (m + 1)
    right = [0.0] * (m + 1)
    self_mass = [0.0] * m
    mean_h = 0.0
    nf = no = nn = 0  # forced, optional, optional nonpositive before i
    for i in range(m):
        o = int(not f[i])
        after = n - no - o
        if y[i]:
            for a in range(min(nn, 9 - nf) + 1):
                t = k - a - o
                if not 0 <= t <= after:
                    continue
                rr = 1.0 / (1 + nf + a)
                h = rr + lam * min(rr, ref_rr)
                mass = h * ((comb(nn, a) * comb(after, t)) / den)
                mean_h += mass
                if o:
                    self_mass[i] += mass
                if a:
                    add = mass * a / nn
                    left[0] += add
                    left[i] -= add
                if t:
                    right[i + 1] += mass * t / after
            if f[i]:
                break  # a forced positive prevents any later first positive
        nf += int(f[i])
        no += o
        nn += o * int(not y[i])
        if nf >= 10:
            break
    top = min(10, m)
    nt = sum(not b for b in f[:top])
    mean = mean_h - lam * ref_rr + beta * ((top - nt) + p * nt) / 10
    b = [0.0] * m
    if k == 0 or k == n:
        return mean, b
    scale = (n - 1) / (n * p * (1.0 - p))
    l = r = 0.0
    for i in range(m):
        l += left[i]
        r += right[i]
        if not f[i]:
            joint = self_mass[i] + r + (0.0 if y[i] else l)
            b[i] = scale * (joint - p * mean_h)
            b[i] += (beta / 10) * (int(i < 10) - nt / n)
    return mean, b


def make_targets(pool, logits, rel, lam=0.5, beta=0.05, tie=None):
    """For train2k only. Pass qrel grades, logits and tie keys in P order."""
    from math import isfinite
    m = len(pool)
    if len(logits) != m or len(rel) != m or not all(map(isfinite, logits)):
        raise ValueError("bad rows")
    # rank in P is a valid tie key only when this matches production
    if tie is None:
        tie = range(m)
    if len(tie) != m:
        raise ValueError("bad tie key")
    order = sorted(range(m), key=lambda i: (-float(logits[i]), tie[i]))
    h = min(48, m)
    k = min(128, m) - h
    base = [i for i in order if i < 160]
    ref = next((1/r for r,i in enumerate(base[:10],1) if rel[i] > 0), 0.0)
    mean, b = admission_labels([i < h for i in order],
                               [rel[i] > 0 for i in order], k, ref, lam, beta)
    out = [0.0] * m
    for i, value in zip(order, b):
        out[i] = value
    return ref, mean, out[h:]
