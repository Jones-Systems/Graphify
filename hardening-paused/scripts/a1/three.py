import sys, json, os, shutil, subprocess, collections, importlib.util
D='/tmp/claude-0/s/933622891086/scratchpad/work/a1/s2'; sys.path.insert(0,D); sys.dont_write_bytecode=True
import fix, steps, graph_pack as packer, graph_read as reader
from pathlib import Path
T=D+'/main/tooling/'; root=Path(D)/'three'; shutil.rmtree(root,ignore_errors=True); root.mkdir()
def put(p,v): p.write_bytes(packer.encoded(v)); return str(p),reader.digest(p.read_bytes())
def docs(part):
    src=dict(repository='Owner/Mono',head='a'*40,slice=part)
    d=dict(graph=dict(built_at_commit='a'*40,directed=True,source=src,nodes=[dict(id=part,label=part,source_file=part+'.py')],links=[],hyperedges=[]),
     validation=dict(source=src,covered_segments_by_file={part+'.py':[]}),
     inventory=dict(schema='graphify-pack-inventory/v1',source=src,files=[dict(path=part+'.py',sha256='1'*64,coverage='structural')],limitations=[]),
     policy=dict(schema='graphify-pack-policy/v1',source=src,name='p',rules={},limitations=[]),
     extractor=dict(schema='graphify-pack-extractor/v1',source=src,name='s',version=None,artifact_sha256=None,limitations=[]))
    d['source']=dict(schema='graphify-pack-source/v1',source=src,build_observation=None,limitations=[],input_sha256={k:reader.digest(packer.encoded(v)) for k,v in d.items()})
    return d
args={}; pkg=[]; hs={}
for part in 'xy':
    i=root/('in-'+part); i.mkdir(); a=[]
    for k,v in docs(part).items(): p,h=put(i/(k+'.json'),v); a+=['--'+k,p,f'--{k}-sha256',h]
    args[part]=a
    o=json.loads(subprocess.run([sys.executable,'-B',T+'graph_pack.py',*a,'--destination',str(root/part)],capture_output=True).stdout); assert o['status']=='ok',o
    hs[part]=o['package_sha256']; pkg+=['--package',str(root/part/'package.json'),o['package_sha256']]
    for f in (root/part/'archives').iterdir(): f.chmod(0o400)
ss=put(root/'ss.json',dict(schema='graphify-slice-set/v1',repository='Owner/Mono',accepted_head='b'*40,tree='c'*40,slices=[dict(name=p,package_sha256=hs[p],built_head='a'*40,input_digest='3'*64,resolution_digest='4'*64,build_state_sha256='5'*64) for p in 'xy']))
P=[sys.executable,'-B']
base=dict(pack=P+[T+'graph_pack.py',*args['x']], catalog=P+[T+'graph_catalog.py',*pkg,'--slice-set',*ss], catlink=P+[T+'graph_catalog.py',*pkg,'--slice-set',*ss,'--link-existing'])
r=subprocess.run(base['catalog']+['--destination',str(root/'cat')],capture_output=True,text=True); assert r.returncode==0,r.stdout
base['pull']=P+[T+'graph_pull.py','--catalog',str(root/'cat/download-catalog.json'),'--repo','Owner/Mono']
def accepted(dest):
    c=dest/'download-catalog.json'
    if not c.exists(): return 'no-catalog'
    ok=[]
    for s in 'xy':
        q=subprocess.run(P+[T+'graph_read.py','--catalog',str(c),'--repo','Owner/Mono','--slice',s,'search','--text',s],capture_output=True,text=True)
        j=json.loads(q.stdout); ok.append(j['status']+(':%d'%len(j['results']) if j['status']=='ok' else ':'+str(j.get('error'))[:60]))
    return ok
if __name__=='__main__':
    for name in ('pull','pack','catalog','catlink'):
        dest=root/'out'; cmd=base[name]+['--destination',str(dest)]
        p,pts=steps.points(cmd,'three/out'); assert p.returncode==0,p.stdout; ref=steps.tree(dest); shutil.rmtree(dest)
        print('==',name,len(pts),'steps',collections.Counter(x[0] for x in pts))
        C=collections.Counter(); odd=[]
        for kind in ('kill','ENOSPC'):
            for n,i,line in pts:
                if kind=='kill' and n in ('close',): continue
                q,hit=steps.inject(cmd,n,i,kind)
                left=steps.tree(dest) if dest.exists() else None
                if kind=='kill':
                    if left is None: s='absent'
                    else:
                        missing=[k for k in ref if k not in left]; partial=[k for k in left if left[k]!=ref.get(k,0)]
                        s=('left missing=%s partial=%s reader=%s'%(missing and sorted('archive' if m.endswith('.gz') else m for m in missing),[x.split('/')[-1][:12] for x in partial],accepted(dest)))
                    again=subprocess.run(cmd,capture_output=True,text=True); a=json.loads(again.stdout)
                    s+=' | rerun '+str(again.returncode)+' '+a.get('error',a['status']); shutil.rmtree(dest,ignore_errors=True)
                    assert q.returncode==137 or q.returncode==-9,(q,hit)
                else:
                    try: j=json.loads(q.stdout); s=f"rc {q.returncode} {j['status']} {j.get('effect','-')} {j.get('error','')[:150]} | {'LEFT '+str(sorted(left)) if left is not None else 'clean'}"
                    except ValueError: s=f'rc {q.returncode} NOJSON {q.stderr[-200:]}'
                    if left is not None and q.returncode==0 and left!=ref: s+=' WRONG-RESULT'
                    shutil.rmtree(dest,ignore_errors=True)
                    if hit is None: s+=' NOHIT'
                print(f'{kind:6} {n}#{i} {line[:0]}{line.split("three/out")[-1][:60]!r:64} -> {s}'.replace(str(root),'R'))
    shutil.rmtree(root/'out',ignore_errors=True)
