"""Prepare the numeric probes and action language. Never use independent exam data here."""
from fork_setup import *
from fork_verify import columns,plus
B=D/'joining'
SHOTS=[4,16,64,256]
@lru_cache(None)
def types():
    return {canon(x):j for j,x in enumerate(forms(3))}
def name(e):
    if isinstance(e,(int,np.integer)):return 'v'
    return (e[0],name(e[1]),name(e[2]))
def fragments(e):
    if isinstance(e,(int,np.integer)):return set()
    if size(name(e))==3:return {types()[canon(name(e))]}
    return fragments(e[1])|fragments(e[2])
def pair(t,a,b):
    return (int(t),a,b)if t<3 else (2,b,a)
@lru_cache(None)
def enumerate_terms():
    terms=[pair(t,int(i),pair(p,int(j),int(k)))for i,j,k,p,t in zip(*columns()[0])]
    tags=np.array([types()[canon(name(x))]for x in terms])
    links=columns()[1]
    ids=np.concatenate([12*tags[a]+tags[b]for op,a,b in links])
    counts=np.bincount(ids,minlength=144)
    return terms,tags,counts,np.concatenate([np.full(len(a),op,np.int32)for op,a,b in links]),np.concatenate([a for op,a,b in links]),np.concatenate([b for op,a,b in links])
def get_tree(code):
    if code<0:raise ValueError()
    expr,_,_,ops,i,j=enumerate_terms()
    return pair(ops[code],expr[i[code]],expr[j[code]])
def make():
    from number_cohort import check_lock
    from inverse_domain import spec
    old=spec(5,'extend')
    bank={k:np.unique(old[k][:,0])for k in (4,5)}
    omit={j for k,_,j,i in check_lock()[0]if k==6}
    omit.update(j for k,_,seq in js('five-lock.json')['order']if k==6 for j in seq)
    assert fh(Q/'layout.json')==js('fork-lock.json')['order']
    omit.update(r[2]for r in js(Q/'layout.json'))
    rng=np.random.default_rng(17302574)
    source=[[k,'lesson',int(j),i] for k in (4,5)for i,j in enumerate(rng.choice(bank[k],128))]
    rng.shuffle(source);rows=[]
    for k in (4,5):
        for j in rng.choice(bank[k],15,replace=False):
            rows.extend([k,'old',int(j),r]for r in range(8))
    for split in [True,False]:
        for t in range(3):
            v=[j for j,f in enumerate(forms(6))if j not in omit and f[0]==t and boundary(f)==split]
            for j in rng.choice(v,10,replace=False):
                rows.extend([6,'split'if split else 'peelable',int(j),r]for r in range(8))
    rng.shuffle(rows)
    assert len(source)==256 and len(rows)==720
    def draw(sets,n):
        pos=[rng.permutation(8)[:k].tolist()for k,tag,j,i in sets]
        x=rng.integers(0,8,(len(pos),8,n),np.int32)
        if n==192:x[:,:,128:]=rng.integers(0,15,(len(pos),8,64),np.int32)
        for a in x:
            seen=set()
            for j in range(n):
                while a[:,j].tobytes()in seen:a[:,j]=rng.integers(0,8 if j<128 else 15,8,np.int32)
                seen.add(a[:,j].tobytes())
        y=np.stack([exact(forms(k)[j],ids,a) for (k,t,j,c),ids,a in zip(sets,pos,x)])
        return pos,x,y
    return [(q,*draw(q,n))for q,n in ((source,64),(rows,192))]
def register():
    from integer_check import truth_all
    src,items=make()
    truth_all(src);truth_all(items)
    v=enumerate_terms();assert len(v[0])==2464 and len(v[-1])==1731520
    source='BRIDGE.md bridge_plan.py bridge_predict.py fork_setup.py fork_verify.py fork-lock.json inverse_search.py inverse_domain.py inverse_net.py inverse_fit.py numbers_io.py lab.py'.split()
    cfg=dict(time=now(),code={k:fh(k)for k in source},weights=js('fork-lock.json')['weights'],
       layout=put(B/'sealed.gz',[src[:2],items[:2]]),source=save_np(B/'practice.npz',x=src[2],y=src[3]),
       data=save_np(B/'support.npz',x=items[2][:,:,:64],y=items[3][:,:64]),
       test=save_np(B/'query.npz',x=items[2][:,:,64:],y=items[3][:,64:]),
       library=put(B/'terms.gz',v[0]),counts=v[2].tolist(),sizes=SHOTS)
    print(put('bridge-lock.json',cfg),cfg['time'])
def verify_plan():
    cfg=js('bridge-lock.json')
    assert all(fh(k)==v for k,v in cfg['code'].items())
    for key,name in [('data','support.npz'),('source','practice.npz'),('library','terms.gz')]:
        assert fh(B/name)==cfg[key]
    return cfg
if __name__=='__main__':
    with job('bridge-setup'):register()
