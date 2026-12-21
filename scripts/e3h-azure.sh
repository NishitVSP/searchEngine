#!/usr/bin/env bash
# E3h (ROUTING.md): one Azure VM with a Zen 4 CPU and local NVMe, from the user's student credits.
# Creates the VM, sets it up, copies E3c's shard indexes to it through short-lived signed links
# (the GitHub token never leaves this machine), runs scripts/e3h-vm.sh, fetches the results and
# deletes the resource group, also on failure.
#   bash scripts/e3h-azure.sh [SIZE] [LOCATION]
# Runs from Git Bash on Windows: the Azure CLI (Windows or WSL), signed in; gh for artifact links.
set -euo pipefail
cd "$(dirname "$0")/.."
SIZE=${1:-Standard_D4ads_v6} LOC=${2:-centralindia}
RG=se-e3h-rg VM=se-e3h RUN=50705336626 REPO=NishitVSP/searchEngine
OUT=runs/phase3-e3h; mkdir -p "$OUT"
# the Windows Azure CLI if installed (browser sign-in; called through its own Python, since az.cmd
# goes through cmd.exe), else the one in WSL (device-code sign-in)
WINPY="/c/Program Files/Microsoft SDKs/Azure/CLI2/python.exe"
if [ -f "$WINPY" ]; then az() { MSYS_NO_PATHCONV=1 "$WINPY" -IBm azure.cli "$@"; }
else az() { MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -- /home/nishit/venvs/az/bin/az "$@"; }; fi
KEY="$HOME/.ssh/se_e3h"; [ -f "$KEY" ] || ssh-keygen -q -t ed25519 -N "" -f "$KEY"
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30)
cleanup() { echo "deleting $RG"; az group delete -n $RG --yes --no-wait || true; }
trap cleanup EXIT
az group create -n $RG -l "$LOC" -o none
az vm create -g $RG -n $VM --size "$SIZE" --image Ubuntu2404 --admin-username azureuser \
  --ssh-key-values "$(cat "$KEY.pub")" --public-ip-sku Standard --os-disk-size-gb 64 -o json > "$OUT/vm.json"
IP=$(python -c "import json,sys; print(json.load(open(sys.argv[1]))['publicIpAddress'])" "$OUT/vm.json")
H="azureuser@$IP"
for i in $(seq 1 30); do "${SSH[@]}" "$H" true 2>/dev/null && break; sleep 10; done
scp -i "$KEY" scripts/e3h-vm.sh "$H":
"${SSH[@]}" "$H" bash e3h-vm.sh setup | tail -12
"${SSH[@]}" "$H" "mkdir -p /mnt/nvme/zips"
gh api "repos/$REPO/actions/runs/$RUN/artifacts" --paginate --jq '.artifacts[] | select(.name|startswith("idx-")) | [.name, .id] | @tsv' |
while read -r name id; do
  url=$(curl -s -o /dev/null -w "%{redirect_url}" -H "Authorization: Bearer $(gh auth token)" "https://api.github.com/repos/$REPO/actions/artifacts/$id/zip")
  "${SSH[@]}" -n "$H" "curl -sSf --retry 3 -o /mnt/nvme/zips/$name.zip '$url'" && echo "$name copied"
done
# the MS MARCO dev questions (6,980), as used throughout
MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -- cat /home/nishit/se-data/msmarco/dev.tsv > "$OUT/dev.tsv"
scp -i "$KEY" "$OUT/dev.tsv" "$H:/mnt/nvme/dev.tsv" && rm "$OUT/dev.tsv"
"${SSH[@]}" "$H" bash e3h-vm.sh bench | tail -30
scp -i "$KEY" "$H:/mnt/nvme/results/*" "$OUT/"
echo "results in $OUT"
