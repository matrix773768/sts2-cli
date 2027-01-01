"""Locked arm receipts only. Comparison probes do not enter live choices."""
from f9 import *
from collections import Counter
def read(q,k):return sum(e['mass']for e in q['hands']if k(e))
def one(q):
    n=q['n'];desc=q['desc'];cards=desc['pool'];bag=desc['bag']or desc['active']
    mask=lambda b,i:((b>>(6*i))&63)
    pool=[i for i in range(len(cards))for _ in range(mask(bag,i))]
    assert not desc['top'] and not desc['bottom'] and len(pool)>=5
    def category(h):
        if n==38:return any(cards[j][2]>=15 for j in h)
        # 73, all damage-only options remain vulnerable, no active draw.
        assert n==73 and desc['v']==[1,0] and desc['power']==2
        best=0
        for size in range(1,len(h)+1):
            for a in itertools.combinations(h,size):
                if sum(cards[j][0]for j in a)>3:continue
                best=max(best,sum((cards[j][1]+2)*3//2 for j in a if cards[j][1]))
        return best>=desc['hp'][0]
    def hand(b):return tuple(i for i in range(len(cards))for _ in range(mask(b,i)))
    freq=Counter(tuple(sorted(x))for x in itertools.combinations(pool,5))
    ones={x:category(x) for x in freq}
    prob=F(sum(v*ones[h] for h,v in freq.items()),sum(freq.values()))
    return dict(pool=len(pool),support=len(freq),exact=str(prob),estimate=read(q,lambda r:ones[hand(r['h'])]),noPay=read(q,lambda r:r['now']==0))
def check():
    from supply9 import Client
    inputs=get(W/'decisions.gz')
    out=[];high=[];memo={}
    with closing(Client())as client:
        for x in inputs:
            if x['c']!=0 or x['arm']not in ('D0E0','D1E1'):continue
            ids=dict(n=x['n'],pick=x['pick'],arm=x['arm'])
            if x['n']in (38,73):out.append(dict(**ids,**one(x)))
            if x['arm']!='D1E1':continue
            q=x['request'];raw,conf=q.split('|');tokens=raw.split()
            fields=conf.split()
            assert int(fields[0])==116 and tokens[16]=='40000'
            tokens[13]='0';tokens[16]='350000'
            fields[0]='0'
            msg=' '.join(tokens)+'|'+' '.join(fields)+'\n'
            v=client.ask(msg)
            h=client.ask(q)
            assert abs(h[0]-sum(a['cost']*a['mass'] for a in x['hands']))<1e-8
            high.append(dict(**ids,base=h[0],nodes=h[1],ref=v[0],expanded=v[1]))
            guard()
    table('HIGH',high);table('EVENT',out)
    print(out)
def extra():
    verify('FINAL')
    data=get(W/'weather.gz')
    rows0=data['all'];audit=[]
    for kind in sorted({r['enemy']for r in rows0}):
        x=[r for r in rows0 if r['enemy']==kind and r['d']>1 and not r['reason']]
        if not x:continue
        k=Counter(r['d']for r in x if r['actual']!=r['next'])
        audit.append(dict(kind=kind,roots=len(set(r['n']for r in x)),seen=len(x),events=sum(k.values()),
             first=min(k,default=''),calendarOK=sum((r['actual']>0)==(r['next']>0)for r in x),
             shieldWrong=sum(r['shield1']!=r['shield']for r in x),
             conditionals=sum(r['conditional']!=r['actual']for r in x)))
    rev=data['revive']
    assert len(rev)>0
    # Equal weights. REATTACH is not any of the three forbidden previous attacks.
    seq=[(12,9,7),(9,7,16),(7,16,11)]
    f=Counter(r['v']for r in rev)
    assert set(f)=={r[0]for r in seq}
    both=Counter((r['n'],r['u'])for r in rev)
    info=dict(n=len(rev),roots=len(set(r['n']for r in rev)),tickets=len(both),counts=f,aliveProbability=1,attackBrier=0,
       intentBrier=st.mean((float(r['v']==12)-1/3)**2 for r in rev),threeWayBrier=2/3,
       predict=st.fmean(r[0]for r in seq),actual=st.fmean(r['v']for r in rev),
       firstThree=seq,scope='Offline only. Conditional on reattach and live fight. Subsequent rows omit external modifiers.')
    table('CYCLE',audit);log(D/'REVIVAL.json',info);print(info)
if __name__=='__main__':check();extra()
