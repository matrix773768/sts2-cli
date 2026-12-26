"""Cross-check conditioning with both distinct triples and rank weights."""
from genstudy5 import *
from math import comb
def bounds(v,name,tag='offer'):
    k=v['k'];p=J/f'reach/{tag}/{k}-{name}'
    root=conditional(v,name)
    lo=Fraction();hi=None;witness=None;ts=[]
    for z in sorted(p.glob('*/result.json')):
        r=read(z);assert r['public']==sha(raw(root))
        ts.append((r['t'],r['status']))
        if 'value'in r.get('low',{}):
            assert r['solve']['lo']==r['low']['value']
            lo=max(lo,Fraction(r['low']['value']))
        if 'value'in r.get('high',{}):
            assert r['solve']['up']==r['high']['value'] and hashfile(z.parent/r['file'])==r['signature']
            x=Fraction(r['high']['value'])
            if hi is None or x<hi:hi=x;witness=str(z.parent.relative_to(J))
    assert hi is None or lo<=hi
    return lo,hi,witness,ts
def expectation(weights):
    if any(k is None for k in weights):return None
    return sum(k*v for k,v in weights.items())/sum(weights.values())
def rank(kinds,vals):
    # Sort the known actions, count each type of offer by its highest
    # priority member; sum the remaining sets under the always-legal Skip.
    remaining=len(kinds);ctr=Counter()
    key=lambda k:(vals[k]is None,vals[k],k=='Skip',k)
    for k in sorted(vals,key=key):
        if remaining<3:break
        if k=='Skip':ctr[k]+=comb(remaining,3);break
        ctr[k]+=comb(remaining-1,2)
        remaining-=1
    return ctr
def analyze(v,prior=None):
    items=pool(v['kind'])
    n=comb(len(items),3)
    rows={c:bounds(v,c,prior(c)if prior else 'offer')for c in v['menu']}
    values=[];keys=[]
    for j in [0,1]:
        table={c:r[j]for c,r in rows.items()}
        choose=Counter();weights=Counter()
        for cards in itertools.combinations(items,3):
            action=min(['Skip',*(k for k in cards if k in table)],key=lambda c:(table[c]is None,table[c],c=='Skip',c))
            choose[action]+=1;weights[table[action]]+=1
        assert sum(choose.values())==n and choose==rank(items,table)
        values.append(expectation(weights));keys.append(choose)
    lo,hi=values
    assert lo is not None and (hi is None or lo<=hi)
    k=v['k'];live=read(DATA/f'live/{k}.gz');pick=live['log']['pick']
    fmt=lambda x:float(x)if x is not None else ''
    line=dict(root=k,pool=v['kind'],setup=v['mode'],total=len(items),admitted=len(rows)-1,triples=n,forced_skip=comb(len(items)-len(rows)+1,3),
        checked=sum(len(r[-1])>0 for r in rows.values()),exact=sum(r[0]==r[1]for r in rows.values()),lo=fmt(lo),up=fmt(hi),closed=int(lo==hi),
        skip_lower=fmt(rows['Skip'][0]),skip_upper=fmt(rows['Skip'][1]),seen='/'.join(live['log']['names']),pick=pick,
        paid=live['trajectory']['loss'],dead=live['trajectory']['dead'],steps=len(live['trajectory']['states'])+len(live['log']['actions']),wall_ms=live['meta']['wall']/1e6)
    evidence=dict(k=k,minimum=str(lo),feasible=str(hi),choices=keys,table={a:[str(x),str(y),w,t]for a,(x,y,w,t)in rows.items()})
    return line,evidence
def report():
    pairs=[analyze(v)for v in read(DATA/'plan.gz')['rows']]
    sheet('GENERATION',[a for a,b in pairs])
    publish('GENERATION-PROOF.json',[b for a,b in pairs])
    for q,_ in pairs:print(q,flush=True)
if __name__=='__main__':report()
