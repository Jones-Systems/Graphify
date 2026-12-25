"""corpus.py LIST OUT dir...: diff each variant against the first over real files"""
import sys, json, multiprocessing as mp, collections, os
from h import load, LIM
ms=[(d,load(d)) for d in sys.argv[3:]]
def one(p):
    raw=open(p,'rb').read(); r=[]
    for d,m in ms:
        try: f=m.fragment_v2(p.lstrip('/'),raw,LIM,m.L)
        except Exception as x: f=dict(outcome='CRASH '+repr(x),reason=None,nodes=[],references=[])
        r.append((f['outcome'],[[n['type'],n['label']] for n in f['nodes']],[[x['kind'],x['target'],x['line']] for x in f['references']]))
    return p,r
if __name__=='__main__':
    with mp.Pool(3) as pool, open(sys.argv[2],'w') as o:
        for p,r in pool.imap(one,open(sys.argv[1]).read().splitlines(),16): o.write(json.dumps([p,r])+'\n')
