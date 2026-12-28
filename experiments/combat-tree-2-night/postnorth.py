"""Post-lock reproductions. Never count a repair as a new transfer success."""
from northtest import *
from functools import lru_cache
import stitch2
@lru_cache(1)
def register():
    w=projector();w.bind8()
    stitch2.apply(w)
    return w
def repaired(frame):
    register()
    g=gate26(frame)
    if g.enemy==201 and g.count[49]:
        assert not g.gen and not g.pp and all(not a[3]or a[0]in (0,2,13,24,26,39,43,50,56)for a in g.data)
    return g
def rerun(tag,dst,keys,enter=repaired,arms='Leaf Tree Rotate Long',script='postnorth'):
    w=register()
    fam=fresh(NAT)
    assert set(keys).isdisjoint(get('north/lock.json')['quarantine'])
    keep(dst+'/plan.json',dict(tag=tag,keys=keys,source=pin(OUT/'north/lock.json'),proof=pin(executable(tag)),
         role='development after forward transfer',arm=arms,adapter=enter.__name__,script=pin(HOME/(script+'.py'))))
    with service(tag)as h,observe(tag)as u,closing(Life())as pr:
        for k in keys:
            r=fam[k]
            for a in arms.split():
                c=grid(r['prefix']['room'])[a]
                f=f'{dst}/{k}-{a}.gz'
                if (OUT/f).is_file():continue
                guard()
                v=live(h,pr,u,tag,r,a,c,entry=enter)
                save(f,v)
                print(k,a,len(v.get('steps',[])),v.get('paid'),v.get('won'),v.get('error','')[:130],flush=True)
                assert h.poll()is None and u.p.poll()is None and pr.p.poll()is None
def run(tag='v38',dst='repaired'):
    rerun(tag,dst,AFFECTED)
def before(tag='v38'):
    register()
    diagnose('Tree',tag,','.join(AFFECTED),repaired)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
