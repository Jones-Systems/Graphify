"""Assorted small state/receipt probes against the shipped driver; prints observations only."""
import json, os, shutil, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import synth
from synth import inc, refresh, packer, reader
base = Path(tempfile.mkdtemp(prefix='logic-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
def fresh(name): return synth.setup(base / name)
def run(root, m): return inc.incremental(*synth.save(root, m))
A = b'def a():\n    pass\n'
try:
    # 1. a slice whose every selected entry is unsupported
    root = fresh('lfs')
    files = {'.gitattributes': b'assets/** filter=lfs\n', 'src/a.py': A, 'assets/x.py': A, 'assets/y.py': A}
    c = synth.mirror(root, files)
    m = synth.manifest_v2(root, c, [dict(prefix='src/', name='src'), dict(prefix='assets/', name='assets')])
    r = run(root, m)
    blob = b''.join(p.read_bytes() for p in Path(r['destination']).rglob('*') if p.is_file())
    states = {}
    for e in json.loads(Path(r['slice_run']['path']).read_bytes())['slices']:
        states[e['name']] = json.loads(Path(e['build_state']['path']).read_bytes())['unsupported']
    print('1 lfs-only slice:', r['status'], 'counts.unsupported', r['counts']['unsupported'], 'slices', r['slices'], 'states.unsupported', states,
          'any artifact names assets/x.py:', b'assets/x.py' in blob)
    # 2. inventory_only request-bytes hold versus receipt rows
    root = fresh('inv'); c = synth.mirror(root, {'a/x.py': A, 'b/y.py': A})
    with patch.object(inc, 'MAX_REQUEST_V2', 512):
        r = run(root, synth.manifest_v2(root, c, [dict(prefix='a/', name='a')], mode='inventory_only'))
    print('2 inventory:', r['status'], 'rows', r['slices'], 'holds', [(h['slice'], h['bounds']) for h in r['hold']['holds']])
    # 3. inventory of a policy admitting nothing
    root = fresh('none'); c = synth.mirror(root, {'a/x.txt': A})
    m = synth.manifest_v2(root, c, [], mode='inventory_only'); m['admission_policy']['include'] = ['*.py']
    r = run(root, m); print('3 inventory, nothing admitted:', r['status'], r['reason'], r['retained'])
    # 4. counters when no adapter was launched / failed run
    root = fresh('cnt'); c = synth.mirror(root, {'a/x.py': A, 'b/y.py': A})
    with patch.object(inc, 'stage_files', side_effect=OSError(28, 'No space left on device')):
        r = run(root, synth.manifest_v2(root, c, [dict(prefix='a/', name='a')]))
    print('4 staging failure:', r['status'], r['reason'], 'attempts', r['attempts'], 'resources.adapter_runs', r['resources']['adapter_runs'], 'failed_slice', r.get('failed_slice'))
    # 5. adapter timeout names no slice
    with patch.object(refresh, 'run_adapter', side_effect=refresh.Deferred('extractor timeout')):
        r = run(root, synth.manifest_v2(root, c, [dict(prefix='a/', name='a')]))
    print('5 timeout:', r['status'], r['reason'], 'failed_slice', r.get('failed_slice'), r['slices'])
finally:
    shutil.rmtree(base)
