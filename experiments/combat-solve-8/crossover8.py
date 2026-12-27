"""Targeted audit of direct finite policies with time/work-limited online
prices. Preserve the original two-rung denominator and all timed outcomes."""
from inter8 import *
from policy8 import evaluate as price8
from policyread8 import review as replay8
from fractions import Fraction as Q
from collections import Counter
def selection():
    preflight()
    pool=read(Z/'stops/primary.gz')
    with (D/'STRICT-OPEN.csv').open(encoding='utf8')as f:rows=list(csv.DictReader(f))
    cases=[]
    for t,v in zip(rows,pool['rows'],strict=True):
        assert t['rank']==v['rank'] and int(t['j'])==v['j']
        if not t['ev']or t['online_status']not in ('work','seconds'):continue
        assert not t['online_price'] and v['status']=='eligible'
        cases.append((v,t))
    return pool['tag'],pool['arm'],cases
def run(mode):
    check=mode=='review';assert check or mode=='price'
    tag,arm,cases=selection();start=NS();out=[]
    print('cases',len(cases),[v['j']for v,t in cases],timestamp(),flush=True)
    with worker8(tag)as u:
        for v,known in cases:
            j=v['j'];p=Z/f'policytrial/extended41/{j}.gz'
            pins=dict(key=v['key'],rank=v['rank'],tag=tag,j=j,arm=arm)
            if not check:
                if p.exists():continue
                if NS()-start>=360*10**9:break
                # Never use the direct prices / policy to select an action.
                x=price8(u,v,arm,18000,16.)
                save(p,dict(x,**pins))
                print(j,x['status'],x['calls'],round(x['elapsed'],2),timestamp(),flush=True)
                continue
            row=dict(j=j,rank=v['rank'],room=v['room'],old=v['old'],prior=known['online_status'],lower=known['joint_lower'],
                alternative=known['ev'],calls='',elapsed='',status='untested',witness='',price='',difference='',width='',worst='',turns='',check_ns='')
            if p.exists():
                z=read(p);assert all(z[k]==w for k,w in pins.items())
                row.update(calls=z['calls'],elapsed=z['elapsed'],status=z['status'],witness=hashfile(p))
                if z['status']=='complete':
                    tick=NS();price=replay8(u,z,v);duration=NS()-tick
                    below=Q(row['lower']);other=Q(row['alternative']);assert below<=min(price,other)
                    delta=price-other
                    verdict='equal'if price==below else'within'if price-below<=2 else'refuted'if delta>2 else'wide'
                    row.update(status=verdict,price=str(price),difference=str(delta),width=str(price-below),
                               worst=z['worst'],turns=z['horizon'],check_ns=duration)
                    print(j,v['rank'],verdict,float(delta),float(price-below),timestamp(),flush=True)
            out.append(row)
    if check and out:
        print(Counter(r['status']for r in out),sum(r['elapsed']or 0 for r in out),sum(r['check_ns']or 0 for r in out)/1e9)
        csv8(D/'EXTRA-PRICE.csv',out)
if __name__=='__main__':run(*sys.argv[1:])
