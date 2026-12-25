set -euo pipefail
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
CG=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
{ echo max $(cat $CG/memory.max); echo swapmax $(cat $CG/memory.swap.max 2>/dev/null); } > /home/runner/work/searchEngine/searchEngine/results/cells/open-U-0.85.cg
/usr/bin/time -f '%e %U %S %F %R %M' -o /home/runner/work/searchEngine/searchEngine/results/cells/open-U-0.85.time /home/runner/work/searchEngine/searchEngine/target/release/se e31-bench --index /home/runner/m --queries /home/runner/w/confirm.tsv --warm /home/runner/w/cwarm.tsv --route /home/runner/w/q.route --budgets /home/runner/w/budgets-E21-Q3.tsv --m 4 --k 160 --floor --arm U --workers 4 --manifest /home/runner/m/e31-manifest.json --out /home/runner/work/searchEngine/searchEngine/results/cells/open-U-0.85.tsv --arrivals /home/runner/w/arr-0.85.txt > /home/runner/work/searchEngine/searchEngine/results/cells/open-U-0.85.json
