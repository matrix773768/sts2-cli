"""Single independent physical stream. Rebind menus and recompute proposals cold."""
from ctx5 import *
from cold4 import show_root
from pairs5m import verify,K1
from native5m import Port
import valid3
show=trial4.show
def cold():
    z=verify();p=Probe('g3');u=Port();plans=dict(K1=K1(),C1=chain4.Chain('C1'))
    rows=[];roots=[];trace=Counter()
    try:
        for r in read(Z5/'dev.gz')+read(Z5/'new.gz')+read(Z5/'forks.gz'):
            n=r['name'];paths=r.get('paths',[])
            for d in ['pilot','screen','study']:
                for file in sorted((Z5/d).glob(f'{n}-*.gz')):
                    a=read(file)['p']['path']
                    if a not in paths:paths.append(a)
            assert paths
            rep=show_root(p,u.large,r,paths);roots.append(dict(name=n,candidates=rep))
            trace.update(roots=1,fragments=len(rep),steps=sum(len(t['steps'])for t in rep))
        put5('moves.gz',roots)
        for label,row in read(Z5/'native.gz').items():
            fresh=valid3.witness(p,u,row['inp'],row['path'])
            assert all(raw(v)==raw(row[k])for k,v in fresh.items()),label
            trace.update(units=1,unit_edges=row['counts']['edges'],unit_steps=row['counts']['steps'])
        for j,pt in enumerate(z['plan']):
            y=read(Z5/f'pairs/{j}.gz')
            assert y['pt']==pt and y['inp']==req(pt['s'],pt['i'],pt['cell'])
            item=dict(j=j,**pt);out={};sig=set()
            for a,v in y['runs'].items():
                ok=reader3.check_x(p,u,y['inp'],v,z['cfg']);sig.add(ok['init'])
                calls=v['row']['parts'];retries=engaged=ns=0
                for part in calls:
                    [q]=part['tries']
                    x=plans[a].plan(part['root'],v['row']['mask'],2,part['hp'],2000000,2,True)
                    assert x['path']==q['path']and abs(x['v']-q['v'])<1e-10
                    assert 14 not in q['path']or part['hp']>3
                    ns+=q['ns'];retries+=bool(q['fallback']);engaged+=bool(q['trigger']and q['extra_nodes'])
                trace.update(battles=1,quotes=len(calls),edges=ok['steps'],fallback=retries,support=ok['artifacts']['successors'])
                item.update({a:ok['loss'],a+'_cpu_ns':ok['cpu'],a+'_quote_ns':ns,a+'_steps':ok['steps'],
                    a+'_dead':ok['dead'],a+'_quotes':len(calls),a+'_retries':retries,a+'_blood':ok['artifacts']['self_loss']})
                if a=='K1':item['K1_active']=engaged
                out[a]=ok
            assert len(sig)==1
            item['init']=sig.pop()
            item['saving']=item['C1']-item['K1']if not(item['C1_dead']or item['K1_dead'])else ''
            def paths(a):return {q['at']:show(q['tries'][0]['path'])for q in y['runs'][a]['row']['parts']}
            l,r=paths('C1'),paths('K1');idx=next((k for k in l if l[k]!=r.get(k)),None)
            item.update(first=idx if idx is not None else '',C1_path=l.get(idx,''),K1_path=r.get(idx,''),status='FULL')
            print(j,item['saving'],idx,item['C1_path'],item['K1_path'])
            rows.append(item);put5(f'cold/{j}.gz',out)
    finally:
        p.close();u.close()
        for v in plans.values():v.close()
    print(trace);put5('physical.json',trace)
    table(D5/'PAIRS.csv',rows)
if __name__=='__main__':cold()
