"""Cold FULL proof in existing independent binaries. The actor process is absent."""
from lab3 import *
def check(h,r,y):
    w=port.base(r,h.probe)
    assert w['frame']['board']['hp']==y['entry']
    z={k:y[k] for k in ('tape','settled','won')}
    h.independent(w,z)
    assert z['proof']and z['won']==(z['settled']>0)and z['paid']==sum(z['fees'])
    return z
def verify_first(folder,n):
    attach()
    with fac.closing(port.Host('confirm1',math=False))as h:
        for j in range(n):
            p=W/f'{folder}/{j}.gz'
            q=get(p)
            assert q['r']==roster('dev')[j]
            target=HOST/f'proof/{folder}/{j}.gz'
            if target.exists():assert get(target)['input']==digest(p);continue
            t=check(h,q['r'],q['result'])
            record(target,dict(input=digest(p),result=t))
            print(j,t['settled'],t['paid'],t['drink'],flush=True)
if __name__=='__main__':verify_first(sys.argv[1],int(sys.argv[2]))
