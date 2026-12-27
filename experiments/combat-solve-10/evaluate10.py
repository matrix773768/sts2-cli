"""Same-pool leaf swaps. References are two disjoint shifted rules per continuation."""
from methods10 import *
def plans():
    cfg={a:config(2,n=24,d=d,eval=e)for a,d,e in [
        ('E0',0,1),('X1',1,3),('X2',2,3),('E1',1,1),('E2',2,1),
        ('T0',0,0),('T1',1,0),('J1',1,2)]}
    for ref,dep,kind,n in [('F',0,0,144),('V',1,0,72),('H',1,2,72)]:
        for i,salt in enumerate((0x3fe06,0xcc3291)):
            cfg[ref+str(i)]=config(2,n=n,d=dep,eval=kind,salt=salt)
    return cfg
def run():
    ids=[k for mode in ('open','closed')for k in roots('plan')[mode]]
    cfg=plans()
    store('costs/lock.json',dict(ids=ids,configs=cfg,binary=hashfile(EXE)))
    with engine()as h:
        for k in ids:
            dest='costs/'+k+'.gz'
            if (OUT/dest).exists():continue
            z=load('diag/'+k+'.gz')
            paths=menu(z['B'],z['C'],z['W'])
            results={}
            for a,v in cfg.items():
                before=b.NS()
                q,stats=rescore(h,*root(k),v,paths)
                results[a]=dict(values=q,ns=b.NS()-before,stats=stats)
                if a=='T1':
                    for arm in 'aBCW':
                        c=z[arm]
                        assert [q[paths.index(p)]for p in menu(c)]==c['values'] or len(c['pool'])==1
                if a=='E0':
                    assert all(q[paths.index(p[:2])]==p[7]*v[6]for arm in 'BCW' for p in z[arm]['pool'])
            store(dest,dict(paths=paths,results=results))
            print(k,len(paths),round(sum(t['ns']for t in results.values())/1e9,2),sum(t['stats']['cuts']for t in results.values()))
if __name__=='__main__':run()
