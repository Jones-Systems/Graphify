"""usage: bench.py KIND [repeats] - per-file min time of main (W/base) and the worktree, interleaved in one process."""
import importlib.util,sys,time
def load(root,name):
    spec=importlib.util.spec_from_file_location(name,root+'/tooling/refresh_adapter_structural.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m,m.load_languages()
sys.dont_write_bytecode=True
A=load('/tmp/claude-0/s/933622891086/scratchpad/work/a5/base','a'); B=load('/home/user/wt/a5','b')
lim=dict(output_bytes=8*1024**2); kind=sys.argv[1]; R=int(sys.argv[2]) if len(sys.argv)>2 else 5; step=int(sys.argv[3]) if len(sys.argv)>3 else 1
files=open('list.'+kind).read().splitlines()[::step]; data=[(p.lstrip('/'),open(p,'rb').read()) for p in files]
fams=(1,2) if kind=='md' else (2,)
for fam in fams:
    tot=[0,0]; worst=[]
    for p,raw in data:
        best=[9e9,9e9]
        for r in range(R):
            for i,(m,L) in enumerate((A,B) if r%2 else (B,A)):
                i=i if r%2 else 1-i
                t=time.perf_counter()
                m.fragment_v2(p,raw,lim,L) if fam==2 else m.fragment(p,raw,lim)
                best[i]=min(best[i],time.perf_counter()-t)
        tot[0]+=best[0]; tot[1]+=best[1]; worst.append((best[1]-best[0],p,best))
    print(f'{kind} family {fam}: {len(data)} files main {tot[0]*1e3:.0f} ms, now {tot[1]*1e3:.0f} ms, ratio {tot[1]/tot[0]:.2f}')
    for d,p,b in sorted(worst,reverse=True)[:2]: print('   ',p[-60:],[round(x*1e3,1) for x in b])
