"""Inject SIGKILL or ENOSPC (strace) at every mutating syscall the tool makes on a marked path."""
import subprocess, re, os, sys
LOG='/tmp/claude-0/s/933622891086/scratchpad/work/a1/s2/strace.log'
NAMES='mkdir,mkdirat,openat,write,fsync,link,linkat,unlink,unlinkat,rename,renameat,renameat2,rmdir,fchmod,close'
def points(cmd, mark, **kw):
    p=subprocess.run(['strace','-qq','-y','-s','8','-o',LOG,'-e','trace='+NAMES,*cmd],capture_output=True,**kw)
    seen={}; out=[]; created=set()
    for line in open(LOG,errors='replace'):
        m=re.match(r'(\w+)\((.*)',line)
        if not m: continue
        n=m.group(1); seen[n]=seen.get(n,0)+1
        if mark not in line: continue
        if n=='openat' and 'O_CREAT' not in line: continue
        if n=='close':
            f=line[line.find('<')+1:line.find('>')]
            if f not in created: continue
        if n=='openat':
            created.add(line.rstrip()[line.rstrip().rfind('<')+1:-1])
        out.append((n,seen[n],line.strip()[:170]))
    return p,out
def inject(cmd, name, index, kind, **kw):
    what='signal=SIGKILL' if kind=='kill' else 'error='+kind
    p=subprocess.run(['strace','-qq','-y','-s','8','-o',LOG,'-e','trace='+name,'-e',f'inject={name}:{what}:when={index}',*cmd],capture_output=True,text=True,timeout=120,**kw)
    lines=open(LOG,errors='replace').read().splitlines()
    hit=[l for l in lines if 'INJECTED' in l] if kind!='kill' else [l for l in lines if l.startswith(name+'(')][-1:]
    return p,(hit[0][:170] if hit else None)
def tree(root):
    r={}
    for base,ds,fs in os.walk(root):
        for d in ds: r[os.path.relpath(os.path.join(base,d),root)+'/']=None
        for f in fs:
            q=os.path.join(base,f); r[os.path.relpath(q,root)]=open(q,'rb').read()
    return r
