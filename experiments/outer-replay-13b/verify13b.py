"""Cold verification, public or local. This file deliberately imports no research code."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import sys,csv,json,gzip
import numpy as np
BASE=Path(__file__).resolve().parent
RESULT=BASE/'results'
REPO=BASE.parents[1]
ASSET=REPO.parent/'sts2-assets'
JOB=ASSET/'experiment-logs/outer-replay-13b/main'
OLD=JOB.parents[1]/'outer-replay-12/night-v3'
POLICY='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
RULE='559611ca729c9e8b36358774a7a1d25c020395d09919da88b105bad655c7b71d'
def read(f):
    b=f.read_bytes()
    return json.loads(gzip.decompress(b) if f.suffix=='.gz' else b)
def csvs(s):
    with (RESULT/(s+'.csv')).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def data(name):
    with np.load(RESULT/(name+'.npz'),allow_pickle=False) as z:return dict(z)
def digest(f):
    h=sha256()
    with f.open('rb') as t:
        for part in iter(lambda:t.read(1048576),b''):h.update(part)
    return h.hexdigest()
def assertclose(x,z):
    np.testing.assert_allclose(x,z,atol=1e-8,rtol=0)
def interval(z):
    n=len(z)
    idx=np.random.default_rng(130013).integers(0,n,size=(10000,n))
    return [float(np.mean(z)),*np.percentile(np.take(z,idx).mean(1),[2.5,97.5])]
def arithmetic():
    stats=read(RESULT/'summary.json')
    assert stats['policy']==POLICY and stats['rule']==RULE and stats['tier']=='L'
    assert stats['labels'][:3]==[11996,23992,47984] and .95*95968<=stats['labels'][3]<=95968
    cells=csvs('missing')
    roots=read(RESULT/'roots.json.gz')
    allids=set()
    for name,quantity in [('held',4),('transfer',64)]:
        panels=data(name)
        y=panels['loss'].astype(float)
        pred=panels['pred']
        order=list(map(int,panels['world']))
        assert sorted(set(order))==order and not allids.intersection(order)
        allids.update(order)
        assert set(order)=={int(k['seed']) for k in cells if k['panel']==name and k['included']=='1'}
        assert len(order)==stats[name]['worlds']
        assert y.shape==(len(order),2,2,quantity,4) and np.isfinite(y).all()
        assert np.isfinite(pred).all()
        assert list(panels['models'][:4])==list(map(str,stats['labels']))
        screen={r['seed']:r for r in roots[name]}
        v=pred[...,-quantity:].transpose(0,3,1,2,4)
        y1=y[:,0].mean(-1);y2=y[:,1].mean(-1)
        m=y.mean((1,4))[:,:,None,None,:];noise=((y1-y2)/2)[:,:,None,None,:]
        loss=np.mean((v-m)**2-noise**2,axis=(1,3,4))
        common=np.mean((v-m).mean(-1)**2-noise.mean(-1)**2,axis=(1,3))
        scenario=np.zeros((len(order),2,7));greedy=np.zeros_like(scenario);rank=np.zeros_like(scenario)
        raw_cases={ (int(k['seed']),k['enemy'],k['model']):k for k in csvs(('absolute' if quantity==4 else 'tree')+'_cases')}
        for h,s in enumerate(order):
            row=screen[s]
            for e,a in product(range(2),range(7)):
                p=v[h,e,a];truth=m[h,e,0,0]
                paths=[min(range(quantity),key=lambda j:q[j]) for q in p]
                scenario[h,e,a]=np.mean(truth[paths])
                i,j=np.tril_indices(quantity,-1)
                signs=(p[:,i]-p[:,j])*(truth[i]-truth[j])
                rank[h,e,a]=np.mean((signs>0)+.5*(signs==0))
                case=raw_cases[s,row['enemies'][e],panels['models'][a]]
                assert json.loads(case['choice'])==paths
                assertclose(rank[h,e,a],float(case['rank']))
                assertclose(scenario[h,e,a],float(case['x']))
                if quantity==64:
                    gp=[]
                    for q in pred[h,a,:,e]:
                        pos=0
                        for base in [0,4,20]:
                            choices=q[base+pos*4:base+pos*4+4]
                            pos=4*pos+min(range(4),key=choices.__getitem__)
                        gp.append(pos)
                    greedy[h,e,a]=np.mean(truth[gp])
                    assert gp==json.loads(case['g_choice'])
                    pairwise=float((y1[h,e,y2[h,e].argmin()]+y2[h,e,y1[h,e].argmin()])/2)
                    assertclose(pairwise,float(case['x4']))
        result=loss if quantity==4 else scenario.mean(1)
        delta=result[:,2]-result[:,3]
        assertclose(stats[name]['estimate'],interval(delta))
        for f in range(2):
            if quantity==4:
                val=np.mean((v-y[:,f].mean(-1)[:,:,None,None,:])**2,axis=(1,3,4))
            else:
                take=v.argmin(-1)
                val=np.take_along_axis(y[:,f].mean(-1)[:,:,None,None,:],take[...,None],axis=-1).mean((1,3,4))
            assertclose(stats[name]['folds'][f],np.mean(val[:,2]-val[:,3]))
        for r in csvs('absolute' if quantity==4 else 'tree'):
            if r['scope']!='all' or r['target']!='both':continue
            a=list(panels['models']).index(r['model'])
            values=dict(mse=loss[:,a].mean(),local=(loss-common)[:,a].mean(),common=common[:,a].mean(),
                       x=scenario[:,:,a].mean(),rank=rank[:,:,a].mean(),x_save=y.mean()-scenario[:,:,a].mean())
            if quantity==64:values.update(g=greedy[:,:,a].mean())
            for key,x in values.items():assertclose(float(r[key]),x)
        print(name,len(order),interval(delta),flush=True)
    train=read(RESULT/'membership.json.gz')
    assert len(train)*4==stats['labels'][-1] and len(set(t['id'] for t in train))==len(train)
    assert len({t['input'] for t in train})==len(train)
    assert not allids&{t['seed'] for t in train}
    assert sum(t['source']=='old' for t in train)==11996
    for row in csvs('profiles'):
        n=int(row['menus']);z=train[:n]
        assert int(row['worlds'])==len(set(t['seed'] for t in z))
        assert int(row['after_public'])==len({x for t in z for x in t['post']})
    fits=csvs('fits')
    assert len(fits)==12
    for f in fits:
        assert int(f['steps'])==4499 and int(f['menu_exposures'])==4499*32
        assert int(f['labels'])==int(f['distinct']) and int(f['min_visits'])>=6
        gen=np.random.default_rng({91061:120161,92317:120317,93871:120871}[int(f['seed'])])
        n=int(f['menus']);seq=[]
        for _ in range((143968+n-1)//n):seq.extend(gen.permutation(n))
        assert sha256(np.asarray(seq[:143968],dtype='<i8').tobytes()).hexdigest()==f['sequence']
    result=stats['held']
    success=(stats['adequate'] and result['worlds']>=64 and min(result['act1'],result['act2'])>=16 and
             min(result['folds'])>0 and result['estimate'][1]>0)
    assert result['confirmed']==success
    print('public arithmetic, X/G/X4, decisions, exposure counts and streams OK',flush=True)
def ref(f):
    p=ASSET/f['path']
    assert p.resolve().is_relative_to(ASSET.resolve()) and f['bytes']==p.stat().st_size and digest(p)==f['sha256']
    return read(p)
def direct(name):
    # Start from the pre-outcome calls and raw receipts only. No published arrays or ranking helpers.
    lock=read(JOB/'model/predictions.json.gz')
    assert lock['predicted']['policy']==POLICY
    streams=['A','B'] if name=='held' else ['TA','TB']
    labels=[str(4*n) for n in read(JOB/'training/ordered.json.gz')['sizes'][-2:]]
    paths=4 if name=='held' else 64
    actual={}
    rejected=set()
    for h,phase in enumerate(streams):
        z=read(JOB/f'batches/{phase}.json.gz')
        audit=read(JOB/f'second/{phase}.json.gz')
        assert z['complete'] and digest(JOB/f'batches/{phase}.json.gz')==audit['source']['sha256']
        design=ref(z['lock'])
        assert design['info']['predictions']['sha256']==digest(JOB/'model/predictions.json.gz')
        assert design['at']>=lock['locked']
        for task,handle,checks in zip(design['tasks'],z['refs'],audit['results'],strict=True):
            info=ref(handle)
            seed=task['seed']
            if checks[0] is None:
                rejected.add(seed)
                continue
            assert task==info['t']
            for x,c in zip(info['rows'],checks[0],strict=True):
                idx=0
                for move in task['moves'][x['a']]:idx=idx*4+move
                k=seed,task['enemy'],h,idx,x['k']
                assert k not in actual
                actual[k]=x['cap']-(x['end'] if x['won'] else 0)
                assert actual[k]==x['net']==c[0] and 1-x['won']==c[1]
    scores={}
    for row in lock['predicted']['data'][name]['rows']:
        q=row['q'];s=q['seed']
        if s in rejected:continue
        for e,foe in enumerate(q['enemies'] if paths==4 else [q['enemy']]):
            pairs=np.array([[sum(actual[s,foe,h,i,r] for r in range(4))/4 for i in range(paths)] for h in range(2)])
            vals=[]
            for label in labels:
                byseed=[]
                for hp in row['hp'][label]:
                    v=np.array(hp[e] if paths==4 else hp[-64:])
                    assert v.shape==(paths,)
                    if paths==4:
                        byseed.append(np.mean((v-pairs.mean(0))**2-np.diff(pairs,axis=0)[0]**2/4))
                    else:
                        byseed.append(pairs[:,min(range(64),key=lambda idx:(v[idx],idx))].mean())
                assert len(byseed)==3
                vals.append(sum(byseed)/3)
            scores.setdefault(s,[]).append(vals)
    assert all(len(v)==2 for v in scores.values())
    obs=np.array([scores[i] for i in sorted(scores)]).mean(1)
    result=interval(obs[:,0]-obs[:,1])
    print('receipt-only',name,len(obs),obs.mean(0).tolist(),result,flush=True)
    return result
def local():
    assert digest(JOB/'design/rules.json')==RULE and digest(REPO/'configs/rep-battle-official.json')==POLICY
    assert digest(OLD/'closed.json')=='57d19c65a8782b5ea6fd7bab11d07b73f765a8a78e518bd92e81ee8b7bff424f'
    lock=read(JOB/'model/predictions.json.gz')
    assert digest(JOB/'model/predictions.json.gz')==read(RESULT/'summary.json')['predictions']
    byid=read(RESULT/'roots.json.gz')
    checked=0
    for name,phases in [('held',['A','B']),('transfer',['TA','TB'])]:
        assertclose(direct(name),read(RESULT/'summary.json')[name]['estimate'])
        raw=data(name);ids=list(map(int,raw['world']))
        meta={r['seed']:r for r in byid[name]}
        for q in lock['predicted']['data'][name]['rows']:
            seed=q['q']['seed']
            if seed not in ids:continue
            i=ids.index(seed)
            for k,m in enumerate(raw['models']):
                out=raw['pred'][i,k]
                if name=='transfer':out=out[:,meta[seed]['enemies'].index(q['q']['enemy'])]
                assert np.array_equal(out,q['hp'][m])
        for f,phase in enumerate(phases):
            z=read(JOB/f'batches/{phase}.json.gz')
            assert z['complete']
            spec=ref(z['lock'])
            assert spec['at']>=lock['locked'] and spec['policy']==POLICY
            assert spec['info']['predictions']['sha256']==digest(JOB/'model/predictions.json.gz')
            count=0
            for q,b in zip(spec['tasks'],z['refs'],strict=True):
                receipt=ref(b);s=q['seed']
                if s not in ids:continue
                assert receipt['t']==q
                i=ids.index(s);e=meta[s]['enemies'].index(q['enemy'])
                for v in receipt['rows']:
                    path=int(''.join(map(str,q['moves'][v['a']])),4)
                    loc=i,f,e,path,v['k']
                    assert meta[s]['cap']-(v['end'] if v['won'] else 0)==raw['loss'][loc]
                    assert raw['dead'][loc]==1-v['won']
                    count+=1
            assert count==len(ids)*2*4*raw['loss'].shape[3]
            checked+=count
    print('independent native receipt join',checked,flush=True)
def sealed():
    info=read(JOB/'closed.json')
    assert info['active_after']==0 and not info['automatic_promotion']
    assert digest(RESULT/'manifest.json')==info['manifest'] and digest(JOB/'inventory.json.gz')==info['inventory']
    assert info['code']=={p.name:digest(p) for p in BASE.glob('*.py')}
    inv=read(JOB/'inventory.json.gz')
    paths={p.relative_to(JOB).as_posix() for p in JOB.rglob('*') if p.is_file()}
    assert paths==set(inv)|{'inventory.json.gz','closed.json'}
    def test(v):
        n,(size,h)=v
        p=JOB/n
        assert p.stat().st_size==size and digest(p)==h,n
    with ThreadPoolExecutor(max_workers=4) as workers:list(workers.map(test,inv.items()))
    print('sealed private files',len(inv),digest(JOB/'closed.json'),flush=True)
if __name__=='__main__':
    assert __debug__ and set(sys.argv[1:])<={'--local','--deep'}
    for line in (BASE/'reference/SHA256SUMS.txt').read_text().splitlines():
        h,k=line.split()
        assert digest(BASE/'reference'/k)==h
    assert digest(BASE/'rerun-history.csv')==digest(BASE/'reference/history.csv')
    if (RESULT/'manifest.json').exists():
        assert read(RESULT/'manifest.json')=={f.name:digest(f) for f in RESULT.iterdir() if f.name!='manifest.json'}
        assert digest(RESULT/'rules.json')==RULE
        assert {p.name:digest(p) for p in BASE.glob('*.py')}==read(RESULT/'sources.json')
    arithmetic()
    if '--local' in sys.argv or '--deep' in sys.argv:local()
    if '--deep' in sys.argv:sealed()
