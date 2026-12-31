"""Read raw evidence again. No import of the primary score, aggregation or price solver."""
from lab3 import *
from fractions import Fraction
import numpy as np
from collections import Counter,defaultdict
import math
def check_duo():
    dual=rows(D/'DUAL.csv');old=rows(PREV/'SEAPUNK-PROOF.csv')
    hist={(q['a'],q['hp']):q for q in old if q['method']=='D21'}
    rm=defaultdict(list)
    for r in dual:
        if r['m']!='D21':continue
        x=hist[r['a'],r['hp']]
        assert abs(float(r['R'])-float(x['R']))<1e-8
        assert abs(float(r['J'])-float(r['opt'])-float(r['R']))<1e-10
        rm[r['a']].append(float(r['R']))
    assert len(rm)==21 and all(len(v)==12 for v in rm.values())
    by=[sum(l)/12 for l in rm.values()]
    result=dict(cells=len(by),mean=sum(by)/21,worst=max(by))
    assert abs(result['mean']-0.07412355)<1e-7
    return result
def check_pin():
    results=defaultdict(list);num=0
    summary=rows(D/'PIN-SCORE.csv')
    assert len({(v['deck'],v['hp'],v['z'],v['m'])for v in summary})==144
    for row in summary:
        p=W/f"m/{int(row['deck'],16)}-{row['hp']}-{row['z']}-{row['m']}.gz"
        x=get(p)
        assert x['end']=='1'
        n=Fraction(0);total=Fraction(0);loss=Fraction(0);end=Fraction(0)
        for state,prob,act,gap,q,offer in x['values']:
            z,hp,h,b,t,e,g=state
            assert not t or t in b
            assert len(h+b)<=sum(int(c,16)for c in row['deck'][2:])
            if z==int(row['z'])and e==3:n+=Fraction(prob)
            dmg={0:0,1:6,2:0,3:9,4:9,5:0}.get(act,9)
            if dmg>=hp:end+=Fraction(prob)
            if act==0:
                expected=0 if z%3==1 else max(0,(z+1)//3*7+6-g)
                total+=expected*Fraction(prob)
            assert q[str(act)][0]==q[str(act)][1]
            d=Fraction(q[str(act)][0])-min(Fraction(v[0])for v in q.values())
            assert d>=0 and abs(float(d)-gap)<1e-10
            loss+=d*Fraction(prob)
            num+=1
        assert n==end==1 and total==Fraction(x['paid'])and loss==Fraction(x['R'])==total-Fraction(x['opt'])
        assert abs(float(loss)-float(row['R']))<1e-11
        results[row['m']].append(loss)
    return dict(visits=num,means={k:str(sum(v)/len(v))for k,v in results.items()})
def check_price():
    obs=rows(D/'CONDITIONS.csv');s=rows(D/'SWITCH.csv');roots=get(D/'OFFLINE-LOCK.json')['plan']['groups']
    assert len(obs)==len(roots)*16*3
    for q in s:
        j=int(q['j']);f=int(q['f']);m=q['m']
        deltas=[]
        for k in range(16):
            a,b=[get(W/f'recheck/{j}-{k}-{u}-{m}.gz')for u in (0,f)]
            assert a['world']==b['world']
            deltas.append(a['result']['settled']-b['result']['settled'])
        assert abs(sum(deltas)/16+float(q['diff']))<1e-9
    return dict(rows=len(obs),contrasts=len(s))
def aggregate():
    plan=get(D/'MIGRATION-LOCK.json')['plan'];dist=plan['rows']
    assert plan['rows']==[get(W/f'trial/0-{j}-T.gz')['r'] for j in range(72)]
    totals=defaultdict(dict);times=Counter();hp=Counter();wins=Counter();saved=lost=0
    raw=rows(D/'MIGRATION.csv');cost=rows(D/'TIME.csv');wgt=rows(D/'WEIGHTED.csv')
    for j,r in enumerate(dist):
        rec={};row=raw[j];assert row['donor']==r['donor'] and row['cell']==r['cell']
        for m in plan['arms']:
            file=HOST/f'proof/trial/{j}-{m}.gz'
            ck=get(file);z=ck['result'];proof=z['proof']['binding']
            assert proof['hp']==z['settled']and proof['win']==z['won']
            assert len(proof['actions'])==len(z['tape']) and z['settled']==int(row[m])
            rec[m]=z['settled']
            hp[m]+=z['settled'];wins[m]+=int(z['won'])
            for i in (0,1):
                p=W/f'trial/{i}-{j}-{m}.gz';x=get(p)
                assert digest(p)==ck['same'][i] and x['r']==r
                assert z['tape']==x['result']['tape']
                times[m]+=x['whole']
        assert r['donor']not in totals[r['cell']]
        totals[r['cell']][r['donor']]=rec
        saved+=int(rec['F']>0 and rec['T']==0)
        lost+=int(rec['T']>0 and rec['F']==0)
    assert len(totals)==4 and saved-lost==wins['F']-wins['T']
    for item in cost:assert abs(float(item['whole'])-times[item['m']]*5e-10)<1e-6
    donors=sorted({r['donor']for r in dist});assert len(donors)==30
    def evaluate(m,counts):
        out=[]
        for cell,v in totals.items():
            den=sum(counts[k]for k in v)
            if not den:return None
            out.append(sum(counts[k]*(t['F']-t[m])for k,t in v.items())/den)
        return sum(out)/len(out)
    points={}
    for e in wgt:
        m=e['m'];val=evaluate(m,Counter(donors))
        assert abs(val-float(e['delta']))<1e-8
        worst=min(evaluate(m,Counter(x for x in donors if x!=d))for d in donors)
        assert abs(worst-float(e['after']))<1e-8
        points[m]=val
    # Independent implementation uses a different random generator and index draws.
    import random
    g=random.Random(130445);samples=[]
    while len(samples)<20000:
        val=evaluate('T',Counter(g.choices(donors,k=len(donors))))
        if val is not None:samples.append(val)
    return dict(hp=hp,won=wins,save=saved,drop=lost,points=points,ci=np.quantile(samples,[.025,.975]).tolist(),n=len(samples))
def main(mode):
    reports={'dual':check_duo,'pin':check_pin,'prices':check_price,'raw':aggregate}
    for k in mode:
        path=W/f'review/{k}.json'
        z=reports[k]()
        if path.exists():assert get(path)==z
        else:record(path,z)
        print(k,z if k!='pin'else z['visits'],flush=True)
if __name__=='__main__':main(sys.argv[1:])
