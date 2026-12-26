"""Independent recomputation of all four eligibility cuts on the same opening."""
from convert3s import *
from runset3s import locked,root
def recount(publish=True):
    locked();verify_source()
    rows=root();ledger=read(Z3s/'ledger.gz');scan=read(Z3s/'scan.gz')
    u=U3('prod');counts=Counter();result=[]
    try:
        for (_,_,x),r,v,e in zip(openings(),rows,ledger,scan['evidence'],strict=True):
            f=x['f'];b=f['board']
            assert r['entry']==x['r']['entry_key']and r['rank']==v['rank']==e['rank']
            assert sha(raw(f))==r['public']and sha(raw(x['request']))==r['request']
            assert e['variants']==[sha(raw(features(c)))for c in f['deck']]
            plain,ok,_=classify(f)
            assert bool(plain)==bool(r['remaining'])and v['bind']==ok
            made={t['kind']for t in f['deck']if t['kind']in u.ir}
            checks={t['kind']for t in f['deck']if t['kind']in CHECK}
            z,_,_=adapt(f,u.ir)
            assert (not z)==(v['stage']in ('base','learn','transfer'))
            if not v['gaps']:
                assert ok and set(plain)=={'joint.card.'+k for k in made|checks}
                assert set(v['used'])==made|checks
                g=Extended(f);s=g.init
                check.project(g,s,b)
                menu=check.compare(g,s,u,f)
                for a in menu:
                    if 1<=a<=64 and g.label(a).split(':')[0].rstrip('+')in made:
                        assert u.call(g,'route',s,a)==['0']
                counts[(r['room'],v['stage'])]+=1
            result.append(dict(rank=r['rank'],mapping=plain,auto=z))
    finally:u.close()
    if publish:put3s('cuts.gz',result)
    else:assert read(Z3s/'cuts.gz')==result
    print(counts)
if __name__=='__main__':recount(not (Z3s/'cuts.gz').exists())
