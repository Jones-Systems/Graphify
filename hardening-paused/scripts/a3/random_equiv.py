"""Random commit chains: every slice of the incremental run must equal a cold build of the same commit."""
import json, random, shutil, sys, tempfile, collections
from pathlib import Path
import synth
from synth import inc
seed = int(sys.argv[1]); rng = random.Random(seed)
root = synth.setup(tempfile.mkdtemp(prefix='rand-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
rules = [dict(prefix='a/', name='a'), dict(prefix='b/core/', name='core'), dict(prefix='b/', name='b', buckets=2)]
names = [f'{d}/{n}{e}' for d in ('a', 'b', 'b/core', 'c') for n in 'uvwxyz' for e in ('.py', '.ts', '.md', '/index.ts', '/__init__.py')]
def body(p):
    out = []
    for q in rng.sample(names, 4):
        stem = q.rsplit('.', 1)[0]
        if p.endswith('.py'): out.append('import ' + stem.replace('/__init__', '').replace('/', '.'))
        elif p.endswith('.ts'): out.append("import { q } from '%s%s';" % ('../' * p.count('/'), stem.replace('/index', '')))
        else: out.append('[x](%s%s)' % ('../' * p.count('/'), q))
    out.append('def f%d():\n    pass' % rng.randrange(99) if p.endswith('.py') else 'export function f%d() {}' % rng.randrange(99) if p.endswith('.ts') else '# H%d' % rng.randrange(99))
    return ('\n'.join(out) + '\n').encode()
def norm(r):
    found = {}
    for s in json.loads(Path(r['slice_run']['path']).read_bytes())['slices']:
        d = Path(s['build_state']['path']).parent / 'evidence'
        docs = {n: json.loads((d / f'{n}.json').read_bytes()) for n in ('graph', 'validation', 'inventory')}
        for v in docs.values():
            v.pop('refresh_request_sha256', None); v.pop('built_at_commit', None); v['source'].pop('head')
        found[s['name']] = docs
    return found
try:
    files = {p: body(p) for p in rng.sample(names, 24)}
    prev, commit, stats = None, None, collections.Counter()
    for step in range(9):
        commit = synth.mirror(root, files, parent=commit)
        r = inc.incremental(*synth.save(root, synth.manifest_v2(root, commit, rules, previous=prev)))
        assert r['status'] == 'completed', r
        cold_state = root / f'cold-{step}'; cold_state.mkdir(mode=0o700)
        k = inc.incremental(*synth.save(root, synth.manifest_v2(root, commit, rules, state_root=str(cold_state))))
        a, b = norm(r), norm(k)
        assert a == b, (seed, step, [n for n in b if a.get(n) != b[n]])
        assert r['counts']['admitted'] == len(files)
        stats['built'] += r['counts']['slices_built']; stats['reused'] += r['counts']['slices_reused']
        prev = r['slice_run']
        for _ in range(rng.choice((1, 1, 2))):
            op, have = rng.choice(('add', 'del', 'mod', 'move')), sorted(files)
            if op in ('add', 'move'):
                q = rng.choice([n for n in names if n not in files]); files[q] = files.pop(rng.choice(have)) if op == 'move' else body(q)
            elif op == 'del' and len(have) > 5: del files[rng.choice(have)]
            else: q = rng.choice(have); files[q] = body(q)
    print('seed', seed, 'equal at all 9 commits', dict(stats))
finally:
    shutil.rmtree(root)
