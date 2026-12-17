#!/usr/bin/env bash
# The same checks CI runs: formatting, lints, tests.
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
cargo fmt --all --check
cargo clippy --all-targets -- -D warnings
cargo test --all -q
