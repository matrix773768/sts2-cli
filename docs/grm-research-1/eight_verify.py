"""Separate explicit expression VM, join proof by sorted residues and separate memory replay."""
from eight_design import *
from bridge_verify import norm,parse
from integer_check import truth,execute
def calc(expr,x):
    if type(expr)==int:return x[expr]
    op,l,r=expr;u=calc(l,x);v=calc(r,x)
    if op==0:return u+v
    if op==1:return u*v
    assert op==2
    return (u-v).clip(min=0)
def match_all(catalog,input,truth):
    # Generate one side at a time; use a different additive signature, then recheck vector equalities.
    ids=[list(v)for v in combinations(range(8),4)if 0 in v]
    pos=ids+[[k for k in range(8)if k not in v]for v in ids]
    x=input[np.array(pos),:8].transpose(1,0,2)
    values=np.stack([calc(ast,x)for ast in catalog],axis=1)
    assert values.shape==(70,812,8)
    coef=np.array([22471,16377,10377,8127,4093,1329,721,53],np.int64)
    sig=values@coef
    key=int(truth[:8]@coef)
    rep=[]
    for start in range(35):
        v=sig[start];w=sig[start+35]
        order=np.argsort(v)
        lo=np.searchsorted(v[order],key-w)
        hi=np.searchsorted(v[order],key-w,'right')
        for j in np.flatnonzero(hi>lo):
            for i in order[lo[j]:hi[j]]:
                if np.array_equal(values[start,i]+values[start+35,j],truth[:8]):
                    rep.append(int((start*812+i)*812+j))
    return sorted(rep),pos
def full_value(id,x,expr,idx):
    if id<0:raise ValueError()
    g,row=divmod(int(id),812**2);l,r=divmod(row,812)
    return calc(expr[l],x[idx[g]])+calc(expr[r],x[idx[35+g]])
def validate_pairs():
    cfg=check()
    assert cfg['catalog']==fh(T/'catalog.gz')
    expr=unpack(T/'catalog.gz')
    assert len(expr)==812
    source=get_np(T/'supports.npz')
    n=0;total=0
    for start,h in js(T/'pairs.json').items():
        p=T/('join-'+start+'.gz')
        assert int(start)==n and h==fh(p)
        for ans,work in unpack(p)['sets']:
            x,y=source['x'][n],source['y'][n]
            ids,idx=match_all(expr,x,y)
            assert ids==ans[0]
            live=np.stack([full_value(i,x,expr,idx)for i in ids])
            for k,t in enumerate((8,16,64)):
                ok=(live[:,:t]==y[:t]).all(1)
                assert ans[k]==np.array(ids)[ok].tolist()
                total+=ok.sum()
            n+=1
        safety()
        if n%96==0:print(now(),n,flush=True)
    assert n==576
    print(put('eight-joins.json',dict(verified=n,options=int(total),source=fh('eight_verify.py'),record=fh(T/'pairs.json'))))
def review():
    cfg=check();result=js('eight-results.json')
    assert js('eight-joins.json')['record']==fh(T/'pairs.json')
    assert result['committed']==fh(T/'sent.json')
    assert all(fh(f'tables/eight-{name}.csv')==h for name,h in result['metrics'].items())
    layout,px,py,tx,ty=draw()
    assert raw(layout)==raw(unpack(T/'sealed.gz'))
    for p,a,b in [('practice',px,py),('supports',tx[:,:,:64],ty[:,:64]),('query',tx[:,:,64:],ty[:,64:])]:
        t=get_np(T/(p+'.npz'))
        assert np.array_equal(t['x'],a)and np.array_equal(t['y'],b)
    src,items,pools=layout
    for i,(world,tag,idx)in enumerate(src):
        assert tag in pools[world] and world==i//64
        assert np.array_equal(py[i],truth(forms(4)[tag],idx,px[i]))
    context=get_np(T/'groups.npz')['context']
    bands=defaultdict(list)
    for i,(w,a,b,order)in enumerate(items):
        assert a!=b and sorted(order)==list(range(8)) and context[i]==w
        val=truth(forms(4)[a],order[:4],tx[i])+truth(forms(4)[b],order[4:],tx[i])
        assert np.array_equal(val,ty[i])
        bands[(a in pools[w])+(b in pools[w])].append(i)
    pool={norm(v):i for i,v in enumerate(forms(4))}
    assert len(pool)==63
    expr=unpack(T/'catalog.gz');tags=np.array([pool[norm(t)]for t in expr])
    prices=np.bincount(tags);assert list(prices)==cfg['counts']
    groups1=[list(v)for v in combinations(range(8),4)if 0 in v]
    groups1+=[[x for x in range(8)if x not in a]for a in groups1]
    rows=[a for start in range(0,576,48)for a,n in unpack(T/f'join-{start}.gz')['sets']]
    allhits={};seen={};checked=0
    for seed,h in js(T/'sent.json')['choices'].items():
        file=T/('picks-'+seed+'.npz');assert fh(file)==h
        sel=get_np(file)
        lib=get_np(T/(seed+'.npz'))
        vals=execute(lib['paths'],px,True)[0]
        ok=(vals==py).all(1)
        assert np.array_equal(ok,lib['checked'])and np.array_equal((vals[:,:16]==py[:,:16]).all(1),lib['fit'])
        names=[pool.get(norm(parse(x)),-1)if a else -1 for a,x in zip(ok,lib['paths'])]
        assert np.array_equal(names,lib['lib'])
        for m in LESSONS:
            local=[set(names[j:j+m])-{-1}for j in range(0,1536,64)]
            random=[]
            for world in range(24):
                rng=np.random.default_rng(int(seed)+58501+991*world)
                z=set()
                for price in sorted(set(prices)):
                    available=[i for i,v in enumerate(prices)if v==price]
                    z.update(rng.permutation(available)[:len(local[world].intersection(available))])
                random.append(z)
                assert sum(prices[i]for i in z)==sum(prices[i]for i in local[world])
            choices=sel['m'+str(m)]
            good=np.zeros_like(choices,bool)
            for i,w in enumerate(context):
                books=[local[w],random[w],local[(w+1)%24]]
                for j,n in enumerate((8,16,64)):
                    ids=rows[i][j]
                    ranked=[];limited=[]
                    for book in books:
                        def level(z):return int(tags[(z//812)%812]in book)+int(tags[z%812]in book)
                        first=max(ids,key=level)
                        ranked.append(first);limited.append(first if level(first)==2 else -1)
                    selected=limited+ranked+[ids[0]]
                    assert selected==choices[i,j].tolist()
                    for k,q in enumerate(selected):
                        if q<0:continue
                        if (i,q)not in seen:
                            v=full_value(q,tx[i],expr,groups1)
                            seen[i,q]=np.array_equal(v[64:],ty[i,64:])
                        good[i,j,k]=seen[i,q]
                    checked+=7
            allhits[seed,m]=good
        safety()
    for v in readtab('eight-seeds'):
        a=allhits[v['seed'],int(v['practice'])]
        k=['limited','sample','cross','priority','sample_priority','cross_priority','whole'].index(v['method'])
        t=[8,16,64].index(int(v['support']))
        u=a[bands[int(v['in_context'])],t,k]
        assert len(u)==int(v['n'])and int(v['correct'])==int(u.sum())
    assert checked==result['actions']and len(seen)==result['unique']
    print(put('eight-verified.json',dict(source=fh('eight_verify.py'),score=fh('eight-results.json'),actions=checked,unique=len(seen),training=len(src)*len(cfg['weights']),queries=len(ty)*128)))
if __name__=='__main__':
    mode=sys.argv[1]
    with job('eight-validation-'+mode):{'pairs':validate_pairs,'review':review}[mode]()
