"""Fresh, independent assignment and table recomputation from the raw-check pass."""
from trajectory import *
from statistics import median
import math
def same(a,b):
    if a=='' and b==None:return
    assert math.isclose(float(a),float(b),abs_tol=1e-9,rel_tol=1e-11),(a,b)
def csvread(name):
    with (L/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def probabilities(ns,cells):
    den=sum(ns)
    baseline=[v/den for v in ns]
    h=[n*c['h'] for n,c in zip(ns,cells)];w=sum(h)
    target=[q/5+4*e/(5*w) if w else q for q,e in zip(baseline,h)]
    return [baseline,target]
def main():
    safe(True);gc.disable()
    source=Z/'checks.json.gz';v=obj(source);units=v['units']
    proof={x['unit']:x for x in units}
    assert len(proof)==len(units) and v['events']==sig(decode(L/'events.json.gz'))
    battles=decode(L/'battles.json.gz')
    for item,y in zip(battles,units,strict=True):
        assert item['bundle']==y['packet'] and item['union']==y['post']
        for k,value in y.items():
            if k not in ('post','packet'):assert item.get(k)==value,k
    lock=read(Z/'lock.json');weights=read(Z/'two.json');cells=weights['cells']
    e=envs();pool=[x for x in e.values() if x['room']=='Boss']
    for boss in BOSSES:
        group=[r for r in pool if r['boss']==boss]
        cut=median(x['pre']['resource']['hp']/x['pre']['resource']['max'] for x in group)
        assert cut==lock['cuts'][boss] and all((x['ratio']>=cut)==x['side'] for x in group)
        cal=[x for x in units if x['stage']=='one' and x['arm']=='E' and x['enc']==boss and x['win']!=None]
        merge=min(sum(x['side']==k for x in cal) for k in (0,1))<32
        assert [x['side'] for x in cells if x['boss']==boss]==([-1] if merge else [0,1])
        for cell in [c for c in cells if c['boss']==boss]:
            sample=[x for x in cal if cell['side'] in (-1,x['side'])]
            y=sum(x['win'] for x in sample);m=len(sample)
            assert (m,y)==(cell['m'],cell['w'])
            same(cell['p'],(y+1)/(m+2));same(cell['h'],2*(y+1)*(m-y+1)/(m+2)**2)
            assert cell['population']==sum(cell['side'] in (-1,x['side']) for x in group)
    for key,row in zip(('R','T'),probabilities([c['population'] for c in cells],cells)):
        assert np.allclose(weights['original'][key],row,atol=1e-14,rtol=0)
    pairs=obj(L/'pairs.json.gz');assigned=load(weights['assignments'])
    assert assigned==obj(L/'assignments.json.gz') and len(pairs)==lock['pairs']
    by={(x['i'],x['env'],x['trial']):x for x in units if x['stage']=='two'}
    scheme=defaultdict(list);paid=set();values=[];lower=upper=0;chosen={};diffs={}
    assigned_sets=load(lock['two'])
    draw_keys=[v for a in assigned_sets for v in a['future']]
    assert len(draw_keys)==2*len(assigned_sets)==len(set(draw_keys))
    assert len({k%(2**32) for k in draw_keys})==len(draw_keys)
    assert len({a['search'] for a in assigned_sets})==len(assigned_sets)
    assert len(weights['cells'])==len(cells)
    assert weights['formal'] and weights['calibration']==pin(Z/'one/verified.json')
    assert weights['lock']==pin(Z/'lock.json') and weights['assignments']==pin(Z/'assignments.json.gz')
    assert sorted(Counter(x['status'] for x in units).items())==sorted(read(Z/'tables.json')['counts'].items())
    block1={x['env'] for x in units if x['stage']=='one'}|set(base()['B'])
    assert not block1.intersection(base()['future'])
    assert set(base()['future'])=={u for p in assigned_sets for u in p['pool']}
    for i,(a,p,request) in enumerate(zip(assigned,pairs,assigned_sets,strict=True)):
        assert a['i']==p['i']==request['i']==i
        assert p['group']==a['group']==groups()[268+i]['group']
        candidates=base()['future'][i::lock['pairs']]
        assert set(request['pool'])==set(candidates)
        rows=[[u for u in candidates if e[u]['boss']==c['boss'] and c['side'] in (-1,e[u]['side'])] for c in cells]
        n=[len(g) for g in rows];assert n==a['n']
        u=int(digest('layer',i)[:13],16)/2**52;assert u==a['uniform']
        success={};possible={}
        for k,prob in zip(('R','T'),probabilities(n,cells),strict=True):
            assert np.allclose(a[k]['prob'],prob,atol=1e-14,rtol=0)
            layer=next(j for j in range(len(prob)) if sum(prob[:j+1])>u)
            uid=min(rows[layer],key=lambda x:digest('inside',i,x))
            assert chosen.setdefault(uid,i)==i and uid==a[k]['env']==p[k]['env'] and a[k]['cell']==layer
            trials=[by[i,uid,j] for j in (0,1)];s=p[k]
            assert all(t['group']==p['group'] and t['h']==s['h'] for t in trials)
            assert s['units']==[t['unit'] for t in trials];paid.update(s['units'])
            scheme[k].extend(trials)
            known=[t for t in trials if t['win']!=None];wins=sum(t['win'] for t in known)
            kind='unknown' if len(known)<2 else ('mixed' if wins==1 else 'WW' if wins else 'LL')
            success[k]=int(kind=='mixed' and min(t['C'] for t in known)>0)
            possible[k]=int(bool(success[k]) or kind=='unknown' and all(t['C'] for t in known))
            assert (kind,success[k],possible[k])==(s['kind'],s['hit'],s['possible'])
            same(s['cpu'],sum(t['paid'] for t in trials))
            if len(known)==2:assert s['hand_same']==(known[0]['hand']==known[1]['hand'])
        assert p['same']==(a['R']['env']==a['T']['env'])
        if p['same']:assert p['R']==p['T']
        else:lower+=success['T']-possible['R'];upper+=possible['T']-success['R']
        values.append(success['T']-success['R']);diffs[i]=values[-1]
    assert len(paid)==len(by) and len(paid)==weights['count']
    ov=read(L/'overlap.json');used=set();distinct=[]
    for i in sorted(range(len(pairs)),key=lambda x:digest('subset',pairs[x]['group'])):
        donors=groups()[268+i]['donors']
        if used.isdisjoint(donors):used.update(donors);distinct.append(i)
    assert distinct==ov['subset']
    earlier={d for y in groups()[12:12+lock['n']] for d in y['donors']}
    cleared=[i for i in range(len(pairs)) if earlier.isdisjoint(groups()[268+i]['donors'])]
    assert set(cleared)==set(ov['isolated'])
    assert len(chosen)==ov['env_distinct']
    for row in csvread('schemes'):
        arm=row['arm'];physical=scheme[arm];n=len(pairs)
        strict_hits=sum(p[arm]['hit'] for p in pairs)
        cost=sum(z['paid'] for z in physical)
        for k,num in dict(n=n,hit=strict_hits,per1000=1000*strict_hits/n,cpu=cost,hit_hr=3600*strict_hits/cost,
            winner=len({t['h'] for t in physical if t['win']}),wins=sum(t['win']==1 for t in physical),
            winC1000=500*sum(t['win']==1 and t['C']>0 for t in physical)/n,
            **{x:sum(p[arm]['kind']==x for p in pairs) for x in ('LL','WW','unknown','mixed')}).items():same(row[k],num)
    for r in csvread('primary'):
        if r['sample']=='all':indices=range(len(values))
        elif r['sample']=='menu_disjoint':indices=distinct
        elif r['sample']=='no_calibration_menu':indices=ov['isolated']
        elif r['sample']=='known':indices=[p['i'] for p in pairs if all(p[k]['full']==2 for k in ('R','T'))]
        else:indices=[p['i'] for p in pairs if not p['same']]
        array=np.array([values[i] for i in indices]);n=len(array);same(r['n'],n)
        if not n:continue
        if r['sample']=='all':
            same(r['worst'],1000*lower/n);same(r['best'],1000*upper/n)
        g=np.random.default_rng(lock['bootstrap_seed'])
        draws=np.concatenate([array[g.integers(n,size=(100,n))].sum(1) for _ in range(100)])
        left,right=np.percentile(draws,[2.5,97.5])*1000/n
        for k,m in dict(T_only=(array==1).sum(),R_only=(array==-1).sum(),delta=array.mean()*1000,ci_low=left,ci_high=right).items():same(r[k],m)
    events=decode(L/'events.json.gz');hits=defaultdict(set);seen=set()
    for ev in events:
        if ev['state']=='strict':
            for tag in (ev['tag'],'union'):
                hits[ev['unit'],tag].update(ev['post']);seen.add((ev['unit'],tag))
    outcomes=csvread('outcomes');mechs=csvread('mechanisms')
    for row in outcomes:
        stage,arm,*boss=row['panel'].split('_',2)
        selected=scheme[arm] if stage=='two' else [x for x in units if x['stage']==stage and x['arm']==arm]
        if boss:selected=[x for x in selected if x['enc']==boss[0]]
        good=[x for x in selected if x['win']!=None]
        for key,value in dict(issued=len(selected),full=len(good),win=sum(x['win'] for x in good),C=sum(x['C'] for x in good),
            hp_sum=sum(x['hp'] for x in good),zero_C=sum(not x['C'] for x in good),win_C=sum(x['win']*x['C'] for x in good),
            cpu=sum(x['paid'] for x in selected),native=sum(x['native_cpu'] for x in selected)).items():same(row[key],value)
        for m in [r for r in mechs if r['panel']==row['panel']]:
            tag=m['tag'];cases=[x for x in good if hits[x['unit'],tag]]
            for k,num in dict(hit=len(cases),strict=sum((x['unit'],tag) in seen for x in good),unique=len({x['h'] for x in cases}),
                Cs=sum(len(hits[x['unit'],tag]) for x in good),win_hit=sum(x['win'] for x in cases)).items():same(m[k],num)
    slam=load(read(L/'slam.json')['data'])
    for row in slam:assert row['unit'] in proof and row['action_events'][row['at'][1]].startswith('slam 0 0 ')
    audit=dict(n=len(units),verified=True,independent=pin(source),tables=pin(Z/'tables.json'),counts=v['counts'],issues=v['issues'],
        pairs=len(values),calibration=len(cells),outcomes=len(outcomes),mechanisms=len(mechs),zero_slam=len(slam),transactions=len(paid),
        hits_only_T=values.count(1),hits_only_R=values.count(-1),bootstrap=10000,
        native=sum(x['native_cpu'] for x in units),paid=sum(x['paid'] for x in units),
        cpu={k:sum(x['paid'] for x in units if x['stage']==k) for k in STAGES})
    emit('review.json',audit);print(audit,flush=True)
if __name__=='__main__':main()
