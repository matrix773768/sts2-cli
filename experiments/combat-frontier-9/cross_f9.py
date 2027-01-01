"""Independent readers for the pre-battle tests. Never execute a planning policy."""
from f9 import *
import numpy as np
def close(x,y):assert abs(float(x)-float(y))<1e-8,(x,y)
def sign(x):return 0 if abs(x)<1e-8 else (1 if x>0 else -1)
def windows():
    old=rows(D.parent/'combat-frontier-7/HAND.csv')
    raw=get(W/'hist.gz')['data'];truth=[float(r['truth'])for r in old]
    pairs=[]
    for i,x in enumerate(old):
        for j,y in enumerate(old[:i]):
            if (x['y'],x['x'])!=(y['x'],y['y']) or x['x']==x['y']:continue
            if not all(x[k]==y[k] for k in ['hand','hp','s','d','k']):continue
            if sign(truth[i])*sign(truth[j])==-1:pairs.append((j,i))
    assert len(pairs)==52
    def gap(r):return [values[0]-values[1]for values,cost in r['rows']]
    methods={q['mode']:gap(q) for q in raw if not q['order']}
    for r in raw:
        if r['mode']=='D1':
            for v,v0 in zip(gap(r),methods['D1']):close(v,v0)
    for item in rows(D/'WINDOW.csv'):
        if item['panel']!='hist' or item['order']!='0':continue
        v=methods[item['arm']]
        close(item['mae'],st.mean(abs(a-b)for a,b in zip(v,truth)))
        assert int(item['right'])==sum(sign(a)==sign(b)!=0 for a,b in zip(v,truth))
        assert int(item['flip'])==sum(all(sign(v[t])==sign(truth[t])for t in p)for p in pairs)
    buckets=defaultdict(list)
    for i,j in pairs:
        buckets[tuple(old[i][k]for k in ('hp','s','d','k','x','y'))].append((i,j))
    u=[]
    for k,v in buckets.items():
        entry=dict(zip(('hp','s','d','k','x','y'),k));entry['indices']=json.dumps(v)
        for m,prices in methods.items():
            tests=[all(sign(prices[t])==sign(truth[t])for t in p)for p in v]
            assert all(tests) or not any(tests)
            entry[m]=int(all(tests))
        u.append(entry)
    table('UNIQUE',u)
    examples=[]
    for i in (260,262,268,274):
        examples.append(dict(i=i,truth=truth[i],D0=methods['D0'][i],D1=methods['D1'][i]))
    trials=get(W/'fresh.gz')['data']
    ref=[float(F(x['cost'][0])-F(x['cost'][1])) for x in get(W/'prices/unseen.json')]
    for q in trials:
        if q['mode'] in ('exact','D1'):
            for v,a in zip(gap(q),ref if q['mode']=='exact'else gap(next(t for t in trials if t['mode']=='D1'and not t['order']))):close(v,a)
    return dict(pairs=len(pairs),distinct=len(u),success={m:sum(r[m]for r in u)for m in methods},examples=examples,transfer=len(ref))
def menu():
    ds=rows(D/'DIAG.csv');idx={(int(r['a']),int(r['j']),r['arm']):r for r in ds}
    assert len(idx)==len(ds)
    v=Counter();tested=0
    for a in sorted({key[0] for key in idx}):
        old=get(U/f'return/{a}.gz')
        current=get(W/f'priced/{a}.gz')
        for i,rec in enumerate(old['records']):
            r=old['rows'][i]
            words=rec['words'];assert current['inputs'][i][2]==words
            for m,g in current['plans'].items():
                row=idx[a,r['j'],m];q=g[i];costs=q['values']
                assert len(costs)==len(words)
                if None in costs:
                    assert row['status']=='fallback';j=0
                else:
                    assert row['status']=='ok'
                    j=min(i for i,x in enumerate(costs)if x-min(costs)<1e-8)
                if m in ['D1online','D0online','D1side']and None not in costs:
                    assert max((s[0]for s in q['work']),default=0)<=(40000 if m=='D1side'else 6000)
                assert j==q['ix']==int(row['ix']) and int(row['word'])==words[j]
                close(row['regret'],rec['values']['menu'][j])
                assert int(row['ns'])==q['ns']
                v[m]+=1;tested+=len(costs)
    assert set(v.values())=={192}
    return dict(menus=len(ds),offers=tested,arms=len(v))
def forecasts():
    x=get(W/'weather.gz');d=x['all'];pairs=defaultdict(list)
    for r in d:
        if r['reason']:assert r['actual'] is None
        elif r['d']==1:assert r['actual']==r['base']==r['next'] and r['shield']==r['shield0']==r['shield1']
        else:pairs[r['n'],r['slot'],r['enemy'],r['d']].append(r)
    stats=next(s for s in rows(D/'WEATHER.csv')if s['tag']=='all')
    assert len(pairs)==int(stats['cells'])
    by=Counter(k[0]for k in pairs)
    for i,k in enumerate(('base','next')):
        err=0
        for cell,v in pairs.items():
            err+=abs(sum(o[k]for o in v)-sum(o['actual']for o in v))/len(v)/by[cell[0]]/len(by)
        close(err,stats['error'+str(i)])
    # Distinguish an absent next observation from an observed zero. Track first errors by phase.
    entries=[]
    for d0 in (2,3,4):
        z=Counter(r['reason'] or 'live'for r in d if r['d']==d0)
        assert sum(z.values())==2237
        entries.append(dict(turn=d0,**{k:z[k]for k in ('live','dead','returned','winEnd','lossEnd','changed')},
            observedDead=z['dead']/sum(z.values())))
    table('CENSOR',entries)
    result=[]
    for name in sorted({o['enemy']for g in pairs.values()for o in g}):
        group=defaultdict(list)
        for a in d:
            if a['enemy']==name and a['d']>1 and not a['reason']:group[a['n'],a['u'],a['slot']].append(a)
        z=sum(group.values(),[])
        first=Counter(min([x['d']for x in vs if x['actual']!=x['next']]or[0])for vs in group.values())
        result.append(dict(enemy=name,roots=len({k[0] for k in group}),tracked=len(group),observed=len(z),
            ok=first[0],first2=first[2],first3=first[3],first4=first[4],errors=sum(x['actual']!=x['next']for x in z),
            conditional=sum(x['actual']!=x['conditional']for x in z),shield=sum(x['shield']!=x['shield1']for x in z)))
    table('FIRSTERROR',result)
    return dict(roots=len(by),cells=len(pairs),observations=sum(map(len,pairs.values())))
def local():
    scored={(int(t['n']),int(t['ix']),int(t['u'])):t for t in rows(D/'TICKETS.csv')}
    allrows=rows(D/'DELTA.csv');out=[];tot=Counter()
    groups=defaultdict(dict)
    for row in allrows:groups[int(row['n'])][row['arm'],row['ref']]=row
    for n in range(96):
        p=get(W/f'paired/{n}.gz');o=p['plan']['o'];m=p['plan']['best'];fixed=get(W/f'fixed/{n}.gz')
        assert digest(W/f'fixed/{n}.gz')==p['plan']['sha']
        for k,z in fixed.items():
            prices={}
            for i in o['ix']:
                items=[b[i]for b in z['worlds']]
                for item in items:
                    if 'states'in item:
                        if item['score']is None:assert item['reason']=='limit'
                        else:
                            assert item['states']<=40000
                            close(item['due']+item['score'],round(item['due']+item['score']))
                if all(s['score'] is not None for s in items):
                    prices[i]=st.mean(float(s['score'])for s in items);close(prices[i],z['values'][i])
            ok=len(prices)==len(o['ix'])
            assert ok==z['supported']
            choice=sorted(prices,key=lambda i:(-round(prices[i],7),i))[0]if ok else o['base']
            assert m[k]==choice
        past=get(U/f'paired/T/{n}.gz')
        ref={(x['a'],x['key']):x for x in past['trials']}
        vals={}
        for t in p['trials']:
            a,u=t['a'],t['u'];key=751810000000000+n*1000000+7919*u
            assert t['key']==key and t['tape'][:len(o['words'][a])]==o['words'][a]
            orig=ref.get((a,key))
            assert t['fresh']==(orig is None)
            if orig:assert t['hp']==orig['hp'] and t['tape']==orig['tape']
            assert len(t['finish'])==64 and min(t['paid'].values(),default=0)>=0
            assert int(scored.pop((n,a,u))['hp'])==t['hp']
            vals[a,u]=t['hp'];tot['fresh' if t['fresh']else 'reuse']+=1
        for (arm,base),r in groups[n].items():
            v=[(vals[m[arm],u],vals[m[base],u])for u in range(16)]
            delta=sum(a-b for a,b in v)/16
            close(r['avg'],delta)
            assert int(r['rescue'])==sum(a>0 and not b for a,b in v)
            assert int(r['lost'])==sum(b>0 and not a for a,b in v)
            if arm=='D1E1'and base=='D0E0':out.append((o['donor'],delta))
    assert not scored and len(out)==96
    for s in rows(D/'LOCAL.csv'):
        z=[r for r in allrows if r['arm']==s['arm'] and r['ref']==s['ref']and (s['sample']=='all'or int(r[s['sample']]))]
        assert len(z)==int(s['n']);close(st.mean(float(r['avg'])for r in z),s['avg'])
        for k in ('rescue','lost'):assert int(s[k])==sum(int(r[k])for r in z)
    g=defaultdict(list)
    for k,x in out:g[k].append(x)
    vec=np.array([(len(v),sum(v))for v in g.values()])
    boot=np.random.default_rng(39082).multinomial(len(g),[1/len(g)]*len(g),size=8000)@vec
    return dict(counts=tot,delta=vec[:,1].sum()/96,independent95=np.percentile(boot[:,1]/boot[:,0],[2.5,97.5]).tolist())
if __name__=='__main__':
    for k in ('BASE','RANK','PAIRS','FINAL','UNPACK'):verify(k)
    r=dict(windows=windows(),menu=menu(),forecast=forecasts(),local=local())
    print(r);log(D/'INDEPENDENT.json',r)
