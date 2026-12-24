set -euo pipefail
/home/runner/work/searchEngine/searchEngine/target/release/se route-features --index /home/runner/m --queries warm.tsv --ranges 64 --out /dev/null --threads 1 > /dev/null
/usr/bin/time -f '%F %I %M %U %S %e' -o /home/runner/work/searchEngine/searchEngine/results/time-router.txt /home/runner/work/searchEngine/searchEngine/target/release/se route-features --index /home/runner/m --queries dev.tsv --ranges 64 --out /dev/null --threads 1 > /dev/null
