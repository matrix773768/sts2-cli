"""Recalculate entry comparisons, timings and donor assignments from raw receipts."""
from secondread import *
from lockactive import locked
def combat():
    import recount10
    cfg=locked()
    rows=get('plan.json')['native']
    assert len(set(t['donor']for t in rows))==len(rows)==42
    rawdata={};count=Counter()
    for r in rows:
        label=r['id']
        main,inverse,cold=[get('entrance/review/'+op+'/'+label+'.gz')for op in ('main','inverse','cold')]
        assert inverse['order']==cold['order']==main['order'][::-1]
        assert main['r']==inverse['r']==cold['r']==r
        assert set(main['order'])==set(cfg['native'])
        for m,y in main['runs'].items():
            assert y['status']=='complete'
            z=y['result'];a=cold['runs'][m]
            assert a['paid']==sum(z['fees'])==z['paid']
            assert a['actions']==len(z['fees'])==len(z['tape'])and a['pot']==z['drink']
            assert a['win']==z['won']==(a['hp']>0)and a['hp']==z['settled']
            assert z['proof']
            if m=='P':assert max(z['steps'],default=0)<=192
            else:
                p=z['proof']
                assert p['binding']['status']=='verified'and p['binding']['hp']==z['settled']
                assert p['boundary']['death']==(not z['won'])
                assert p['trace']['settlements'][-1][-1]==z['settled']
            count['fights']+=1
            count['actions']+=a['actions']
            count[z['arm']]+=1
            if z['arm']=='T'and z['backend']=='native':
                k=cfg['tree10']
                if m=='extend':k=dict(k,look=dict(k['look'],samples=52))
                count.update(recount10.tree(z,k))
            if m=='pair':
                ref=main['runs']['fix']['result']
                assert z['tape']==ref['tape']
                for h,j in zip(z.get('log',[]),ref.get('log',[]),strict=True):
                    if 'cx'not in h[4]:continue
                    cx=h[4]['cx'];new=j[4]
                    assert all(h[4][t]==new[t]for t in ('grid','test','options','challenger','best','salt'))
                    challenge=h[4]['challenger']
                    score=1;pos=0
                    for k in range(3):
                        delta=abs(cx['pilot'][0][k]-cx['pilot'][challenge][k])
                        if delta>score:pos=k+1;score=delta
                    assert cx['rule']==pos
                    if pos:
                        assert all(0<=v<=34 for v in cx['picked'])
                        assert h[4]['n']==10
                        if not h[4]['clipped']:
                            assert len(cx['original'])==len(cx['alternative'])==34
                            for k,(left,right)in enumerate(cx['alternative']):
                                assert [left,right]==[h[4]['test'][i][k]for i in (0,1)]
                    else:assert not any(cx['picked'])
            rawdata[label,m]=(z,y['ns'],inverse['runs'][m])
    comp=table('ROOMS')
    for t in comp:
        if t['batch']!='review':continue
        m=t['method']
        ids=[r['id']for r in rows if t['cell']in ('all',r['cell'])]
        d={k:[rawdata[k,j]for j in (m,'T','P')]for k in ids}
        win=gain=fall=diff=pot=nfail=num=both=paid=0
        timings=[];ratios=[]
        for x,b,p in d.values():
            z,y=x[0],b[0]
            win+=z['won'];gain+=z['won']>y['won'];fall+=z['won']<y['won']
            diff+=z['settled']-y['settled'];pot+=z['drink']
            if z['won']and y['won']:both+=1;paid+=z['paid']-y['paid']
            timings.append((x[1]+x[2])*5e-10)
            ratios.extend([x[i]/p[i]for i in (1,2)])
            nfail+=max(ratios[-2:])>20;num+=sum(v>20 for v in ratios[-2:])
        n=len(ids)
        for key,ans in dict(n=n,wins=win,rescues=gain,losses=fall,gain=diff/n,drinks=pot,joint=both,
                 p95=sorted(timings)[math.ceil(.95*n)-1],maximum=max(timings),mean_s=mean(timings),worst_P=max(ratios),above20=nfail,
                 exceedances=num,vs_T=sum(u[1]+u[2]for u,_,_ in d.values())/sum(v[1]+v[2]for _,v,_ in d.values())).items():
            assert abs(float(t[key])-ans)<1e-7,(m,key)
        if both:assert abs(float(t['joint_paid'])-paid/both)<1e-7
        count['metric_rows']+=1
    assert count['fights']==420 and count['metric_rows']==90
    return count
def inventory_check():
    plan=get('plan.json')
    old=get('roles.json')
    assert old==rolebook()
    h=old['groups']['h']
    assert all(r['i']not in plan['displayed']and r['i']not in old['blocked']and h[r['id']]['prefix']==r['prefix']for r in plan['native'])
    dev={t['i']for g in ('e','t')for t in old['groups'][g].values()}
    assert not dev&{r['i']for r in plan['native']}
    assert len(plan['roots'])==38 and len(plan['compact'])==3
    for r in plan['compact']:
        a=get('compact/'+r['id']+'.gz')['result']
        b=historical('base/'+r['id']+'.gz')['result']
        assert a['arm']=='M'and all(a[k]==b[k]for k in ['won','settled','tape'])
    oldkey=None
    for r in table('CLOCKS'):
        k=r['key'];m=r['method']
        if k!=oldkey:
            oldkey=k
            vals={d:get(d+'/'+k+'.gz')['runs']for d in ('trial','inverse')}
        for d,n in [('trial','direct_ms'),('inverse','inverse_ms')]:
            assert abs(vals[d][m]['wall']/1.e6-float(r[n]))<1.e-7
    return dict(dev=len(dev),admitted=old['available'],marked=len(set(plan['displayed'])&{r['i']for r in h.values()}),
        passages=len(plan['roots']),entrances=len(plan['native']),protected=old['reserved'],m=len(plan['compact']))
def run():
    checks=combat()
    v=dict(at=now(),freeze=digest(OUT/'freeze.json'),fights=checks,partition=inventory_check(),source=code(),
        points=digest(OUT/'auditpoints.json'),payoff=digest(OUT/'auditpay.json'))
    info('audit',checks,save('audit.json',v))
if __name__=='__main__':run()
