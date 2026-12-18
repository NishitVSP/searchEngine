"""Site and homepage fields from a URL (NAVIGATION.md, section 4).

The site name of a URL is its registrable domain's label from the Public Suffix List
("maps.google.co.uk" -> "google") plus subdomain labels other than www/m/amp ("maps").
Hyphens are dropped inside a name token ("coca-cola" -> "cocacola").

  site   every page: the domain label as one token ("google")             [exact field]
  home   root pages only (path "", "/" or /index.*, no query string): the whole site name
         as one token, labels sorted ("googlemaps" for maps.google.com)   [exact field]
  homet  root pages only: the name's words, for per-term matching ("maps google";
         "coca-cola cocacola")                                            [separate field]

On a registrable domain's own root, home and homet are repeated by URL type and popularity,
so term frequency carries both: 2 times, plus with popularity 1 more for each of the top
1M, 100k, 10k, 1k and 100 domains. A subdomain's root has them once.

Popularity comes from Common Crawl's domain-level web graph ranks (harmonic centrality):
  python sitefields.py pop OUT.tsv [--top 1000000]   writes domain<TAB>bucket (1-4)
"""
import gzip, re, sys, urllib.parse, urllib.request

SKIP_SUB = {"www", "www1", "www2", "www3", "m", "mobile", "amp", "web"}
ROOT_FILE = re.compile(r"^/(index|default|home)\.(html?|php|aspx?|jsp|cfm)$", re.I)
CC_RANKS = ("https://data.commoncrawl.org/projects/hyperlinkgraph/{r}/domain/{r}-domain-ranks.txt.gz")
CC_RELEASE = "cc-main-2026-sep-oct-nov"
BUCKETS = (100, 1_000, 10_000, 100_000, 1_000_000)  # rank limits; a domain gets 1 per limit it is under

_ext = None


def _extract(host: str):
    global _ext
    if _ext is None:
        import tldextract
        _ext = tldextract.TLDExtract(suffix_list_urls=())  # the bundled list: no network
    return _ext(host)


def label_words(label: str):
    """A label and, if hyphenated, its joined form."""
    if "-" in label:
        return [label, label.replace("-", "")]
    return [label]


class SiteFields:
    """Computes the fields, cached per host (pages of one host repeat)."""

    def __init__(self, pop=None, cache_max=200_000):
        self.pop = pop or {}
        self.cache = {}
        self.cache_max = cache_max

    def host_info(self, host: str):
        r = self.cache.get(host)
        if r is None:
            e = _extract(host)
            if not e.suffix or not e.domain or e.domain.startswith("xn--") or e.domain.replace(".", "").isdigit():
                r = (None, [], [], 0)
            else:
                subs = [s for s in e.subdomain.split(".") if s and s not in SKIP_SUB and not s.startswith("xn--")]
                domain = f"{e.domain}.{e.suffix}"
                bucket = sum(self.pop.get(domain, 1 << 62) <= lim for lim in BUCKETS)
                r = (domain, subs, e.domain, bucket)
            if len(self.cache) >= self.cache_max:
                self.cache.clear()
            self.cache[host] = r
        return r

    def fields(self, url: str):
        """{"site", "home", "homet"} for a URL (empty strings when it has no site name)."""
        empty = {"site": "", "home": "", "homet": ""}
        try:
            u = urllib.parse.urlsplit(url)
            host = (u.hostname or "").lower()
        except ValueError:
            return empty
        domain, subs, name, bucket = self.host_info(host)
        if domain is None:
            return empty
        label = name.replace("-", "")
        out = {"site": label, "home": "", "homet": ""}
        if (u.path in ("", "/") or ROOT_FILE.match(u.path)) and not u.query:
            whole = "".join(sorted([x.replace("-", "") for x in subs] + [label]))
            words = " ".join(w for x in subs + [name] for w in label_words(x))
            reps = 1 if subs else 2 + bucket
            out["home"] = " ".join([whole] * reps)
            out["homet"] = " ".join([words] * reps)
        return out


def load_pop(path):
    """domain -> Common Crawl harmonic-centrality rank, from `pop` output."""
    pop = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            d, r = line.rstrip("\n").split("\t")
            pop[d] = int(r)
    return pop


def write_pop(out, top=1_000_000, release=CC_RELEASE):
    """Streams the first `top` lines of Common Crawl's domain ranks (sorted by harmonic
    centrality) and writes domain<TAB>rank. Reads only the start of the 2.7 GB file."""
    url = CC_RANKS.format(r=release)
    req = urllib.request.Request(url, headers={"User-Agent": "se-bench/0.1"})
    n = 0
    with urllib.request.urlopen(req, timeout=300) as r, gzip.GzipFile(fileobj=r) as g, \
            open(out, "w", encoding="utf-8") as f:
        for raw in g:
            line = raw.decode("utf-8", "replace")
            if line.startswith("#"):
                continue
            p = line.rstrip("\n").split("\t")
            rank, rev = int(p[0]), p[4]
            f.write(f"{'.'.join(reversed(rev.split('.')))}\t{rank}\n")
            n += 1
            if n >= top:
                break
    return n


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pop")
    p.add_argument("out")
    p.add_argument("--top", type=int, default=1_000_000)
    t = sub.add_parser("show")
    t.add_argument("urls", nargs="+")
    t.add_argument("--pop")
    a = ap.parse_args()
    if a.cmd == "pop":
        print(write_pop(a.out, a.top), "domains")
    else:
        sf = SiteFields(load_pop(a.pop) if a.pop else None)
        for u in a.urls:
            print(u, sf.fields(u))
