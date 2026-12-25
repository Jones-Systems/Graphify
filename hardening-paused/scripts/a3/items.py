"""One TypeScript slice within every documented bound; how many JSON items does the adapter response hold?"""
import json, os, sys, tempfile, shutil, time
from pathlib import Path
import synth
from synth import inc, refresh, packer, reader
nfiles, nimports, nfuncs = map(int, sys.argv[1:4])
root = synth.setup(tempfile.mkdtemp(prefix='items-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
def items(v):
    n, st = 0, [v]
    while st:
        x = st.pop(); n += 1
        if isinstance(x, dict): st.extend(x.values())
        elif isinstance(x, list): st.extend(x)
    return n
try:
    files = {}
    for i in range(nfiles):
        body = [b"import { f%d } from './m%04d';" % (k, (i + k + 1) % nfiles) for k in range(nimports)]
        body += [b'export function f%d(a: number): number { return a; }' % k for k in range(nfuncs)]
        files[f'src/m{i:04d}.ts'] = b'\n'.join(body) + b'\n'
    c = synth.mirror(root, files)
    m = synth.manifest_v2(root, c, [dict(prefix='src/', name='src')])
    t = time.time(); code, r, err = synth.cli(root, m)
    print('exit', code, r['status'], r['reason'], 'failed_slice', r.get('failed_slice'), 'wall', round(time.time() - t, 1))
    resp = Path(r['destination']) / 'slices/src/attempts/1/adapter-response.json'
    if resp.exists():
        v = json.loads(resp.read_bytes()); g, val = v['graph'], v['validation']
        rec = len(g['nodes']) + len(g['links']) + len(val['unresolved_references']) + len(val['cross_slice_references']) + len(val['parser_errors'])
        print(json.dumps(dict(files=nfiles, content_bytes=sum(map(len, files.values())), records=rec, response_bytes=resp.stat().st_size, json_items=items(v), cap=packer.MAX_ITEMS,
              candidates_per_ref=len(next(iter(v['fragments'].values()))['references'][0]['candidates']))))
finally:
    shutil.rmtree(root)
