"""Before/after in fresh processes: reader search on a1's 36 MB graph (time, peak RSS) and pack on its 40k/60k inputs."""
import subprocess, sys, time, statistics, resource, os, shutil, json, hashlib
S='/tmp/claude-0/s/933622891086/scratchpad/work/'; W=S+'a1/'; P=S+'a4/p3/'
T={'old':P+'oldtool/tooling/','new':'/home/user/wt/a4/tooling/'}
def run(cmd):
    s=time.perf_counter(); p=subprocess.Popen(cmd,stdout=subprocess.PIPE); out=p.stdout.read(); _,st,ru=os.wait4(p.pid,0); p.returncode=os.waitstatus_to_exitcode(st); assert p.returncode==0,out; return time.perf_counter()-s,ru.ru_maxrss//1024,out
R={k:[] for k in T}; O=set()
for _ in range(9):
    for k,t in T.items():
        s,m,out=run([sys.executable,'-B',t+'graph_read.py','--catalog',W+'big/download-catalog.json','--repo','Owner/Repo','search','--text','handle_request_059999']); R[k].append((s,m)); O.add(out)
for k,v in R.items(): print('search',k,'median s',round(statistics.median(x[0] for x in v),3),'peak MiB',statistics.median(x[1] for x in v))
print('same output',len(O)==1)
names=('graph','validation','inventory','policy','extractor','source'); R={k:[] for k in T}; O=set()
args=[]
for n in names: f=W+'pack/'+n+'.json'; args+=['--'+n,f,'--'+n+'-sha256',hashlib.sha256(open(f,'rb').read()).hexdigest()]
for _ in range(4):
    for k,t in T.items():
        d=P+'packout'; s,m,out=run([sys.executable,'-B',t+'graph_pack.py','--destination',d,*args]); shutil.rmtree(d); R[k].append(s); O.add(json.loads(out)['package_sha256'])
for k,v in R.items(): print('pack',k,'median s',round(statistics.median(v),2),'min',round(min(v),2))
print('same package',len(O)==1)
