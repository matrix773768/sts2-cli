
"""Read the direct and rolling evidence separately; aggregate only after matching roots."""
from inter8 import *
from statistics import mean,median
from math import ceil
def tabulate(label='ladder26',levels='4'):
    preflight()
    v=read(Z/f'proof/band-{label}-{levels}.gz');assert v['tag']=='s26a'
    j=read(Z/'proof/valid23.gz')['results']
    stops=read(Z/'stops/stops21.gz')['stops']
    items=[]
    for r in v['rows']:
        i=r['i'];h=j[i];s=stops[i]
        assert r['rank']==h['rank']==s['rank']and s['q']==0 and s['constraint']=='open'
        t=r['trials'];y=t[-1];cost=y['total']
        start=next((q for q in t if q['first']is not None),None)
        f=(t[y['origin']]['result'] if y['origin']is not None else None)
        if f:assert f['i']==i
        low=F(y['best_lo'],10**9);up=F(f['ev']) if f else None
        price=F(h['price'])if h['status']=='complete'else None
        if price is not None:assert low<=price
        if up is not None:assert low<=up<=F(y['best_hi'],10**9)
        item=dict(i=i,rank=h['rank'],old=h['old'],room=h['room'],rung=y['level']+1,
                status='pass'if y['pass2']else'wide'if f else'unbound',
                first_rung=''if not start else start['level']+1,first_ms=''if not start else y['first']/1e6,
                pass_ms=cost/1e6 if y['pass2']else'',total_ms=cost/1e6,lower=str(low),
                strategy=''if not f else str(up),gap=''if not f else str(up-low),
                original=h['status'],j=''if price is None else str(price),
                diff=''if up is None or price is None else str(price-up),
                graph=f['n']if f else'',hops=f['hops']if f else'',chance=f.get('chance',0)if f else'',
                method=''if not f else y['origin']+1,verified_ms=''if not f else f['read_ns']/1e6,
                states=sum(q['states']for q in t),edge_checks=sum(q['actions']for q in t),upper_work=sum(q['work']for q in t))
        items.append(item)
    def timing(ms):
        ms=sorted(v for v in ms if v!='')
        if not ms:return []
        return [len(ms),median(ms),ms[ceil(.95*len(ms))-1],max(ms),sum(ms)]
    def section(t):
        yes=[f for f in t if f['status']=='pass']
        gaps=[float(F(f['gap']))for f in yes];matched=[float(F(f['diff']))for f in yes if f['diff']!='']
        return dict(n=len(t),passed=len(yes),closed=gaps.count(0.),wide=sum(r['status']=='wide'for r in t),
              price=sum(f['original']=='complete'for f in t),first=timing(r['first_ms']for r in t),
              pass_at=timing(r['pass_ms']for r in t),all=timing(r['total_ms']for r in t),
              matched=[len(matched),mean(matched),median(matched),min(matched),max(matched)]if matched else[],
              nodes=sum(f['graph']or 0 for f in t),recheck=timing(f['verified_ms']for f in t))
    groups={k:section([x for x in items if k=='all'or x['room']==k or ('old'if x['old']else'new')==k])for k in ['Normal','Weak','all','new','old']}
    rungs=[]
    for k in range(int(levels)):
        layer=[r['trials'][k]for r in v['rows']if len(r['trials'])>k]
        rungs.append(dict(n=len(layer),first=sum(f['first']==f['total']for f in layer),passed=sum(f['pass2']for f in layer),
                        wall=timing(q['ns']/1e6 for q in layer),states=sum(q['states']for q in layer),upper=sum(q['work']for q in layer)))
    print(groups['all'],rungs)
    csv8(D/'STRICT.csv',items)
    save(f'proof/band-table-{label}.json',dict(tag=v['tag'],groups=groups,rungs=rungs,hash=hashfile(D/'STRICT.csv')))
if __name__=='__main__':tabulate(*sys.argv[1:])
