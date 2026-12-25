#!/bin/bash
# usage: suite.sh LABEL ; run whole suite serially-by-module, 2 at a time, with caller's PATH/HOME/umask, print failing modules and counts
S=/tmp/claude-0/s/933622891086/scratchpad; W=$S/work/a9; O=$W/m_$1; mkdir -p $O; T=${TREE:-/home/user/wt/a9}
export PYTHONDONTWRITEBYTECODE=1 O PY=${PY:-python3}
cd $T/tests
ls test_*.py | sed 's/\.py$//' | xargs -P ${J:-2} -I{} bash -c '$PY -B -m unittest {} > $O/{}.log 2>&1; echo "{} rc=$? $(grep -E "^Ran " $O/{}.log | tail -1) | $(tail -1 $O/{}.log)"' > $O/summary
grep -v "rc=0" $O/summary; echo "$1: total $(grep -oE 'Ran [0-9]+' $O/summary | awk '{s+=$2}END{print s}') failing modules $(grep -vc 'rc=0' $O/summary)"
