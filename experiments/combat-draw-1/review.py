"""Read-only independent recomputation from primitive tickets, menus and world receipts."""
from lock import *
import register8
from fractions import Fraction as F
from itertools import groupby
from fuzzy import rank
from copy import deepcopy
def group(name):return table(DOC/(name+'.csv'))
def lookup(name,*keys):
    data=group(name);result={tuple(x[k]for k in keys):x for x in data};assert len(data)==len(result)
    return result
def near(a,b):
    assert math.isclose(float(a),float(b),abs_tol=1e-9,rel_tol=1e-10),(a,b)
def run():
    sig=locked()
    assert sig=='0f71eee9a1db29ab0918ace987012476a17efcc0cf537eff2fd6fdb5c46677c6'
    seen=set();links=Counter();roster=old.get('registry.json')['worlds']
    for role in ['pilot','confirm']:
        for r in panel(role):
            w=roster['dev'][r['i']];tags=register8.ids.four(w);assert not seen&tags
            seen|=tags;assert sha(raw(w))[:16]==r['donor']
    assert len(seen)==320
    for k,rows in roster.items():
        if k!='dev':assert not any(register8.ids.four(w)&seen for w in rows)
    assert digest(OUT/'readback.json')=='dfd6a30f435da0c401c894388daded15ea921d157851db85a4017f26d47808cd'
    assert digest(OUT/'proof.json')=='3acab88e31359bd3e06d3ea59c320fa86ddc65f6a08e1fe2e02c286a9e953542'
    full=lookup('FULL','id','arm');choices=lookup('CHOICE','key','arm')
    sums=Counter();trials=0;calls=0;steps=0;extra=0
    for r in panel('confirm'):
        if r['cell'][1:]not in ('Elite','Boss'):continue
        data=get('full/'+r['id']+'.gz')
        assert data['lock']==sig
        for a in FULL:
            x=data['arms'][a];p=full[r['id'],a]
            assert p['status']=='FULL' and 'gap'not in x
            z=x['proof'];b=z['settlement' if a=='P' else 'binding']
            assert z['boundary']['death']!=b['win']
            assert b['hp']==x['settled']==int(p['hp'])
            assert x['paid']==sum(x['fees'])==int(p['paid'])
            assert b['potions']==int(p['drink']) and len(b['actions'])==len(x['tape'])
            links[a]+=len(x['tape'])
            sums[a]+=b['hp']
            near(p['ratio'],x['whole']/data['arms']['P']['whole'])
    assert sums==dict(P=601,archive=455,fast=412,deep=424)
    gain=Counter()
    for r,q in roots('confirm'):
        k=r['key'];d=get('held/'+k+'.gz');assert d['lock']==sig
        t=get('ticket/'+k+'.gz')
        assert t['lock']==sig and 'gap'not in t
        values=[];extra+=len(t['items'])-t['m']
        for labels,rows in t['items']:
            assert len(rows)==96
            cost=0;calls+=1
            for pay,drinks,drop,won,actions,events in rows:
                assert pay==int(pay) and 0<=events<=actions<=400
                steps+=actions;trials+=1
                cost+=int(pay)+3*drinks+12*drop+155*(not won)
            values.append(cost)
        for arm in ['archive','fast','deep','suffix']:
            x=d['arms'][arm];menu=x['s']['trace'][0][5]
            i=x['s']['trace'][0][4]
            p=choices[k,arm];assert i==int(p['j']) and p['selected']==' '.join(t['items'][i][0][0])
            near(p['regret'],F(values[i]-min(values[:len(menu)]),96))
            near(p['price'],F(values[i],96))
            gain[arm]+=values[d['arms']['archive']['s']['win']]-values[i]
        logs=d['rows']
        for arm in ARMS:
            clock=[z for z in logs if z['arm']==arm]
            assert len(clock)==2 and clock[0]['rank']+clock[1]['rank']==6
            assert clock[0]['action']==clock[1]['action']
    assert gain['deep']==-3015 and (calls,trials,steps,extra)==(833,79968,1722846,38)
    # Independent first-boundary integration. Use base as the reference price for each lane.
    margin=[]
    for v in group('INFLUENCE'):
        if v['prior']!='archive'or v['next']!='deep'or v['diff']=='0':continue
        arms=get('held/'+v['key']+'.gz')['arms']
        def integrals(arm):
            sel=[]
            for idx in (int(v['i']),int(v['j'])):
                a=arms[arm]['s']['trace'][0][5][idx];assert a[5]
                sel.append((math.fsum(c[1]*(c[4]-a[2])for c in a[5]),math.fsum((g[1]-g[0])*(g[3]-a[2])for g in a[6])))
                near(sum(sel[-1]),a[3]-a[2])
            return sum(sel[0])-sum(sel[1])
        near(integrals('deep')-integrals('archive'),float(v['initial'])-float(v['final']))
        margin.append(int(v['needs_residual']))
    assert (len(margin),sum(margin))==(27,21)
    # Enemy HP alone cannot identify a continuation, even when the hand is unchanged.
    phase=[rank(t,1,42,1,'DSSSS','C')[0][0]for t in (1,2)]
    assert phase==[0,8]
    assert sum(int(x['stale_card'])for x in group('REPEATS'))==8173
    assert sum(int(x['wrong_cost'])for x in group('REPEATS'))==6585
    for a in group('CLOCK'):
        z=[float(q['ns'])for q in group('HELD_CLOCK')if q['arm']==a['arm']]
        near(a['ms'],sum(z)/1e6/len(z));near(a['max'],max(z)/1e6)
    for a in group('MASS'):
        v=[x for x in group('DEPTH')if x['arm']==a['arm']and x['rank']==a['rank']and a['stage']in ('all',x['stage'],x['cell'][0])]
        near(sum(float(x['cross'])for x in v)/len(v),a['cross'])
        near(sum(float(a[k])for k in ('terminal','unopened','rep')),1)
    c=get('readback.json');assert c['online']['injected']['duplicate-losing-edge']
    out=dict(lock=sig,proof=digest(OUT/'proof.json'),aliases=len(seen),readback=digest(OUT/'readback.json'),
        calls=calls,trials=trials,steps=steps,suffix=extra,paths=links,hp_total=sums,saving_per_9216=gain,
        phase=[str(y)for y in phase],switches=len(margin),residual_needed=sum(margin),source=src_hash(),
        tables={f.name:digest(f)for f in sorted(DOC.glob('*.csv'))})
    info('fresh audit',{k:v for k,v in out.items()if k not in ('source','tables')})
    info('receipt',save('review.json',out))
    export('REVIEW.json',raw(out))
    export('FREEZE.json',(OUT/'freeze.json').read_bytes())
if __name__=='__main__':run()
