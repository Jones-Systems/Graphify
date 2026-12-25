import json,re,html,collections
A='/tmp/claude-0/s/933622891086/scratchpad/work/a5/'
SCH=re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*:')
o={r['p']:r for r in map(json.loads,open(A+'orc.md'))}
names=['base','v5','v8','v68','vall']
norm=lambda s: re.sub(r'[\s\\*_`]+','',re.sub(r'<[^>]*>','',html.unescape(s)))
T=[collections.Counter() for _ in names]; ex=collections.defaultdict(list)
for p,r in map(json.loads,open('md.json')):
    q=o[p]; want={l['u'] for l in q['links'] if l['u'] and not SCH.match(l['u']) and l['u'][0] not in '/#'}
    oh=collections.Counter(norm(h['t']) for h in q['heads'] if h['path']=='' and norm(h['t']))
    allh=collections.Counter(norm(h['t']) for h in q['heads'] if norm(h['t']))
    prev=None
    for i,(oc,nodes,refs) in enumerate(r):
        t=T[i]; t[oc]+=1; got={x[1] for x in refs if x[0]=='links_to'}
        uh=collections.Counter(norm(n[1]) for n in nodes if n[0]=='heading')
        t['links lost']+=len(want-got); t['links invented']+=len(got-want); t['heads lost']+=sum((oh-uh).values()); t['heads invented']+=sum((uh-allh).values())
        cur=(want-got,got-want,oh-uh,uh-allh)
        if i==0: base=cur
        else:
            for k,a,b in zip(('+lost','+inv','+headlost','+headinv'),cur,base):
                d=(a-b) 
                if d: ex[names[i]+' '+k].append((p,list(d)[:3]))
    t=None
print('files',sum(1 for _ in open('md.json')),'oracle links',sum(len({l['u'] for l in q['links'] if l['u'] and not SCH.match(l['u']) and l['u'][0] not in '/#'}) for q in o.values()))
for n,t in zip(names,T): print(n,dict(t))
for k,v in ex.items():
    print('REGRESSION',k,len(v)); [print('    ',str(x)[:260]) for x in v[:7]]
