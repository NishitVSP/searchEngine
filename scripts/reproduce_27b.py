#!/usr/bin/env python3
"""27B: one exact reproduction command per measured stage, and the offline reviewer check.

  python3 scripts/reproduce_27b.py            print the commands and which local inputs are present (nothing runs)
  python3 scripts/reproduce_27b.py --check    the offline check: verify.py --claims-only and python/test_e27b.py
                                              (no corpus, GPU, credentials, tokens or downloads)
The laptop stages read the private training artifacts listed in runs/phase27b/inputs.sha (WSL home); the runner stages
are workflow dispatches on standard free runners.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
R = HOME / "se-runs"
STAGES = [
    ("E47 audit (committed 27A artifacts)", [], "python3 python/e47_audit.py runs/phase27b/e47-audit.json"),
    ("E48 features, 14 v1 shards (laptop)", [R / "e23b-v1", R / "e27/t2ktrain.tsv"],
     "cargo build --release -p se && bash scripts/e48-local.sh export && bash scripts/e48-local.sh again"),
    ("E48 dataset, Gate 0 data checks", [R / "e40", R / "e27/t2ktrain"], "python3 python/e48_train.py build"),
    ("E48 five-fold fits (M, Witness, I)", [R / "e48/data.npz"], "python3 python/e48_train.py fit"),
    ("E48 out-of-fold gates 1-2", [R / "e48/data.npz"], "python3 python/e48_eval.py runs/phase27b/e48-oof.json"),
    ("E48 reference fixtures and Rust-vs-reference differential", [], "python3 python/test_e48.py"),
    ("E48 Gate 3 replay (laptop)", [R / "e48/oof-I.npy"],
     "python3 python/e48_eval.py routes I && bash scripts/e48-local.sh g3 I && python3 python/e48_eval.py gate3 I runs/phase27b/e48-gate3.json"),
    ("E48 Gate 4 judge (laptop GPU, cached training logits)", [R / "e40/judge-t2ktrain"],
     "python3 python/e48_judge.py prep && python3 python/e48_judge.py tokens && python3 python/e48_judge.py score_new && "
     "python3 python/e48_judge.py validate && python3 python/e48_judge.py score runs/phase27b/e48-gate4.json"),
    ("E48 Gate 5 refit and tree-walk equality", [R / "e48/data.npz"],
     "python3 python/e48_train.py refit && se e48-predict --model MODEL --features X.f32 --cols 41 --out S.f64 (vs LightGBM raw)"),
    ("E48 Gate 5 + E50 runner A (104.9M shard, run 51557419962)", [],
     "gh workflow run e50-served   # bash scripts/e50-runner.sh prep|e48check|e50check|e48pairs|e50pairs|rollback"),
    ("E51 runner B (prefix stores, run 51557427656)", [], "gh workflow run e51-reads   # python3 python/e51_account.py RESULTS"),
    ("E49 owner model", [], "python3 python/e49_capacity.py runs/phase27b/e49-capacity.json [EVIDENCE_KB_PER_PAGE]"),
    ("E49 replay (frozen 25B traces, gunzipped first)", [ROOT / "runs/phase25b/replay/traces.json.gz"],
     "gunzip -c runs/phase25b/replay/traces.json.gz > TRACES && for s in repro screen75 judge stress q3grid f18 q100 choose confirm; "
     "do E31_POOL=4 python3 python/e49_replay.py TRACES runs/phase27b $s; done && "
     "E31_POOL=4 python3 python/e49_replay.py TRACES runs/phase27b confirm q3amend && "
     "python3 python/e49_capacity.py runs/phase27b/e49-capacity-z.json 3.3273695320745866 && "
     "python3 python/e49_capacity.py windows runs/phase27b/e49-windows-75Q.json 3.3273695320745866"),
    ("27B chart", [], "python3 python/e27b_chart.py docs/27b-frontier.png"),
    ("E52 shard-group scaling", [R / "e48/sel-I.npy"], "python3 python/e52_scale.py runs/phase27b/e52-scale.json"),
]


def main():
    if "--check" in sys.argv:
        a = subprocess.call([sys.executable, str(ROOT / "scripts/verify.py"), "--claims-only"])
        b = subprocess.call([sys.executable, "-B", str(ROOT / "python/test_e27b.py")])
        return a or b
    for name, needs, cmd in STAGES:
        tag = "runner or committed inputs" if not needs else ("inputs present" if all(p.exists() for p in needs) else "inputs missing")
        print(f"[{tag}] {name}\n    {cmd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
