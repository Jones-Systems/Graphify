import json,subprocess,re,collections
c=collections.Counter()
for r in map(json.loads,open('out.sh')):
    if r['p'].endswith('.zsh'): continue
    q=subprocess.run(['bash','--norc','--pretty-print',r['p']],capture_output=True,stdin=subprocess.DEVNULL,timeout=20,env={'PATH':'/usr/bin:/bin'})
    out=q.stdout.decode('utf-8','replace')
    if q.returncode or b'syntax error' in q.stderr: print('oracle err',r['p'],q.stderr[:100]); c['orc-err']+=1; continue
    f=collections.Counter(m.group(1) for m in re.finditer(r'(?:^\s*|; )(?:function )?(\S+) \(\) $',out,re.M))
    s=[m.group(1).strip() for m in re.finditer(r'(?:^|&& |\|\| |; |then |do |else |\{ )\s*(?:source|\.|\\\.) ([^\n;&|]+)',out,re.M)]
    u=collections.Counter(n[1] for n in r['nodes']); us=[x[1] for x in r['refs']]
    c['n']+=1
    if r['o']!='structural' : print('UNKNOWN',r['r'],r['p'],len(f),'functions'); continue
    if f!=u: c['fdiff']+=1; print(r['p'],'lost',list(f-u)[:5],sum((f-u).values()),'inv',list(u-f)[:5])
    if len(s)!=len(us): c['sdiff']+=1; print('  SRC',r['p'],'oracle',s[:5],len(s),'ours',us[:5],len(us))
print(c)
