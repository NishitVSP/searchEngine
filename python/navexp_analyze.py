"""Which ORCAS navigational queries each mechanism finds (NAVIGATION.md, E1b).

usage: navexp_analyze.py RESULTS_DIR [SET]      (SET: orcas-dev, the default, or orcas-test)
  RESULTS_DIR/navexp-CONFIG/  outputs of scripts/navexp.sh: SET.tsv, SET.qrels,
                              judged-roots.tsv, VARIANT.SET.top10
Each query falls in one class by how its words relate to the site names of its clicked roots:
  exact      the query's words joined (typed or sorted) are a clicked root's whole site name:
             "github", "bank of america", "google maps"; the exact homepage field can fire
  name+words a clicked root's domain label is one of the query's words, or its words joined
             contain it, with other words besides: "facebook login", "irs refund status"
  other      neither: a brand that differs from its domain ("bofa", "usps tracking" for
             usps.com is name+words), a misspelling, or a description of the site
For every configuration and variant: queries per class, hit@1 and MRR@10 per class.
"""
import hashlib, re, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sitefields import SiteFields  # noqa: E402

WORD = re.compile(r"[a-z0-9]+")


def words(text):
    return WORD.findall(text.lower())


def classify(q, names):
    """names: (whole site name, domain label) of each clicked root."""
    w = words(q)
    if not w:
        return "other"
    joined, joined_sorted = "".join(w), "".join(sorted(w))
    if any(whole and whole in (joined, joined_sorted) for whole, _ in names):
        return "exact"
    if any(label and (label in w or label in joined) for _, label in names):
        return "name+words"
    return "other"


def read_top10(p):
    r = defaultdict(list)
    for line in open(p, encoding="utf-8"):
        q, _, d, rank, *_ = line.split()
        r[q].append((int(rank), d.lstrip("D")))
    return {q: sorted(v) for q, v in r.items()}


def main(results: Path, set_name="orcas-dev"):
    dirs = sorted(d for d in results.iterdir() if d.is_dir() and (d / f"{set_name}.tsv").exists())
    if not dirs:
        sys.exit(f"no {set_name}.tsv under {results}")
    first = dirs[0]
    queries = dict(line.rstrip("\n").split("\t", 1) for line in open(first / f"{set_name}.tsv", encoding="utf-8"))
    rel = defaultdict(set)
    for line in open(first / f"{set_name}.qrels", encoding="utf-8"):
        q, _, d, r = line.split()
        if int(r) > 0:
            rel[q].add(d.lstrip("D"))
    host = dict(line.rstrip("\n").split("\t", 1) for line in open(first / "judged-roots.tsv", encoding="utf-8"))
    sf = SiteFields()
    name_of = {}
    for d, h in host.items():
        f = sf.fields(f"http://{h}/")
        name_of[d] = (f["home"].split(" ")[0] if f["home"] else "", f["site"])
    cls = {q: classify(t, [name_of[d] for d in rel[q] if d in name_of]) for q, t in queries.items() if rel[q]}
    classes = ["exact", "name+words", "other"]
    count = {c: sum(v == c for v in cls.values()) for c in classes}
    n = len(cls)

    rows = []
    for d in dirs:
        config = d.name.removeprefix("navexp-")
        for p in sorted(d.glob(f"*.{set_name}.top10")):
            variant = p.name[: -len(f".{set_name}.top10")]
            run = read_top10(p)
            hit, rr = defaultdict(float), defaultdict(float)
            for q, c in cls.items():
                ranked = run.get(q, [])
                first_rel = next((rank for rank, doc in ranked if doc in rel[q]), None)
                hit[c] += first_rel == 1
                rr[c] += 1 / first_rel if first_rel else 0
            rows.append((config, variant, hit, rr))

    md = [f"## ORCAS navigational queries by class ({set_name}, {n} queries)", "",
          "| Class | queries | share |", "|---|---:|---:|"]
    md += [f"| {c} | {count[c]} | {count[c] / n:.1%} |" for c in classes]
    md += ["", "hit@1 / MRR@10 per class, and over all queries:", "",
           "| Config | Variant | " + " | ".join(classes) + " | all |", "|---|---|" + "---:|" * (len(classes) + 1)]
    for config, variant, hit, rr in rows:
        cells = [f"{hit[c] / max(1, count[c]):.3f} / {rr[c] / max(1, count[c]):.3f}" for c in classes]
        cells.append(f"{sum(hit.values()) / n:.3f} / {sum(rr.values()) / n:.3f}")
        md.append(f"| {config} | {variant} | " + " | ".join(cells) + " |")
    md += ["", "Examples per class (query -> clicked site):", ""]
    for c in classes:
        ex = [q for q, v in sorted(cls.items(), key=lambda x: hashlib.md5(x[0].encode()).hexdigest()) if v == c][:8]
        md.append(f"- {c}: " + "; ".join(f"\"{queries[q]}\" -> {host[next(iter(rel[q] & host.keys()))]}"
                                       for q in ex if rel[q] & host.keys()))
    print("\n".join(md))


if __name__ == "__main__":
    main(Path(sys.argv[1]), *(sys.argv[2:3]))
