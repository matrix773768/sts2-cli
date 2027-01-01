"""Independent settlement from replay witnesses, timing logs and F8 controls. No host imports."""
from lab10 import *
from random import Random
import orjson
def get(p):return orjson.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
def same(x,y):assert abs(float(x)-float(y))<1e-8,(x,y)
def check():
    import gc
    gc.disable()  # all large trees are decoded acyclic JSON records
    plan=verify('FINAL');panel=get(H/'confirm.gz')
    assert panel==get(H9/'confirm.gz')
    old=verify('BASE')
    assert set(q['donor']for q,b in panel)==set(sorted(r['donor']for r in rows(D/'SPLIT.csv')if r['group']=='battle'))
    modes=plan['modes'];doc=rows(D/'FIGHTS.csv');times=Counter();control=Counter();fresh=Counter()
    table0={(x['id'],x['method']):x for x in doc}
    assert len(doc)==len(table0)==1386
    for tag in ('forward','backward'):
        diary=get(H/'matches'/tag/'order.json')
        seq=[(i,m)for _,i,m,*rem in diary['order']]
        assert set((panel[i][0]['id'],m) for i,m in seq)==set(table0)
        if tag=='forward':original=seq
        else:assert seq==original[::-1]
    copies=Counter();raw={};group=defaultdict(list);extra=Counter();miss=Counter();trace=Counter()
    for ordinal,(q,b) in enumerate(panel):
        if ordinal%30==0:print(ordinal,flush=True)
        name=q['id'];t=get(W/'review'/(name+'.gz'));f=get(W9/'review'/(name+'.gz'))
        prev={('Joint'if u['mode']=='Both'else u['mode']):u for u in f['rows'] if u['mode']!='Joint'}
        copies.update(t['total'])
        assert len(t['witness'])==t['total']['unique']
        for row in t['rows']:
            m=row['mode'];case=table0[name,m];w=t['witness'][row['shared']]['native']
            assert case['donor']==q['donor']and case['cell']==q['cell']
            raw[name,m]=w['settled'];group[q['cell'],m,q['donor']].append(w['settled'])
            for k,field in [('settled','hp'),('drink','potions'),('paid','paid'),('discard','discard')]:same(case[field],w[k])
            if m in prev:
                p=prev[m]
                assert all(row[k]==p[k] for k in ('hp','drinks','discard','paid'))
                control[m]+=1;fresh[m]+=int(row['receipt']==p['receipt'])
            for j,tag in enumerate(('forward','backward'),1):
                a=get(W/tag/m/(name+'.gz'))
                fee=a['control']['whole'] if 'control'in a else a['result']['outer7']
                same(case['s'+str(j)],fee/1e9)
                assert fee>0
                if j==1 and m in prev:
                    other=get(W9/tag/('Both'if m=='Joint'else m)/(name+'.gz'))
                    if 'control' in a:assert a['control']['tape']==other['control']['tape']
                    else:
                        v,u=a['result']['world'],other['result']['world']
                        assert v['tape']==u['tape']
                        assert [y['f6'].get('offer')for y in v['search_log']]==[y['f6'].get('offer')for y in u['search_log']]
                times[m]+=fee
                if j>1 or m!='Joint':continue
                for step in a['result']['world']['search_log']:
                    f6=step['f6'];act=f6.get('result7',{});join=act.get('join8')
                    if not join:continue
                    extra[m,'passed']+=1;cols=join['columns'];assert len(cols)==2
                    miss0=set()
                    for col in cols:
                        for item in col.values():
                            extra[m,'values']+=1
                            if item['score']is None:
                                miss[m,item['reason']]+=1;miss0.add(item['reason'])
                            elif 'states'in item:assert item['states']<=6000
                            if 'states'in item:
                                for field in ('states','plans','cache','distinct','laws','memoHits','exact','reduced'):
                                    extra[m,field]+=item.get(field,0)
                                extra[m,'requests']+=1;extra[m,'memo']+=item.get('hit',False)
                    if miss0:
                        for x in miss0:trace[m,x]+=1
                        assert join['previous']==act['pick']
                    else:extra[m,'ok']+=1
                    if join['previous']!=act['pick']:extra[m,'changed']+=1
    assert copies['submitted']==1386 and sum(control.values())==770
    by={k:sum(v)/len(v)for k,v in group.items()}
    def score(arm,ds):
        sums=[]
        for c in CELLS:
            xs=[by[c,arm,d]for d in ds if (c,arm,d)in by]
            sums.append(sum(xs)/len(xs))
        return sum(sums)/4
    donors=sorted(r['donor']for r in rows(D/'SPLIT.csv')if r['group']=='battle');avg={m:score(m,donors)for m in modes}
    for r in rows(D/'STRATA.csv'):
        if r['cell']=='equal':same(avg[r['method']],r['hp'])
    for r in rows(D/'RESIDENT.csv'):
        m=r['method']
        if r['order']=='seconds':
            same(r['sum'],times[m]/2e9)
            same(r['maxP'],max(float(x['seconds'])/float(table0[x['id'],'P']['seconds'])for x in doc if x['method']==m))
    for r in rows(D/'PAIRED.csv'):
        m,b=r['arm'],r['ref']
        same(r['delta'],avg[m]-avg[b])
        gaps=[(raw[q['id'],m],raw[q['id'],b])for q,_ in panel]
        assert sum(a>0 and not z for a,z in gaps)==int(r['rescued'])and sum(z>0 and not a for a,z in gaps)==int(r['lost'])
        same(r['worst'],min(a-z for a,z in gaps))
        omit=[donors[:i]+donors[i+1:]for i in range(len(donors))]
        same(r['drop'],min(score(m,v)-score(b,v)for v in omit))
    draws=defaultdict(list);gen=Random(6895123)
    for _ in range(10000):
        ds=gen.choices(donors,k=len(donors))
        if not all(any((c,'P',u)in by for u in ds)for c in CELLS):continue
        current=score('N2',ds)
        for m in modes:
            if m!='N2':draws[m].append(current-score(m,ds))
    bounds={m:[sorted(xs)[int(p*len(xs))]for p in (.025,.975)]for m,xs in draws.items()}
    usage=[]
    for m in ('Joint',):
        z={k:x for (a,k),x in extra.items()if a==m}
        assert z['passed']==sum(int(r['offered'])for r in doc if r['method']==m)
        assert z['ok']==sum(int(r['usable'])for r in doc if r['method']==m)
        assert z.get('changed',0)==sum(int(r['swaps'])for r in doc if r['method']==m)
        usage.append(dict(mode=m,resources=z,missing={k:v for (a,k),v in miss.items()if m==a},
            affected={k:v for (a,k),v in trace.items()if m==a}))
    res=dict(control=control,semantic=fresh,counts=copies,arms=avg,seconds={k:v/2e9 for k,v in times.items()},
        match=times['N2']/times['Add10']-1,usage=usage,replicas=len(draws['Plan']),boot95=bounds)
    print(res);log(D/'BATTLECHECK.json',res)
if __name__=='__main__':check()
