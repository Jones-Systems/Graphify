"""usage: mutate.py CLONE SOURCE.py SECONDS testmod[,testmod...] [start]  -- neutralise each require() condition, one at a time."""
import ast,subprocess,sys,time,os
from pathlib import Path
clone,src,budget,mods=Path(sys.argv[1]),sys.argv[2],float(sys.argv[3]),sys.argv[4].split(',')
start=int(sys.argv[5]) if len(sys.argv)>5 else 0
p=clone/'tooling'/src; raw=p.read_bytes(); lines=raw.splitlines(keepends=True)
off=[0]
for l in lines: off.append(off[-1]+len(l))
sites=[]
for n in ast.walk(ast.parse(raw)):
    if isinstance(n,ast.Call) and (getattr(n.func,'id',None)=='require' or getattr(n.func,'attr',None)=='require') and len(n.args)>=2:
        a=n.args[0]; sites.append((off[a.lineno-1]+a.col_offset,off[a.end_lineno-1]+a.end_col_offset,n.lineno,ast.unparse(n.args[1])[:70]))
sites.sort(key=lambda s:s[2])
only=os.environ.get('ONLY')
if only:
    import re
    keep={int(l) for l in re.findall(re.escape(src)+r':(\d+) ',Path(only).read_text())}; sites=[s for s in sites if s[2] in keep]
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'); t0=time.time(); surv=0; done=0
def test():
    for m in mods:
        try: r=subprocess.run([sys.executable,'-B','-m','unittest','-f',m],cwd=clone/'tests',env=env,capture_output=True,text=True,timeout=60)
        except subprocess.TimeoutExpired: return 'timeout'
        if r.returncode: return 'killed'
    return 'SURVIVED'
try:
    assert test()=='SURVIVED','baseline not green'
    for i,(a,b,line,msg) in enumerate(sites):
        if i<start: continue
        if time.time()-t0>budget: print(f'NEXT {i} of {len(sites)}'); break
        p.write_bytes(raw[:a]+b'(('+raw[a:b]+b') or True)'+raw[b:]); done+=1
        r=test()
        if r!='killed': surv+=1; print(f'{r} {src}:{line} {msg}',flush=True)
finally: p.write_bytes(raw)
print(f'{src}: {done} mutants, {surv} not killed, {time.time()-t0:.0f}s',flush=True)
