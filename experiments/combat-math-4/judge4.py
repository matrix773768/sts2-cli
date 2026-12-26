"""Offline only. Actual hand, full integer top menu, no heuristic dominance."""
from ctx4 import *
def judge(r):
    name=r['name'];path=f'proof/{name}.gz'
    if (Z4/path).exists():return
    assert r['mask']==4 and dp.width(4,16)==8
    g,h,b,e,d=roots3.state(r['st'])
    assert hashfile(dp.K/'build/k8/dp.exe')==read(dp.K/'build/k8/meta.json')['binary']
    u=dp.DP('k8')
    try:lo,hi,m,word,c,stats,opts,bits=u.call(3,4,16,g,b,h,e,d,True)
    finally:u.close()
    assert set(opts)==set(rules4.segments(4,g,h,e))
    q=dict(root=r['public'],t=16,mode=3,lo=lo,hi=hi,mass=m,path=word,paid=c,stats=stats,bits=bits,options={dp.show(k):v for k,v in opts.items()})
    print(name,stats[-1]*1e-9,word,lo==hi,len(opts),put4(path,q))
if __name__=='__main__':
    roots={r['name']:r for r in read(Z4/'roots.gz')}
    for k in sys.argv[1:]:gate();judge(roots[k])
