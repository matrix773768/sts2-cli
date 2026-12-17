"""Read-only second implementation. Requires only NumPy, Python and the two published result trees.
--deep additionally checks private checkpoint and closure evidence with no engine or CUDA imports.
"""
import argparse,csv,gzip,json,math,hashlib
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
P=ROOT/'results'
B=ROOT.with_name('outer-replay-13b')/'results'
BASE='9dfcef4d81ec864b199410ef858bce23fa71b60c85da9a50a424b3efe497a233'
SEED=[91061,92317,93871]
POINTS=[0,562,1125,1687,2250,2812,3374,3937,4499]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while block:=f.read(1048576):h.update(block)
    return h.hexdigest()
def get(f):
    blob=f.read_bytes()
    return json.loads(gzip.decompress(blob) if f.suffix=='.gz' else blob)
def rows(n):
    with (P/(n+'.csv')).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def eq(a,b):
    np.testing.assert_allclose(np.asarray(a,dtype=float),np.asarray(b,dtype=float),rtol=0,atol=2e-9)
def check_inputs():
    assert __debug__ and sha(P/'protocol.json')==BASE
    c=get(P/'protocol.json')
    assert c['points']==POINTS and c['cfg']['seeds']==SEED and c['tier']=='L' and len(c['runs'])==24
    assert c['beta']==2**(-1/128) and c['steps']==4499
    evidence=get(P/'evidence.json')
    for name,d in [(P,c['sources']),(ROOT,c['scripts']),(ROOT/'reference',evidence['reference'])]:
        assert all(sha(name/f)==h for f,h in d.items())
    assert sha(ROOT/'historical-replay.txt')==evidence['history']
    assert sha(B/'manifest.json')==evidence['manifest']
    assert (ROOT/'reference/archive.sha256').read_text().split()[0]==c['initial']['archive']
    prior=get(B/'manifest.json')
    for name in ('held.npz','transfer.npz','roots.json.gz','membership.json.gz'):assert sha(B/name)==prior[name]
    m=get(B/'membership.json.gz')
    plans=get(P/'paired-indices.json')
    assert len(m)==23992 and all(i+1==v['index'] for i,v in enumerate(m))
    def cell(i):
        a=m[i-1]
        return a['source'],a['act'],(a['floor']-1)//4,a['enemy']
    target=sorted(map(cell,range(1,11997)))
    for pair in plans['plans']:
        w,d=[pair[k]['indices'] for k in ('wide','dense')]
        for ids,k in ((w,'wide'),(d,'dense')):
            assert len(ids)==len(set(ids))==11996 and min(ids)>=1 and max(ids)<=23992
            assert sorted(map(cell,ids))==target
            digest=hashlib.sha256((np.array(ids,dtype='<i8')-1).tobytes()).hexdigest()
            assert digest==c['allocation'][k+str(pair['salt'])]
        assert list(map(cell,w))==list(map(cell,d))
        assert len({m[i-1]['seed'] for i in w})>=1.25*len({m[i-1]['seed'] for i in d})
    print('contract, sampling, prior identities OK',flush=True)
    return c
def monitor(c):
    with np.load(P/'updates.npz') as a:trace,rates=a['trace'],a['rates']
    assert trace.shape==(24,4499,4) and np.isfinite(trace).all()
    assert rates.shape==(24,4499,2)
    factors=np.where(np.arange(1,4500)>2250,.55+.45*np.cos(np.pi*(np.arange(1,4500)-2250)/2249),1.)
    fits=rows('fits')
    curve=rows('curve')
    stops=rows('stopping')
    assert len(fits)==24 and len(stops)==48 and len(curve)==432
    selected={}
    for i,(pool,s,arm) in enumerate(c['runs']):
        x=fits[i]
        assert (pool,s,arm)==(x['pool'],int(x['seed']),x['arm'])
        assert int(x['exposures'])==143968 and int(x['clipped'])==sum(trace[i,:,3]>2.)
        assert int(x['skipped'])==int(x['nonfinite'])==0 and x['indices']==c['allocation'][pool]
        ratio=factors if arm=='B' else np.ones_like(factors)
        np.testing.assert_allclose(rates[i],ratio[:,None]*[.0001,.00035],rtol=1e-14,atol=0)
        if arm=='B' and pool in ('full','half'):
            assert x['initial']==fits[i-1]['initial'] and x['draw']==fits[i-1]['draw']
            assert np.array_equal(trace[i,:2250],trace[i-1,:2250])
        for g in ('AC' if arm=='A' else 'BD'):
            a=[r for r in curve if r['group']==g and int(r['run'])==i]
            assert list(map(int,[r['step'] for r in a]))==POINTS
            best=min(a[1:],key=lambda r:float(r['dev']))
            pick,=[v for v in stops if v['group']==g and int(v['seed'])==s and v['pool']==pool]
            assert best['weight']==pick['hash'] and best['step']==pick['step']
            selected[i,g]=POINTS.index(int(pick['step']))
    return selected

@lru_cache(None)
def draws(n):return np.random.default_rng(140014).choice(n,size=(10000,n))
def ci(v):
    return [np.mean(v),*np.percentile(v[draws(len(v))].mean(1),[2.5,97.5])]
def actions(z):
    # Recover a greedy base-4 path from level order, with stable ties.
    pick=lambda x:np.argsort(x,kind='stable',axis=-1)[...,0]
    path=pick(z[...,:4])
    if z.shape[-1]==4:return path[...,None]
    for start in (4,20):
        pos=start+4*path[...,None]+np.arange(4)
        path=4*path+pick(np.take_along_axis(z,pos,axis=-1))
    return np.stack([pick(z[...,20:]),path],-1)
def direct(z,y):
    # z is seed x world x enemy x path. De-noise by subtracting half-difference squared.
    k=y.shape[3]
    l,h=y.mean(-1).transpose(1,0,2,3)
    m=(h+l)/2
    diff=(h-l)/2
    allp=np.concatenate([z,z.mean(0,keepdims=True)],0)
    chosen=actions(allp)
    p=allp[...,-k:]
    residual=p-m
    center=residual.mean(-1)
    mean_d=diff.mean(-1)
    fetch=lambda data,c:np.take_along_axis(data[None],c[...,None],-1)[...,0]
    x=chosen[...,0]
    values=dict(mse=np.mean(residual**2-diff**2,-1),common=center**2-mean_d**2,
        local=residual.var(-1)-diff.var(-1),bias=center,foldA=np.mean((p-l)**2,-1),foldB=np.mean((p-h)**2,-1),
        span=p.max(-1)-p.min(-1),x=fetch(m,x),xA=fetch(l,x),xB=fetch(h,x),
        gap=np.diff(np.partition(p,1,axis=-1)[...,:2],axis=-1)[...,0])
    if k==64:
        values['g']=fetch(m,chosen[...,1])
        values['x_over_g']=values['g']-values['x']
    i,j=np.tril_indices(k,-1)
    prod=(p[...,i]-p[...,j])*(m[...,i]-m[...,j])
    values['rank']=((prod>0)+.5*(prod==0)).mean(-1)
    per={s:v[:3].mean(-1) for s,v in values.items()}
    raw={s:v[:3].mean(0) for s,v in values.items()}
    raw.update({'ensemble_'+s:v[3] for s,v in values.items()})
    pairs=p[[0,0,1]]-p[[1,2,2]]
    raw.update(spread=(pairs**2).mean(-1).sum(0)/9,spread_common=(pairs.mean(-1)**2).sum(0)/9,
               spread_local=pairs.var(-1).sum(0)/9)
    return raw,per,x
def panel(c,selected,name):
    summary=get(P/'summary.json')
    assert summary['protocol']==BASE and summary['stopping']==sha(P/'stopping.csv')
    with np.load(B/(name+'.npz')) as d:
        w=d['world'];old=d['pred'];y=d['loss']
    assert list(w)==sorted(set(w)) and len(w)==(117 if name=='held' else 23)
    with np.load(P/(name+'.npz')) as d:
        scores=d['pred']
        assert np.array_equal(w,d['world']) and np.array_equal(d['step'],POINTS)
        assert np.array_equal(actions(scores),d['action'])
    saved=np.load(P/(name+'_worlds.npz'))
    assert np.array_equal(saved['world'],w)
    lookup={s:i for i,s in enumerate(saved['models'])}
    fields={s:i for i,s in enumerate(saved['fields'])}
    world=saved['values']
    def subset(n):
        return [r for r in rows(n) if r['panel']==name and r['scope']=='all' and r['target']=='both']
    stats={(r['step'],r['model']):r for r in subset('metrics')}
    seeds={(r['model'],int(r['seed'])):r for r in subset('seeds') if r['step']=='4499'}
    pairs=[r for r in subset('comparisons') if r['step']=='4499']
    assert len(stats)==160 and len(pairs)==18 and len(seeds)==48
    for index,point in enumerate(POINTS+['early']):
        groups={}
        for j,(p,s,arm) in enumerate(c['runs']):
            for a,letter in enumerate('AC' if arm=='A' else 'BD'):
                v=scores[j,selected[j,letter] if point=='early' else index,a]
                if point==0:assert np.array_equal(v,old[:,4,SEED.index(s)])
                if point==4499 and letter=='A':assert np.array_equal(v,old[:,3 if p=='full' else 2,SEED.index(s)])
                groups.setdefault(p+'/'+letter,{})[s]=v
        if point==4499:
            vectors={};decisions={};per_model={}
        for ident,part in groups.items():
            raw,pers,choice=direct(np.stack([part[s] for s in SEED]).astype(float),y)
            r=stats[str(point),ident]
            eq([r[k] for k in raw],[z.mean() for z in raw.values()])
            if point==4499:
                eq([world[:,lookup[ident],:,fields[k]] for k in raw],list(raw.values()))
                assert np.array_equal(choice.transpose(1,0,2),saved['choice'][:,lookup[ident]])
                for j,s in enumerate(SEED):
                    data=seeds[ident,s]
                    eq([data[k] for k in pers if k in data],[v[j].mean() for k,v in pers.items() if k in data])
                vectors[ident]={k:v.mean(-1) for k,v in raw.items()}
                decisions[ident]=choice
                per_model[ident]=pers
    saved.close()
    for r in pairs:
        a,b=r['left'],r['right']
        changes=decisions[a]!=decisions[b]
        eq([r['switch'],r['ensemble_switch']],[changes[:3].mean(),changes[3].mean()])
        for k in vectors[a]:
            if k not in r or not r[k]:continue
            v=vectors[a][k]-vectors[b][k]
            if k in ('rank','x_over_g'):v=-v
            eq(r[k],v.mean())
            if k+'_lo' in r and r[k+'_lo']:eq([r[k],r[k+'_lo'],r[k+'_hi']],ci(v))
    for r in subset('interactions'):
        if r['step']!='4499':continue
        for k in ('mse','common','local','x','spread','ensemble_mse'):
            a,b,d,e=[vectors[r['pool']+'/'+t][k] for t in 'ABCD']
            eq([r[k],r[k+'_lo'],r[k+'_hi']],ci(b-e-a+d))
    a,b='full/A','full/D'
    for k in ('mse','x'):
        eq(summary[name][k],ci(vectors[a][k]-vectors[b][k]))
        eq(summary[name][k+'_seeds'],(per_model[a][k]-per_model[b][k]).mean(1))
    g=summary[name]
    if name=='held':
        assert g['retest']==(g['mse'][1]>0 and min(g['foldA'],g['foldB'])>0 and sum(t>0 for t in g['mse_seeds'])>=2)
    print(name,'checked',len(w),'worlds',len(stats),'readouts',len(pairs),'contrasts',g['mse'],g['x'],flush=True)

def raw_receipts():
    # Join the earlier native outcome receipts back to each element of the input tensor.
    root=ROOT.parents[2]/'sts2-assets'
    job=root/'experiment-logs/outer-replay-13b/main'
    assert sha(job/'closed.json')==get(P/'evidence.json')['previous']
    def loadref(r):
        path=root/r['path']
        assert path.stat().st_size==r['bytes'] and sha(path)==r['sha256']
        return get(path)
    count=0
    for name,keys in [('held',['A','B']),('transfer',['TA','TB'])]:
        with np.load(B/(name+'.npz')) as z:
            y=z['loss']
            dead=z['dead']
            ids={s:i for i,s in enumerate(z['world'])}
        origins={row['seed']:row for row in get(B/'roots.json.gz')[name]}
        seen=np.zeros(y.shape,bool)
        for f,phase in enumerate(keys):
            pack=get(job/f'batches/{phase}.json.gz')
            for call,ref in zip(loadref(pack['lock'])['tasks'],pack['refs'],strict=True):
                receipt=loadref(ref)
                s=call['seed']
                assert receipt['t']==call
                i=ids[s]
                e=origins[s]['enemies'].index(call['enemy'])
                for r in receipt['rows']:
                    moves=call['moves'][r['a']]
                    path=sum(4**k*digit for k,digit in enumerate(reversed(moves)))
                    pos=i,f,e,path,r['k']
                    assert not seen[pos] and origins[s]['cap']==r['cap']
                    assert y[pos]==r['cap']-(r['end'] if r['won'] else 0) and dead[pos]==1-r['won']
                    seen[pos]=True
        assert seen.all()
        count+=seen.size
    assert count==31040
    print('receipt join',count,flush=True)
    return count

def assets(c):
    base=ROOT.parents[2]/'sts2-assets/experiment-logs'
    folder=base/'outer-replay-14/main'
    assert sha(ROOT.parents[1]/'configs/rep-battle-official.json')==c['policy']
    assert sha(base/'outer-replay-13b/main/closed.json')==c['initial']['prev']
    assert sha(base/'outer-replay-12/night-v3/closed.json')==get(P/'evidence.json')['old']
    meta=get(folder/'closed.json')
    assert meta['policy']==c['policy'] and meta['manifest']==sha(P/'manifest.json')
    assert meta['code']==get(P/'sources.json') and meta['protocol']==BASE
    assert not meta['active_after'] and not meta['automatic_promotion'] and meta['elapsed_monotonic']<10800
    assert meta['inventory']==sha(folder/'inventory.json.gz')
    inventory=get(folder/'inventory.json.gz')
    paths={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
    assert paths==set(inventory)|{'closed.json','inventory.json.gz'}
    def file(name):
        p=folder/name
        assert [p.stat().st_size,sha(p)]==inventory[name],name
    with ThreadPoolExecutor(4) as pool:list(pool.map(file,inventory))
    snaps=rows('snapshots')
    assert len(snaps)==len({x['path'] for x in snaps})==216
    for r in snaps:assert inventory[r['path']]==[int(r['bytes']),r['sha256']]
    assert sha(folder/'selection.json')==get(P/'summary.json')['selection']==get(folder/'scores.json')['selection']
    assert get(folder/'selection.json')['time']<get(folder/'scores.json')['start']
    print('closed',len(inventory),'files',len(snaps),'checkpoint pairs OK',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--deep',action='store_true')
    ap.add_argument('--preseal',action='store_true')
    args=ap.parse_args()
    config=check_inputs()
    if not args.preseal:
        for name,where in (('manifest',P),('sources',ROOT)):
            index=get(P/(name+'.json'))
            actual={p.name for p in where.glob('*' if name=='manifest' else '*.py') if p.is_file()}-{'manifest.json'}
            assert set(index)==actual and all(sha(where/k)==h for k,h in index.items())
        assert get(P/'cold.json')['weights']==432
    choices=monitor(config)
    for tag in ('held','transfer'):panel(config,choices,tag)
    if args.deep:
        raw_receipts()
        assets(config)
    print('verified')
