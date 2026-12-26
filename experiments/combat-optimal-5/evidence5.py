"""Read independently checked rational endpoints, not rounded estimates."""
from support5 import *
from fractions import Fraction as F
REAL_TAGS={'real','finite-penalty-128','transfer'}
def norm(path):
    q=read(path);reached='solve'in q
    if reached:
        k=q['key'];t=q['t'];x=q['solve'];src=q['meta']
        lower=q.get('low',{});signature=q.get('signature');wit=q.get('file')
    else:
        k=str(q['rank']);t=q['depth'];x=q['primary'];src=q['rules']
        lower=q.get('low',{});signature=q.get('witness');wit='upper.txt'
        independent=J/'ceilings/r1'/q['tag']/(path.parent.name+'.json')
        if independent.exists():
            other=read(independent)
            assert other['original']==hashfile(path)
            if other['other'].get('value')is not None:
                assert other['other']['value']==x['lo']
                if 'value'not in lower:lower=other['other']
    low=lower.get('value');high=q.get('high',{}).get('value')
    if high is not None:
        assert x['up']==high and q['high']['states']==x['proof']
        assert signature and (path.parent/wit).is_file()
    if low is not None:assert x['lo']==low
    assert high is None or low is None or F(low)<=F(high)
    return dict(key=str(k),depth=t,open=q['opening'],source=path.relative_to(J).as_posix(),version=q['ver'],rules=src,
        root=q['public'],status=q['status'],lo=low if low is not None else '',up=high if high is not None else '',
        nodes=x.get('nodes',''),edges=x.get('edges',''),memo=x.get('memo',''),witness_states=q.get('high',{}).get('states',''),
        solve_ms=q['cpu']/1e6,wall_ms=q['wall']/1e6,peak=q['peak'],floor_ms=lower.get('cpu',0)/1e6,
        witness_ms=q.get('high',{}).get('cpu',0)/1e6,signature=signature or '')
def combine(arr):
    lo=[(F(z['lo']),z)for z in arr if z['lo']!='']
    hi=[(F(z['up']),z)for z in arr if z['up']!='']
    low,v=max(lo,key=lambda x:x[0])if lo else (None,{})
    high,w=min(hi,key=lambda x:x[0])if hi else (None,{})
    assert low is None or high is None or low<=high
    state=('equal'if high==low else 'interval'if low is not None else 'feasible')if high is not None else 'lower'if low is not None else 'unknown'
    return dict(proof=state,lower=str(low)if low is not None else '',upper=str(high)if high is not None else '',
        lower_value=float(low)if low is not None else '',upper_value=float(high)if high is not None else '',
        lo_source=v.get('source',''),hi_source=w.get('source',''),max_complete=max([z['depth']for z in arr if z['lo']!=''or z['up']!='']or [0]),
        tiers=len(arr),work=sum(z['solve_ms']+z['floor_ms']+z['witness_ms']for z in arr),maxnodes=max([z['nodes']for z in arr if z['nodes']!='']or [0]),
        maxmemo=max([z['memo']for z in arr if z['memo']!='']or [0]))
def real_table():
    layers=defaultdict(list)
    for path in (J/'cert').glob('c*/*/checked.json'):
        r=norm(path);layers[int(r['key'])].append(r)
    for tag in ['deeper','opened','started','belt','crowded','forked','powers','finite','ec0','ec1','advance']:
        for path in (J/f'reach/{tag}').glob('*/*/result.json'):
            q=read(path);assert q['source']in REAL_TAGS
            r=norm(path);layers[int(r['key'])].append(r)
    assert len(layers)==57
    for k,v in layers.items():
        assert all(q['root']==sha(raw(real(k)))and not q['open']for q in v),k
    return layers
def print_real():
    d=real_table();z={k:combine(v)for k,v in d.items()}
    print(Counter(v['proof']for v in z.values()))
    for k in sorted(z):
        v=z[k]
        if v['proof']!='equal':print(k,v['proof'],v['max_complete'],round(v['lower_value']or 0,3),round(v['upper_value']or 0,3),v['maxnodes']//1000,v['maxmemo']//1000)
def subsets():
    done=[];series=defaultdict(list)
    plan=read(J/'subsets/q1/plan.json')
    for row in plan['jobs']:
        k=row['k'];lv=row['level'];base=J/f'subsets/q1/{k}/{lv}'
        assert (base/'end.json').exists()
        for d in sorted(base.glob('*/checked.json')):
            old=read(d);x=old['result']
            if d.with_name('supplement.json').exists():
                s=read(d.with_name('supplement.json'));assert s['original']==hashfile(d);v=s
            else:v=old
            assert v['task']==row
            q=dict(rank=k,level=lv,depth=v['depth'],path=d.parent.relative_to(J).as_posix(),actions='/'.join(row['names']),
                potion=int(bool(row['action_set']['pot'])),status=old['status'],updated=v['status'],cpu_ms=v['cpu']/1e6,
                nodes=x.get('nodes',''),memo=x.get('memo',''),upper='',proof='',policy_states='',concrete_states='',cold_loss='',cold_dead='')
            if v['status']=='complete':
                u=read(d.with_name('lifted.json'));a,b=u['proofs'][0],u['proofs'][-1]
                if len(u['proofs'])==1:
                    from subset5 import Quotient
                    g=Quotient(real(k),row['action_set'])
                    assert g.labels==list(range(len(g.labels))) and not g.o.count[27]
                assert v['witness']==u['witness']and a['value']==v['check']['value']==x['up']
                concrete=d.with_name('concrete.json')
                if concrete.exists():
                    c=read(concrete);assert c['witness']==v['witness']
                    if 'value'in c:b=c
                if 'value'in b:assert b['value']==x['up']
                q.update(upper=x['up'],proof='physical'if 'value'in b else 'projection',policy_states=a['states'],
                    concrete_states=b.get('states',''),cold_loss=u['cold']['loss'],cold_dead=u['cold']['dead'])
                series[k].append(q)
            done.append(q)
    print(len(done),len(series),Counter(r['proof']for r in done),now())
    return done,series
if __name__=='__main__':print_real();subsets()
