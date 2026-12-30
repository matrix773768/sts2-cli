"""Independent reconstruction of estimands from sealed per-condition receipts."""
from resourceenv import *
import math,csv,random
from collections import defaultdict
from statistics import mean
def records(k):
    with (DOC/(k+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def check(a,b):
    assert math.isclose(float(a),float(b),abs_tol=1e-8),(a,b)
def eff(v):return int(v['settled'])+46*int(v['won'])
def stat(z,keys,order=None):
    # Root aggregates sort donor indices. Whole-fight bootstrap enumerates
    # the frozen enrollment order, important for a finite random sequence.
    x=[keys[i]for i in (sorted(keys)if order is None else order)]
    assert len(x)==z['n']
    check(sum(x)/len(x),z['avg'])
    assert sum(q>0 for q in x)==z['win'] and sum(q==0 for q in x)==z['tie']and sum(q<0 for q in x)==z['loss']
    drop=[sum(x[:i]+x[i+1:])/(len(x)-1)for i in range(len(x))]
    check(min(drop),z['min_drop']);check(max(drop),z['max_drop'])
    gen=random.Random(342731)
    sample=sorted(sum(x[int(len(x)*gen.random())]for i in x)/len(x)for _ in range(8192))
    check(sample[204],z['low']);check(sample[7987],z['high'])
def roots(f):
    doc=records('ROOTS');q=records('COLUMNS')
    assert len(doc)==len({x['id']for x in doc})==30
    assert len(q)==240==len({(x['id'],x['col'])for x in q})
    tab=get('roots.json')
    a={r['id']:r for r in doc};b={(t['id'],int(t['col'])):t for t in q}
    deltas=defaultdict(dict);n=Counter()
    for r in f['rows']:
        i=r['id'];row=a[i];d=get(f'registered/{i}.gz')
        g=d['head']['resource']
        assert row['selected']==('11'if g['confirm']['ok']else'00')
        totals=Counter()
        for col in range(8):
            t=b[(i,col)];z=get(f'score/{i}-{col}.gz')
            assert z['actual']==row['selected']==t['selected']
            values={k:ea['result']for k,ea in z['runs'].items()}
            values['policy']=values[z['actual']]
            for k,v in values.items():
                check(v['whole']/1e6,t['ms_'+k])
                for key,name in [('won','win'),('drink','pot'),('paid','paid'),('settled','hp')]:
                    check(v[key],t[name+'_'+k])
                check(eff(v),t['U_'+k])
                totals[k]+=eff(v)
            n['new_wins']+=values['policy']['won']and not values['00']['won']
            n['lost_wins']+=values['00']['won']and not values['policy']['won']
            n['changed']+=values['00']['tape']!=values['policy']['tape']
            n['same_policy']+=int(d['actual']=='00')
        x,y,z,w=[totals[k]/8 for k in ['00','01','10','11']]
        v=totals['policy']/8
        metrics=dict(early=z-x,late=y-x,G=w-x,extra=w-z,over_late=w-y,I=(w-y)-(z-x),
             policy=v-x,vsX=v-totals['X']/8,vs24=v-totals['x24']/8,joint_single=w-totals[d['single']]/8)
        assert (w>x>max(y,z))==bool(int(row['complementary']))
        for k,num in metrics.items():
            check(num,row[k]);deltas[k][r['i']]=num
    for k,h in deltas.items():stat(tab['stats'][k],h)
    for k,m in [('new_wins','rescue'),('lost_wins','lost')]:assert n[k]==tab['outcomes']['00'][m]
    assert sum(int(row['changes'])for row in doc)==n['changed']
    assert len(records('HISTORY'))==480
    assert len(records('FUTURE'))==tab['counts']['accept']
    return n
def health(f):
    outcomes=get('fights.json');runs=records('FIGHTS');timing=records('TIMES')
    entry={(x['id'],x['method']):x for x in runs};cost={(x['id'],x['method']):x for x in timing}
    assert set(cost)==set(entry)and len(cost)==len(timing)==len(runs)==32*len(f['arms'])
    ctr=Counter();timers=defaultdict(list);worst=defaultdict(list)
    u=defaultdict(dict)
    for i,r in enumerate(f['native']):
        a,b=[get(f"native/full/{p}/{r['id']}.gz")for p in ('main','inverse')]
        order=list(f['arms']);random.Random(708915+i).shuffle(order)
        assert order==a['order']==b['order'][::-1]
        for m in order:
            key=(r['id'],m)
            h,t=entry[key],cost[key]
            v=a['runs'][m]['result']
            assert int(h['main'])==int(t['main'])==(i<30)
            assert int(h['n'])==len(v['tape'])
            check(h['hp'],v['settled']);check(h['U'],eff(v));check(h['pot'],v['drink'])
            check(h['paid'],v['paid']);check(h['win'],v['won'])
            ms=a['runs'][m]['ns']/1e6;reverse=b['runs'][m]/1e6
            check(ms,t['ms']);check(reverse,t['reverse']);check((ms+reverse)/2,t['avg'])
            p=a['runs']['P']['ns'];s=b['runs']['P']
            ratio=(ms+reverse)*1e6/(p+s)
            check(ratio,t['vsP']);check(max(ms/p,reverse/s)*1e6,t['worst'])
            ctr['full']+=1
            if i<30:
                u[m][r['i']]=eff(v)
                timers[m].append((ms+reverse)/2);worst[m].append(ratio)
    for m,t in timers.items():
        z=outcomes['clock'][m]
        check(max(worst[m]),z['maxP'])
        for x,k in [(mean(t),'mean'),(sorted(t)[28],'p95'),(max(t),'maximum')]:check(x,z['avg'][k])
    for key in ('whole_T','one_T','whole_P','whole_Z','one_X'):
        a,b=key.split('_')
        stat(outcomes['comparison'][key]['stats']['U'],{i:v-u[b][i]for i,v in u[a].items()},
             [r['i']for r in f['rows']])
    return ctr
def verify_run():
    from regresource import locked
    f=locked();g=get('roles.json')['groups']
    assert get('roles.json')==rolebook_r()
    for k in ['i','donor','prefix']:
        assert not {r[k]for r in g['h'].values()}&{r[k]for r in g['t'].values()}
    perf=health(f);pairs=roots(f)
    assert get('fights.json')['counters']['FULL']==perf['full']
    assert get('roots.json')['counts']['permutations']==240
    checkset=get('streams.json');assert checkset['overlap']==0
    tests=get('faults.json');swaps=Counter(x for s in tests['swaps'].values()for x in s)
    assert len(tests['swaps'])==30 and len(tests['assertions'])==10
    assert get('start.json')['head']==HEAD and git('rev-parse','HEAD')==HEAD
    assert git('branch','--show-current')=='research/m1-rep-9d2a'
    verify();guard()
    x=dict(when=now(),freeze=digest(OUT/'freeze.json'),registered=digest(OUT/'registered.json'),
        fights=perf,paired=pairs,scores=get('roots.json')['counts'],live=get('fights.json')['counters'],
        streams=checkset,swaps=swaps,negatives=tests['assertions'],watch=watch())
    info(save('audit.json',x),x)
if __name__=='__main__':verify_run()
