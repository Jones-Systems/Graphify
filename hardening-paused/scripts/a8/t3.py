"""T3 own check: single-fault stores (every other check satisfied); is each accepted once its guard is off, and rejected with it?"""
import sys,json,io,tarfile,tempfile,re,importlib.util
from pathlib import Path
SRC=Path('/home/user/wt/a8/tooling/graph_read.py').read_text(); H='a'*40; R='Owner/Repo'
def load(off):
    t=SRC
    if off:
        ls=[l for l in t.splitlines() if f"'{off}')" in l]; assert len(ls)==1,(off,len(ls))
        t=t.replace(ls[0],ls[0][:len(ls[0])-len(ls[0].lstrip())]+'pass')
    m=type(sys)('graph_read_m'); m.__file__='x'; exec(compile(t,'gr','exec'),m.__dict__); return m
base=load(None); d=base.digest
def build(root,fault):
    (root/'archives').mkdir(); g=dict(built_at_commit=H,directed=True,nodes=[dict(id='a')],links=[]); src=dict(repository=R,head=H)
    if fault=='graph source head mismatch': g['built_at_commit']='b'*40
    if fault=='malformed directed graph': g['directed']=False
    c={'enriched/graph.json':json.dumps(g).encode(),'enriched/validation.json':b'{"coverage_meaning":"x"}'}
    hs={n.split('/')[-1]:d(v) for n,v in c.items()}
    if fault=='enriched checksum mismatch': hs['graph.json']='0'*64
    c['enriched/hashes.json']=json.dumps(hs).encode(); files={n:d(v) for n,v in c.items()}
    if fault=='member checksum mismatch': files['enriched/graph.json']='0'*64
    c['archive-manifest.json']=json.dumps(dict(schema='portable-graph-archive/v1',source=dict(repository='Wrong/Repo' if fault=='archive source identity mismatch' else R,head=H),files=files)).encode()
    a=root/'archives/r.tar.gz'
    with tarfile.open(a,'w:gz') as t:
        def add(n,b): m=tarfile.TarInfo(n); m.size=len(b); t.addfile(m,io.BytesIO(b))
        for n,b in c.items(): add(n,b)
        if fault=='duplicate archive member': add('enriched/graph.json',c['enriched/graph.json'])
        if fault=='unsafe archive member': add('../x',b'x')
        if fault=='archive has nonregular member': m=tarfile.TarInfo('lnk'); m.type=tarfile.SYMTYPE; m.linkname='/etc'; t.addfile(m)
    k=dict(schema=base.CATALOG_SCHEMA,status='partial' if fault=='unsupported or incomplete catalog' else 'complete',archive_directory='elsewhere' if fault=='archive directory must be archives' else 'archives',
      archives=[dict(source=src,archive='r.tar.gz',sha256=d(a.read_bytes()),bytes=a.stat().st_size)],empty_repositories=[dict(repository=R if fault=='duplicate repository identity' else 'Owner/E',status='empty_repository')])
    p=root/'download-catalog.json'; p.write_text(json.dumps(k)); return p
def q(m,p):
    try: return m.query(m.parser().parse_args(['--catalog',str(p),'--repo',R,'node','--id','a']))['status']
    except m.StoreError as e: return f'StoreError {e}'
print('valid ->',(lambda r:q(base,build(Path(r.name),None)))(tempfile.TemporaryDirectory()))
for f in ("unsupported or incomplete catalog","archive directory must be archives","duplicate repository identity","duplicate archive member","archive has nonregular member","unsafe archive member","archive source identity mismatch","member checksum mismatch","enriched checksum mismatch","graph source head mismatch","malformed directed graph"):
    with tempfile.TemporaryDirectory() as r:
        p=build(Path(r),f); print(f'{f:38} guard on: {q(base,p)[:55]:57} guard off: {q(load(f),p)}')
