"""Queries for learned sparse indexes whose query side is plain words (DeepImpact).

usage: lsr_queries.py basic TOPICS.tsv > ENCODED.tsv
       lsr_queries.py check TOPICS.tsv PUBLISHED.tsv   (agreement with a published encoding, JSON)

`basic` applies BERT's basic tokenization (lowercase, strip accents, split off punctuation) and
keeps each word once, as in the published DeepImpact dev queries.
"""

import json
import sys
import unicodedata


def basic(text):
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    out, cur = [], []
    for c in text:
        cat = unicodedata.category(c)
        if c.isspace() or cat.startswith("P") or (cat.startswith("S") and not c.isalnum()):
            if cur:
                out.append("".join(cur))
                cur = []
            if not c.isspace():
                out.append(c)
        else:
            cur.append(c)
    if cur:
        out.append("".join(cur))
    seen, words = set(), []
    for w in out:
        if w not in seen:
            seen.add(w)
            words.append(w)
    return words


def read(path):
    with open(path, encoding="utf-8") as f:
        return dict(line.rstrip("\n").split("\t", 1) for line in f if "\t" in line)


def main():
    mode = sys.argv[1]
    topics = read(sys.argv[2])
    if mode == "basic":
        for qid, text in topics.items():
            print(f"{qid}\t{' '.join(basic(text))}")
    elif mode == "check":
        pub = read(sys.argv[3])
        same = sum(set(basic(topics[q])) == set(pub[q].split()) for q in pub if q in topics)
        # words of the published encoding that our tokenization also produces
        hit = tot = 0
        for q, enc in pub.items():
            if q in topics:
                ours = set(basic(topics[q]))
                for w in enc.split():
                    tot += 1
                    hit += w in ours
        print(json.dumps({"queries": len(pub), "same_word_set": same / len(pub), "word_recall": hit / max(tot, 1)}))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
