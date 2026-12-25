"""SIGTERM while execute_sliced's finally block measures the destination of an already completed run."""
import json, os, signal, sys, tempfile, shutil, io, contextlib
from pathlib import Path
from unittest.mock import patch
import synth
from synth import inc
root = synth.setup(tempfile.mkdtemp(prefix='late-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
try:
    c = synth.mirror(root, {'a/x.py': b'x = 1\n'})
    m = synth.manifest_v2(root, c, [dict(prefix='a/', name='a')])
    p, sha = synth.save(root, m)
    real = inc.logical_bytes
    def slow(path):
        os.kill(os.getpid(), signal.SIGTERM); return real(path)
    out = tempfile.TemporaryFile()
    saved = os.dup(1); sys.stdout.flush(); os.dup2(out.fileno(), 1)
    try:
        with patch.object(inc, 'logical_bytes', slow): code = inc.main(['--manifest', str(p), '--manifest-sha256', sha])
    finally:
        sys.stdout.flush(); os.dup2(saved, 1)
    out.seek(0); print('exit', code, 'receipt', out.read().decode().strip()[:400])
    print('on disk:', sorted(x.name for x in Path(m['destination']).iterdir()))
finally:
    shutil.rmtree(root)
