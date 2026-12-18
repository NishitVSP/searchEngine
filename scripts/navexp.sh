#!/usr/bin/env bash
# Navigational experiment E1 (NAVIGATION.md) on MS MARCO documents: build one index
# configuration, then score every query-time variant on TREC DL 2019/2020, MS MARCO document
# dev and the ORCAS navigational dev/test sets.
#   bash scripts/navexp.sh CONFIG OUT_DIR [POP_FILE]
#   CONFIG: base | nav | navpop | anchor | anchorsep | navpopanchor | anchornav | anchornav10
#     anchornav: link text as an ordinary field (weight 3, the E1 winner) plus the homepage
#     fields; anchornav10 the same with link-text weight 10
#   env: WORK (scratch), THREADS, LIMIT (documents; 0 = all)
#   Keeps the top 10 of every ORCAS run, the ORCAS queries and the judged roots' hosts, for
#   python/navexp_analyze.py.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
CONFIG=$1 OUT=$2 POP=${3:-}
WORK="${WORK:-$HOME/se-data/navexp-work}"
THREADS="${THREADS:-$(nproc)}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
mkdir -p "$OUT" "$WORK"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"

BASE="text:1:0.4 url:10:0.75"
NAV="site:0.25:0:exact home:0.25:0:exact homet:0.25:0:sep"
OFF=(--sep-weight site=0 --sep-weight home=0 --sep-weight homet=0)
case "$CONFIG" in
  base)         FIELDS="$BASE";                           STREAM=() ;;
  nav)          FIELDS="$BASE $NAV";                      STREAM=(--site-fields) ;;
  navpop)       FIELDS="$BASE $NAV";                      STREAM=(--site-fields --pop "$POP") ;;
  anchor)       FIELDS="$BASE anchor:3:0.6";              STREAM=(--anchors) ;;
  anchorsep)    FIELDS="$BASE anchor:1:0.6:sep";          STREAM=(--anchors) ;;
  navpopanchor) FIELDS="$BASE $NAV anchor:1:0.6:sep";     STREAM=(--site-fields --pop "$POP" --anchors) ;;
  anchornav)    FIELDS="$BASE $NAV anchor:3:0.6";         STREAM=(--site-fields --pop "$POP" --anchors) ;;
  anchornav10)  FIELDS="$BASE $NAV anchor:10:0.6";        STREAM=(--site-fields --pop "$POP" --anchors) ;;
  *) echo "unknown config $CONFIG"; exit 1 ;;
esac
FIELD_ARGS=(); for f in $FIELDS; do FIELD_ARGS+=(--field "$f"); done

# Query-time variants: name and search flags. Separate-field weights set the boost's size.
declare -A VAR
case "$CONFIG" in
  base|anchor) VAR=([plain]="" [concat]="--concat") ;;
  anchorsep) VAR=([a0]="--sep-weight anchor=0" [a1]="" [a2]="--sep-weight anchor=2" [a1-concat]="--concat") ;;
  anchornav|anchornav10)
    VAR=([off]="${OFF[*]}"
         [h2]="--sep-weight site=0 --sep-weight homet=0 --sep-weight home=2"
         [h3]="--sep-weight site=0 --sep-weight homet=0 --sep-weight home=3"
         [h2-concat]="--concat --sep-weight site=0 --sep-weight homet=0 --sep-weight home=2"
         [h3-concat]="--concat --sep-weight site=0 --sep-weight homet=0 --sep-weight home=3"
         [h2t1]="--sep-weight site=0 --sep-weight home=2 --sep-weight homet=1"
         [h2t1-concat]="--concat --sep-weight site=0 --sep-weight home=2 --sep-weight homet=1") ;;
  nav|navpop|navpopanchor)
    VAR=([off]="${OFF[*]}"
         [h1]="--sep-weight site=0 --sep-weight homet=0 --sep-weight home=1"
         [h2]="--sep-weight site=0 --sep-weight homet=0 --sep-weight home=2"
         [h3]="--sep-weight site=0 --sep-weight homet=0 --sep-weight home=3"
         [t1]="--sep-weight site=0 --sep-weight home=0 --sep-weight homet=1"
         [h2t1]="--sep-weight site=0 --sep-weight home=2 --sep-weight homet=1"
         [h2s1]="--sep-weight site=1 --sep-weight home=2 --sep-weight homet=0"
         [h2-concat]="--concat --sep-weight site=0 --sep-weight homet=0 --sep-weight home=2"
         [h2t1-concat]="--concat --sep-weight site=0 --sep-weight home=2 --sep-weight homet=1"
         [t1-concat]="--concat --sep-weight site=0 --sep-weight home=0 --sep-weight homet=1")
    if [ "$CONFIG" = navpopanchor ]; then
      for k in "${!VAR[@]}"; do VAR[$k]="${VAR[$k]} --sep-weight anchor=1"; done
      VAR[h2t1-noanchor]="--sep-weight site=0 --sep-weight home=2 --sep-weight homet=1 --sep-weight anchor=0"
    fi ;;
esac

idx="$WORK/idx-$CONFIG"
rm -rf "$idx"
python -I python/msmarco_doc.py stream --roots "$WORK/roots.tsv" --limit "${LIMIT:-0}" "${STREAM[@]}" \
  | /usr/bin/time -v "$SE" index --corpus /dev/stdin --out "$idx" --threads "$THREADS" "${FIELD_ARGS[@]}" \
    > "$OUT/index.json" 2> "$OUT/index.log"
python -I python/msmarco_doc.py queries "$WORK/q" --roots "$WORK/roots.tsv" 2> "$OUT/queries.log"
cp "$WORK"/q/*.qrels "$WORK"/q/orcas-*.tsv "$OUT"/ 2>/dev/null || true
awk '{ print $3 }' "$WORK"/q/orcas-*.qrels | sort -u > "$WORK/judged"
awk -F'\t' 'NR == FNR { j[$1]; next } ("D" $1) in j || $1 in j' "$WORK/judged" "$WORK/roots.tsv" \
  > "$OUT/judged-roots.tsv"

for v in "${!VAR[@]}"; do
  read -r -a flags <<< "${VAR[$v]}"
  for s in dl19 dl20 dev orcas-dev orcas-test; do
    "$SE" search --index "$idx" --queries "$WORK/q/$s.tsv" --threads "$THREADS" --k 100 \
      --run "$OUT/$v.$s.trec" "${flags[@]}" > "$OUT/$v.$s.json"
  done
  python -I python/navexp_score.py "$OUT" "$v" > "$OUT/$v.scores.json"
  for s in orcas-dev orcas-test; do awk '$4 <= 10' "$OUT/$v.$s.trec" > "$OUT/$v.$s.top10"; done
  rm -f "$OUT"/"$v".*.trec
done
rm -rf "$idx"
echo done
