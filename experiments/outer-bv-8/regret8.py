"""Sequential static-menu diagnostic on fresh held-out worlds. No action, fight or training call."""
from bv import *
from itertools import product
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import numpy as np
import public8 as pub,draw,keys8,labels8
from evidence8 import filecheck,subsets,group,cluster
STRATA=[('first',1,0.),('middle1',1,1/3),('late1',1,2/3),('middle2',2,1/3)]
def start():
    global reader,pre,m
    import model8 as m
    from scoring import Reader
    reader=Reader('main')
    assert reader.identity==load(OUT/'regret-lock.json')['model']
    ref=load(OUT/'protocol.json')['backend']['preflight']
    assert digest(A/ref['path'])==ref['sha256']
    pre=subprocess.Popen([A/ref['path']],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def close():
        pre.stdin.close();pre.stdout.close();pre.wait(timeout=20)
    Finalize(None,close,exitpriority=18)
def source(a,num,j):
    name,act,threshold=STRATA[j]
    w=a['world'];req={q['step']:q for q in a['query']}
    valid={r['step'] for r in pub.candidates(a)}
    rows=[];progress=[]
    for r in w['rows']:
        if r['ov_pre']['act']!=act or r['ov']['kind']!='card':continue
        t=pub.progress(r['ov_pre'],w['maps'][r['pre']['map']])
        if t<threshold:continue
        if r['step'] not in valid:
            if rows:break
            continue
        rows.append(r);progress.append(t)
        if len(rows)==5:break
    if len(rows)<2:return 'too_short'
    boss=req[rows[0]['step']]['boss']
    assert all(req[r['step']]['boss']==boss and not req[r['step']]['after'] for r in rows)
    p=dict(rows[0]['ov_pre'],boss=boss)
    # Only validate native menu projections. These unused keys supply no labels or queries to the model.
    index=30000+num*4+j
    t=dict(seed=a['seed'],step=rows[0]['step'],steps=[r['step'] for r in rows],act=act,t=progress[0],
        boss=boss,kind='C',target='B',protocol='N',group=sig(['regret',num,j]),region=pub.region(p),
        paths=[[3]*len(rows)],rep=1,keys=[keys8.keys('panel',index)])
    _,_,qs,_=draw.bind(t,a)
    pre.stdin.write(orjson.dumps(qs[0][0])+b'\n');pre.stdin.flush()
    trace=orjson.loads(pre.stdout.readline())
    if 'failure' in trace:return 'native_rejected'
    draft=trace['fields']['trace']['draft']
    assert len(draft['audit'])==len(rows) and trace['fields']['trace']['source']['deck']==p['deck']
    additions=[]
    for r,check in zip(rows,draft['audit']):
        assert check['step']==r['step'] and check['pick']==3 and all(x['adjacent'] for x in check['checks'])
        cards=[x['stored'] for x in check['checks']]
        assert len(cards)==4 and cards[-1] is None
        if any(cards[i]!=v['deck'][-1] for i,v in enumerate(pub.post(r)[:3])):return 'hook_drift'
        additions.append(cards)
    return dict(seed=a['seed'],stage=name,t=progress,p=p,steps=t['steps'],base=[r['ov']['base'] for r in rows],
             cards=additions,source=sig(draft),key_index=index,seen=pub.history(w,t['step']))
def score(v):
    target=pub.targets(v['p'])
    levels=[]
    for j in range(1,len(v['cards'])+1):
        paths=list(product(range(4),repeat=j))
        builds={};order=[]
        b=m.Builder()
        # At level j only cards 1..j are addressable. Collapse equal multisets before evaluation.
        for seq in paths:
            cards=[v['cards'][k][c] for k,c in enumerate(seq) if c!=3]
            key=tuple(sorted(map(sig,cards)))
            if key not in builds:
                builds[key]=len(builds)
                state=dict(v['p'],deck=v['p']['deck']+cards)
                b.add(labels8.features(state,v['t'][0],v['seen']),False,target)
            order.append(builds[key])
        pack=m.Pack(b.arrays())
        vals=[]
        with m.torch.inference_mode():
            for i in range(0,len(builds),128):
                feed=pack.get(m.torch.arange(i,min(i+128,len(builds))))
                allnets=[m.unpack_current(net.current(net.hidden(*feed)))[...,0].double().numpy() for net in reader.nets]
                z=np.mean(allnets,axis=0)
                assert np.isfinite(z).all()
                vals.extend([[r[0],sum(r[1:4])/3.,r[4]] for r in z])
        levels.append(dict(ids=order,values=np.asarray(vals).tolist()))
    return levels
def analyze(v,levels,moving=False):
    old=();greedy=();records=[];past=[]
    for j,level in enumerate(levels):
        coeff=pub.weights(v['t'][j if moving else 0])
        values=[pub.fsum(x*y for x,y in zip(row,coeff)) for row in level['values']]
        scores=[values[k] for k in level['ids']]
        keys=list(product(range(4),repeat=j+1))
        assert len(keys)==len(scores)
        lo=min(scores)
        same=[k for k,x in zip(keys,scores) if x==lo]
        b=v['base'][j]
        choose=lambda q:(q[-1]!=b,q[-1])
        first=int(''.join(map(str,greedy)) or '0',4)*4
        best=min(scores[first:first+4])
        nxt=min((keys[i] for i in range(first,first+4) if scores[i]==best),key=choose)
        optimum=min(same,key=lambda q:(sum(x!=y for x,y in zip(old,q)),choose(q),q))
        changed=[i for i in range(j) if optimum[i]!=old[i]]
        forced=[i for i in range(j) if all(seq[i]!=old[i] for seq in same)]
        assert set(forced)<=set(changed)
        back=[i for i in forced if any(len(path)>i and path[i]==optimum[i] for path in past)]
        switch=int(all(seq[:j]!=old for seq in same))
        assert switch==int(bool(changed))
        records.append(dict(level=j+1,G=nxt,R=optimum,available=j,forced=forced,changes=changed,
            switch=switch,back=back,take_skip=sum(optimum[i]==3 for i in forced),
            skip_take=sum(old[i]==3 for i in forced),minimum=lo,greedy=best,paths=len(keys),
            distinct=len(values),optimal=len(same)))
        old=optimum;past.append(optimum);greedy=nxt
    n=len(greedy)
    # All conditional optima below are evaluated against exactly the final set of weights.
    V=[min(s for key,s in zip(keys,scores) if key[:i]==greedy[:i]) for i in range(n+1)]
    costs=np.diff(V)
    assert min(costs)>=0 and abs(costs.sum()-(V[-1]-V[0]))<1e-10
    assert V[-1]==records[-1]['greedy'] and V[0]==records[-1]['minimum']
    return dict(n=n,stage=v['stage'],seed=v['seed'],rows=records,values=V,costs=costs.tolist(),gap=V[-1]-V[0],
                distinct=sum(q['distinct'] for q in records),switches=sum(q['switch'] for q in records))
def one(item):
    i,rec=item
    s=rec['seed'];out=U/'regret-offline'/f'{s}.gz'
    if out.exists():return s
    assert digest(U/rec['path'])==rec['hash'] and s==roles()['regret'][i]
    a=load(U/rec['path']);data=[]
    for j in range(4):
        safe()
        if elapsed()>=33800:return None
        v=source(a,i,j)
        if type(v)==str:data.append(v);continue
        levels=score(v)
        data.append(dict(window=v,levels=levels,fixed=analyze(v,levels),moving=analyze(v,levels,True)))
    save(out,dict(seed=s,hash=rec['hash'],model=reader.identity,data=data))
    return s
def pipeline():
    lock=load(OUT/'regret-lock.json')
    assert all(digest(OUT/n)==h for n,h in lock['hashes'].items())
    items=[r for p in sorted((U/'blocks/regret').glob('*.gz')) for r in load(p)['receipts']]
    assert [r['seed'] for r in items]==lock['keys']
    with ProcessPoolExecutor(4,initializer=start) as pool:
        for i in range(0,len(items),8):
            if elapsed()>=33650:break
            complete=list(pool.map(one,enumerate(items[i:i+8],i)))
            print('regret',i,sum(bool(x) for x in complete),stamp(),flush=True)
def summary():
    rows=[];skip=Counter();paths=0;both={'fixed':[],'moving':[]};index={}
    for f in sorted((U/'regret-offline').glob('*.gz')):
        d=load(f)
        index[f.stem]=digest(f)
        for j,v in enumerate(d['data']):
            if type(v)==str:
                skip[STRATA[j][0]+'/'+v]+=1;continue
            for mode in both:
                a=v[mode]
                r=v['window'];n=a['n']
                assert d['seed']==a['seed']==r['seed']
                # An independent reduction over reshaped final tensor by prefix.
                level=v['levels'][-1]
                t=r['t'][0 if mode=='fixed' else -1]
                x=(np.asarray(level['values'])@np.asarray(pub.weights(t)))[level['ids']].reshape([4]*n)
                g=tuple(a['rows'][-1]['G'])
                values=[np.min(x[g[:i]]) for i in range(n+1)]
                np.testing.assert_allclose(a['values'],values,rtol=0,atol=1e-9)
                assert abs(sum(a['costs'])-a['gap'])<1e-9
                both[mode].append(a)
            paths+=sum(item['paths'] for item in v['fixed']['rows'])
    result=dict(worlds=len(index),skipped=skip,paths=paths,windows=len(both['fixed']),index=index)
    for name,b in both.items():
        out=result[name]={}
        for key,grouped in group(b,lambda r:r['stage']+'/'+str(r['n'])).items():
            levels=[]
            for i in range(grouped[0]['n']):
                k=[a['rows'][i] for a in grouped]
                levels.append(dict(i=i+1,new_paths=sum(v['paths'] for v in k),
                    changed_windows=sum(v['switch'] for v in k),positions=sum(v['available'] for v in k),
                    forced=sum(len(v['forced']) for v in k),changes=sum(len(v['changes']) for v in k),
                    back=sum(len(v['back']) for v in k),take_skip=sum(v['take_skip'] for v in k),
                    skip_take=sum(v['skip_take'] for v in k),cost=np.mean([a['costs'][i] for a in grouped])))
            out[key]=dict(n=len(grouped),gap=cluster(grouped,lambda r:r['gap']),
                changed=sum(r['switches']>0 for r in grouped),worse=sum(r['gap']>0 for r in grouped),levels=levels)
    filecheck(OUT/'regret.json',result)
    filecheck(U/'analysis/regret.gz',both)
    print('verified',len(index),result['windows'],paths,skip)
if __name__=='__main__':
    if sys.argv[1:] == ['check']:summary()
    else:run(lambda *_:pipeline())
