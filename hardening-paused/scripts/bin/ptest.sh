#!/bin/bash
# usage: ptest.sh REPO_DIR JOBS [module ...]
# Runs every test of the named modules (default: all). Slow modules are split into per-test shards; nothing is skipped.
S=/tmp/claude-0/s/933622891086/scratchpad
export PATH=$S/gitbin:$PATH PYTHONDONTWRITEBYTECODE=1
repo=$(cd "$1" && pwd) || exit 2; jobs=${2:-2}; shift 2
export repo out=$(mktemp -d $S/ptest.XXXXXX) PY=${PTEST_PY:-python3}
cd "$repo/tests" || exit 2
mods=("$@"); [ ${#mods[@]} -eq 0 ] && mods=($(ls test_*.py | sed 's/\.py$//'))
$PY -B - "${mods[@]}" > $out/shards <<'PY'
import sys, unittest
sys.path.insert(0, '.')
N = dict(test_graph_refresh_incremental=6, test_incremental_slices=6, test_install_portable=6, test_graph_refresh=4)
def walk(s):
    for t in s:
        if isinstance(t, unittest.TestSuite): yield from walk(t)
        else: yield t.id()
out = []
for m in sys.argv[1:]:
    ids = list(walk(unittest.defaultTestLoader.loadTestsFromName(m)))
    n = N.get(m, 1)
    for i in range(n):
        if ids[i::n]: out.append((n, m, i, ids[i::n]))
for n, m, i, ids in sorted(out, key=lambda x: -x[0]): print(f'{m}.{i}', *ids)
PY
run() { set -- $1; n=$1; shift; s=$(date +%s%N); timeout 300 $PY -B -m unittest "$@" >$out/$n.log 2>&1; rc=$?
  printf '%-36s rc=%s %5sms %s | %s\n' $n $rc $(( ($(date +%s%N)-s)/1000000 )) "$(grep -E '^Ran ' $out/$n.log | tail -1)" "$(tail -1 $out/$n.log)"; }
export -f run
xargs -d '\n' -P "$jobs" -I{} bash -c 'run "$1"' _ {} < $out/shards | tee $out/summary
echo "total tests: $(grep -oE 'Ran [0-9]+' $out/summary | awk '{s+=$2}END{print s}')  failing shards: $(grep -vc 'rc=0' $out/summary)  logs: $out"
