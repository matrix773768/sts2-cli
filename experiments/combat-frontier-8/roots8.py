"""The roster and first two distinct public turns are selected without any outcome."""
from native8 import *
def ordered(part):
    data=subset(part)
    return sorted(data,key=lambda x:h.sig(['roots-v1',x[0]['donor'],x[0]['id']]))
def pick(obj):
    w=obj['doc']['result']['world'];out=[];stats=Counter()
    for l in w['search_log']:
        stats['logged']+=1
        s=l['f6'];a=s.get('result7')
        if not a or not a.get('prior'):continue
        j=l['step'];words=s['offer']['words'];cap=obj['capture'][str(j)]
        ix=[i for i,v in enumerate(a['prior']) if v is not None and words[i]]
        assert all(len(z)==len(words)for z in cap)
        if a['base']not in ix or a['pick']not in ix or len({tuple(words[i])for i in ix})<2:continue
        stats['eligible']+=1
        out.append((l,ix))
    if not out:return [],stats
    more=[p for p in out if p[0]['turn']>=max(3,out[0][0]['turn']+1)]
    return [out[0]]+more[:1],stats
def roster(part):
    files={'reserve':'measure','lab':'labObs'}
    stats=Counter();allrows=[];take=Counter()
    for r,b in ordered(part):
        name=r['id'];p=W/files[part]/'Plan'/(name+'.gz')
        obj=get(p);d=obj['doc'];assert (d['case'],d['b'])==(r,b)
        w=d['result']['world'];c=r['cell']
        pairs,stat=pick(obj)
        stats.update(stat);stats['possible']+=len(pairs)
        for l,ix in pairs:
            if take[c]>=(24 if part=='reserve'else 4):continue
            a=l['f6']['result7'];j=l['step']
            take[c]+=1
            allrows.append(dict(**r,n=len(allrows),step=j,turn=l['turn'],ix=ix,prefix=w['tape'][:j],
              words=l['f6']['offer']['words'],base=a['base'],plan=a['pick'],source=digest(p)))
    print(part,take,stats,len(set(x['donor']for x in allrows)),Counter(len(x['ix'])for x in allrows))
    log(W/('roots-'+part+'.json'),dict(rows=allrows,stats=stats,take=take))
def seal():
    pin('COHORT',dict(split='lab 20 donors, reserve 50 historical DEV hard. First eligible and first eligible from T3 with different turn. 24 roots per cell in hash order. ALL logged counts retained.',
        valid='two different executable offers with Fast prices and comparable Plan and Fast picks; no selection on future loss or verdict',
        matched='keep every eligible offer. Price all distinct winning proposals and base on 16 common TREE10 physical tickets. Extra +48 for first 3 full/legacy mismatches in each cell in locked order. Fast sensitivity first 4 in each cell, 16.',
        charge='raw paired delta of HP after settlement vs base, cluster percentile CI by donor, death=0. No menu optimality assertion. Severe <= -5 HP on root mean.',
        labels='T T48 F families 75181 75182 75183, 1000000*root + 7919*t. Same coupling only within the same root, selector tickets excluded.'),
        [D/'BASE.json',Path(__file__),E/'native8.py'])
if __name__=='__main__':
    if sys.argv[1]=='lock':seal()
    else:verify('COHORT');roster(sys.argv[1])
