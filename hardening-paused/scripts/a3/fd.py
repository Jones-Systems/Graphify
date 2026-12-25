"""Cold sliced build of a repository with DIRS directories under a soft RLIMIT_NOFILE of 1024."""
import sys, tempfile, shutil, time, json
from pathlib import Path
import synth
dirs, soft = int(sys.argv[1]), sys.argv[2]
root = synth.setup(tempfile.mkdtemp(prefix='fd-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
try:
    files = {f'src/p{i:04d}/m.py': b'def f%d():\n    pass\n' % i for i in range(dirs)}
    c = synth.mirror(root, files)
    m = synth.manifest_v2(root, c, [dict(prefix='src/', name='src', buckets=4)])
    t = time.time()
    code, out, err = synth.cli(root, m, prefix=('prlimit', '--nofile=%s:20000' % soft))
    print(json.dumps(dict(dirs=dirs, soft=soft, code=code, status=out and out['status'], reason=out and out['reason'], retained=out and out['retained'],
          slices=out and out['slices'], seconds=round(time.time()-t, 2), err=err[-400:])))
finally:
    shutil.rmtree(root)
