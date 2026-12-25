"""For chosen reader checks: a fixture that only that check rejects. Shows original verdict and verdict with the check removed."""
import sys,io,json,tarfile,importlib.util,re
from pathlib import Path
T=Path(sys.argv[1]); sys.path[:0]=[str(T/'tests'),str(T/'tooling')]
import test_graph_read as t, graph_read as good
def mutant(msg):
    src=(T/'tooling/graph_read.py').read_text()
    n=src.count("'"+msg+"')"); assert n==1,(msg,n)
    lines=src.split('\n'); i=[k for k,l in enumerate(lines) if "'"+msg+"')" in l][0]
    l=lines[i]; ind=l[:len(l)-len(l.lstrip())]; lines[i]=ind+'pass'
    m=type(sys)('m_'+re.sub(r'\W','_',msg)); m.__file__=str(T/'tooling/graph_read.py'); exec(compile('\n'.join(lines),'m','exec'),m.__dict__); return m
def q(mod,path): return mod.query(mod.parser().parse_args(['--catalog',str(path),'--repo',t.REPO,'node','--id','a']))
def verdict(mod,path):
    try: r=q(mod,path); return 'ACCEPTED source=%s results=%d'%(json.dumps(r.get('source') or r.get('repository')),len(r.get('results',[])))
    except Exception as e: return type(e).__name__+': '+str(e)[:80]
def reseal(x,files=True,**src):
    man=json.loads(x['archive-manifest.json']); man['source'].update(src)
    if files: man['files']={n:good.digest(v) for n,v in x.items() if n!='archive-manifest.json'}
    x['archive-manifest.json']=json.dumps(man).encode()
def wrongrepo(x): reseal(x,repository='Wrong/Repo')
def enriched(x): 
    x['enriched/validation.json']=x['enriched/validation.json'].replace(b'Partial fixture',b'Changed later'); reseal(x)
def member(x): x['enriched/validation.json']=x['enriched/validation.json'].replace(b'Partial fixture',b'Changed later'); x['enriched/hashes.json']=json.dumps({n.split('/')[-1]:good.digest(x[n]) for n in('enriched/graph.json','enriched/validation.json')}).encode()
def head(x):
    g=json.loads(x['enriched/graph.json']); g['built_at_commit']='b'*40; x['enriched/graph.json']=json.dumps(g).encode()
    x['enriched/hashes.json']=json.dumps({n.split('/')[-1]:good.digest(x[n]) for n in('enriched/graph.json','enriched/validation.json')}).encode(); reseal(x)
def undirected(x):
    g=json.loads(x['enriched/graph.json']); g['directed']=False; x['enriched/graph.json']=json.dumps(g).encode()
    x['enriched/hashes.json']=json.dumps({n.split('/')[-1]:good.digest(x[n]) for n in('enriched/graph.json','enriched/validation.json')}).encode(); reseal(x)
for msg,mut in (('archive source identity mismatch',wrongrepo),('enriched checksum mismatch',enriched),('member checksum mismatch',member),('graph source head mismatch',head),('malformed directed graph',undirected)):
    with t.store(mutate=mut) as (_,p,c): print(msg,'| now:',verdict(good,p),'| removed:',verdict(mutant(msg),p))
def rewrite(root,path,c,extra):
    a=root/'archives'/'repo.tar.gz'
    with tarfile.open(a) as f: items=[(m.name,f.extractfile(m).read()) for m in f]
    with tarfile.open(a,'w:gz') as f:
        for n,d in items: m=tarfile.TarInfo(n); m.size=len(d); f.addfile(m,io.BytesIO(d))
        extra(f)
    c['archives'][0].update(sha256=good.digest(a.read_bytes()),bytes=a.stat().st_size); path.write_text(json.dumps(c))
def dup(f): m=tarfile.TarInfo('other.txt'); f.addfile(m); f.addfile(tarfile.TarInfo('other.txt'))
def sym(f): m=tarfile.TarInfo('linked'); m.type=tarfile.SYMTYPE; m.linkname='x'; f.addfile(m)
def unsafe(f): f.addfile(tarfile.TarInfo('../escape'))
for msg,ex in (('duplicate archive member',dup),('archive has nonregular member',sym),('unsafe archive member',unsafe)):
    with t.store() as (root,p,c): rewrite(root,p,c,ex); print(msg,'| now:',verdict(good,p),'| removed:',verdict(mutant(msg),p))
for msg,chg in (('unsupported or incomplete catalog',lambda c:c.update(status='partial')),('archive directory must be archives',lambda c:c.update(archive_directory='elsewhere')),('duplicate repository identity',lambda c:c['empty_repositories'].append(dict(repository=t.REPO)))):
    with t.store() as (root,p,c): chg(c); p.write_text(json.dumps(c)); print(msg,'| now:',verdict(good,p),'| removed:',verdict(mutant(msg),p))
