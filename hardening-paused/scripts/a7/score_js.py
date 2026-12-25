import json,collections
A='/tmp/claude-0/s/933622891086/scratchpad/work/a5/'; o={}
for f in ('orc.js.0','orc.js.1'):
    for l in open(A+f): r=json.loads(l); o[r['p']]=r
names=['base','v1','v2','v3','vall']; T=[collections.Counter() for _ in names]; ex=collections.defaultdict(list)
for p,r in map(json.loads,open('js.json')):
    q=o[p]
    if q['diag']: continue
    od={tuple(x) for x in q['decls'] if x[0]!='variable+'}; alld={(x[0].rstrip('+'),x[1]) for x in q['decls']}; om=set(q['methods']); oe=set(q['exps'])
    for i,(oc,nodes,refs) in enumerate(r):
        t=T[i]; t[oc[:12]]+=1; c={tuple(n) for n in nodes}
        if oc!='structural': continue
        dec={x for x in c if x[0] not in('export','method')}; m={x[1] for x in c if x[0]=='method'}; e={x[1] for x in c if x[0]=='export'}
        cur=dict(decl_lost=od-dec,decl_inv=dec-alld,meth_lost=om-m,meth_inv=m-om,exp_lost=oe-e,exp_inv=e-oe)
        for k,v in cur.items(): t[k]+=len(v); t[k+'_files']+=bool(v)
        if i==0: base=cur
        else:
            for k in cur:
                d=cur[k]-base[k]
                if d: ex[names[i]+' '+k].append((p,sorted(d)[:3]))
for n,t in zip(names,T): print(n,{k:v for k,v in sorted(t.items()) if v})
for k,v in ex.items(): print('REGRESSION',k,len(v)); [print('    ',str(x)[:240]) for x in v[:6]]
