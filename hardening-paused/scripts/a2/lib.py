"""a2 synthetic fixtures (own directories only)."""
import copy, json, os, subprocess, sys, shutil, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
WT = Path('/home/user/wt/a2')
S = Path('/tmp/claude-0/s/933622891086/scratchpad')
W = S / 'work/a2'
os.environ['PATH'] = os.environ.get('A2_GIT', str(S / 'gitbin')) + ':' + os.environ['PATH']
sys.path.insert(0, str(WT / 'tooling')); sys.path.insert(0, str(WT / 'tests'))
import graph_refresh as refresh, graph_pack as packer, graph_read as reader, graph_freshness as freshness

def git(root, *args, **kw):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
               GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
               GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid')
    return subprocess.check_output(['git', '-C', str(root), *args], env=env, **kw).decode().strip()

def installer_source(root):
    src = root / 'source'; (src / 'tooling').mkdir(parents=True)
    for p in (WT / 'tooling').glob('*.py'):
        shutil.copyfile(p, src / 'tooling' / p.name)
    git(src, 'init', '-q'); git(src, 'remote', 'add', 'origin', 'https://github.com/Jones-Systems/Graphify.git')
    git(src, 'add', 'tooling'); git(src, 'commit', '-qm', 'fixture')
    dest = root / 'releases'; dest.mkdir(mode=0o700)
    return src, git(src, 'rev-parse', 'HEAD'), dest

import test_graph_refresh as T
def select(p): return dict(path=str(p), sha256=reader.digest(Path(p).read_bytes()))
def refresh_fixture(root, adapter=T.ADAPTER, files=None, init=()):
    source = root / 'source'; source.mkdir()
    git(source, 'init', '-q', *init)
    files = files or {'a.py': 'new extraction input\n'}
    for n, d in files.items():
        p = source / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(d)
    git(source, 'add', '-A'); git(source, 'commit', '-qm', 'synthetic')
    head = git(source, 'rev-parse', 'HEAD')
    script = root / 'adapter.py'; script.write_text(adapter)
    lock = root / 'refresh.lock'; lock.touch()
    task = dict(source=dict(repository='Fixture/Source', head=head), root=str(source), target_oid=None, existing=None,
                files=[dict(path=n, sha256=reader.digest((source / n).read_bytes())) for n in list(files)[:256]],
                deny=['private/*'], destination=str(root / 'transaction'), lock=str(lock),
                extractor=dict(protocol='python-json/v1', name='synthetic', version='1',
                               executable=select(Path(sys.executable).resolve()), script=select(script)))
    return dict(schema=refresh.SCHEMA, limits=dict(refresh.LIMITS, seconds=20), tasks=[task])
def write_manifest(root, m, name='manifest.json'):
    raw = packer.encoded(m); (root / name).write_bytes(raw); return root / name, reader.digest(raw)
