import json,collections
o={r['p']:r for r in map(json.loads,open('orc.go'))}
n=bad=0;kinds=collections.Counter()
for r in map(json.loads,open('out.go')):
    q=o[r['p']]
    if q['err']:
        continue
    n+=1
    if r['o']!='structural': print('UNKNOWN but valid',r['r'],r['p']); continue
    a={(t,l) for _,t,l in r['refs']}; b={(t,l) for t,l in q['refs']}
    c=collections.Counter(map(tuple,r['nodes'])); d=collections.Counter(map(tuple,q['decls']))
    if a!=b or c!=d:
        bad+=1
        if bad<40: print(r['p'],'refs+',list(a-b)[:3],'refs-',list(b-a)[:3],'n+',list((c-d).items())[:4],'n-',list((d-c).items())[:4])
print(n,'valid; bad',bad, 'oracle-invalid', sum(bool(x['err']) for x in o.values()))
