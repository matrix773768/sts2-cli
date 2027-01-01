"""Reconstruct relative hazards and the allocation from the recorded candidate evidence.
No selector, price oracle, network, real RNG or controller code is imported."""
from statistics import fmean
from math import sqrt,ulp
def allocation(cfg,r,mat,stats):
    net,complete=mat[:2];active=[k for k,t in enumerate(r['prior'])if t is not None]
    records=r['steps'][1];indices=records['job']['indices']
    grid={i:[u['score']for u in col]for i,col in zip(indices,records['evidence'],strict=True)if i in active}
    assert indices==[i for i,t in enumerate(net)if t is not None]
    m=cfg['margin'];h=r['base'];priority={};s=r['windows']
    rejected=r.get('interrupted',[])
    if cfg.get('forecast_guard'):
        assert all(v[0][3]<1000000 for v in s.values())
        if rejected:
            assert not s and cfg['focus']=='full'
            assert all(i in active and hp>=1000000 and r['steps'][0]['evidence'][i][0]['hp']is None
                       for i,hp in rejected)
            stats['interruptedPhase']+=1
    else:assert not rejected
    assert cfg['focus']not in ('uniform','gap')or not s
    assert not s or str(h)in s
    for i in active:
        if i==h:continue
        excess=r['prior'][i]-r['prior'][h]+m*((i==0)-(h==0))
        d=net[i]-net[h]
        delta=[x-y for x,y in zip(grid[i],grid[h],strict=True)]
        center=fmean(delta)
        se=sqrt(sum((t-center)**2 for t in delta)/len(delta)/(len(delta)-1))
        target=(1+se+.22*min(20,abs(d-center)))/(1+max(0.,-excess))
        expected=[excess,d,center,se,target]
        uncertainty=0.
        if str(i)in s:
            def heads(k):return r['steps'][0]['evidence'][k][0]['c_hp']
            a,b=s[str(i)][1],s[str(h)][1]
            result=heads(i)-heads(h)+b['loss']-a['loss']
            offset=abs(a['extend']-b['extend'])+2*abs(a['avoid']-b['avoid'])
            expected[4]+=(offset+.38*min(12,max(0.,result))+.15*min(8,abs(d-result)))/(1+.45*abs(excess))
            expected.append(result)
            # Old diagnostic only. JSON roundtrip of 0.13 * 999999999 can cost
            # one last bit in each input. Never apply this to the HP score or choice.
            if max(a['loss'],b['loss'])>=1.e6:
                assert not cfg.get('forecast_guard')
                uncertainty=4*(ulp(a['loss'])+ulp(b['loss']))
                stats['historicalSentinel']+=1
        observed=r['priority'][str(i)]
        for k,(u,v)in enumerate(zip(expected,observed,strict=True)):
            assert abs(u-v)<1.e-8+(uncertainty if k>=4 else 0.)
            if abs(u-v)>=1.e-8:stats['historicalRoundoff']+=1
        priority[i]=observed
    assert len(priority)==len(r['priority'])
    mode=cfg['focus']
    if mode=='uniform':chosen=active
    elif mode=='blind':
        rest=active[1:]
        j=(r['steps'][0]['job']['keys'][0][0]-cfg['key'])//100003
        shift=(j+len(rest)//2)%len(rest)
        chosen=[0]+(rest[shift:]+rest[:shift])[:2]
    else:
        assert mode in ('gap','full')
        choices=[h,0]+sorted(priority,key=lambda i:-priority[i][4])
        chosen=list(dict.fromkeys(choices))[:3]
    assert chosen==r['focus']
    gate=cfg['gate']
    assert gate in (0,1,2,3)
    use=not gate or h!=0 or r['initial']!=h
    if not use and gate==2:use=any(t[3]>.5 and t[4]>1 or t[1]>1 for t in priority.values())
    if not use and gate==1:
        if max(complete[i]for i in active)<=0:
            use=max(net[i]for i in active)>=0
        else:use=max(y[4]for y in priority.values())>.55 and max(max(y[3],abs(y[1]-y[2]))for y in priority.values())>.25
    assert bool(len(mat)>2)==bool(cfg['units']and use)
    if len(mat)>2:
        target=cfg['units']*len(active)/len(chosen)
        kind=cfg['query'];last=r['steps'][2]['job']
        if kind=='G':
            p=cfg['blend']
            want={'more':[(0,0,17)],'dual':[(0,14,12)],'deep':[(3,0,8)]}.get(p,[(0,0 if p=='same'else 14,6),(3,0,4)])
            for item,(depth,policy,amt)in zip(r['steps'][2:],want,strict=True):
                job=item['job']
                assert job['depth']==depth and job['policy']==policy and len(job['keys'])==max(1,min(180,round(amt*target)))
        if kind=='KD':
            assert last['policy']==cfg['style']and last['depth']==1
            assert len(last['keys'])==max(1,round(target))
        if kind=='DD':
            assert last['policy']==0 and last['depth']==2 and len(last['keys'])==max(1,round(target))
        if kind=='RR':
            assert last['policy']==last['depth']==0 and len(last['keys'])==min(192,max(1,round(4*target)))
        stats['finalists']+=len(chosen)
        stats['eligible']+=len(active)
    stats['prioritySets']+=1
