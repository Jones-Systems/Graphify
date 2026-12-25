"""Cancellation windows: signal raised while Popen has CANCEL_SIGNALS masked, for git() and run_adapter()."""
import os, signal, subprocess, sys, tempfile, shutil, time, gc
from pathlib import Path
import synth
from synth import inc, refresh, packer, reader
root = synth.setup(tempfile.mkdtemp(prefix='cancel-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
def cancel(s, f): raise KeyboardInterrupt('cancelled')
signal.signal(signal.SIGTERM, cancel)
real = subprocess.Popen
seen = []
def popen(*a, **k):
    p = real(*a, **k); seen.append(p); os.kill(os.getpid(), signal.SIGTERM); return p
def alive(p):
    try: return Path(f'/proc/{p.pid}/stat').read_text().rsplit(')', 1)[1].split()[0]
    except FileNotFoundError: return 'reaped'
try:
    c = synth.mirror(root, {'a.py': b'x = 1\n'})
    subprocess.Popen = popen
    try: inc.git(root / 'mirror.git', 'cat-file', '--batch', stdin=b'0' * 40 + b'\n')
    except KeyboardInterrupt: print('git(): KeyboardInterrupt; child state right after:', alive(seen[-1]), 'returncode', seen[-1].returncode)
    with open(sys.executable, 'rb') as exe, open(os.devnull, 'rb') as null, tempfile.NamedTemporaryFile(dir=root) as s:
        s.write(b'import time; time.sleep(30)\n'); s.flush()
        try: refresh.run_adapter(exe, s, null, root, dict(output_bytes=10, seconds=5))
        except KeyboardInterrupt: print('run_adapter(): KeyboardInterrupt; child state right after:', alive(seen[-1]), 'returncode', seen[-1].returncode)
finally:
    subprocess.Popen = real
    for p in seen:
        if p.returncode is None: p.kill(); p.wait()
    shutil.rmtree(root)
