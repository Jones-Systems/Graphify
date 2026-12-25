import json,collections,re,html
SCH=re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*:')
o={r['p']:r for r in map(json.loads,open('orc.md'))}
c=collections.Counter(); ex=collections.defaultdict(list)
def norm(s): return re.sub(r'[\s\\*_`]+','',re.sub(r'<[^>]*>','',html.unescape(s)))
for r in map(json.loads,open('out.md')):
    if r['o']!='structural': continue
    q=o[r['p']]; src=open(r['p'],encoding='utf-8').read(); lines=src.split('\n')
    ours=collections.defaultdict(list)
    for _,t,l in r['refs']: ours[t].append(l)
    want=[l for l in q['links'] if l['u'] and not SCH.match(l['u']) and l['u'][0] not in '/#']
    c['oracle rel links']+=len(want)
    wu={l['u'] for l in want}
    for l in want:
        u=l['u']
        if u in ours: continue
        body='\n'.join(lines[l['s']-1:l['e']])
        if ('![' in body and re.search(r'\]\([^)]*\)[^\]]*\]\s*[\[(]',body)): k='image inside link'
        elif 'L' in l['path'] and lines[l['s']-1].startswith(('    ','\t')): k='nested list (4+ indent)'
        elif any(re.search(re.escape(u.split('#')[0][:20]),x) and x.startswith(('    ','\t')) for x in lines[l['s']-1:l['e']]): k='continuation line indented 4+'
        elif l['e']>l['s'] and not any(re.search(r'\[[^\]]*\]\(\s*<?'+re.escape(u),x) for x in lines[l['s']-1:l['e']]): k='wrapped over lines'
        elif '(' in u or ' ' in u: k='parens/space in target'
        else: k='other'
        c['lost '+k]+=1; ex['lost '+k].append((r['p'],l['s'],u))
    for t in ours:
        if t not in wu:
            c['invented links']+=1; ex['invented links'].append((r['p'],ours[t][0],t))
    oh=collections.Counter(norm(h['t']) for h in q['heads'] if h['path']=='' and norm(h['t']))
    uh=collections.Counter(norm(n[1]) for n in r['nodes'])
    c['oracle headings']+=sum(oh.values())
    a,b=oh-uh,uh-oh
    c['heads lost']+=sum(a.values()); c['heads invented']+=sum(b.values())
    if a or b: ex['heads'].append((r['p'],'lost',list(a)[:3],sum(a.values()),'inv',list(b)[:3],sum(b.values())))
print(json.dumps(c,indent=0))
import sys
n=int(sys.argv[1]) if len(sys.argv)>1 else 6
for k in sorted(ex):
    print('==',k,len(ex[k]),'files',len({x[0] for x in ex[k]}))
    for x in ex[k][:n]: print('  ',str(x)[:300])
print('=== heading classes')
cl=collections.Counter(); e2=collections.defaultdict(list)
for r in map(json.loads,open('out.md')):
    if r['o']!='structural': continue
    q=o[r['p']]; lines=open(r['p'],encoding='utf-8').read().split('\n')
    uh=collections.Counter(norm(n[1]) for n in r['nodes']); 
    fm=lines[0].strip()=='---'
    oh=collections.Counter()
    for h in q['heads']:
        if h['path']=='' and norm(h['t']): oh[norm(h['t'])]+=1
    a,b=oh-uh,uh-oh
    for h in q['heads']:
        t=norm(h['t'])
        if h['path'] or a.get(t,0)<=0: continue
        a[t]-=1; line=lines[h['s']-1]
        if fm and h['s']<=12: k='front matter'
        elif '![' in line: k='image/badge in heading'
        elif re.search(r'\]\[|\[[^\]]*\](?!\()',line): k='reference link or brackets in heading'
        elif not re.match(r' {0,3}#',line): k='multi-line/other setext'
        elif re.search(r'<|&|\\|_|\*',line): k='html/escape/emphasis text'
        else: k='other'
        cl[k]+=1; e2[k].append((r['p'],h['s'],line[:140]))
    for t,n in b.items():
        cl['inv']+=n; e2['inv'].append((r['p'],t[:100]))
print(cl)
for k in ('image/badge in heading','multi-line/other setext','other','html/escape/emphasis text','inv'):
    print('==',k,len({x[0] for x in e2[k]}),'files')
    for x in e2[k][:14]: print('  ',str(x)[:260])
