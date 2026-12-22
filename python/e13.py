"""E13 (E13.md): text selection for the judge under fixed token and storage budgets. Pure functions shared by the
FineWeb sizing (e13_size.py) and the document evaluation (e13_eval.py).

Tokens are MiniLM WordPiece ids. Words are rebuilt from WordPieces ("##" pieces join the previous word) and analyzed
by the engine's analyzer (python port in e11_select.py: lowercase, apostrophes, Lucene stopwords, Porter2).
"""
import math
import re

from e11_select import STOP, STEM, tokens as lex_tokens

PUNCT = re.compile(r"^[^\w]+$")
URLISH = re.compile(r"(http|www|\.com|\.org|\.net|/)")
SEP_TOKEN = "."  # the one separator token between a shortened prefix and an evidence span (counted in the budget)


def words(pieces):
    """[(word, first_index, last_index_exclusive)] from WordPiece strings."""
    out = []
    for i, p in enumerate(pieces):
        if p.startswith("##") and out:
            w, a, _ = out[-1]
            out[-1] = (w + p[2:], a, i + 1)
        else:
            out.append((p, i, i + 1))
    return out


def stems_of(word):
    """Analyzed terms of one rebuilt word (usually one)."""
    return [STEM.stemWord(t) for t in lex_tokens(word) if t not in STOP]


def term_positions(pieces):
    """Per WordPiece index, the analyzed stems its word yields (assigned to the word's first piece), plus per-word info."""
    ws = words(pieces)
    per = [[] for _ in pieces]
    for w, a, b in ws:
        per[a] = stems_of(w)
    return per, ws


def bm25_idf(df, n):
    return math.log(1 + (n - df + 0.5) / (df + 0.5))


# ---------- E13b: query-time matched windows over the first 480 body tokens (diagnostic) ----------

def window_starts(n, size, stride, first=0):
    if n <= first + size:
        return [first]
    s = list(range(first, n - size + 1, stride))
    if s[-1] != n - size:
        s.append(n - size)
    return s


def snap(pieces, a, b):
    """Move a window to whole-word boundaries: start forward past '##' pieces, end back before a split word."""
    while a < b and pieces[a].startswith("##"):
        a += 1
    while b < len(pieces) and b > a and pieces[b].startswith("##"):
        b -= 1
    return a, b


def window_score(per, a, b, qidf, total):
    """S = 0.60 coverage + 0.25 frequency + 0.15 proximity, each normalized by the query's eligible IDF total."""
    tf = {}
    for i in range(a, b):
        for t in per[i]:
            if t in qidf:
                tf[t] = tf.get(t, 0) + 1
    cov = sum(qidf[t] for t in tf)
    freq = sum(qidf[t] * min(c, 3) / 3 for t, c in tf.items())
    prox = 0.0
    for c in range(a, max(a + 1, b - 31), 8):  # 32-token subwindows, 8-token steps
        seen = {t for i in range(c, min(b, c + 32)) for t in per[i] if t in qidf}
        prox = max(prox, sum(qidf[t] for t in seen))
    return (0.60 * cov + 0.25 * freq + 0.15 * prox) / total


def matched_window(pieces, ids, qidf, size=192, stride=32, margin=0.05):
    """Variant 1: the best contiguous window of <= size tokens; the leading prefix unless it gains >= margin."""
    total = sum(qidf.values())
    lead = ids[:size]
    if not qidf or total <= 0:
        return lead, False
    per, _ = term_positions(pieces)
    base = window_score(per, 0, min(size, len(ids)), qidf, total)
    best, best_ab = base, (0, min(size, len(ids)))
    for s in window_starts(len(ids), size, stride):
        a, b = snap(pieces, s, min(s + size, len(ids)))
        sc = window_score(per, a, b, qidf, total)
        if sc > best + 1e-12:
            best, best_ab = sc, (a, b)
    if best - base < margin or best_ab[0] == 0:
        return lead, False
    a, b = best_ab
    return ids[a:b], True


def lead_plus_evidence(pieces, ids, qidf, sep_id, lead=64, span=127, stride=32, margin=0.05):
    """Variant 2: first `lead` tokens + separator + best later span of <= span tokens (192 in all)."""
    total = sum(qidf.values())
    whole = ids[:lead + 1 + span]
    if not qidf or total <= 0 or len(ids) <= lead + 1 + span:
        return ids[:192], False
    per, _ = term_positions(pieces)
    base = window_score(per, lead, min(lead + span, len(ids)), qidf, total)   # the text W192 already shows there
    best, best_ab = base, None
    for s in window_starts(len(ids), span, stride, first=lead):
        a, b = snap(pieces, s, min(s + span, len(ids)))
        if a < lead:
            continue
        sc = window_score(per, a, b, qidf, total)
        if sc > best + 1e-12:
            best, best_ab = sc, (a, b)
    if best_ab is None or best - base < margin or best_ab[0] <= lead:
        return ids[:192], False
    a, b = best_ab
    return ids[:lead] + [sep_id] + ids[a:b], True


# ---------- E13c: index-time evidence span (query-independent) and query-time substitution ----------

def span_penalty(pieces, a, b):
    """Share of the span's tokens that are punctuation, part of a URL-like word, or a repeat of the previous token."""
    bad = 0
    for i in range(a, b):
        p = pieces[i]
        if PUNCT.match(p.replace("##", "")) or (i > a and pieces[i] == pieces[i - 1]):
            bad += 1
    for w, wa, wb in words(pieces[a:b]):
        if URLISH.search(w):
            bad += wb - wa
    return min(1.0, bad / max(1, b - a))


def index_span(pieces, ids, df, n, m, cap_df=10, common=0.10):
    """The stored evidence span: (a, b) in tokens 192..480 maximizing (novelty + 0.25 continuity) x (1 - penalty)^2,
    or None. importance(t) = min(idf, idf(cap_df)) x (1 + ln(1 + min(tf(t, D), 5))); terms with df/n > common
    are boilerplate and ignored; D is the first 480 tokens."""
    if len(ids) <= 192:
        return None
    per, _ = term_positions(pieces)
    cap = bm25_idf(cap_df, n)
    tfD = {}
    for i in range(len(ids)):
        for t in per[i]:
            tfD[t] = tfD.get(t, 0) + 1
    head = {t for i in range(min(192, len(ids))) for t in per[i]}

    def imp(t):
        d = df.get(t, 0)
        if d == 0 or d / n > common:
            return 0.0
        return min(bm25_idf(d, n), cap) * (1 + math.log(1 + min(tfD.get(t, 0), 5)))
    best, best_ab = 0.0, None
    for s in window_starts(len(ids), m, max(1, m // 2), first=192):
        a, b = snap(pieces, s, min(s + m, len(ids)))
        if b <= a or a < 192:
            continue
        terms = {t for i in range(a, b) for t in per[i]}
        nov = sum(imp(t) for t in terms if t not in head)
        cont = sum(imp(t) for t in terms if t in head)
        sc = (nov + 0.25 * cont) * (1 - span_penalty(pieces, a, b)) ** 2
        if sc > best + 1e-12:
            best, best_ab = sc, (a, b)
    return best_ab


def substitute(head_pieces, head_ids, ev_pieces, ev_ids, qterms, sep_id, budget=192):
    """Query time: the stored prefix, or a shortened prefix + separator + evidence when the evidence holds a query term
    the prefix lacks and the cut drops no query term found only in the removed tail."""
    if not ev_ids or not qterms:
        return head_ids[:budget], False
    hper, _ = term_positions(head_pieces)
    eper, _ = term_positions(ev_pieces)
    in_h = {t for ts in hper for t in ts}
    in_e = {t for ts in eper for t in ts}
    if not ((in_e - in_h) & qterms):
        return head_ids[:budget], False
    keep = budget - len(ev_ids) - 1
    # whole words only: cut the kept head back to a word start
    while keep > 0 and keep < len(head_pieces) and head_pieces[keep].startswith("##"):
        keep -= 1
    kept = {t for ts in hper[:keep] for t in ts}
    removed = {t for ts in hper[keep:] for t in ts}
    if (removed - kept) & qterms:
        return head_ids[:budget], False
    return head_ids[:keep] + [sep_id] + ev_ids, True
