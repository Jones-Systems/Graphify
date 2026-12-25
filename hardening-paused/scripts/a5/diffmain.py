"""Records only main or only the worktree has, over the samples: KIND FAMILY"""
import importlib.util,sys,collections,multiprocessing as mp
sys.path.insert(0,'/tmp/claude-0/s/933622891086/scratchpad/work/a5'); sys.argv=[sys.argv[0],'/home/user/wt/a5']+sys.argv[1:]
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): import inv
kind,fam=sys.argv[2],int(sys.argv[3])
def one(p):
    raw=open(p,'rb').read(); r=[inv.key(m.fragment_v2(p[1:],raw,inv.lim,L) if fam==2 else m.fragment(p[1:],raw,inv.lim)) for m,L in (inv.A,inv.B)]
    return p,sorted(r[0]-r[1],key=str),sorted(r[1]-r[0],key=str)
if __name__=='__main__':
    c=collections.Counter()
    for p in open('/tmp/claude-0/s/933622891086/scratchpad/work/a5/list.'+kind).read().splitlines():
        p,a,b=one(p); c['lost']+=len(a); c['new']+=len(b); c['files']+=bool(a or b)
        if a: print(p[-70:],'LOST',a[:4],len(a),'NEW',b[:2],len(b))
        elif b and c['shown']<8: c['shown']+=1; print(p[-70:],'NEW',b[:3],len(b))
    print(kind,fam,dict(c))
