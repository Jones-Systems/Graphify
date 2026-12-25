#!/bin/bash
# corpus.sh KIND... : run the worktree extractor over the samples and compare with the oracles
set -e; W=/tmp/claude-0/s/933622891086/scratchpad/work/a5; mkdir -p $W/now; cd $W/now; ln -sf ../orc.* ../list.* .
for k in "$@"; do python3 ../run.py list.$k out.$k; python3 ../summ.py out.$k | head -1
 case $k in js) python3 ../cmp_js.py zz | head -1; python3 ../cls.py | head -1;; md) python3 ../cmp_md.py 0 | sed '/^==/,$d';; sh) python3 ../cmp_sh.py | cut -c1-160;; go) python3 ../cmp_go.py | tail -1;; esac; done
