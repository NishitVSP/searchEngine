#!/usr/bin/env bash
# One-time developer setup inside WSL Ubuntu (run as your normal user).
# System packages are installed separately as root:
#   wsl -u root -- apt-get install -y build-essential pkg-config libssl-dev cmake clang lld \
#       python3-venv python3-pip python3-dev curl unzip zstd pigz jq
set -euo pipefail

# Rust (official installer from rustup.rs)
if ! command -v cargo >/dev/null 2>&1 && [ ! -x "$HOME/.cargo/bin/cargo" ]; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal -c clippy,rustfmt
fi
. "$HOME/.cargo/env"
rustc --version

# Python environment for experiments, evaluation and model training
VENV="$HOME/venvs/se"
[ -d "$VENV" ] || python3 -m venv "$VENV"
. "$VENV/bin/activate"
pip install -q --upgrade pip
pip install -q numpy scipy polars pyarrow pandas tqdm ir_datasets ir-measures huggingface_hub lightgbm
pip install -q torch transformers sentence-transformers onnx onnxruntime
python - <<'PY'
import torch, sys
print("python", sys.version.split()[0], "torch", torch.__version__, "cuda", torch.cuda.is_available())
PY

# Data and build output live on the Linux filesystem (fast, and what servers will use)
mkdir -p "$HOME/se-data" "$HOME/se-target"
echo "setup done"
