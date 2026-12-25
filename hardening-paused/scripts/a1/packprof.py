import sys, time, cProfile, pstats, shutil, json
W=sys.argv[1]; sys.path.insert(0,W); import fix, graph_pack as packer, graph_catalog as cat, graph_read as reader
from pathlib import Path
root=Path(W)/'pack'; shutil.rmtree(root,ignore_errors=True); root.mkdir()
g=fix.big(40000,60000)
src=dict(repository=fix.REPO,head=fix.HEAD); g['source']=src
files=sorted({n['source_file'] for n in g['nodes']})
docs=dict(graph=g,validation=dict(source=src,status='partial',covered_segments_by_file={f:[] for f in files},unresolved_references=fix.unresolved(12000)),
 inventory=dict(schema='graphify-pack-inventory/v1',source=src,files=[dict(path=f,sha256='1'*64,coverage='structural') for f in files],limitations=[]),
 policy=dict(schema='graphify-pack-policy/v1',source=src,name='p',rules={},limitations=[]),
 extractor=dict(schema='graphify-pack-extractor/v1',source=src,name='s',version=None,artifact_sha256=None,limitations=[]))
raws={k:packer.encoded(v) for k,v in docs.items()}
raws['source']=packer.encoded(dict(schema='graphify-pack-source/v1',source=src,build_observation=None,limitations=[],input_sha256={k:reader.digest(v) for k,v in raws.items()}))
inp={}
for k,v in raws.items(): (root/(k+'.json')).write_bytes(v); inp[k]=(root/(k+'.json'),reader.digest(v))
print('graph MB',len(raws['graph'])/1e6)
def prof(label,f,k=12):
    s=time.perf_counter(); r=f(1); print(label,'seconds',round(time.perf_counter()-s,2))
    pr=cProfile.Profile(); pr.enable(); f(2); pr.disable(); pstats.Stats(pr).sort_stats('tottime').print_stats(k); return r
r=prof('pack',lambda i:packer.pack(inp,root/f'p{i}'))
prof('assemble',lambda i:cat.assemble([(root/'p1/package.json',r['package_sha256'])],root/f'c{i}'))
