"""Replay-only ordinary fight checks. Never mix later decisions with the opening benchmark."""
from local10 import *
def run():
    focused='focused' in sys.argv
    folder='later_first' if focused else 'later'
    out='FOCUS' if focused else 'LATE'
    from review10 import verify_dag
    plan=[]
    for i,r in enumerate(load('trial/lock.json')['sample'][1:],1):
        if r['room']!='Normal':continue
        quotes=load(f'trial/{i}.gz')['results']['C']['quotes']
        ids=[j for j,x in enumerate(quotes)if j>0 and x['signals'] and len(x['pool'])>=3]
        plan.extend([dict(i=i,rank=r['rank'],donor=r['donor'],stage=j,room=r['room'])for j in ids[-2:]])
    store(folder+'/plan.json',plan)
    rows=[];errors=[];options=[]
    with engine()as h:
        for item in plan:
            i=item['i'];k=item['rank'];j=item['stage']
            old=load(f'trial/{i}.gz')['results']['C']['quotes'][j]
            t=load('observed/'+k+'/C-'+str(j)+'.gz')
            g=SimpleNamespace(code=t['code']);s=t['state']
            assert s[124]==0
            z={a:query(h,g,s,METHODS[a])for a in 'BC'}
            assert check(old)==check(z['C'])
            paths=menu(z['C'])[:old['initial']]if focused else menu(z['B'],z['C'])
            dest=f'{folder}/{k}-{j}.gz'
            if not (OUT/dest).exists():
                data=solve(h,'exact',g,s,[80000 if focused else 24000,3,2,len(paths),*sum(paths,[])])
                records=dag(data)if data[-1][0]=='N'else []
                store(dest,dict(records=records,graph=data,paths=paths))
            data=load(dest);n,nodes=verify_dag(data)
            last=data['graph'][-1];meta=dict(**item,menu=len(paths),closed=n,status=last[0],code=last[1][0],calls=last[1][1],nodes=nodes)
            if n:
                q=formula(data)
                for a in 'BC':
                    if z[a]['pool'][z[a]['winner']][:2] not in paths:continue
                    pick=paths.index(z[a]['pool'][z[a]['winner']][:2])
                    meta[a]=rnd(q['Q2'][pick])
                    meta[a+'_path']=word(paths[pick])
                for a in 'Q0 Q1 Q2 E0 E1 E2'.split():
                    meta[a]=rnd(min(q[a]))
                for ref,methods in [('Q0',['E0','X1','X2']),('Q2',['E0','E1','E2'])]:
                    for a,before in zip(methods,['E0',*methods[:-1]]):
                        errors.append(unit(item,paths,q,ref,a,before,'later'))
                for a,p in enumerate(paths):
                    options.append(dict(**item,path=word(p),**{m:rnd(v[a])for m,v in q.items()}))
            rows.append(meta);print(k,j,len(paths),last)
    print(table('FOCUS.csv' if focused else 'LATER.csv',rows))
    if errors:
        print(table(out+'-PRICE.csv',list(metric(errors))))
        print(table(out+'-POOL.csv',options))
