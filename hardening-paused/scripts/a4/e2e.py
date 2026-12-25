import subprocess, sys, json, time
W='/tmp/claude-0/s/933622891086/scratchpad/work/a1/f1/'; P='/tmp/claude-0/s/933622891086/scratchpad/work/a4/p3/'
def ask(tool, store, *a):
    r=subprocess.run([sys.executable,'-B',tool,'--catalog',W+store+'/download-catalog.json','--repo','Owner/Repo',*a],capture_output=True,text=True); d=json.loads(r.stdout); return r, d
for store,a in (('unres300',()),('unres12000',()),('unres12000',('--max-bytes','1048576')),('slice50',('--slice','services')),('slice75',('--slice','services')),('slice100',('--slice','services')),('slice5000',('--slice','services')),('unres12000',('--max-bytes','2048'))):
    for name,tool in (('old',P+'oldtool/tooling/graph_read.py'),('new','/home/user/wt/a4/tooling/graph_read.py')):
        r,d=ask(tool,store,*a,'search','--text','Alpha')
        cov=d['validation_coverage']; print(store,a,name,'exit',r.returncode,'results',len(d['results']),d['truncation_reason'],'bytes',len(r.stdout),{k:(v if len(str(v))<120 else '(kept)') for k,v in cov.items() if k in ('status','unresolved_references','cross_slice_references')},d['hints'][-1][:110])
