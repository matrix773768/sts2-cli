"""Second numeric implementation. Only the standard library and NumPy. No producer imports."""
import sys,csv,hashlib,json,gzip,random,itertools
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
HERE=Path(__file__).resolve().parent
RES=HERE/'results'
REPO=HERE.parents[1]
ASSETS=REPO.parent/'sts2-assets'
JOB=ASSETS/'experiment-logs/outer-replay-13a/main'
RP12=HERE.with_name('outer-replay-12')/'results'
def text(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def get(f):return text(RES/f)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(f):
    with (RES/(f+'.csv')).open(encoding='utf8',newline='') as file:return list(csv.DictReader(file))
def npz(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)
tests=0
def check(row,**values):
    global tests
    for name,v in values.items():
        assert np.isclose(float(row[name]),v,atol=1e-8,rtol=0),(name,row['model'],row[name],v)
        tests+=1
def interval(v):
    n=len(v)
    freq=np.random.default_rng(130012).multinomial(n,[1/n]*n,size=10000)
    return np.percentile((freq@v)/n,[2.5,97.5],axis=0)
def files():
    pin=text(HERE/'reference/checksums.json')
    for name,h in pin['files'].items():
        f=REPO/'docs/outer-replay-13a-contract.md' if name=='REPLAY13.md' else HERE/'reference'/name
        assert sha(f)==h
        if name.startswith('results/'):assert sha(HERE/'recomputed'/f.name)==h
    for f in [RP12/'panel.npz',RP12/'questions.json.gz']:
        assert text(RP12/'manifest.json')[f.name]==sha(f)
    assert get('scoring.json')['policy']=='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
    if (RES/'manifest.json').is_file():
        assert get('manifest.json')=={p.name:sha(p) for p in RES.iterdir() if p.name!='manifest.json'}
        assert get('sources.json')=={p.name:sha(p) for p in HERE.glob('*.py')}
def one():
    z=npz(RP12/'panel.npz');s=npz(RES/'scores0.npz')
    raw=get('inputs0.json.gz')
    scores=s['prediction']
    for a,m in enumerate(z['models']):np.testing.assert_array_equal(z['predicted'][:,a],scores[:,:,list(s['models']).index(m)].swapaxes(1,2))
    ix=[i for i,k in enumerate(z['world']) if k!=1841300213]
    ids=sorted({int(z['world'][k]) for k in ix})
    assert len(ids)==163 and len(ix)==288
    q=defaultdict(list)
    for i in ix:
        row=raw[i];assert row['seed']==z['world'][i]
        l,r=z['net'][i].mean(-1)
        u=scores[i]
        a=u-l[:,None,None,:];b=u-r[:,None,None,:]
        h=row['history']
        q[row['seed']].append(np.stack([(a*b).mean((0,2,3)),(a.mean(-1)*b.mean(-1)).mean((0,2)),
                                     (a[...,h]*b[...,h]).mean((0,2))]))
    vals=np.stack([np.mean(q[k],0) for k in ids])
    conf=interval(vals[:,0,:1]-vals[:,0]);full,offset,hist=vals.mean(0)
    for r in read('absolute'):
        if r['scope']=='all' and r['target']=='both':
            a=list(s['models']).index(r['model'])
            if r['sample']=='equal4':
                check(r,mse=full[a],common=offset[a],local=full[a]-offset[a],gain_lo=conf[0,a],gain_hi=conf[1,a])
            else:check(r,mse=hist[a])
    # Rebuild pairs from bins, not a triangular index over all rows.
    ranks=read('rank')
    for j,name in enumerate(['elite','boss']):
        bins=defaultdict(list)
        for i in ix:
            t=raw[i];bins[t['act'],t['slot'],t['enemies'][j]].append(i)
        edges=[]
        for group in bins.values():
            for i,k in itertools.combinations(group,2):
                a,b=raw[i],raw[k]
                if a['seed']==b['seed']:continue
                u,v=a['history'],b['history']
                m=z['net'][i,:,j,u].mean()-z['net'][k,:,j,v].mean()
                label=(scores[i,j,:,:,u]-scores[k,j,:,:,v])*m
                score=((label>0)+.5*(label==0)).mean(1)
                edges.append((ids.index(a['seed']),ids.index(b['seed']),score))
        rank=np.mean([t for _,_,t in edges],0)
        # Quadratic form for resampling with zero diagonal.
        mat=np.zeros((len(ids),len(ids)));den=mat.copy()
        for i,k,v in edges:
            mat[i,k]+=v[1]-v[0];den[i,k]+=1
        n=len(ids)
        mult=np.random.default_rng(130012).multinomial(n,[1/n]*n,size=10000).astype(float)
        def times(x):return ((mult@x)*mult).sum(1)
        lo,hi=np.quantile(times(mat)/times(den),[.025,.975])
        for r in ranks:
            if (r['target'],r['stage'],r['subset'])==(name,'pooled','all'):
                check(r,rank=rank[list(s['models']).index(r['model'])],pairs=len(edges))
                if r['model']=='Mix-Card':check(r,gain_lo=lo,gain_hi=hi)
def paths(n):
    items=get('inputs%d.json.gz'%n);scores=npz(RES/f'scores{n}.npz')
    z=npz(RES/f'observed{n}.npz')
    allrows=defaultdict(list)
    table={ (t['bucket'],t['model']):t for file in ['methods','distance','terminal'] for t in read(file)
           if t['panel']==str(n) and t['scope']=='all' and t['target']=='both'}
    direct=[]
    for i in np.argsort(z['world']):
        t=items[i];assert t['seed']==z['world'][i]
        p=scores['prediction'][i]
        y=z['loss'][i].mean(-1);truth=y.mean(1)
        q=p[...,20:];mid=truth[:,None,None,:]
        half=(y[:,0]-y[:,1])[:,None,None,:]/2
        err=q-mid
        mse=(err**2-half**2).mean(-1)
        com=err.mean(-1)**2-half.mean(-1)**2
        allrows['paths'].append(np.stack([mse,com,mse-com]).mean((1,3)))
        # Independent distance through multiset intersection, no stored bins.
        decks=[];seq=[]
        for k in range(64):
            acts=[k//16,k//4%4,k%4]
            decks.append(Counter(t['permanent'][j][a] for j,a in enumerate(acts) if a<3))
            seq.append(acts)
        pairs=defaultdict(list)
        for a in range(1,64):
            for b in range(a):
                d=sum(x!=v for x,v in zip(seq[a],seq[b]))
                e=max(decks[a].total(),decks[b].total())-(decks[a]&decks[b]).total()
                assert (e==0)==(t['endpoints'][a]==t['endpoints'][b])
                for k in ('all','d'+str(d),'edit'+str(e)):pairs[k].append((a,b))
        for k,idx in pairs.items():
            if k=='edit0':continue
            a,b=np.array(idx).T
            dif=q[...,a]-q[...,b]
            obs=y[...,a]-y[...,b]
            val=obs.mean(1)[:,None,None]
            noise=((obs[:,1]-obs[:,0])/2)[:,None,None]**2
            mult=dif*val
            gap=((dif-val)**2-noise).mean((0,2,3))
            rank=((mult>0)+.5*(mult==0)).mean((0,2,3))
            save=np.where(dif>0,val/2,np.where(dif<0,-val/2,0)).mean((0,2,3))
            allrows[k].append(np.stack([gap,rank,save,np.repeat((val**2-noise).mean(),len(rank))]))
        loss=defaultdict(list)
        for j,k in itertools.product(range(2),range(3)):
            a=p[j,:,k,:4].argmin(1)
            b=np.array([p[j,h,k,4+4*u:8+4*u].argmin() for h,u in enumerate(a)])
            base=16*a+4*b
            greedy=[u+q[j,h,k,u:u+4].argmin() for h,u in enumerate(base)]
            exact=q[j,:,k].argmin(1)
            m=np.zeros(len(a),int)
            for axis,step in enumerate([16,4,1]):
                # Preserve the original summation order for exact ties.
                dims=tuple(v+1 for v in range(3) if v!=axis)
                m+=step*q[j,:,k].reshape(-1,4,4,4).mean(dims).argmin(1)
            for key,path in zip('MGX',[m,greedy,exact]):loss[key].append(truth[j,path])
        for key,x in loss.items():
            avg=np.mean(x,0)
            allrows[key].append(np.stack([avg,truth.mean()-avg,truth[:,t['history']].mean()-avg,avg[0]-avg]))
    for key,values in allrows.items():
        a=np.stack(values)
        fields=['mse','common','local'] if key=='paths' else ['loss','uniform_hp','history_hp','vs_V7'] if key in ('M','G','X') else ['gap_mse','rank','hp','signal']
        m=a.mean(0)
        ci=interval(a[:,3]) if key in ('M','G','X') else None
        for i,arm in enumerate(scores['models']):
            r=table[key,arm]
            check(r,**dict(zip(fields,m[:,i])))
            if ci is not None:check(r,vs_V7_lo=ci[0,i],vs_V7_hi=ci[1,i])
def extra():
    actions=read('actions')
    t=get('inputs12.json.gz');y=npz(RES/'observed12.npz')['loss'].mean(-1)
    lookup={(a['seed'],e):(i,j) for i,a in enumerate(t) for j,e in enumerate(a['enemies'])}
    act=defaultdict(list)
    seq=list(itertools.product(range(4),repeat=3))
    for r in actions:
        i,j=lookup[int(r['seed']),r['enemy']]
        k=int(r['path'])
        indices=[u for u,path in enumerate(seq) if all((a==3)==(b==3) for a,b in zip(path,seq[k]))]
        m=y[i,j][:,indices].mean()
        check(r,pattern_mean=m,loss=y[i,j,:,k].mean())
        act[r['model'],r['method']].append(m-float(r['loss']))
    for r in read('matched_choices'):
        key=r['model'],r['method']
        if r['panel']=='12' and r['target']=='both' and key in act:check(r,same_pattern=np.mean(act[key]))
    q=npz(RES/'scores12.npz')['prediction'][:,:,1,:,20:]
    diff=[];classes=[]
    grouping=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for i,row in enumerate(t):
        fp=row['endpoints']
        classes.append(len(set(fp)))
        a,b=np.triu_indices(64,1)
        slots=np.array([fp[u]!=fp[v] for u,v in zip(a,b)])
        raw=npz(RES/'observed12.npz')['loss'][i]
        diff.extend((raw[:,:,a[~slots]]-raw[:,:,b[~slots]]).ravel())
        for e in range(2):
            signed=(q[i,e][:,a[slots]]-q[i,e][:,b[slots]])
            folds=(y[i,e][:,a[slots]]-y[i,e][:,b[slots]])
            for first,second in [folds,folds[::-1]]:
                groups=np.searchsorted([0,5,15],abs(first))
                for label,name in enumerate(['zero','0to5','5to15','above15']):
                    where=groups==label
                    if not where.any():continue
                    rank=.5+.5*np.sign(signed[:,where]*second[where]).mean()
                    grouping[name][i][e].append(rank)
    same=get('same_query.json')
    assert len(diff)==same['keys'] and np.count_nonzero(diff)==same['different']
    assert max(abs(np.array(diff)))==same['max'] and sum(classes)==984
    for r in read('margins'):
        if (r['panel'],r['target'],r['model'])==('12','both','Mix-Card'):
            group=grouping[r['bin']]
            vals=[np.mean([np.mean(a) for a in row.values()]) for row in group.values()]
            check(r,worlds=len(group),rank=np.mean(vals))
def linked(ref):
    f=ASSETS/ref['path']
    assert f.resolve().is_relative_to(ASSETS.resolve()) and f.stat().st_size==ref['bytes'] and sha(f)==ref['sha256']
    return text(f)
def local():
    gen=random.Random(130012)
    scanned=0
    # Independent path. No check12 imports and no decoder-produced raw matrices.
    for n in [0,12,11,10]:
        items=get('inputs%d.json.gz'%n)
        if not n:
            z=npz(RP12/'panel.npz')
            y=z['net'].swapaxes(1,2);dead=z['dead'].swapaxes(1,2)
        else:
            z=npz(RES/f'observed{n}.npz')
            y=z['loss'];dead=z['dead']
        src=n or 12
        root=ASSETS/f'experiment-logs/outer-replay-{src}'/('night-v3' if src==12 else 'main')
        assert get(f'receipts{src}.json')['closed']==sha(root/'closed.json')
        lookup={t['id']:i for i,t in enumerate(items)}
        for j,phase in enumerate(('TA','TB') if n==12 else ('A','B')):
            if src==12:
                refs=text(root/f'batches/{phase}.json.gz')['refs']
            else:
                data=text(HERE.with_name('outer-replay-'+str(n))/f'results/observations-{phase}.json.gz')
                refs=[h['receipt'] for b in data['blocks'] for h in b['shards'] if h['task']['depth']==3]
            for ref in gen.sample([r for r in refs if r['path'].endswith('.receipt')],3):
                rec=linked(ref);e=linked(rec['payload'])
                task=e['cfg']['task'];i=lookup[task['id']];k=items[i]['enemies'].index(task['enemy'])
                assert len(e['records'])==32
                for rr in e['records']:
                    idx=0
                    for a in task['moves'][rr['a']]:idx=4*idx+a
                    proof=rr['proof']
                    combat=proof['fight'];start=proof['entry']['entry_hp']
                    assert proof['verified'] and not proof['invalid'] and start==items[i]['cap']
                    assert task['enemy']==combat['enc'] and proof['query']['hp']=='full'
                    assert start-(combat['hp'] if combat['win'] else 0)==y[i,k,j,idx,rr['k']]
                    assert int(not combat['win'])==dead[i,k,j,idx,rr['k']]
                    scanned+=1
    assert scanned==768
    print('direct native record sample',scanned,flush=True)
def sealed():
    seal=text(JOB/'closed.json')
    assert seal['active_after']==0 and not seal['automatic_promotion'] and seal['manifest']==sha(RES/'manifest.json')
    assert seal['inventory']==sha(JOB/'inventory.json')
    assert text(JOB/'inventory.json')=={f.relative_to(JOB).as_posix():sha(f) for f in JOB.rglob('*') if f.is_file() and f.name not in ('inventory.json','closed.json')}
    assert seal['reference']==sha(HERE/'reference/checksums.json')
    assert get('cost.json')['min_free']>110_000_000_000
    assert all(int(r['active_after'])==0 for r in read('jobs'))
    print('closed set and hashes OK',sha(JOB/'closed.json'))
if __name__=='__main__':
    assert __debug__ and set(sys.argv[1:])<={'--local','--deep','--single'}
    files();one()
    if '--single' not in sys.argv:
        for n in [12,11,10]:paths(n)
        extra()
        if '--local' in sys.argv or '--deep' in sys.argv:local()
        if '--deep' in sys.argv:sealed()
    print('independent scalar checks',tests,flush=True)
