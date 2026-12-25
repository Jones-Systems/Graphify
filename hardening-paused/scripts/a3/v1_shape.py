"""v1 driver with a pinned adapter whose response.graph is a list."""
import json, os, sys, subprocess, tempfile, shutil
from pathlib import Path
sys.path[:0] = ['/home/user/wt/a3/tests']
import synth
from synth import inc, refresh, packer, reader
root = synth.setup(tempfile.mkdtemp(prefix='v1-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
try:
    c = synth.mirror(root, {'a.py': b'x = 1\n'})
    adapter = root / 'adapter.py'
    src = (synth.WT / 'tooling/refresh_adapter_structural.py').read_text()
    src = src.replace("response = encoded(dict(schema='graphify-refresh-response/v2', request_sha256=sha, graph=graph,\n                            validation=validation, coverage=coverage, fragments=extracted))",
                      "response = encoded(dict(schema='graphify-refresh-response/v2', request_sha256=sha, graph=[graph],\n                            validation=validation, coverage=coverage, fragments=extracted))")
    adapter.write_text(src)
    m = dict(schema=inc.SCHEMA, repository='Fixture/Source', mirror_git_dir=str(root / 'mirror.git'), commit=c,
             target=dict(oid=None, observed_at=None, method=None),
             admission_policy=dict(schema=inc.POLICY_SCHEMA, include=['*.py'], deny=[], max_files=256, max_file_bytes=4 * 1024**2, max_total_bytes=16 * 1024**2),
             extractor=dict(protocol='python-json/v2', name='graphify-stdlib-structural', version='1', executable=synth.select(synth.PY), script=synth.select(adapter)),
             runtime_probe=synth.select(synth.WT / 'tooling/runtime_identity.py'), state_root=str(root / 'state'), previous_state=None,
             destination=str(root / 'builds/one'), lock=str(root / 'lock'), cache_quota_bytes=10**7, limits=dict(refresh.LIMITS))
    code, out, err = synth.cli(root, m)
    print('exit', code, 'receipt', out, 'stderr tail:', err.strip().splitlines()[-1:])
finally:
    shutil.rmtree(root)
