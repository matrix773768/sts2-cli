"""Keep the price class view below the shared constructor that rebinds growth_view."""
import outpost
from outpost import *
@lru_cache(1)
def ready58():
    w=ready57()
    ordinary=w.base_view6
    def view(g,s):
        z=ordinary(g,s)
        if z is g or not (g.enemy in (122,204)and g.count[51]and g.count[76]and 1<=s[139]<=33 and not s[140]):
            return z
        c=list(w.wire6.catalog().values())[s[139]-1]
        if c[0]not in (23,29,48,73)or c not in g.data:return z
        assert len(g.data)<16 and not g.sale and not g.razor and s[91+len(g.data)]==1
        t=copy.copy(z)
        t.names=z.names+[z.names[g.data.index(c)]+'/-1']
        t.tags=z.tags+[c[:2]]
        t.data=z.data+[c]
        t.sale={c[:2]:[len(g.data)]}
        return t
    w.base_view6=view
    w.bind8()
    return w
def review():prove(ready58(),'strata57','STRATA-CHECK')
def checks(dst='cut2'):
    import cuttest
    cuttest.ready57=ready58
    cuttest.check(dst)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
