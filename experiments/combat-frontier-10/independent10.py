"""Independent checks of model weights, rescoring, whitelist and split. No simulator or trainer imports."""
from lab10 import *
import numpy as np
import orjson,base64,zlib
def get(p):return orjson.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
def model(r):
    path=H/'models'/(r['key']+'.npz')
    assert digest(path)==r['sha']
    with np.load(path,allow_pickle=False)as data:return {k:data[k].astype(np.float64)for k in data.files}
def score(w,x):
    y=(x*w['scale']).clip(-5,5)
    def layer(name,b,hidden=True):
        a=w[name+'.bias']+np.einsum('bi,ji->bj',b,w[name+'.weight'])
        return a/(1+np.exp(-a))if hidden else a[:,0]
    sides=np.column_stack((y[:,:14],y[:,654:661]))
    t=np.column_stack([layer('time',y[:,675+27*i:675+27*(i+1)])for i in range(4)])
    z=np.column_stack((layer('base',y[:,:654]),layer('value',y[:,654:675]),t,sides))
    return 10*(layer('head',layer('combine',z),False)+layer('linear',sides,False))
def matrix(stage):
    m=get(W/(stage+'.gz'));p=W/'tensor'/(stage+'.npy')
    c=get(H/('encoded'+stage+'.json'));assert digest(p)==c['hash']
    arr=np.load(p,allow_pickle=False)
    assert arr.shape==(sum(x['n']for x in m),783)
    groups=np.split(arr,np.cumsum([x['n'] for x in m])[:-1])
    return list(zip(m,groups))
def splits():
    reg=get(Z.parents[1]/'combat-tree-8-night/run01/registry.json')['worlds']['dev']
    roster=rows(D/'SPLIT.csv');sp={q['donor']:q for q in roster}
    assert len({q['source']for q in roster})==len(sp)==len(reg)==192
    tokens=set()
    for q in roster:
        alias=sorted(str(x)for x in reg[int(q['i'])].values())
        assert sig(alias)==q['aliases']and len(set(alias))==4 and not tokens.intersection(alias)
        tokens.update(alias)
    i=get(H/'index.json');counts=Counter()
    for key,t in i.items():
        meta=sp[t['donor']];assert t['prefix']==meta['source']and t['split']==meta['group']and t['occ']==1
        counts[t['split']]+=1
    assert set(r['id']for r,b in get(H/'confirm.gz'))=={k for k,t in i.items()if t['split']=='battle'}
    roots=set()
    for stage in ('train','dev','fixed','short'):
        for r in get(W/(stage+'.gz')):
            case=i[r['case']];assert case['split']==('dev'if stage=='short'else stage)
            assert r['donor']==case['donor']and r['base']not in roots
            roots.add(r['base'])
    return dict(n=len(sp),aliases=len(tokens),entries=counts,states=len(roots))
def check():
    import gc
    gc.disable()
    for lock in ('BASE','DESIGN','FIT','PREDICT','FINAL','CROSS'):verify(lock)
    elapsed=get(next((H/'batch').glob('learnT-*.json')))['start']['clock']
    train=matrix('train');dev=matrix('dev');fixed=matrix('fixed')
    pair={m['root']:get(W/'labels/dev'/(m['root']+'.gz'))['records']for m,x in dev}
    obs={}
    for k,row in pair.items():
        d=defaultdict(list)
        for v in row:d[v['a']].append(v['hp'])
        obs[k]={i:st.fmean(a)for i,a in d.items()}
    preds=get(W/'choices.gz')
    picks={(t['root'],t['arm'],int(t['seed'])):int(t['candidate'])for t in rows(D/'picks.csv')}
    sizes={'N2':783,'NQ':675,'N1':661,'N0':654}
    errors=[];audit=[];weights=0
    for n in (128,256,512,1024):
        entries=train[:n];raw=[]
        labels=0
        for m,x in entries:
            a=m['measured'];raw.extend(x[a+[a[-1]]*(3-len(a))]);labels+=len(a)*4
        scale=1/np.maximum(.32,np.sqrt(np.mean(np.array(raw,dtype=np.float64)**2,axis=0)))
        items=get(H/f'models{n}.json')
        t1=get(next((H/'clock').glob(f'fit{n}_*.json')))['clock']
        t2=get(next((H/'clock').glob(f'fitted{n}_*.json')))['clock']
        for r in items:
            weights+=1;w=model(r);arm=r['arm'];seed=r['seed'];width=sizes[arm]
            assert np.allclose(scale[:width],w['scale'][:width],atol=.00003) and not np.any(w['scale'][width:])
            curve=get(H/'models'/(r['key']+'.json'))['curve']
            assert len(curve)==32 and min(curve,key=lambda v:v['dev'])['epoch']==r['epoch']
            def cost(group,store):
                losses=[]
                for m,x in group:
                    z=score(w,x);y=store[m['root']]
                    losses.append(st.mean(abs((z[a]-z[b])-(y[a]-y[b]))for a,b in itertools.combinations(y,2)))
                return st.mean(losses)
            if n==1024 and weights==37:
                trainObs={}
                for m,x in entries:
                    g=get(W/'labels/train'/(m['root']+'.gz'))['records']
                    trainObs[m['root']]={i:st.fmean(t['hp']for t in g if t['a']==i)for i in m['measured']}
            devmae=cost(dev,obs)
            assert abs(devmae-r['dev'])<.00005
            audit.append(dict(arm=arm,seed=seed,n=n,labels=labels,epoch=r['epoch'],
                independentMAE=round(devmae,6),trainMAE=round(cost(entries,trainObs),6)if n==1024 else '',
                lastDev=round(curve[-1]['dev'],6),startToEligible=round(t1-elapsed,3),stageCost=round(t2-t1,3),endSinceStart=round(t2-elapsed,3)))
            if n!=1024 and (n!=512 or arm!='N2'):continue
            key='Half' if n==512 else arm
            for m,x in fixed:
                k=m['root'];z=score(w,x);pred=preds[k][key+str(seed)]
                i=picks[k,key,seed]
                errors.append(float(np.max(np.abs(z-pred))))
                assert np.max(z)-z[i]<.00015
    assert len(errors)==1440 and max(errors)<.0001 and weights==48
    table('CHECKPOINTS',audit)
    costs=Counter();samples=0
    for stage in ('train','dev','fixed','short'):
        for m,x in matrix(stage):
            k=m['root'];doc=get(W/'features'/(k+'.gz'))
            assert set(doc)=={'public','words','known','columns','flows'} and set(doc['public'])=={'board','actions','events'}
            assert len(doc['flows'])==len(doc['columns'])==2 and sig(doc)==m['input']
            for column,receipts in zip(doc['columns'],doc['flows']):
                for q,r in zip(column,receipts,strict=True):
                    costs['quotes']+=1
                    if r.get('series')!=None:
                        series=r['series'];due=r['due']
                        assert len(series)==65 and abs(due-sum(series[:5]))<1e-6
                        assert 0<=r['states']<=6000 and abs(r['score']+due-q['bound']['hp'])<1e-6
                        assert abs(series[5]-1)<1e-7 and all(series[j+7]<=min(series[j+5],series[j+6])+1e-6 for j in range(5,65,15))
                        for j in (5,20,35):assert abs(series[j]-series[j+13]-series[j+15])<1e-6
                        costs['series']+=1
                    elif r.get('terminal'):
                        assert q['hp']==r['score'];costs['terminal']+=1
                    else:assert r['score']==None and r['reason'];costs['missing']+=1
            samples+=len(x)
    check=dict(split=splits(),models=weights,verdicts=len(errors),maxAbs=max(errors),features=samples,pricing=costs,
        secondObserver={s:get(H/('observer'+s+'.json'))['n']for s in ('train','dev','noise','fixed','plan')})
    log(D/'INDEPENDENT.json',check);print(check)
if __name__=='__main__':check()
