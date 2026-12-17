#!/usr/bin/env bash
# Release build of the workspace inside WSL, with build output on the Linux filesystem.
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
cargo build --release "$@"
