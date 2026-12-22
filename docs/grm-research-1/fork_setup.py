"""Named six-variable diagnostic. Submit support separately from layout and evaluation arrays."""
from numbers_io import *
Q=D/'fork'
APP=Q/'ShapeScope.exe'
def size(f):
    return 1 if f=='v'else size(f[1])+size(f[2])
def boundary(f):
    t,a,b=f
    return size(a)==size(b)==3 and (t==2 or t not in (a[0],b[0]))
def choose_again():
    from number_cohort import check_lock
    omit={j for k,_,j,i in check_lock()[0]if k==6}
    omit.update(j for k,_,seq in js('five-lock.json')['order']if k==6 for j in seq)
    rng=np.random.default_rng(8301171)
    examples=[]
    for only in [True,False]:
        for t in range(3):
            pool=[j for j,f in enumerate(forms(6))if j not in omit and f[0]==t and boundary(f)==only]
            got=rng.choice(pool,8,replace=False)
            examples.extend([6,'split'if only else 'peelable',int(j),r]for j in got for r in range(12))
    rng.shuffle(examples)
    assert len(examples)==576 and len({r[2]for r in examples})==48
    p=np.stack([rng.permutation(8)[:6]for _ in examples])
    x=rng.integers(0,8,(576,8,192),np.int32)
    x[:,:,128:]=rng.integers(0,15,(576,8,64),np.int32)
    for u in x:
        used=set()
        for j in range(192):
            while u[:,j].tobytes()in used:u[:,j]=rng.integers(0,8 if j<128 else 15,8,np.int32)
            used.add(u[:,j].tobytes())
    y=np.stack([exact(forms(6)[r[2]],order,b)for r,order,b in zip(examples,p,x)])
    return examples,p,x,y
def compile_solver():
    Q.mkdir(exist_ok=True)
    cfg=js('exact-compiler.json')
    assert fh(cfg['path'])==cfg['compiler']
    assert not APP.exists()
    args=[cfg['path'],'/nologo','/optimize+','/platform:x64','/target:exe','/out:'+str(APP),str(X/'ShapeScope.cs')]
    subprocess.run(args,cwd=X/'tmp',check=True,timeout=60)
    return fh(APP)
def prepare():
    binary=compile_solver()
    rows,p,x,y=choose_again()
    from integer_check import truth_all
    truth_all((rows,p,x,y))
    src='FORK.md ShapeScope.cs fork_setup.py fork_solve.py number-lock.json five-lock.json exact-compiler.json numbers_io.py inverse_search.py inverse_fit.py inverse_domain.py inverse_net.py'.split()
    cfg=dict(source={k:fh(k)for k in src},binary=binary,weights={i:fh(D/f'inverse-fit/extend/{i}/32768.pt')for i in js('five-lock.json')['seeds']},cases=len(rows),at=now())
    cfg.update(order=put(Q/'layout.json',rows),inputs=save_np(Q/'issued.npz',x=x[:,:,:64],y=y[:,:64]),reference=save_np(Q/'truth.npz',x=x,y=y,p=p))
    print(put('fork-lock.json',cfg),cfg['cases'])
def config():
    cfg=js('fork-lock.json')
    assert cfg['binary']==fh(APP) and all(v==fh(k)for k,v in cfg['source'].items())
    assert cfg['inputs']==fh(Q/'issued.npz')
    assert not Path('freeze.json').exists()
    return cfg
if __name__=='__main__':
    with job('fork-prepare'):prepare()
