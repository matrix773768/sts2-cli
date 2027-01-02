"""Post-lock retrospective only. Native data never leave this reader."""
from base13 import *
from cache13 import Views,batches
import deal13 as dl
def verify():
    prior=digest(W/'models.json');stats=Counter();reasons=Counter();discrepancy=[];bins=defaultdict(Counter)
    seal=digest(W/'scored.json')
    db=Views()
    for c,u,k,i,b,_ in batches('report'):
        cards,zones,(status,f,p,m)=dl.single(b);stats['all']+=1
        if status!='ok':stats['abstain']+=1;continue
        stats['applicable']+=1
        v=db.battle(k);row=v['cuts'][i]
        assert row['state']==b and group(u)=='report'
        if row['d']is None or row['kind']!='play':
            stats['no_regular_'+row['kind']]+=1
            discrepancy.append([k,i,row['kind']]);continue
        def arrive(j):return dl.arrival(cards[j],dict(b['powers']))if j not in zones[0]else cards[j]
        hand=v['states'][row['d']][0]['hand']
        for field,key in [('kind',lambda a:(a['kind'],a['level'])),('full',raw)]:
            lower=Counter(key(arrive(j))for j in f)
            upper=lower+Counter(key(arrive(j))for j in p)
            obs=Counter(map(key,hand))
            ok=len(hand)==len(f)+m and lower<=obs<=upper
            stats[field+('/ok'if ok else '/miss')]+=1
            if not ok:
                discrepancy.append([k,i,field,len(f)+m,len(hand)])
                candidates=[arrive(j) for j in f+p]
                for card in hand:
                    if card in candidates:candidates.remove(card);continue
                    similar=[v for v in candidates if v['kind']==card['kind']]
                    changes=sorted(t for t in card if not similar or similar[0][t]!=card[t])
                    reasons[card['kind']+'/'+','.join(changes)]+=1
        if m and len(p)>m:
            # A single prechosen public card type per state, without conditioning on D.
            name=cards[p[0]]['kind'];n=sum(cards[j]['kind']==name for j in p)
            seen=sum(x['kind']==name for x in hand)-sum(cards[j]['kind']==name for j in f)
            bins[c].update(states=1,observed=seen,expectation=m*n/len(p),variance=m*n/len(p)*(1-n/len(p))*(len(p)-m)/(len(p)-1))
    print(stats,reasons.most_common(8),bins)
    save(W/'checked/arrivals.gz',dict(counter=stats,reasons=reasons,cases=discrepancy,frequency=bins,model=prior,scored=seal))
    assert prior==digest(W/'models.json') and seal==digest(W/'scored.json')
