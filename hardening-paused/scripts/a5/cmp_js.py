import json,collections,sys
o={}
for f in ('orc.js.0','orc.js.1'):
    for l in open(f):
        r=json.loads(l); o[r['p']]=r
stat=collections.Counter(); ex=collections.defaultdict(list)
for r in map(json.loads,open('out.js')):
    q=o[r['p']]
    if q['diag']: stat['oracle-diag']+=1; continue
    if r['o']!='structural': stat['unk '+str(r['r'])]+=1; ex['unk'].append((r['p'],r['r'])); continue
    stat['ok-both']+=1
    a={(t,l) for _,t,l in r['refs']}; b={(t,l) for t,l,e in q['refs'] if not e and t}
    esc={(l) for t,l,e in q['refs'] if e}
    if a-b: stat['refs invented']+=1; ex['refs invented'].append((r['p'],sorted(a-b)[:4],len(a-b)))
    if b-a: stat['refs lost']+=1; ex['refs lost'].append((r['p'],sorted(b-a)[:4],len(b-a)))
    c=set(map(tuple,r['nodes'])); 
    dec={x for x in c if x[0] not in('export','method')}
    od={tuple(x) for x in q['decls'] if x[0]!='variable+'}
    alld={(x[0].rstrip('+'),x[1]) for x in q['decls']}
    if dec-alld: stat['decl invented']+=1; ex['decl invented'].append((r['p'],sorted(dec-alld)[:4],len(dec-alld)))
    if od-dec: stat['decl lost']+=1; ex['decl lost'].append((r['p'],sorted(od-dec)[:4],len(od-dec)))
    m={x[1] for x in c if x[0]=='method'}; om=set(q['methods'])
    if m-om: stat['method invented']+=1; ex['method invented'].append((r['p'],sorted(m-om)[:4],len(m-om)))
    if om-m: stat['method lost']+=1; ex['method lost'].append((r['p'],sorted(om-m)[:4],len(om-m)))
    e={x[1] for x in c if x[0]=='export'}; oe=set(q['exps'])
    if oe-e: stat['export lost']+=1; ex['export lost'].append((r['p'],sorted(oe-e)[:4],len(oe-e)))
print(stat)
lim=int(sys.argv[2]) if len(sys.argv)>2 else 12
for k in ([sys.argv[1]] if len(sys.argv)>1 else sorted(ex)):
    print('==',k,len(ex[k]))
    for x in ex[k][:lim]: print('  ',str(x)[:330])
