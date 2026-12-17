"""Portable independent verifier. Only NumPy and the supplied reference. No runner imports."""
from pathlib import Path
from itertools import combinations,product,permutations
import csv,json,gzip,hashlib,sys
import numpy as np
from reference import depth15

ROOT=Path(__file__).resolve().parent
P=ROOT/'results'
def js(p):
    buf=p.read_bytes()
    return json.loads(gzip.decompress(buf) if p.suffix=='.gz' else buf)
def rows(name):
    with (P/name).open(encoding='utf-8',newline='') as stream:return list(csv.DictReader(stream))
def h(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def close(x,y):np.testing.assert_allclose(x,y,rtol=1e-11,atol=1e-11)
def expect_error(f):
    try:f()
    except (AssertionError,ValueError,IndexError):return
    raise AssertionError('axis fault escaped')
def address(a):
    return sorted((tuple(t),int(a[t])) for t in np.ndindex(a.shape))
def compare(data,truth):
    for position,expected in truth:assert int(data[position])==expected
def sentinel():
    # Swap every pair, including equal-length axes. Separate all five digits.
    for shape in [(2,2,2,2,2),(3,2,2,7,4)]:
        a=np.zeros(shape,dtype=int);expected=[]
        for w,e,b,p,k in product(*map(range,shape)):
            a[w,e,b,p,k]=10000*w+1000*e+100*b+10*p+k
            expected.append(((w,e,b,p,k),int(str(100000+10000*w+1000*e+100*b+10*p+k)[1:])))
        compare(a,expected)
        for j,k in combinations(range(5),2):
            expect_error(lambda:compare(a.swapaxes(j,k),expected))
        for j in range(5):expect_error(lambda:compare(np.flip(a,j),expected))
    # An asymmetric 3-way tie and a unique final winner.
    for d in (3,5):
        n=4**d;levels=[np.ones((2,4**k)) for k in range(1,d+1)]
        levels[-1][0,[n-3,1,n//2]]=-1
        levels[-1][1,n-2]=-1
        v=depth15.strategies(levels)
        assert list(v['X'+str(d)])==[1,n-2]
        assert all(a.shape==(2,) for a in v.values())
def choose(a):
    pred=a['pred'];n=3 if a['loss'].shape[-2]==64 else 5
    sections=np.cumsum([4**j for j in range(1,n)])
    levels=np.split(pred,sections,axis=-1)
    answer=depth15.strategies(levels)
    for i,label in enumerate(a['methods']):np.testing.assert_array_equal(a['path'][...,i],answer[label])
    # Blind every prohibited layer separately at every decision. Re-score each visible prefix.
    horizons={3:[[1,1,1],[3,2,1]],5:[[1,1,1,1,1],[3,3,3,2,1],[4,4,3,2,1],[5,4,3,2,1],[5,3,3,2,1]]}
    assert list(a['methods'])==(['G','X3'] if n==3 else ['G','R3','R4','X5','H53'])
    for i,schedule in enumerate(horizons[n]):
        target=a['path'][...,i].ravel().astype(int)
        for j,steps in enumerate(schedule):
            stop=j+steps;prefix=target//4**(n-j)
            v=levels[stop-1].reshape(len(prefix),4**j,4**steps)
            decision=np.argmin(v[np.arange(len(prefix)),prefix],axis=1)//4**(steps-1)
            np.testing.assert_array_equal(decision,target//4**(n-j-1)%4)
    return n
def sets(tag,a,worlds):
    n=choose(a);width=4**n
    assert list(a['models'])==(['A','Ae','B','C','D'] if n==3 else ['D'])
    assert list(a['seeds'])==[91061,92317,93871]
    assert (np.diff(a['world'])>0).all()
    axes=js(P/(tag+'-axes.json'))['axes']
    assert axes['loss']==axes['dead']==['world','enemy','fold','path','key']
    assert axes['pred']==['world','model','init','enemy','node'] and axes['path']==['world','model','init','enemy','method']
    for key,v in a.items():assert v.ndim==len(axes[key])
    assert a['loss'].shape==(len(a['world']),2,2,width,4)
    assert np.array_equal(a['loss']==-32768,a['dead']==-1)
    assert np.isin(a['dead'],[-1,0,1]).all()
    for i,w in enumerate(a['world']):
        spec=worlds[w]
        assert spec['tag']==tag and a['matrix'][i]==spec['matrix'] and a['act'][i]==spec['act']
        assert list(a['uniform'][i])==spec['uniform']
        assert list(a['enemy'][i])==[q['enemy'] for q in spec['enemies']]
        for e in range(2):
            union=set(a['path'][i,:,:,e].ravel())
            assert sorted(union)==spec['union'][e]
            need=list(range(64)) if spec['matrix'] else sorted(union|set(spec['uniform']))
            assert spec['paths'][e]==need==list(np.where(a['planned'][i,e])[0])
    return n
def binding(a,label):
    m,q=label.split('.')
    return a['path'][:,list(a['models']).index(m),:,:,list(a['methods']).index(q)]
def terminal(a,i,j,b,idx):
    d=a['loss'][i,j,b,idx]
    return None if -32768 in d else int(d.astype('i8').sum())
def recompute(a,left,right):
    v=binding(a,left);u=binding(a,right);keep={};part={}
    for i,w in enumerate(a['world']):
        diffs=np.empty((2,3,2),dtype=np.int64);ok=True
        for b,l,j in np.ndindex(2,3,2):
            x=terminal(a,i,j,b,v[i,l,j]);y=terminal(a,i,j,b,u[i,l,j])
            if x is None or y is None:ok=False;break
            diffs[b,l,j]=x-y
        if ok:
            keep[w]=int(diffs.sum())/48
            part[w]=diffs/4
    return keep,part
def stats(tag,a,summary):
    expected={k:tuple(v) for k,v in js(P/'preregister.json')['spec']['pairs'][tag].items()}
    checks={'P0-3':('D.G','D.X3'),'P0-5':('D.R3','D.X5'),'P0-V':('Ae.X3','D.X3')}
    pairs={(r['contrast'],int(r['world'])):r for r in rows('paired.csv') if r['panel']==tag}
    folds={};deltas={};groups={}
    for k,(x,y) in expected.items():
        if k in checks:assert (x,y)==checks[k]
        d,v=recompute(a,x,y)
        assert set(d)=={w for (name,w) in pairs if name==k}
        deltas[k]=d;folds[k]=v
        groups.setdefault(tuple(sorted(d)),[]).append(k)
    statuses={}
    for ids,names in groups.items():
        raw=np.array([[deltas[k][j] for k in names] for j in ids])
        if len(ids)<2:continue
        z=depth15.bootstrap(np.array(ids),raw,150003 if tag=='T' else 150005)
        for k,row,vals in zip(names,z,raw.T,strict=True):
            obs=summary['effects'][k]
            assert len(ids)==obs['n'] and int((vals==0).sum())==obs['tied']
            assert int((vals>0).sum())==obs['improved'] and int((vals<0).sum())==obs['worse']
            close(row[:3],[obs['mean']]+obs['ci95'])
            b=np.array([folds[k][w] for w in ids])
            close(b.mean(axis=(0,2,3)),obs['folds'])
            close(b.mean(axis=(0,1,3)),obs['seeds'])
            cutoff=sorted(vals)[:-2]
            if cutoff:close(np.mean(cutoff),obs['remove2'])
            for j,w in enumerate(ids):
                r=pairs[k,w]
                close([float(r[t]) for t in ('delta','foldA','foldB')],[vals[j],b[j,0].mean(),b[j,1].mean()])
                close(float(r['omit']),np.delete(vals,j).mean())
            for act in (1,2):
                v=[deltas[k][w] for w in ids if a['act'][np.searchsorted(a['world'],w)]==act]
                section=obs['act'+str(act)]
                assert section['n']==len(v)
                if v:close(section['mean'],np.mean(v))
            if k in checks:
                close(row[3:],obs['adjusted'])
                enough=js(P/'summary.json')['finished'] and len(ids)>=40 and np.count_nonzero(vals)>=10
                rule=('confirmed' if row[3]>0 and min(obs['folds'])>0 else 'unconfirmed') if enough else 'insufficient'
                assert rule==obs['status']
                statuses[k]=rule
    if tag=='F':
        for w in set(deltas['P0-5'])&set(deltas['first'])&set(deltas['second']):
            close(deltas['P0-5'][w],deltas['first'][w]+deltas['second'][w])
        r,x,m=(binding(a,t) for t in ('D.R3','D.X5','D.H53'))
        assert np.all(x//256==m//256) and np.all((x//256!=r//256)|(m==r))
        pred=a['pred'][:,0,:,:,-1024:]
        for idx in np.ndindex(x.shape):
            assert pred[idx][r[idx]]>=pred[idx][x[idx]]==pred[idx].min()
    return dict(statuses=statuses,worlds=len(a['world']),pairs=len(pairs),actions=int(a['path'].size))
def calibration(a):
    checks=0
    for r in rows('calibration_questions.csv'):
        i=int(np.searchsorted(a['world'],int(r['world'])));e=['elite','boss'].index(r['tier'])
        assert r['enemy']==a['enemy'][i,e]
        m=list(a['models']).index(r['model'])
        index=list(range(64)) if r['sample']=='matrix' else a['uniform'][i].tolist()
        p=a['pred'][i,m,:,e,-64:].astype('float64')[:,index]
        y=np.array([[a['loss'][i,e,b,j].mean() for j in index] for b in [0,1]])
        total=np.multiply(p-y[0],p-y[1]).mean()
        local=np.mean([np.cov(x-y[0],x-y[1],ddof=int(len(index)==4))[0,1] for x in p])
        if len(index)==4:local*=63/64
        else:
            val=np.mean([y[1,np.argmin(y[0])],y[0,np.argmin(y[1])]])
            close(val,float(r['cross_loss']))
            joint=y.mean(0)
            def rank(x,y):
                products=np.sign(x[:,None]-x)*np.sign(y[:,None]-y)
                return .5+products.sum()/(2*64*63)
            close(float(r['rank']),np.mean([rank(x,joint) for x in p]))
            close(float(r['fold_rank']),rank(y[0],y[1]))
        close([total,local,total-local],[float(r[k]) for k in ['MSE','local','common']])
        checks+=1
    return checks
def verify():
    sentinel()
    q=js(P/'questions.json.gz');r=js(P/'summary.json');w={x['seed']:x for x in q['worlds']}
    assert len(w)==len(q['worlds'])
    matrix=js(P/'dose.json')['matrix']
    for act in [1,2]:
        group=sorted([x for x in w.values() if x['tag']=='T' and x['act']==act],key=lambda t:t['order'])
        assert [x['seed'] for x in group if x['matrix']]==[x['seed'] for x in group[:matrix//2]]
    out={};used=0
    for tag in 'FT':
        with np.load(P/(tag+'.npz'),allow_pickle=False) as f:a={k:f[k] for k in f}
        sets(tag,a,w)
        assert set(a['world'])=={s for s in w if w[s]['tag']==tag}
        out[tag]=stats(tag,a,r['panels'][tag]);used+=int((a['dead']>=0).sum())
        if tag=='T':out['calibration_rows']=calibration(a)
    assert used==r['measurements']['total']['battles']
    if (P/'manifest.json').exists():
        for name,hash_value in js(P/'manifest.json').items():assert h(P/name)==hash_value,name
    out.update(verified_battles=used,summary=h(P/'summary.json'),verifier=h(Path(__file__)),reference=h(ROOT/'reference/depth15.py'))
    return out
if __name__=='__main__':
    if '--test' in sys.argv:sentinel();print('OK: 30 asymmetric transposition/reversal faults rejected')
    else:print(json.dumps(verify(),indent=2))
