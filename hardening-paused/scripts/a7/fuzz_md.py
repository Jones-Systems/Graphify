import random,json,subprocess,os,re,collections
from h import *
V={k:load(k) for k in ('base','proto','vall','live')}
rnd=random.Random(7)
L=['- a','* b','1. c','10. d','para','# Head','Title','---','===','***','- - -','```','~~~','```sh','    ```','> q','| t |','','','','<!-- c -->','+ e','- ```','1. ```','- # In','text']
def link(n): return '[l%d](l%d.md)'%(n,n)
docs=[]
for d in range(6000):
    o=[];n=0
    for _ in range(rnd.randint(3,9)):
        ind=' '*rnd.choice([0,0,0,0,1,2,2,3,4,4,5,6,8]); x=rnd.choice(L)
        if rnd.random()<.45: n+=1; x=rnd.choice(['','','- ','1. ','> ','text '])+link(n)
        o.append(ind+x if x else '')
    docs.append('\n'.join(o)+'\n')
os.makedirs('fz/md',exist_ok=True)
names=[]
for i,s in enumerate(docs):
    p=os.path.abspath('fz/md/%d.md'%i); open(p,'w').write(s); names.append(p)
open('fz/md.list','w').write('\n'.join(names)+'\n')
import sys
subprocess.run([os.path.abspath('../../a5/mdorc.bin'),'fz/md.list','fz/md.out'],check=True)
orc={r['p']:r for r in map(json.loads,open('fz/md.out'))}
T=collections.defaultdict(collections.Counter); ex=collections.defaultdict(list)
for p,s in zip(names,docs):
    q=orc[p]; want={l['u'] for l in q['links'] or []}; hw=collections.Counter(h['t'].strip() for h in q['heads'] or [] if h['path']=='')
    for fam in (2,1):
        res={}
        for k,m in V.items():
            r=run(m,'d.md',s,fam); g={x[1] for x in r[3]}; h=collections.Counter(x[1] for x in r[2] if x[0]=='heading')
            res[k]=(g,h); t=T[k,fam]; t['want']+=len(want); t['lost']+=len(want-g); t['invented']+=len(g-want)
            if fam==2: t['heads lost']+=sum((hw-h).values()); t['heads inv']+=sum((h-hw).values())
        for k in ('proto','vall','live'):
            b,v=res['base'],res[k]
            for lab,bad in (('new invented link',(v[0]-want)-b[0]),('newly lost link',(b[0]&want)-v[0]),('new invented head',set((v[1]-hw)-(b[1]-hw)) if fam==2 else set()),('newly lost head',set((hw-v[1])-(hw-b[1])) if fam==2 else set())):
                if bad: T[k,fam][lab]+=len(bad); ex[k,fam,lab].append((len(s),s,sorted(bad)))
for k in T: print(k,dict(T[k]))
for k in ex:
    if k[0] in ('proto','vall') and k[1]==2 or k[0]=='vall': print('==',k,len(ex[k])); [print('   ',repr(s),b) for _,s,b in sorted(ex[k])[:5]]
