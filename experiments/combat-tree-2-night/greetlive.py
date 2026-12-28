"""Record the compulsory visible pre-hand menu separately. Its zero fee is included in the timing."""
from greet import *
def run(tag='h1',dst='hello',keys=','.join(KEYS),arms='Leaf,Rotate,Tree,Press'):
    fam=fresh(AREA);readyh()
    spec=dict(role='Post South development',keys=keys,arms=arms,tag=tag,code=pin(HOME/'greetlive.py'),
        policy='When the mandatory Toolbox offer is public take Impatience then Bolas, else reject. No later reveal consulted.',
        adapter=pin(HOME/'greet.py'),proof=pin(executable(tag)))
    keep(dst+'/plan.json',spec)
    old=match8.open_live
    with service(tag)as h,observe(tag)as u,closing(Life())as pr:
        for k in keys.split(','):
            r=fam[k];cfg=lineup(r['prefix']['room'])
            assert k not in get('south/lock.json')['quarantine']
            for a in arms.split(','):
                guard();path=f'{dst}/{k}-{a}.gz'
                if (OUT/path).is_file():continue
                fast=[]
                def enter(pr,req):
                    f=old(pr,req)
                    assert {k:f[k]for k in r['frame']}==r['frame']
                    j=toolbox(f)
                    if j is None:return f
                    nf,=pr(actions=[j])
                    assert not nf['paid']and nf['board']['hp']==f['board']['hp']
                    fast.append(dict(index=j,opening=f))
                    return nf
                try:
                    match8.open_live=enter
                    v=live(h,pr,u,tag,dict(r,frame={}),a,cfg[a],entry=make)
                finally:match8.open_live=old
                v['tool']=fast;save(path,v)
                print(k,a,len(fast),len(v.get('steps',[])),v.get('paid'),v.get('won'),round(v['whole']/1e6),v.get('error','')[:132],flush=True)
                assert h.poll()is None and u.p.poll()is None
if __name__=='__main__':run(*sys.argv[1:])
