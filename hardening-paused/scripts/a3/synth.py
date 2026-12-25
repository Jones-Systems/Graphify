"""Synthetic bare mirrors via fast-import and v2 manifests; everything below one owned directory."""
import json, os, subprocess, sys
from pathlib import Path
WT = Path(os.environ.get('A3_WT', '/home/user/wt/a3'))
sys.dont_write_bytecode = True
sys.path[:0] = [str(WT / 'tooling')]
import graph_pack as packer, graph_read as reader, graph_refresh as refresh
import graph_refresh_incremental as inc
PY = str(Path(sys.executable).resolve())

def select(path):
    return dict(path=str(path), sha256=reader.digest(Path(path).read_bytes()))

def mirror(root, files, parent=None):
    """files: {path: bytes}; returns commit id of a full tree commit."""
    m = root / 'mirror.git'
    env = dict(PATH=os.environ['PATH'], GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
    if not m.exists():
        subprocess.run(['git', 'init', '-q', '--bare', str(m)], check=True, env=env)
    out, marks = [], {}
    for raw in files.values():
        if raw not in marks:
            marks[raw] = len(marks) + 1
            out.append(b'blob\nmark :%d\ndata %d\n' % (marks[raw], len(raw)) + raw + b'\n')
    out.append(b'commit refs/heads/main\ncommitter S <s@example.invalid> 1700000000 +0000\ndata 1\nx\n')
    if parent:
        out.append(b'from %s\ndeleteall\n' % parent.encode())
    for p, raw in files.items():
        out.append(b'M 100644 :%d %s\n' % (marks[raw], p.encode()))
    out.append(b'\n')
    subprocess.run(['git', '-C', str(m), 'fast-import', '--quiet', '--force'], input=b''.join(out), check=True, env=env)
    return subprocess.run(['git', '-C', str(m), 'rev-parse', 'refs/heads/main'], check=True, env=env,
                          capture_output=True).stdout.decode().strip()

def setup(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for n in ('builds', 'manifests'):
        (root / n).mkdir(exist_ok=True)
    (root / 'state').mkdir(mode=0o700, exist_ok=True)
    (root / 'lock').touch()
    return root

N = [0]
def manifest_v2(root, commit, rules, previous=None, mode='build', slicing=None, **changes):
    N[0] += 1
    limits = dict(rules=rules, max_slice_files=2048, max_slice_bytes=inc.OPERATING_MAX_SLICE_BYTES, max_slice_records=100000)
    limits.update(slicing or {})
    m = dict(schema=inc.SCHEMA_V2, mode=mode, repository='Fixture/Source', mirror_git_dir=str(root / 'mirror.git'),
             commit=commit, target=dict(oid=None, observed_at=None, method=None),
             admission_policy=dict(schema=inc.POLICY_SCHEMA_V2, include=['*'], deny=[], max_files=32768,
                                   max_file_bytes=4 * 1024**2, max_total_bytes=128 * 1024**2, slicing=limits),
             extractor=dict(protocol='python-json/v2', name='graphify-stdlib-structural', version='2',
                            executable=select(PY), script=select(WT / 'tooling/refresh_adapter_structural.py')),
             runtime_probe=select(WT / 'tooling/runtime_identity.py'), state_root=str(root / 'state'),
             previous_run=previous, destination=str(root / 'builds' / f'r{os.getpid()}-{N[0]}'), lock=str(root / 'lock'),
             cache_quota_bytes=4 * 1024**3, limits=dict(inc.LIMITS_V2))
    m.update(changes)
    return m

def save(root, m):
    raw = packer.encoded(m)
    p = root / 'manifests' / f'm{os.getpid()}-{N[0]}.json'
    p.write_bytes(raw)
    return p, reader.digest(raw)

def cli(root, m, prefix=(), timeout=900):
    p, sha = save(root, m)
    done = subprocess.run([*prefix, PY, '-B', str(WT / 'tooling/graph_refresh_incremental.py'), '--manifest', str(p),
                           '--manifest-sha256', sha], capture_output=True, timeout=timeout,
                          env={'PATH': os.environ['PATH'], 'LC_ALL': 'C.UTF-8'})
    try:
        out = json.loads(done.stdout)
    except ValueError:
        out = None
    return done.returncode, out, done.stderr.decode()[-3000:]
