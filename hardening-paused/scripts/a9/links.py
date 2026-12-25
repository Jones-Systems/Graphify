import re,sys,subprocess
from pathlib import Path
root=Path('/home/user/wt/a9')
files=[root/p for p in subprocess.run(['git','-C',str(root),'ls-files','*.md'],capture_output=True,text=True).stdout.split()]
def slug(t):
    t=re.sub(r'`','',t); t=re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',t)
    t=t.strip().lower(); t=re.sub(r'[^\w\- ]','',t); return t.replace(' ','-')
anch={}
def anchors(p):
    if p in anch: return anch[p]
    out={}; res=set(); fence=False
    for l in p.read_text().splitlines():
        if l.startswith('```'): fence=not fence
        m=None if fence else re.match(r'#{1,6}\s+(.*?)\s*#*$',l)
        if m:
            s=slug(m[1]); n=out.get(s,0); out[s]=n+1; res.add(s if not n else f'{s}-{n}')
        for a in re.findall(r'<a (?:name|id)="([^"]+)"',l): res.add(a)
    anch[p]=res; return res
n=0
for f in files:
    text=f.read_text()
    for m in re.finditer(r'\[(?:[^\]]*)\]\(([^)\s]+)\)|^\[[^\]]+\]:\s*(\S+)',text,re.M):
        t=m[1] or m[2]; line=text[:m.start()].count('\n')+1
        if re.match(r'[a-z]+:',t): continue
        n+=1
        path,_,frag=t.partition('#')
        q=(f.parent/path).resolve() if path else f
        if not q.exists(): print('MISSING',f.relative_to(root),line,t); continue
        if frag and q.suffix=='.md' and frag not in anchors(q): print('ANCHOR',f.relative_to(root),line,t)
print('checked',n,'links in',len(files),'files')
# backticked repo paths
for f in files:
    text=f.read_text()
    for m in re.finditer(r'`([A-Za-z0-9_.\-/]+/[A-Za-z0-9_.\-/]+)`',text):
        t=m[1]; line=text[:m.start()].count('\n')+1
        if t.split('/')[0] in ('tooling','docs','deploy','research','tests','.agents','policies','corpora') and not (root/t).exists():
            print('PATH',f.relative_to(root),line,t)
