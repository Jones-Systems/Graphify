"""Real SIGTERM at random moments: outcome must be JSON, and an error must leave no destination (or say effect unknown)."""
import sys, subprocess, random, time, json, signal, shutil, collections
W=sys.argv[1]; sys.path.insert(0,W); import fix, graph_pack as packer, graph_read as reader
from pathlib import Path
root=Path(W)/'pack'; T='/home/user/wt/a1/tooling/'; r=random.Random(3); C=collections.Counter(); d=root/'sig'
h=lambda p:reader.digest(Path(p).read_bytes())
cmds=dict(pull=['graph_pull.py','--catalog',str(root/'p1/download-catalog.json'),'--repo',fix.REPO],
 pack=['graph_pack.py']+[x for k in packer.NAMES for x in ('--'+k,str(root/(k+'.json')),f'--{k}-sha256',h(root/(k+'.json')))],
 catalog=['graph_catalog.py','--package',str(root/'p1/package.json'),h(root/'p1/package.json')])
span=dict(pull=.6,pack=2.4,catalog=.9)
for name,n in (('pull',40),('catalog',30),('pack',14)):
    for _ in range(n):
        p=subprocess.Popen([sys.executable,'-B',T+cmds[name][0],*cmds[name][1:],'--destination',str(d)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        time.sleep(r.uniform(.08,span[name])); 
        if p.poll() is None: p.send_signal(signal.SIGTERM)
        o,e=p.communicate()
        try: s=json.loads(o)['status']
        except ValueError: s='nojson'
        C[(name,'rc',p.returncode,s,'left' if d.exists() else 'clean')]+=1
        if s=='nojson': C[(name,e.strip().splitlines()[-1][:90] if e.strip() else 'silent')]+=1
        shutil.rmtree(d,ignore_errors=True)
for k,v in sorted(C.items(),key=str): print(v,k)
