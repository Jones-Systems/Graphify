"""Odd names, attribute sources and a SHA-256 repository."""
import json, os, shutil, subprocess, tempfile, sys
from pathlib import Path
import synth
from synth import inc
base = Path(tempfile.mkdtemp(prefix='odd-', dir='/tmp/claude-0/s/933622891086/scratchpad/work/a3'))
env = dict(PATH=os.environ['PATH'], GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
def g(m, *a, inp=None): return subprocess.run(['git', '-C', str(m), *a], input=inp, capture_output=True, check=True, env=env).stdout.strip()
def tree_commit(m, entries):
    lines = b''.join(mode + b' ' + (b'commit ' + oid if mode == b'160000' else b'blob ' + oid) + b'\t' + p + b'\0' for mode, oid, p in entries)
    env2 = dict(env, GIT_INDEX_FILE=str(m / 'tmp-index'), GIT_AUTHOR_NAME='s', GIT_AUTHOR_EMAIL='s@example.invalid', GIT_COMMITTER_NAME='s', GIT_COMMITTER_EMAIL='s@example.invalid')
    if (m / 'tmp-index').exists(): (m / 'tmp-index').unlink()
    subprocess.run(['git', '-C', str(m), 'update-index', '-z', '--index-info'], input=lines.replace(b' blob ', b' ').replace(b' commit ', b' '), check=True, env=env2)
    t = subprocess.run(['git', '-C', str(m), 'write-tree'], capture_output=True, check=True, env=env2).stdout.strip().decode()
    return subprocess.run(['git', '-C', str(m), 'commit-tree', t, '-m', 'x'], capture_output=True, check=True, env=env2).stdout.strip().decode()
try:
    for fmt in ('sha1', 'sha256'):
        root = synth.setup(base / fmt); m = root / 'mirror.git'
        subprocess.run(['git', 'init', '-q', '--bare', '--object-format=' + fmt, str(m)], check=True, env=env)
        def b(raw): return g(m, 'hash-object', '-w', '--stdin', inp=raw)
        x, e = b(b'def f():\n    pass\n'), b(b'')
        attrs = b(b'[attr]lfs filter=lfs diff=lfs\n*.big.py lfs\nnested/** ident\nnested/ok.py -ident\n')
        names = [b'plain.py', b'sp ace.py', b'quo"te.py', b"-dash.py", b'uni\xc3\xa9.py', b'star*.py', b'col:on.py', b'nl\n.py', b'back\\slash.py', b'bad\xff.py', b'tab\t.py',
                 b'.graphify-path-index.json', b'.graphify-fragments', b'm.big.py', b'nested/a.py', b'nested/ok.py', b'info.py', b' lead.py', b'trail.py ']
        ent = [(b'100644', x, n) for n in names] + [(b'100644', e, b'empty.py'), (b'100755', x, b'exe.py'), (b'120000', x, b'link.py'), (b'160000', b'1' * len(x), b'sub'), (b'100644', attrs, b'.gitattributes')]
        c = tree_commit(m, ent)
        (m / 'info').mkdir(exist_ok=True); (m / 'info/attributes').write_text('info.py working-tree-encoding=UTF-16\n')
        r = inc.incremental(*synth.save(root, synth.manifest_v2(root, c, [dict(prefix='nested/', name='nested')])))
        print(fmt, r['status'], r['reason'])
        if r['status'] == 'completed':
            for s in json.loads(Path(r['slice_run']['path']).read_bytes())['slices']:
                st = json.loads(Path(s['build_state']['path']).read_bytes())
                print('  ', s['name'], 'admitted', len(st['files']), 'unsupported', [(u['path'], u['reason']) for u in st['unsupported']])
            c0 = r
            r = inc.incremental(*synth.save(root, synth.manifest_v2(root, c, [dict(prefix='nested/', name='nested')], previous=c0['slice_run'])))
            print('   same head:', r['status'])
            (m / 'info/attributes').write_text('')
            r = inc.incremental(*synth.save(root, synth.manifest_v2(root, c, [dict(prefix='nested/', name='nested')], previous=c0['slice_run'])))
            print('   mirror attributes changed, same head:', r['status'], {k: v for k, v in r['counts'].items() if v})
finally:
    shutil.rmtree(base)
