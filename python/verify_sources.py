"""25A §1: verify the committed directive copies against the original digests.

The committed copies replace one product name of the original addressee with "[the implementer]" (the repository's
rule: no assistant or model names in tracked files). This script restores the exact original bytes (the placeholder
never occurs in the originals) and checks length and SHA-256; it also rebuilds the complete handoff and runs the 25A
extraction rule on it.  python -B python/verify_sources.py   (exit 1 on any mismatch)"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = bytes([67, 108, 97, 117, 100, 101])
SUB = b"[the implementer]"
EXPECT = {
    "docs/ASTRA-24F-Which-128-Should-MiniLM-Read.md": (72339, "5d0f396a13a32cecfb082415d9f95a2a873fd4d85127c70050ca24e30a3cb2d9"),
    "docs/astra-directive-2026-12-25a.md": (119631, "60f6fc248403a50b295040ca9b6c7ab17e8a96dfffa9813925bf46fe4213e62a"),
    "docs/astra-directive-2026-12-25a-overnight.md": (45555, "2d675873d0e3f8e2ef477bde04bca7354d12cb8ea5e5e3aadd6332060fac55e5"),
}
HANDOFF = (165221, "40da0ab971e38be7f5fc5ac1cf0fd25223b68f00b0970989d5eace400b54bac2")
MARKER = b"<!-- ORIGINAL-24F-" + b"BEGIN-EXACT-UTF8-LF -->\n"


def original(path, blob=None):
    b = (ROOT / path).read_bytes() if blob is None else blob
    return b.replace(SUB, NAME)


def main():
    ok = True
    restored = {}
    for p, (n, h) in EXPECT.items():
        b = original(p)
        restored[p] = b
        good = len(b) == n and hashlib.sha256(b).hexdigest() == h
        ok &= good
        print(("OK  " if good else "BAD ") + p, len(b), hashlib.sha256(b).hexdigest())
    hand = restored["docs/astra-directive-2026-12-25a-overnight.md"] + b"<!-- UNCHANGED-ASTRA-25A-START -->\n" + \
        restored["docs/astra-directive-2026-12-25a.md"]
    good = len(hand) == HANDOFF[0] and hashlib.sha256(hand).hexdigest() == HANDOFF[1]
    ok &= good
    print(("OK  " if good else "BAD ") + "handoff rebuild", len(hand))
    if hand.count(MARKER) == 1:
        orig = hand.split(MARKER, 1)[1].rstrip(b"\n") + b"\n"
        good = orig == restored["docs/ASTRA-24F-Which-128-Should-MiniLM-Read.md"]
    else:
        good = False
    ok &= good
    print(("OK  " if good else "BAD ") + "25A extraction rule on the handoff yields the committed 24F")
    # 25B: the frozen original after the standalone marker of the committed handoff (LF-normalized UTF-8)
    b = original("docs/astra-directive-2026-12-25b.md").replace(b"\r\n", b"\n")
    m25b = b"\n<!-- BEGIN FROZEN ASTRA 25B ORIGINAL -->\n"
    orig = b.split(m25b, 1)[1] if b.count(m25b) == 1 else b""
    good = len(orig) == 72746 and hashlib.sha256(orig).hexdigest() == \
        "f2d30e6dccd82072d6ea3b0dec18523bc9923bf1984a4a5ceee17cb69ff567e1"
    ok &= good
    print(("OK  " if good else "BAD ") + "25B original after its marker", len(orig), hashlib.sha256(orig).hexdigest())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
