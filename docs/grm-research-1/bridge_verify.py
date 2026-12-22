"""Tag and join proofs from the saved triples. No teaching formulas used to select submissions."""
from bridge_plan import *
from integer_check import execute,truth_all
def norm(tree):
    if isinstance(tree,(int,np.integer))or tree=='v':return '_'
    tag,x,y=tree
    a=norm(x);b=norm(y)
    if tag==2:return ('o',a,b)
    out=[]
    for v in (a,b):out.extend(v[1:]if v[0]==tag else [v])
    return (tag,*sorted(out,key=repr))
def vec(t,a,b):
    return np.where(t==0,a+b,np.where(t==1,a*b,np.maximum(a-b,0)))
def triples(bank):
    # Unpack each stored term independently. Undo the single-pair ordering, check all three leaf identities.
    ops=[];ids=[];labels=[]
    index={norm(e):i for i,e in enumerate(forms(3))}
    assert len(bank)==2464 and len(index)==12
    for t in bank:
        a,b,c=t
        p,r=(b,c) if type(b)==int else (c,b)
        assert type(p)==int and len(r)==3
        f,j,k=r
        assert len({p,j,k})==3
        ops.append((a,f,type(b)==int,p,j,k));ids.append(2**p+2**j+2**k);labels.append(index[norm(t)])
    return np.array(ops,np.int32).T,np.array(ids),np.array(labels)
def check_index():
    cfg=verify_plan()
    terms,mask,tags=triples(unpack(B/'terms.gz'))
    op,inner,lr,p,j,k=terms
    ai,bi=np.nonzero((mask[:,None]&mask[None])==0)
    al=[];bl=[];ol=[]
    for v in range(3):
        allow=(ai<bi)&(op[ai]!=v)&(op[bi]!=v) if v!=2 else np.ones_like(ai,bool)
        al.append(ai[allow]);bl.append(bi[allow]);ol.append(np.full(allow.sum(),v,np.int32))
    a,b,t=(np.concatenate(g).astype(np.int32)for g in (al,bl,ol))
    assert len(a)==1731520
    typecode=tags[a]*12+tags[b]
    assert np.array_equal(np.bincount(typecode,minlength=144),cfg['counts'])
    obs=get_np(B/'support.npz')
    assert fh(B/'index.npz')==js(B/'index.json')['digest']
    orig=get_np(B/'index.npz')['head']
    rng=np.random.default_rng(19551);verify=0
    withouts=0
    for h,(m,answer) in enumerate(zip(obs['x'],obs['y'])):
        y=vec(inner[:,None],m[j],m[k]);x=m[p]
        data=np.where(lr[:,None],vec(op[:,None],x,y),vec(op[:,None],y,x))
        # Filter in an independently permuted order, starting with a nonzero measurement where possible.
        first=rng.permutation(16)
        if np.any(answer[:16]>0):first=first[np.argsort(answer[first]<=0)]
        rem=np.arange(len(t),dtype=np.int32)
        for target,sub in enumerate([first,16+rng.permutation(48)]):
            for u in sub:
                if not len(rem):break
                z=data[:,u]
                hit=vec(t[rem],z[a[rem]],z[b[rem]])==answer[u]
                verify+=len(rem)
                rem=rem[hit]
            ids,ix=np.unique(typecode[rem],return_index=True)
            expected=np.full(144,2000000,np.int32);expected[ids]=rem[ix]
            assert np.array_equal(orig[h,target],expected)
        if h%120==0:print(now(),h,'joins verified',flush=True);safety()
    print(put('bridge-joins.json',dict(script=fh('bridge_verify.py'),source=fh(B/'index.json'),checked=len(orig)*2,comparisons=verify)))
def parse(path):
    from integer_check import PAIRS0
    def unit(i):
        if i<8:return i
        j,k=PAIRS0[(i-8)//4];r=i%4
        return (2,k,j)if r==3 else (r,j,k)
    z=[int(u)for u in path if u>=0];e=unit(z.pop()-480)
    while z:
        token=z.pop();l=unit(token//4);r=token%4
        e=(2,e,l)if r==3 else (r,l,e)
    return e
def validate():
    config=verify_plan()
    final=js('bridge-results.json')
    assert final['receipt']==fh(B/'committed.json')
    assert all(fh('tables/bridge-'+k+'.csv')==v for k,v in final['files'].items())
    assert js('bridge-joins.json')['source']==fh(B/'index.json')
    data=make()
    assert raw(unpack(B/'sealed.gz'))==raw([r[:2]for r in data])
    for r in data:truth_all(r)
    for target,ix,part in [('practice',0,slice(None)),('support',1,slice(64)),('query',1,slice(64,None))]:
        s=get_np(B/(target+'.npz'))
        assert np.array_equal(data[ix][2][:,:,part],s['x'])and np.array_equal(data[ix][3][:,part],s['y'])
    items,loc,x,y=data[1]
    index={norm(v):i for i,v in enumerate(forms(3))}
    arrays=get_np(B/'index.npz')['head']
    layout=unpack(B/'terms.gz')
    _,_,_,o,a,b=enumerate_terms()
    panels=defaultdict(list);templates=defaultdict(list);verified=0;changed=0
    for j,(k,h,s,i)in enumerate(items):panels[h].append(j);templates[h,k,s].append(j)
    outcome={};evaluated=0
    def sub(t,row):
        if type(t)==int:return row[t]
        return vec(t[0],sub(t[1],row),sub(t[2],row))
    for seed,h in js(B/'committed.json')['programs'].items():
        path=B/seed
        assert fh(path/'decisions.npz')==h
        d=get_np(path/'decisions.npz')
        z=get_np(path/'p.npz')
        result=execute(z['path'],data[0][2],True)[0]
        accepted=(result==data[0][3]).all(1)
        assert np.array_equal(accepted,z['accepted'])and np.array_equal(z['fit'],(result[:,:16]==data[0][3][:,:16]).all(1))
        v=np.zeros((256,12),bool)
        for j,code in enumerate(z['path']):
            if not accepted[j]:continue
            stack=[parse(code)]
            while stack:
                u=stack.pop()
                if isinstance(u,tuple):
                    s=norm(u)
                    if s in index:v[j,index[s]]=True
                    stack.extend(u[1:])
        assert np.array_equal(v,z['fragments'])
        decoys=np.random.default_rng(int(seed)+714319).permutation(12)
        for j,t in enumerate('ab'):
            samples=(16,64)[j]
            model=get_np(path/(t+'.npz'))
            base=execute(model['path'],x,True)[0];match=(base[:,:samples]==y[:,:samples]).all(1)
            assert np.array_equal(match,model['fit'])
            for key,selected in d.items():
                if key[0]!=t:continue
                name=key[1:]
                if name=='none':terms=[]
                elif name=='unlimited':terms=list(range(12))
                else:
                    n=int(name[4:])if name.startswith('self')else int(name[6:])
                    terms=np.flatnonzero(v[:n].any(0))
                    if not name.startswith('self'):terms=decoys[:len(terms)]
                allow=[u*12+p for u in terms for p in terms]
                answer=base.copy()
                for pos,i in enumerate(selected):
                    cand=2000000 if match[pos]else min((int(arrays[pos,j,ind])for ind in allow),default=2000000)
                    assert i==(-1 if cand==2000000 else cand)
                    if i>=0:
                        answer[pos]=vec(o[i],sub(layout[a[i]],x[pos]),sub(layout[b[i]],x[pos]))
                        assert np.array_equal(answer[pos,:samples],y[pos,:samples]);changed+=1
                outcome[seed,samples,name]=(answer[:,64:]==y[:,64:]).all(1)
                evaluated+=len(answer)
        safety()
    for r in readtab('bridge-template'):
        idx=templates[r['kind'],int(r['k']),int(r['template'])]
        assert len(idx)==int(r['n'])
        assert sum(outcome[r['seed'],int(r['dose']),r['strategy']][idx])==int(r['correct'])
    for r in readtab('bridge-seed'):
        idx=panels[r['kind']]
        x0,x1=(outcome[r['seed'],int(r['dose']),r[s]][idx]for s in ['first','second'])
        assert int(r['lost'])==sum(x1&~x0)and int(r['gained'])==sum(x0&~x1)
    print(put('bridge-verified.json',dict(program=fh('bridge_verify.py'),source=fh('bridge-results.json'),checked=evaluated,changed=changed,exercises=len(final['seeds'])*256)))
if __name__=='__main__':
    k=sys.argv[1]
    with job('bridge-proof-'+k):{'index':check_index,'results':validate}[k]()
