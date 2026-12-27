"""Independent post-freeze price audit in the hardest new Normal stratum.
The first 24 indices in the original order, before opening a new graph."""
from inter8 import *
from policy8 import evaluate as price8
from policyread8 import review as replay8
from floor8 import below as lower8
from fractions import Fraction as Q
from collections import Counter
def subset():
    preflight()
    root=read(Z/'stops/primary.gz')
    with (D/'CERTIFICATES.csv').open(encoding='utf8')as f:full=list(csv.DictReader(f))
    work=[]
    for x,v in zip(full,root['rows'],strict=True):
        assert x['rank']==v['rank']and v['j']==int(x['j'])
        if (v['room']=='Normal'and not v['old'] and x['two_pass']in ('work','seconds')
            and x['direct_standalone']=='unbound'):
            assert not x['actual']and not x['direct']and x['old']=='False'
            work.append((x,v))
    assert len(work)==83
    return root['tag'],root['arm'],work[:24]
def run(mode):
    tag,arm,work=subset();order=[v['j']for x,v in work]
    review=mode=='review';assert review or mode=='price'
    lock=dict(order=order,source=hashfile(D/'CERTIFICATES.csv'),tag=tag,arm=arm,cap=18000,seconds=12)
    save('study/late44.json',lock)
    start=NS();timer=elapsed();cnt=Counter();out=[]
    print(order,timestamp(),flush=True)
    with worker8(tag)as u:
        for x,v in work:
            j=v['j'];p=Z/f'policytrial/additional44/{j}.gz'
            pins=dict(key=v['key'],rank=v['rank'],tag=tag,j=j,arm=arm)
            if not review:
                if p.exists():continue
                if elapsed()>=min(34786,timer+300):break
                y=price8(u,v,arm,18000,12.)
                save(p,dict(y,**pins));cnt[y['status']]+=1
                print(j,y['status'],y['calls'],round(y['elapsed'],3),cnt,timestamp(),flush=True)
                continue
            r=dict(j=j,rank=v['rank'],donor=v['donor'],prior=x['two_pass'],prior_lower=x['lower'],status='untested',
                   calls='',elapsed='',receipt='',ev='',worst='',turns='',lower='',width='',check_ns='',bound_ns='')
            if p.is_file():
                z=read(p);assert all(z[k]==w for k,w in pins.items())
                r.update(status=z['status'],calls=z['calls'],elapsed=z['elapsed'],receipt=hashfile(p))
                if z['status']=='complete':
                    tick=NS();a=replay8(u,z,v);t=NS()-tick
                    g,initial=subject(v)
                    low=Q(x['lower']);steps=[]
                    for cfg in [(0,16000,420),(1,16000,420),(2,16000,420),(3,54000,600),(4,120000,1200)]:
                        if a-low<=2:break
                        y=lower8(u,g,initial,cfg);steps.append(y)
                        low=max(low,Q(y['low'],y['unit']))
                    assert 0<=low<=a
                    r.update(status='equal'if low==a else'within'if a-low<=2 else'wide',ev=str(a),lower=str(low),
                             width=str(a-low),worst=z['worst'],turns=z['horizon'],check_ns=t,bound_ns=sum(v['elapsed']for v in steps))
                    print(j,r['status'],float(a),float(a-low),round(t/1e9,3),timestamp(),flush=True)
                    save(f'proof/additional44/{j}.gz',dict(steps=steps,row=r))
            cnt[r['status']]+=1;out.append(r)
    if review:
        assert len(out)==24
        csv8(D/'HARD-PRICE.csv',out)
        print(cnt,sum(r['elapsed'] or 0 for r in out),sum(r['check_ns']or 0 for r in out)/1e9)
    print(mode,round((NS()-start)/1e9,3),timestamp())
if __name__=='__main__':run(*sys.argv[1:])
