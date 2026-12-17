"""Write MS MARCO in PISA's input formats.

usage: pisa_inputs.py DATA OUT
  OUT/collection.txt   one passage per line: "<id> <text>" (PISA plaintext: first token is the title)
  OUT/<set>.queries    "<qid>:<text>" for dl19, dl20, dev
  OUT/stopwords.txt    Lucene's English stopwords, as our engine and Anserini use
"""
import io, json, subprocess, sys
from pathlib import Path

STOP = ("a an and are as at be but by for if in into is it no not of on or such that the their then there "
        "these they this to was will with").split()


def main(data: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    coll = out / "collection.txt"
    if not coll.exists():
        src = subprocess.Popen(["zstd", "-dc", str(data / "msmarco" / "passages.jsonl.zst")], stdout=subprocess.PIPE)
        with open(coll, "w", encoding="utf-8") as f:
            for line in io.TextIOWrapper(src.stdout, encoding="utf-8"):
                d = json.loads(line)
                f.write(f"{d['id']} {' '.join(d['text'].split())}\n")
        src.wait()
    for s in ("dl19", "dl20", "dev"):
        with open(data / "msmarco" / f"{s}.tsv", encoding="utf-8") as fi, open(out / f"{s}.queries", "w", encoding="utf-8") as fo:
            for line in fi:
                qid, text = line.rstrip("\n").split("\t", 1)
                fo.write(f"{qid}:{' '.join(text.split())}\n")
    (out / "stopwords.txt").write_text("\n".join(STOP) + "\n")
    print(f"wrote PISA inputs to {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
