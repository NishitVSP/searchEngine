"""Review archived results without the corpus, or print the commands for a private reconstruction."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument("--check",action="store_true",help="Standard-library claims and integrity tests")
    g.add_argument("--bootstrap",action="store_true",help="Recompute paired intervals using NumPy")
    args=p.parse_args()
    if args.check:
        subprocess.run([sys.executable,"-B","scripts/verify.py","--claims-only"],cwd=ROOT,check=True)
    elif args.bootstrap:
        subprocess.run([sys.executable,"-B","python/e61_results.py","--bootstrap"],cwd=ROOT,check=True)
    else:
        print("""Public review
  python3 scripts/reproduce_28b.py --check
  python3 scripts/reproduce_28b.py --bootstrap

To reconstruct the private comparison, use a separate clean copy at the results commit.
Use a fresh directory W outside the checkout and protect its contents.
The 24E artifact dependency, production inputs and limitations are in DECISION-REPORT-28B.md.
The following example assumes Bash, GH CLI and the 24E archives still available.

  umask 077
  openssl req -new -x509 -newkey rsa:3072 -nodes -days 10 -subj /CN=28B -keyout "$W/key.pem" -out "$W/recipient.crt"
  gh workflow run e61-v2.yml -f "recipient=$(base64 -w0 "$W/recipient.crt")"
  # Once the 14 standard jobs complete, set RUN to the rebuild ID.
  gh run download "$RUN" --pattern 'e61-v2-*' --dir "$W/packets"
  python3 -B python/e61_merge.py unpack "$W"
  python3 -B python/e61_merge.py merge "$W"
  python3 -B python/e61_merge.py check "$W"

The merge compares the regenerated seal with the committed one. No relevance grades
are needed to reproduce candidate identity. A new run with different list hashes
requires its own registration and review. The sealed comparison is never re-evaluated
by the review command. For the original evaluation commands see DECISION-REPORT-28B.md.
Keep all private data, including encrypted packet keys, outside the repository.""")


if __name__=="__main__":
    main()
