"""Validate pending hand transfers against the public picked options before finalization."""
from relay2 import *
@lru_cache(1)
def ready50():
    ready48();w=register();old=w.edge8
    def check_edge(g,s,a,m,hp,nf):
        if s[290] and s[27]in(1,2,3):
            assert 65<=a<=81 and s[30] and g.count[20]==g.count[40]==1
            fee,draw,turn,den,ys=m.step(g,s,a)
            assert fee==draw==turn==0 and sum(n for n,v in ys)==den
            assert len(ys)==1 and nf['board']['hp']==hp and all(x==y for x,y in nf['paid'])
            n,v=ys[0]
            assert bool(v[290])==bool(v[27])==bool(v[30])
            w.compare8(g,v,m,nf)
            return v,fee,n,den
        return old(g,s,a,m,hp,nf)
    w.edge8=check_edge
if __name__=='__main__':
    ready50()
    globals()[sys.argv[1]](*sys.argv[2:])
