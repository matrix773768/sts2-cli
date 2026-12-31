"""Export raw per-world, per-option scores and times for reuse in offline diagnostics."""
from bridge_read import *
import csv,gzip,io
from record_count import unroll
EXP=W/'paired'
def export(name,items):
    target=EXP/(name+'.csv.gz')
    if not target.exists():
        with gzip.open(target,'xt',encoding='utf8',newline='',compresslevel=4)as f:
            writer=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(items)
    with gzip.open(target,'rt',encoding='utf8',newline='')as f:
        for source,y in zip(items,csv.DictReader(f),strict=True):
            assert {k:str(v)if v is not None else ''for k,v in source.items()}==y
    return dict(file=target.relative_to(W).as_posix(),rows=len(items),size=target.stat().st_size,sha=digest(target))
def corr(x,y,within=True):
    if within:x=x-x.mean(0);y=y-y.mean(0)
    else:x=x-x.mean();y=y-y.mean()
    n=x.size-(x.shape[1]if within and x.ndim==2 else 1)
    a=(x*x).sum()/n;b=(y*y).sum()/n;c=(x*y).sum()/n
    d=((x-y)**2).sum()/n
    assert abs(a+b-2*c-d)<1e-7
    return dict(var_T=a,var_POR=b,cov=c,rho=c/(a*b)**.5 if a*b>1e-12 else '',var_difference=d,
        var_sum=a+b,slope=c/b if b>1e-12 else '',fit_var=a-c*c/b if b>1e-12 else a)
def meters(g,m):
    tag=g['j']
    raw=data(f'bridge2/{m}-{tag}.gz');extra=data(f'b_prof/{m}-{tag}.gz')
    q=extra['result'];p=point(q,g['at'])['resource'];fees,ticks=p.pop('meter')
    assert q['log']==raw['result']['log']and q['tape']==raw['result']['tape']
    assert raw['bin']==binary('g8')and extra['bin']==binary('g8_meter')
    assert raw['cfg']==extra['cfg']
    assert p['status']=='screen' and p['actual']==g['ix'][0]
    ts={(ix,k):(ns,steps)for stage,ix,k,ns,steps in ticks if stage==33}
    assert all(t[0]==33 for t in ticks)and len(ts)==len(g['ix'])*192
    price={a:(ns,w)for a,ns,w in fees}
    assert set(price)==set(g['ix'])
    return ts,fees,dict(wall=raw['result']['whole'],cpu=raw['result']['cpu']+raw['worker_cpu'],setup=sum(q[1]for q in fees),
                        draw=sum(t[3]for t in ticks),steps=sum(t[4]for t in ticks),build=sum(q[2]for q in fees))
def matched(n,methods):
    safe()
    EXP.mkdir(exist_ok=True)
    common0=confirm_plan()
    cases=data('recheck/same.gz')['cases']
    bundle=[];comparisons=[];timings=[];descs=[];pairs=[];options=[]
    by=collections.defaultdict(list)
    for j,g in enumerate(cases):
        guard()
        if j%5==0:print(j,now(),flush=True)
        t=[data(f"recheck/same/{g['name']}-{k}.gz")for k in range(n)]
        assert all(z['ticket']==common(TAG2,g,k)for k,z in enumerate(t))
        v=np.array([[r['settled']for r in z['runs']]for z in t],float)
        for k,z in enumerate(t):
            path=f"same/{g['name']}-{k}.gz"
            p=data('verified/'+path)
            assert p['source']=='frozen'and p['sha']==digest(OUT/('recheck/'+path))and p['settled']==v[k].tolist()
        actions=[dict(j=j,at=g['at'],donor=g['r']['i'],cell=g['r']['cell'],position=i,
            index=g['ix'][i],T=int(i==0),path=' '.join(map(str,word)))for i,word in enumerate(g['paths'])]
        options+=actions
        cheap={};times={};bills={};ledger=[]
        for m in methods:
            cheap[m],_,_=matrix(g,m)
            times[m],fees,meta=meters(g,m)
            bills[m]={i:(ns,c)for i,ns,c in fees}
            timings.append(dict(j=j,m=m,**meta))
        runms=[v['whole']for z in t for v in z['runs']]
        assert all(x>0 for x in runms)
        for i,r in enumerate(actions):
            ix=g['ix'][i]
            for k in range(192):
                u=dict(j=j,position=i,index=ix,column=k,ticket=common0['draws'][k])
                for m in methods:
                    ns,steps=times[m][ix,k]
                    u.update({m:int(cheap[m][k,i]),m+'_delta':int(cheap[m][k,i]-cheap[m][k,0]),m+'_ns':ns,m+'_steps':steps})
                if k<n:
                    b=t[k]['runs'][i]
                    u.update(T=b['settled'],T_delta=int(v[k,i]-v[k,0]),T_won=int(b['won']),T_ns=b['whole'],
                             T_paid=b['paid'],T_drink=b['drink'],T_actions=len(b['tape']))
                else:u.update(T='',T_delta='',T_won='',T_ns='',T_paid='',T_drink='',T_actions='')
                ledger.append(u)
            for m in methods:
                q=cheap[m][:n];u=v[:,i]-v[:,0];d=q[:,i]-q[:,0]
                survey,steps=bills[m][ix]
                time0=[times[m][ix,k][0]for k in range(n)]
                options_t=[z['runs'][i]['whole']for z in t]
                pairs.append(dict(j=j,i=i,index=ix,m=m,meanT=v[:,i].mean(),meanPOR=q[:,i].mean(),mean_dT=u.mean(),
                      mean_dPOR=d.mean(),P_minus_T=(d-u).mean(),T_ms=mean(options_t)/1e6,POR_ms=mean(time0)/1e6,
                      survey_ns=survey,survey_steps=steps,**corr(u,d)))
        for m,all0 in cheap.items():
            q=all0[:n]
            by[m].append((v,q))
        bundle.append(export(f'cross-{j:02}',ledger))
    for m,cases0 in by.items():
        for label in ['all','1Boss','2Boss','1Elite','2Elite','2Normal']:
            t=[p for p,g in zip(cases0,cases,strict=True)if label=='all'or g['r']['cell']==label]
            for which in ['level','gap']:
                f=(lambda u:u)if which=='level'else(lambda u:hp(u)[:,1:])
                a,b=[np.column_stack([f(v)for v in q])for q in zip(*t)]
                x=corr(a,b)
                delta=(a-b).mean(0)
                between=corr(a.mean(0),b.mean(0),False)
                comparisons.append(dict(m=m,label=label,scope=which,n=a.shape[1],columns=n,**x,
                    rho_across=between['rho'],mae=abs(delta).mean(),rms=np.mean(delta**2)**.5,
                    bias2=clean_square(a-b).mean(),meanT=a.mean(),meanPOR=b.mean(),sign=int((a.mean(0)*b.mean(0)<0).sum())))
    assert len(options)==401 and len(timings)==len(methods)*47
    for tag,rows0 in [('OPTIONS',options),('CORR',comparisons),('TIME',timings),('MANIFEST',bundle)]:
        save(DOC/f'MATCH-{tag}.csv',rows0)
    for m in methods:save(DOC/f'MATCH-{m.upper()}.csv',[v for v in pairs if v['m']==m])
    print([(v['m'],v['scope'],v['rho'],v['var_difference'])for v in comparisons if v['label']=='all'])
if __name__=='__main__':matched(int(sys.argv[1]),sys.argv[2:])
