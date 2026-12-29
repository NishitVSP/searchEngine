#!/usr/bin/env bash
# Standard Actions VM only. The public artifact contains only an encrypted packet.
set -euo pipefail
umask 077
i=$1
[[ "$i" =~ ^([0-9]|1[0-3])$ ]]
W="$RUNNER_TEMP/e61"
mkdir -p "$W/old" "$W/private" packet
printf '%s' "$RECIPIENT" | base64 -d > "$W/recipient.crt"
openssl x509 -in "$W/recipient.crt" -checkend 0 -noout
# The archive also contains qrels. Extract only the 70 tar offsets.
gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/17733485628/zip" > "$W/locators.zip"
unzip -p "$W/locators.zip" members.json > "$W/members.json"
gh run download 51500186535 -n "e26v2-shard-$i" -D "$W/old"
unset GH_TOKEN
n=$(python python/e61_shard.py prep "$W")
cut=$(( (4096*n + 104938070) / 104938071 ))
echo "restored 24E workload, shard $i, expected $n pages, cutoff $cut"
openssl cms -encrypt -binary -aes-256-gcm -outform DER -in "$W/members.json" -out "$W/test.der" "$W/recipient.crt"
SE=target/release/se
cargo build --locked --release -q -p se
python python/e7f_runner.py shard "$URL" "$W/members.json" "$(( i * 5 ))" 5 "$W" "$W/data"
"$SE" index --corpus "$W/data/part.jsonl.zst" --out "$W/idx0" --threads "$(nproc)" --field text:1:0.4 > /dev/null
I="$W/idx"
"$SE" rewrite --index "$W/idx0" --out "$I" --order bp --threads "$(nproc)" > /dev/null
rm -rf -- "$W/idx0"
for k in 10 200; do "$SE" kth --index "$I" --k "$k" > /dev/null; done
"$SE" range-stats --index "$I" --ranges 64 --min-df "$cut"
"$SE" e31-manifest --index "$I" --ranges 64 > /dev/null
"$SE" e40-sidecar --index "$I" --ranges 64 --cutoff "$cut"
for s in dl21 dl22; do
  "$SE" e10-analyze --index "$I" --queries "$W/$s.tsv" --out "$W/$s.qt.jsonl"
  for a in R0 R3; do
    b=Q
    if [ "$a" = R3 ]; then b=Q3; fi
    "$SE" e17-shard --index "$I" --queries "$W/$s.tsv" --route "$W/old/$s.route" --ranges 64 \
      --budget 4 --budgets "$W/old/budgets-$b-$s.tsv" --m 16 --k 160 --reps 1 --only b0 --out "$W/$s-$a.jsonl"
  done
  "$SE" e48-check --index "$I" --queries "$W/$s.tsv" --route "$W/old/$s.route" \
    --budgets "$W/old/budgets-Q-$s.tsv" --ref-budgets "$W/old/budgets-Q3-$s.tsv" \
    --model runs/phase27c/models/I-full.txt --manifest "$I/e31-manifest.json" --champion-io random \
    --route-impl fast --web 0 --exact-out "$W/$s-I0.jsonl" > "$W/$s-check.json"
done
python python/e61_shard.py compact "$W" "$i"
python python/e7_v2.py texts "$W/data/part.jsonl.zst" "$W/private/texts.jsonl" "$W/union.trec"
tar -C "$W/private" -czf "$W/packet.tgz" summary.json dl21.jsonl dl22.jsonl texts.jsonl
openssl cms -encrypt -binary -aes-256-gcm -outform DER -in "$W/packet.tgz" -out "packet/shard-$i.der" "$W/recipient.crt"
sha256sum "packet/shard-$i.der"
