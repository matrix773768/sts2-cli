"""Validation on the entire other fold. Input decisions and eligibility are separate."""
from rp_discover11 import *
from rules11 import mass,model_options,means
from stats11 import paired,sequence,split,variability
from collections import defaultdict
from statistics import fmean
from itertools import combinations
from functools import lru_cache
from metrics7 import groups

PANEL=('separate','elite','boss','shared','shared_elite','shared_boss','available')
ARMS11=('V7','M999-N','Abs','AbsQ')
CONTROL=('X8','G8','L8','M2','R8','L8_one','M2_one','R8_one','S25','S50','S75','skip','random')
CONTRASTS=[('M8','X8'),('M8','history'),('L8','M2'),('L8','M8'),('R8','M2'),('L8','R8'),
           ('R8','M8'),('L8_one','M2_one'),('L8_one','M8'),('R8_one','M2_one'),
           ('M8','random'),('M8','skip'),('M8','G8'),('X8','G8')]
CONTRASTS+=[(k,'history') for k in CONTROL]+[('S'+str(i),'M8') for i in (25,50,75)]
CONTRASTS+=[('M'+d,'X'+d) for d in ('1','2prefix','4')]
for a in ARMS11:
    CONTRASTS+=[(a+'-M',a+'-X'),(a+'-M','M8'),(a+'-X','X8'),(a+'-M','history'),(a+'-X','history')]
for d in ('M','X'):
    CONTRASTS+=[('AbsQ-'+d,'Abs-'+d),('AbsQ-'+d,'V7-'+d),('Abs-'+d,'V7-'+d)]
assert len(CONTRASTS)==len(set(CONTRASTS))
FIELDS=('hp','add','res','death_pp','disc','disc_add','disc_res','shared_ties_hp','skip_pct','tie_pct','size',
        'agreement_pct','outside_pct','all_skip_pct')
def panel():
    docs=setup('held')
    locks=[decision(g) for g in 'AB']
    for g,f in zip('AB',locks):
        assert f['fold']==g and f['evidence']==sha(R/f'observations-{g}.json.gz')
        assert f['lock']==sha(R/'held.json.gz')
    return docs,[arrays(observe(g)) for g in 'AB'],locks

def predicted(pred):
    by=defaultdict(dict)
    for t in pred['results']+pred['extra']['results']:
        if t['arm'] not in ARMS11:continue
        v=np.asarray(t['values'][-64:],dtype=np.float64)
        by[t['id'],t['enemy']][t['arm'],t['run']]=v
    return by
def plans(pred):
    index={}
    for v in pred['methods']+pred['extra']['results']:
        index[v['id'],v['enemy'],v['arm'],v['run']]=v['choices']
    return index

def prepare(data,folds,locks):
    p=data['lock']['prediction']
    model=predicted(p);prior=plans(p)
    actions=[{(x['id'],x['scope']):x['picks'] for x in f['decisions']} for f in locks]
    coverage=[];whole=[]
    for i,items in groupby(p['allocation'],key=lambda x:x['id']):
        items=list(items)
        w=items[0]['seed'];hist=number(items[0]['history'])
        assert len(items)==2 and hist==number(items[1]['history'])
        ok=[all((i,t['enemy'],3) in a for a in folds) for t in items]
        for t,good in zip(items,ok):
            e=t['enemy']
            coverage.append(dict(**t,eligible=int(good),whole=int(all(ok)),
                A=int((i,e,3) in folds[0]),B=int((i,e,3) in folds[1]),
                pre_A=int((i,e,2) in folds[0]),pre_B=int((i,e,2) in folds[1])))
        def entry(t):
            e=t['enemy'];role=t['tier'].lower()
            assert len(model[i,e])==len(ARMS11)*len(RUNS)
            for a,s in model[i,e]:assert prior[i,e,a,s]==model_options(model[i,e][a,s])
            return dict(t=t,e=e,m=model[i,e],acts=[f[i,role] for f in actions],
                        values=np.stack([f[i,e,3] for f in folds]))
        valid=[entry(t) for t,k in zip(items,ok) if k]
        shared=[f[i,'shared'] for f in actions] if all(ok) else []
        if valid:whole.append(dict(id=i,seed=w,hist=hist,valid=valid,shared=shared))
    return sorted(whole,key=lambda v:v['seed']),coverage
def npz_data(worlds):
    good=[w for w in worlds if w['shared']]
    z=np.array([[t['values'] for t in w['valid']] for w in good])
    assert z.shape==(len(good),2,2,8,64,2)
    assert np.isin(z[...,1],[0,1]).all() and np.isfinite(z).all() and np.array_equal(z,np.round(z))
    return dict(world=np.asarray([str(w['seed']) for w in good]),history=np.asarray([w['hist'] for w in good],dtype=np.int64),
        loss=z[...,0].astype(np.int32),dead=z[...,1].astype(np.int8))
def save_panel(data):
    path=R/'panel.npz'
    if path.exists():
        with np.load(path,allow_pickle=False) as v:
            assert set(v.files)==set(data) and all(np.array_equal(v[k],x) for k,x in data.items())
    else:
        tmp=path.with_suffix('.stage')
        with tmp.open('xb') as f:np.savez_compressed(f,**data)
        tmp.rename(path)

def choices(acts,scores,hist):
    out=[dict(x) for x in acts]
    for m,idx in [('history',[hist]),('skip',[63]),('random',list(range(64)))]:
        v=dict(index=idx,ties=[1]*len(idx),split=(np.bincount(idx,minlength=64)/len(idx)).tolist())
        for d in out:d[m]=v
    for (arm,seed),v in scores.items():
        for kind,t in model_options(v).items():
            for d in out:d[arm+'-'+kind+'@'+str(seed)]=t
    return out
def weighted(d,other,mat):
    p=mass(d)
    hp,add,res,death,disc,da,dr=mat@p
    assert abs(hp-add-res)<1.e-8 and abs(disc-da-dr)<1.e-8
    q=np.asarray(d['ties'])
    match=np.mean(np.asarray(d['index'])==np.asarray(other['index']))
    return np.array((hp,add,res,death,disc,da,dr,mat[0]@d['split'],
        100*p@((PATH==3).sum(1)/3),100*np.mean(q>1),q.mean(),100*match,
        100*np.mean(d.get('outside',[0])),100*p[-1]))
def score(v,picks):
    # For each design evaluate its own path, then average via the empirical
    # distribution of selected indices. No averaging scores before argmin.
    z=v.mean(axis=1)
    rows={}
    for f in range(2):
        g=1-f
        mat=np.vstack((split(z[g,:,0]),z[g,:,1]*100,split(z[f,:,0])))
        for k,d in picks[f].items():
            if k not in picks[g]:continue
            rows.setdefault(k,[]).append(weighted(d,picks[g][k],mat))
    rows={k:np.array(u) for k,u in rows.items()}
    for a in ARMS11:
        for d in ('M','X'):
            rows[a+'-'+d]=np.mean([rows[a+'-'+d+'@'+str(r)] for r in RUNS],axis=0)
    return rows

def combine(rows):
    return {k:np.mean([r[k] for r in rows],axis=0) for k in rows[0] if all(k in r for r in rows)}
def evaluate(worlds):
    vectors={scope:{} for scope in PANEL}
    for w in worlds:
        seed=w['seed']
        indiv=[score(t['values'],choices(t['acts'],t['m'],w['hist'])) for t in w['valid']]
        vectors['available'][seed]=combine(indiv)
        if not w['shared']:continue
        x,y=w['valid']
        modes={k:.5*(v+y['m'][k]) for k,v in x['m'].items()}
        joint=choices(w['shared'],modes,w['hist'])
        joined=[score(t['values'],joint) for t in (x,y)]
        for section,pair in [(('separate','elite','boss'),indiv),(('shared','shared_elite','shared_boss'),joined)]:
            for tag,r in zip(section,[combine(pair)]+pair):vectors[tag][seed]=r
        # Same selected distribution evaluated against the averaged target.
        check=score((x['values']+y['values'])/2,joint)
        assert all(np.allclose(v,vectors['shared'][seed][k]) for k,v in check.items())
    return vectors
def comparisons(scope,rows):
    for a,b in CONTRASTS:
        yield a,b
    if scope in ('separate','shared'):
        for s in RUNS:
            suffix='@'+str(s)
            for a,b in CONTRASTS:
                if a.split('-')[0] not in ('V7','Abs','AbsQ') and not a.startswith('M999-N'):continue
                yield a+suffix,b+suffix if b not in ('M8','X8','history') else b

def stats(vectors):
    summary=[];details=[];methods=[]
    for scope,records in vectors.items():
        ids=sorted(records)
        if not ids:continue
        for k in sorted(set().union(*(r.keys() for r in records.values()))):
            arr=np.stack([records[w][k] for w in ids if k in records[w]])
            avg=arr.mean((0,1))
            methods.append(dict(scope=scope,method=k,worlds=len(arr),AtoB=arr[:,0,0].mean(),
                BtoA=arr[:,1,0].mean(),**dict(zip(FIELDS,avg))))
        pairs=list(comparisons(scope,records))
        if scope in ('shared','shared_elite','shared_boss'):
            pairs.extend((a,'separate/'+a) for a in ['M8','X8','M2','L8','R8','G8','V7-M','M999-N-M'])
        for a,b in pairs:
            ref=records;control=b
            if b.startswith('separate/'):
                control=b.split('/')[1]
                ref=vectors[{'shared':'separate','shared_elite':'elite','shared_boss':'boss'}[scope]]
            worlds=[w for w in ids if a in records[w] and control in ref[w]]
            if not worlds:continue
            diff=np.array([ref[w][control]-records[w][a] for w in worlds])
            assert np.allclose(diff[:,:,0],diff[:,:,1]+diff[:,:,2]) and np.allclose(diff[:,:,4],diff[:,:,5]+diff[:,:,6])
            by=diff.mean(1)
            risk=paired(-by[:,3]);effect=paired(by[:,0])
            def fields(x):
                h=x.mean(0)
                return dict(AtoB=x[0,0],BtoA=x[1,0],add=h[1],res=h[2],death_pp=-h[3],
                            disc=h[4],disc_add=h[5],disc_res=h[6],split_gain=h[7])
            base=dict(scope=scope,method=a,control=b)
            summary.append(dict(**base,**effect,peak_world=worlds[effect['index']],**fields(diff.mean(0)),
                          death_lo=risk['lo'],death_hi=risk['hi']))
            if '@' not in a and scope!='available':
                for w,x in zip(worlds,diff):
                    details.append(dict(**base,seed=w,delta=x[:,0].mean(),**fields(x)))
    return dict(paired=summary,worlds=details,methods=methods)
def official(d):
    return sequence({(r['method'],r['control']):r for r in d['paired'] if r['scope']=='separate'})
