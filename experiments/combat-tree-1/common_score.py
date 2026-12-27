"""Post-hoc common target. Locked G1 continuations, same 64 outer shifts.
Never minimize the noisy labels. Compare every pair of candidate prices."""
from score import *
import itertools
def run():
    checkplan()
    (OUT/'common').mkdir(exist_ok=True)
    def worker(k):
        with service(Z3/'v1') as u:
            for r in roster()[k::5]:
                f='common/'+r['rank']+'.gz'
                if (OUT/f).exists():continue
                x=send(u,'value',r,*r['state'],'price',1,64,number('complete-verify',r['key']),4095)
                assert all(len(q)==69 and min(q[5:])>=0 for q in x['Q'])
                save(f,x)
    with ThreadPoolExecutor(5) as pool:list(pool.map(worker,range(5)))
    labels=[];detail=[];av=[]
    for r in roster():
        k=r['rank']; q=get(f'common/{k}.gz')['Q']
        y=[mean(z[5:]) for z in q]
        for j,z in enumerate(q):
            labels.append(dict(rank=k,room=r['room'],ix=j,n=len(z[5:]),hp=y[j],paid=z[3],g1=z[4]/1000))
        for a in PANEL:
            v=get(f'eval/{k}-{a}.gz')
            d=v['D'][0];j=d[2]
            assert q[j][5:]==[z[1] for z in v['Y']]
            assert all(l[:4]==h[1:5] for l,h in zip(q,v['F'],strict=True))
            prices=[z[-1]/1e9 for z in v['F']]
            err=[p-u for p,u in zip(prices,y)]
            pairs=[(prices[i]-prices[j],y[i]-y[j]) for i,j in itertools.combinations(range(len(y)),2)]
            active=[(p,u) for p,u in pairs if u]
            def agree(p,u):return .5 if p==0 else float(p*u>0)
            detail.append(dict(rank=k,room=r['room'],arm=a,n=len(y),first=y[j],bias=mean(err),mae=mean(map(abs,err)),
              pair_mae=mean(abs(p-u) for p,u in pairs),diffs=len(active),
              direction=mean(agree(p,u) for p,u in active) if active else None))
    for room in ['Normal','Weak']:
        for a in PANEL:
            g=[r for r in detail if r['arm']==a and r['room']==room]
            av.append(dict(room=room,arm=a,n=len(g),actions=sum(z['n'] for z in g),nongap=sum(z['direction'] is None for z in g),
                **{key:mean(z[key] for z in g if z[key]!=None) for key in ['first','bias','mae','pair_mae','direction']}))
    table('LABELS.csv',labels);table('COMMON.csv',detail);table('COMMON_AVG.csv',av)
    print('priced',len(labels))
if __name__=='__main__':run()
