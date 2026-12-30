"""Score hidden deeper prices, then compare independently scored decisions.
These price comparisons are not simulations of each controller's later moves."""
from sumss import *
def broad():
    table=[];channels=[];how=[]
    for series in ('e48','t48','h48','small32','smallH','mcE','mcH'):
        source=get(f'score/{series}.gz');rows=source['cases'];arms=source['arms']
        if series.startswith('mc'):
            tag='mcDev'if series=='mcE'else'mcH'
            finite={f.stem:read(f)['data']for f in (OUT/'grid'/tag).glob('*.gz')}
            branch={k:'finite'if v['finite']else'unlimited'for k,v in finite.items()}
            cats=['finite','unlimited']
        else:
            branch={v['key']:v['kind']for v in rows}
            cats=['both','closed','proxy']
        for scope in cats:
            selected=[r for r in rows if scope=='both'or branch[r['key']]==scope]
            part=[r for r in arms if scope=='both'or branch[r['key']]==scope]
            if not selected:continue
            if series.startswith('mc'):
                cohort=[k for k in finite if branch[k]==scope]
                total=len(cohort);missing=sum(bool(finite[k]['holes'])for k in cohort)
            else:
                total=len(list((OUT/'grid'/series).glob('*.gz')))
                missing=0
            channels.append(dict(series=series,scope=scope,total=total,pairs=len(part)//2,unresolved=missing,
                donors=len(set(t['donor']for t in part)),**brief(part,'n mass base fix reselect deeper switch change avgabs scatter term')))
            for (method,policy,k),case in groups(selected,'method select k'):
                if policy!='uniform'and method not in ('mean','fit','kernel','shuffle','grid'):continue
                if scope!='both'and k!=4:continue
                if k not in (1,2,4,8,16):continue
                if series in ('e48','t48')and k!=4:continue
                table.append(dict(series=series,scope=scope,method=method,policy=policy,k=k,n=len(case),
                  donors=len({v['donor']for v in case}),**brief(case,'probe physical assigned hidden sent better worse wrong mae abs'),
                  misses=sum(v['wrongPick']for v in case),**brief(case,'wrongPick regret gain public sim')))
    output('FORECAST',table);output('DECOMPOSE',channels)
    fits=[]
    for name in ['tm','hmfit']:
        for (method,k),v in groups(get('score/'+name+'-model.gz')['rows'],'method k'):
            fits.append(dict(series=name,k=k,method=method,n=len(v),**brief(v,'probes abs mae miss regret better worse')))
    output('RIDGE',fits)
    for t in channels:print(t['series'],t['scope'],t['pairs'],t['unresolved'],t['change'],t['mass'])
    for x in table:
        if x['series']in ('h48','smallH','mcH')and x['scope']not in ('proxy','closed') and x['k']==4 and x['policy']=='uniform'and x['method']in ['point','mean','fit','kernel','shuffle','draw']:
            print(x['series'],x['scope'],x['method'],x['misses'],x['abs'],x['regret'])
def sparse_tables():
    table=[];pairs=[];bridge=[];cases=[];rows_by={}
    for series in ('e12','h12'):
        v=get(f'score/{series}-sparse.gz')['rows']
        for (method,policy,k),z in groups(v,'method select width'):
            if method not in ('shallow','draw','grid','fit','mean','kernel','rotated')and (policy!='uniform'or k!=3):continue
            table.append(dict(series=series,policy=policy,k=k,method=method,n=len(z)//4,
                    donors=len(set(r['donor']for r in z)),**brief(z,'probes observed physical proxy repeated abs miss regret abs48 miss48 regret48 public ms')))
        if series=='h12':
            core=[q for q in v if q['width']==3 and q['select']=='uniform']
            for (k,),items in groups(core,'key'):
                rec=get('grid/h48/'+k+'.gz');p=get('price/hp/'+k+'.gz')
                actions=menu(p);z=price(p)
                a,b=[actions.index(t['path'])for t in rec['data']['arms']]
                assert a!=b and rec['r']==p['r']
                indexed={}
                for q in items:
                    indexed[q['method'],q['rotation']]=q
                    choose=b if q['estimate']>1e-8 else a
                    direct=b if q['base']>1e-8 else a
                    ref=b if q['full']>1e-8 else a
                    bridge.append(dict(key=k,donor=q['donor'],method=q['method'],rotation=q['rotation'],
                        v=z[choose]-z[direct],deep=z[ref]-z[direct],disagree=int(choose!=direct),
                        same=int(choose==ref),moved=int(ref!=direct),worth=abs(z[a]-z[b]),
                        maxgain=max(z[a],z[b])-z[direct],better=int(z[choose]>z[direct]),worse=int(z[choose]<z[direct])))
                for i in range(4):
                    for baseline,target in [('draw','fit'),('grid','fit'),('fit','cross'),('shape','fit'),('static8','fit'),
                          ('pooled','fit'),('rotated','kernel'),('mean','fit'),('fit','cap9'),('kernel','fit')]:
                        old=indexed[baseline,i];now=indexed[target,i]
                        pairs.append(dict(key=k,donor=now['donor'],old=baseline,new=target,
                            err=now['abs']-old['abs'],miss=now['miss']-old['miss'],loss=now['regret']-old['regret']))
                    q=indexed['fit',i];o=indexed['draw',i]
                    cases.append(dict(key=k,donor=q['donor'],rotation=i,action0=a,action1=b,price0=fmt(z[a]),price1=fmt(z[b]),
                        shallow=fmt(q['base']),goal=fmt(q['goal']),estimate=fmt(q['estimate']),draw=fmt(o['estimate']),
                        gain=fmt(o['regret']-q['regret']),closed=q['closed']))
        del v
    output('SPARSE',table)
    summary=[]
    for (a,b),rows in groups(pairs,'old new'):
        summary.append(dict(old=a,new=b,n=len(rows)//4,**interval(rows,'err'),**interval(rows,'miss'),**interval(rows,'loss')))
    output('SPARSE_PAIRED',summary)
    agg=[]
    for (name,),rows in groups(bridge,'method'):
        agg.append(dict(method=name,n=len(rows)//4,**interval(rows,'v'),**interval(rows,'deep'),
           **brief(rows,'disagree same moved worth maxgain better worse')))
    output('TRANSFER',agg)
    output('SPARSE_CASES',sorted(cases,key=lambda q:-abs(q['gain']))[:32])
    for t in table:
        if t['series']=='h12'and t['k']==3 and t['policy']=='uniform':print(t['method'],t['n'],t['abs'],t['miss'],t['regret'])
    print([x for x in agg if x['method']=='fit'])
def tactical():
    cert=[];local=[];full=[];examples=[]
    for name in ('small32','smallH'):
        z=get('score/'+name+'_cert.gz')
        for (k,),v in groups(z['totals'],'k'):
            cert.append(dict(series=name,k=k,laws=len(v),donors=len({q['donor']for q in v}),
                 **{t:fmt(sum(q[t]for q in v),6)for t in
                   'n lib sample hidden hard menu hit novel nonmenu preview rejected false calls edges oracle tests tries terminal'.split()}))
    for key in ('localE','localH'):
        z=get(f'score/{key}-witness.gz')
        for (cap,),v in groups(z['rows'],'cap'):
            local.append(dict(series=key,cap=cap,laws=len(v),donors=len(set(q['donor']for q in v)),
                  **{t:fmt(sum(q[t]for q in v),6)for t in
                    'count eligible safe kill prior hint new exists trigger direct reuse better worse exact calls calls_reuse source_calls legal_miss unsafe hidden dead'.split()}))
    for key in ('locTime','locHold'):
        z=get(f'score/{key}-order.gz')
        for (cap,m),v in groups(z['rows'],'cap mode'):
            direct=[x for x in z['rows']if x['cap']==cap and x['mode']==0]
            delta=[]
            for a,b in zip(direct,v,strict=True):
                assert (a['key'],a['j'])==(b['key'],b['j']) and abs(b['found']-a['found']-b['net'])<1.e-8
                delta.append(dict(donor=b['donor'],cost=(b['cost']-a['cost'])/1e6))
            tot=lambda k:sum(t[k]for t in v)
            full.append(dict(series=key,cap=cap,m=m,laws=len(v),donors=len({q['donor']for q in v}),
                mass=fmt(tot('target')),possible=fmt(tot('truth')),found=fmt(tot('found')),rate=fmt(tot('found')/tot('truth')),
                helped=fmt(tot('improve')),hurt=fmt(tot('loss')),**interval(v,'net'),edges=tot('edges'),
                ms=fmt(tot('cost')/1e6),ratio=fmt(tot('cost')/sum(t['cost']for t in direct)),**interval(delta,'cost')))
    output('CERT',cert);output('WITNESS',local);output('ROUTES',full)
    print(cert[3])
    print(local[6])
    for r in full:
        if r['series']=='locHold'and r['m']==1:print(r['cap'],r['rate'],r['helped'],r['hurt'],r['ratio'])
if __name__=='__main__':
    for cmd in sys.argv[1:]:dict(broad=broad,sparse=sparse_tables,local=tactical)[cmd]()
