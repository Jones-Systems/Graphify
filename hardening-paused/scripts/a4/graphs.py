"""Old against new reader.query on random multigraphs: only repeated edges may disappear."""
import sys, json, random, collections
P='/tmp/claude-0/s/933622891086/scratchpad/work/a4/p3'; sys.path[:0]=[P,'/home/user/wt/a4/tooling']
import graph_read as new, graph_read_old as old
HEAD='a'*40; cat=dict(archives=[dict(source=dict(repository='O/R',head=HEAD),sha256='0'*64)])
def q(m,g,*a):
    m.load_catalog=lambda *x:(cat,'0'*64); m.read_graph=lambda *x:(g,{n['id']:n for n in g['nodes']},'0'*64,{})
    return m.query(m.parser().parse_args(['--catalog','x','--repo','O/R',*map(str,a)]))
r=random.Random(int(sys.argv[1])); n=collections.Counter()
for _ in range(20000):
    ids='abcdef'[:r.randint(1,6)]
    g=dict(nodes=[dict(id=i) for i in ids],links=[dict(source=r.choice(ids),target=r.choice(ids),key=k) for k in range(r.randint(0,9))])
    a=['path','--from-id',r.choice(ids),'--to-id',r.choice(ids),'--max-hops',r.randint(0,5)]; mx=['--max-explored',r.choice([1,3,7,1000])]
    assert q(old,g,*mx,*a)==q(new,g,*mx,*a); n['path same']+=1
    a=['neighbors','--id',r.choice(ids),'--direction',r.choice(['in','out','both']),'--depth',r.randint(1,2)]
    x,y=q(old,g,*mx,*a),q(new,g,*mx,*a); seen=set(); first=[]
    for item in x['results']:
        if item['edge']['key'] not in seen: seen.add(item['edge']['key']); first.append(item)
    assert y['results']==first and dict(x,results=0)==dict(y,results=0); n['neighbors changed' if len(first)<len(x['results']) else 'neighbors same']+=1
    lim=r.randint(1,4); z=q(new,g,'--limit',lim,*a); full=q(new,g,'--limit',1000,*a)['results']
    assert z['results']==full[:lim] and (z['truncation_reason']=='record_limit')==(len(full)>lim); n['limit exact']+=1
print(dict(n))
