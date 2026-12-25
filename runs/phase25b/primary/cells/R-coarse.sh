set -euo pipefail
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
CG=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
{ echo max $(cat $CG/memory.max); echo swapmax $(cat $CG/memory.swap.max 2>/dev/null); } > /home/runner/work/searchEngine/searchEngine/results/cells/R-coarse.cg
/usr/bin/time -f '%e %U %S %F %R %M' -o /home/runner/work/searchEngine/searchEngine/results/cells/R-coarse.time /home/runner/work/searchEngine/searchEngine/target/release/se e31-bench --index /home/runner/m --queries /home/runner/w/measure.tsv --warm /home/runner/w/warm.tsv --route /home/runner/w/q.route --budgets /home/runner/w/budgets-E21-Q3.tsv --m 4 --k 160 --floor --arm R --workers 4 --manifest /home/runner/m/e31-manifest.json --out /home/runner/work/searchEngine/searchEngine/results/cells/R-coarse.tsv --coarse > /home/runner/work/searchEngine/searchEngine/results/cells/R-coarse.json
