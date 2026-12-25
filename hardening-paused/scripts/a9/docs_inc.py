"""End-to-end doc check for the incremental sections, synthetic fixtures only."""
import json, os, subprocess, sys
from pathlib import Path
T='/home/user/wt/a9'
sys.dont_write_bytecode=True
sys.path[:0]=[T+'/tests',T+'/tooling']
import test_graph_refresh_incremental as base, test_incremental_slices as sl
import graph_read as reader
TL=T+'/tooling/'
def run(*a,env=None,flags=('-B',)):
    return subprocess.run([sys.executable,*flags,*map(str,a)],capture_output=True,text=True,env=env)
def drive(fx,m,env=None,flags=('-B',)):
    path=fx.root/'manifests'/f'm{fx.next()}.json'; path.write_bytes(base.packer.encoded(m))
    p=run(TL+'graph_refresh_incremental.py','--manifest',path,'--manifest-sha256',reader.digest(path.read_bytes()),env=env,flags=flags)
    return p.returncode,(json.loads(p.stdout) if p.stdout else None),p.stderr[-300:]
def show(t,r):
    rc,d,e=r
    print('##',t,'rc',rc,json.dumps({k:v for k,v in (d or {}).items() if k in('status','reason','counts','cache_status','hold','attempts')})[:600],e)
    return d
old=dict(os.environ,PATH='/usr/bin:/bin')
with sl.fixture() as fx:
    c1=fx.commit(dict(base.C1))
    show('v1 system git 2.43',drive(fx,fx.manifest(c1),env=old))
    show('v2 inventory system git 2.43',drive(fx,fx.manifest_v2(c1,mode='inventory_only'),env=old))
    a=show('v1 cold -I',drive(fx,fx.manifest(c1),flags=('-I','-B')))
    print(sorted(p.name for p in Path(a['build_state']['path']).parent.iterdir()),sorted(a['counts']))
    b=show('v1 same',drive(fx,fx.manifest(c1,previous=a['build_state'])))
    print('same package',b['package']==a['package'],'retained',b['retained'])
    c2=fx.commit(base.C2); c=show('v1 next',drive(fx,fx.manifest(c2,previous=a['build_state'])))
    k=c['package']
    for label,args,fl in (('ok',['--package',k['path'],k['sha256'],'--destination',fx.root/'k1'],('-B',)),('-I',['--package',k['path'],k['sha256'],'--destination',fx.root/'k2'],('-I','-B')),('usage',[],('-B',)),('badsha',['--package',k['path'],'0'*64,'--destination',fx.root/'k3'],('-B',))):
        p=run(TL+'graph_catalog.py',*args,flags=fl); print('catalog',label,'rc',p.returncode,p.stdout[:160],p.stderr.strip()[-110:])
with sl.fixture() as fx:
    c1=fx.commit(dict(sl.FILES))
    i=show('v2 inventory',drive(fx,fx.manifest_v2(c1,mode='inventory_only')))
    doc=json.loads(Path(i['inventory']['path']).read_text()); print(doc['schema'],sorted(doc),doc['totals'],doc['path_length'],sorted(doc['slices'][0]))
    a=show('v2 cold',drive(fx,fx.manifest_v2(c1)))
    dest=Path(a['slice_run']['path']).parent
    print(sorted(p.name for p in dest.iterdir()),sorted(p.name for p in (dest/'slices/a').iterdir()),'resources',sorted(a['resources']))
    print('report',sorted(json.loads((dest/'slice-report.json').read_text())['slices'][0]))
    show('v2 same',drive(fx,fx.manifest_v2(c1,previous=a['slice_run'])))
    c2=fx.commit({'b/target.py':b'def target():\n    return 2\n','c/unrelated.py':None})
    c=show('v2 next',drive(fx,fx.manifest_v2(c2,previous=a['slice_run'])))
    run2=json.loads(Path(c['slice_run']['path']).read_text()); print([(s['name'],s['status']) for s in run2['slices']])
    cat=fx.root/'cat2'; args=[]
    for s in run2['slices']: args+=['--package',s['package']['path'],s['package']['sha256']]
    p=run(TL+'graph_catalog.py',*args,'--slice-set',c['slice_set']['path'],c['slice_set']['sha256'],'--destination',cat); print('cat2',p.returncode,p.stdout[:400],p.stderr[-200:])
    print(sorted(x.name for x in cat.iterdir()))
    args=['--slice-set',c['slice_set']['path'],c['slice_set']['sha256']]
    for s in run2['slices']: args+=['--slice-state',s['build_state']['path'],s['build_state']['sha256']]
    tail=['--baseline-none','--model-id','synthetic-model','--max-output-tokens-per-file','800','--input-overhead-percent','120','--requested-ceiling','2000000','--valid-hours','24']
    p=run(TL+'semantic_batch.py','plan',*args,*tail,'--output',fx.root/'plan.json',flags=('-I','-B')); print('plan',p.returncode,p.stdout[:300],p.stderr[-200:])
    p=run(TL+'semantic_batch.py','plan',*args[:-3],*tail,'--output',fx.root/'plan2.json',flags=('-I','-B')); print('plan missing slice',p.returncode,p.stdout[:300],(fx.root/'plan2.json').exists())
