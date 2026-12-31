from transfer import *
from statistics import mean
def bounds():
    data=[]
    for num,(h,methods)in enumerate(arms):
        p=namepath('proof'+str(num),'close',4,22)
        b=list(csv.reader(p.read_text('utf8').splitlines()))
        exact=read(p.with_suffix('.run'))
        assert exact['rc']==0 and exact['sha']==digest(p)
        assert len(b)==2*len(methods.split(','))
        for kind,name,hp,k,n,peak,j,q,lo,hi,w,limit,up in b:
            assert kind=='BOUND'and int(k)==h
            unit=10**19
            assert int(hi)+int(w)*int(limit)==int(up) and int(lo)<=int(hi)
            assert int(limit)*(unit-int(q))>=int(hp)*int(peak)*int(j)*unit
            data.append(dict(i=4,a=22,name=name,h=h,hp=hp,n=n,peak_hit=peak,k=j,q=str(F(int(q),unit)),paid_lo=str(F(int(lo),unit)),paid_hi=str(F(int(hi),unit)),p_upper=str(F(int(w),unit)),remaining_max=limit,upper=str(F(int(up),unit))))
    save(D/'TAIL.csv',data)
    return data
def costs():
    b=bounds()
    jkey=lambda r:(int(r['i']),int(r['a']),r['name'],int(r['h']))
    z=rows(D/'TRANSFER.csv')
    costs={(int(t['i']),int(t['a']),t['m'],int(t['h'])):t for t in rows(W/'timing1-times.csv')}
    assert len(costs)==len(z)==300
    table={}
    rmax=0
    for r in z:
        i,a,k,h=key=jkey(r)
        score=float(r['J'])
        lo=hi=score
        if (i,a)==(4,22):
            assert float(r['mass'])>0
            block=[t for t in b if t['name']==k and t['h']==h]
            assert len(block)==2
            lo=float(mean(F(t['paid_lo'])for t in block))
            hi=float(mean(F(t['upper'])for t in block))
            assert abs(lo-score)<1e-10
        else:assert float(r['mass'])==0
        cost=costs[key]
        assert int(cost['N'])==24*len(roots(i,a))
        rmax=max(rmax,hi-lo)
        val=float(ref(i,a))
        table[key]=dict(i=i,a=a,arm=k+'@'+str(h),ref=val,J=score,R=score-val,Rlo=lo-val,Rhi=hi-val,
            scoring='bounded'if float(r['mass'])else 'float',**{f:float(cost[f])for f in ['actor','total','cpu','setup','opening','decisions','turns','segments','p95_ms','batch_peak','N']})
    def get(k,h):return [table[i,a,k,h]for i,a in grid]
    olds={k:mean(d['R']for d in get(k,7))for k in controls.split(',')}
    choices=[k for k,v in olds.items()if v-min(olds.values())<1e-8]
    champion=min(choices,key=lambda k:mean(r['actor']for r in get(k,7)))
    assert champion=='plan0'
    print('winner',olds,'max interval width',rmax)
    metrics=[]
    for i in [0,1,2,3,4,5,6]:
        part=[x for x in table.values()if (i==0 or x['i']==i or i==6 and x['i']!=4)]
        for arm in dict.fromkeys(x['arm']for x in part):
            group=[x for x in part if x['arm']==arm]
            old=[table[x['i'],x['a'],champion,7]for x in group]
            sc=dict(group=i,arm=arm,n=len(group),mean=mean(x['R'] for x in group),worst=max(x['R']for x in group),
                maxExtra=max(x['Rhi']-y['Rlo']for x,y in zip(group,old)),meanExtra=mean(x['Rhi']-y['Rlo']for x,y in zip(group,old)),
                actor_ms=mean(x['actor']for x in group),total_ms=mean(x['total']for x in group),cpu_ms=mean(x['cpu']for x in group),
                setup_ms=mean(x['setup']for x in group),opening_ms=mean(x['opening']for x in group),
                speed=sum(x['actor']for x in old)/sum(x['actor']for x in group),
                all_speed=sum(x['total']for x in old)/sum(x['total']for x in group),
                games=int(sum(x['N']for x in group)),peak=max(x['batch_peak']for x in group))
            metrics.append(sc)
            if arm=='F21@12':print(i,*(round(sc[f],6)for f in ('mean','worst','meanExtra','maxExtra','actor_ms','speed','all_speed')))
    save(D/'COSTS.csv',table.values());save(D/'TECH.csv',metrics)
if __name__=='__main__':costs()
