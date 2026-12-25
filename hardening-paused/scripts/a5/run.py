"""usage: run.py LIST OUT [family] — extract every file in parallel, one JSON line each."""
import importlib.util, json, sys, time, multiprocessing as mp
sys.path[:0]=['/home/user/wt/a5/tooling']; sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('ad','/home/user/wt/a5/tooling/refresh_adapter_structural.py')
ad=importlib.util.module_from_spec(spec); spec.loader.exec_module(ad)
L=ad.load_languages()
lim=dict(output_bytes=8*1024**2)
def one(p):
    raw=open(p,'rb').read(); t=time.perf_counter()
    f=ad.fragment_v2(p.lstrip('/'),raw,lim,L)
    dt=time.perf_counter()-t
    return dict(p=p,n=len(raw),s=round(dt,4),o=f['outcome'],r=f['reason'],nodes=[(x['type'],x['label']) for x in f['nodes']],refs=[(x['kind'],x['target'],x['line']) for x in f['references']])
if __name__=='__main__':
    files=open(sys.argv[1]).read().splitlines()
    with mp.Pool(4) as pool, open(sys.argv[2],'w') as o:
        for r in pool.imap(one,files,16): o.write(json.dumps(r)+'\n')
