"""Recalculate every pre-specified conjunct directly from cold unit rows.
Intervals for HP, net survival and potion use independently resampled as whole donors."""
from nbase import *
from ncp import csvtext
import csv,numpy as np
def calculate(recs,arms):
    n=len(recs)
    names=sorted({r['W']['master']for r in recs.values()});ix={u:i for i,u in enumerate(names)}
    rooms=sorted({v['W']['cell']for v in recs.values()})
    assert len(rooms)==8 and n==8192
    data=np.zeros((len(names),len(rooms),1+3*len(arms)))
    for stack in recs.values():
        w=stack['W'];j=ix[w['master']];c=rooms.index(w['cell']);data[j,c,0]+=1
        for a,s in enumerate(arms):
            y=stack[s]
            assert y['full']and w['full']and all(y[k]==w[k]for k in ('master','entry','seed','j','cell','source_steps'))
            data[j,c,1+3*a:4+3*a]+=[y['end']-w['end'],y['win']-w['win'],w['drink']-y['drink']]
    seeds=np.random.default_rng(241225+n);draws=[]
    # A separate reconstruction. Sum sampled per-cluster totals before computing cell means.
    for pos in range(0,4096,16):
        ids=seeds.integers(len(ix),size=(16,len(ix)))
        samples=np.asarray([data[g].sum(0)for g in ids])
        assert samples[:,:,0].min()>0
        draws.extend((samples[:,:,1:]/samples[:,:,:1]).mean(1))
    bounds=np.quantile(draws,[.025,.975],axis=0)
    raw=data.sum(0)
    point=raw[:,1:]/raw[:,:1]
    return {k:(point.mean(0)[3*i:3*i+3],bounds[:,3*i:3*i+3],point[rooms.index('2.Boss'),3*i])for i,k in enumerate(arms)}
def verify():
    lock=read(D/'FINAL-LOCK.json')
    assert fh(D/'FINAL-LOCK.json')==fh(T/'root-freeze.json')and fh(D/'DECISION.md')==lock['decision']
    fits=T/'fixed/f5'
    approved=read(fits/'verified.json')
    assert approved['results']==fh(fits/'matrix.gz')and approved['grade']=='FULL'
    rows=defaultdict(dict);timing=Counter()
    for y in read(fits/'matrix.gz'):
        assert y['arm']not in rows[y['rank']]
        rows[y['rank']][y['arm']]=y
        timing[y['arm']]+=y['cost']
    names=lock['args'][6].split(',')
    assert all(set(r)==set(names)for r in rows.values())
    fees=read(fits/'paired/main.json')
    controls=calculate(rows,names)
    sheet=list(csv.DictReader((D/'CRITERIA.csv').open(encoding='utf-8-sig')))
    assert len(sheet)==len(names)
    crit=lock['practical'];a=T/'roots/late';b=T/'roots/latelink'
    roots=read(a/'main/roots.gz')
    assert fh(a/'main/roots.gz')==read(a/'main/second.gz')['rows']
    front=defaultdict(Counter)
    for name,th,t in read(b/'main/front.json'):front[name].update(t)
    x=read(T/'curves/latelink/index.json')
    assert x['files']['front']==fh(T/'curves/latelink/front.csv')
    checks=[];total=0.
    for line in sheet:
        s=line['arm'];p,ci,boss=controls[s]
        if s not in('P','W'):
            e=fees['scores']['W-'+s]
            assert not e['missing']and not e['point_only']
            bench=e['summary'];assert bench['draws']==4096
            for j,k in enumerate(('hp','rescued_net','saved_potions')):
                assert abs(p[j]-bench['main'][k])<1e-10
                assert np.allclose(ci[:,j],bench['intervals']['main'][k],atol=1e-10,rtol=0)
        run=roots[s];assert len(run)==7680
        values=Counter()
        for r in run:
            for k in ('cost','invalid','found','target','hit','had','lost','exclusive','w_win','lose_win','worse_win','near_any','has_c','bare','bare_keep'):values[k]+=r[k]
        assert not values['invalid']
        assert values['cost']>=total;total=values['cost']
        assert abs(total/len(run)/1e6-float(line['strategy_ms']))<1e-6
        assert abs(timing[s]/timing['P']-float(line['paired_vs_P']))<1e-7
        assert abs(timing[s]/timing['W']-float(line['paired_vs_W']))<1e-7
        assert np.allclose(ci[0],[float(line[k])for k in ('hp_lower','net_win_lower','saved_lower')],rtol=0,atol=1e-8)
        assert abs(boss-float(line['boss2']))<1e-7
        passed=values['found']/values['exclusive']>=crit['min_exclusive'] and values['lost']/values['had']<=crit['max_lost']
        passed=passed and values['near_any']/values['has_c']>=crit['min_near'] and not(values['lose_win']or values['worse_win'])
        passed=bool(passed and values['bare_keep']/values['bare']>=crit['min_reveal'] and
          front[s]['no_worse']/front[s]['groups']>=crit['min_match_front'] and ci[0,0]>=crit['min_hp_lo']and
          ci[0,1]>=crit['min_net_win_lo']and ci[0,2]>=crit['min_item_lo']and boss>=crit['min_final_boss_point'])
        strict=values['target']==values['hit']
        assert int(strict)==int(line['pass_strict']) and int(passed)==int(line['pass_practical'])
        checks.append(dict(arm=s,delta=p.tolist(),ci=ci.tolist(),boss=float(boss),practical=passed,strict=strict))
    stamp=put(D/'INDEPENDENT-DECISION.json',dict(comparisons=checks,source=fh(fits/'matrix.gz'),main=fh(D/'CRITERIA.csv'),
        register=fh(D/'FINAL-LOCK.json'),reader=fh(Path(__file__)),reps=4096,templates=len(rows)))
    print(stamp,[(u['arm'],u['practical'],u['strict'])for u in checks])
if __name__=='__main__':verify()
