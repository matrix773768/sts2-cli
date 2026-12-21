"""Read-only inference harness for pinned GRM-5. Never imports base5 or train5."""
from panels import *
import gzip,types,os
sys.dont_write_bytecode=True
os.environ.update(OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
STAGES=['L2/u01024','L3/u00256','L3/u00512','L3/u01024','L4/u01024','L5/u08192']
SEEDS=[51023,61027,71039,81041,91043,101051,111053]
def machine(read,ext=None):
    # Import the pinned Python VM with no parent cwd/cache writes.
    assert 'base5' not in sys.modules and 'machine' not in sys.modules
    b=types.ModuleType('base5')
    b.np=np;b.SEEDS=[7739,21833,39079,50147,62819,73237,91331]
    b.time=__import__('time')
    sys.modules['base5']=b
    def attach(name):
        f=read(name+'.py');m=types.ModuleType(name);m.__file__=str(f)
        sys.modules[name]=m;exec(compile(f.read_bytes(),str(f),'exec'),m.__dict__);return m
    m=attach('machine')
    if ext is None:return m
    with np.load(read('parent.npz',ext),allow_pickle=False) as z:
        assert z['seeds'].tolist()==b.SEEDS and np.all(z['best']==z['best'][:,:1])
        m.Batch.cat=z['best'][:,0].copy();m.Batch.vectors=z['vec'].astype('f')
    return attach('policy')
def prefix(g,flip=False):
    a=['act','amount'] if flip else ['amount','act']
    b=['respond','level'] if flip else ['level','respond']
    return {5:a+['*'],6:b+['*'],7:['amount','+power','act','*'],
            8:a+['*']+b+['*','+'],18:b+['*','act','*']}[g]
def validprefix(m,vm,g,flip=False):
    for op in prefix(g,flip):
        vm.step(np.full(vm.N,m.OP[op],int),np.zeros(vm.N),np.ones(vm.N))
    assert not vm.done.any() and (vm.sp==1).all() and (vm.context==1).all()
def evaluate(p,net,rows,forced=False,flip=False):
    # Each forced block must have just one goal. VM runs the legal paid prefix, then the original controller.
    result=[];n=net.m;assert n==7
    for i in range(0,len(rows),512):
        batch=rows[i:i+512];b=len(batch);size=n*b
        data=p.Batch([(q,w) for q,w,y in batch]);feat=data.visible(list(range(n)),net.V)
        idx=np.tile(np.arange(b),(n,1));q=data.q
        target=np.array([y for _,_,y in batch])
        if not forced:
            v,_=p.rollout(net,feat,data,idx,64,128,record=True)
        else:
            g=int(q[0,0]);assert (q[:,0]==g).all()
            v=p.VM(*data.take(idx.flatten()),64)
            validprefix(p,v,g,flip)
            for j,(question,w,_) in enumerate(batch):
                assert v.st[j,1,:len(w)].tolist()==reference(question,w)[0]
            paths=[np.full(size,p.OP[k],np.int8) for k in prefix(g,flip)]
            order=np.random.default_rng(5119).permutation(p.K)
            for t in range(len(paths),128):
                if v.done.all():break
                mem=v.last,v.prev,v.sp,v.context
                z=net(p.tensor(p.makeX(feat,mem,t))).detach().numpy().reshape(size,-1)
                d,prob=p.terminal(z[:,net.a:])
                choice=p.choose(net,z,p.maskof(mem,v.q[:,2]>=0,64),None,False,order)
                paths.append(np.where(v.done,-1,choice).astype(np.int8))
                v.step(choice,d,prob)
                if t>=16:v.error(np.flatnonzero((v.last==p.OP['think'])&(v.prev==v.last)&~v.done),10)
            v.finish();v.paths=np.stack(paths,1)
        status=v.fail.reshape(n,b);ans=v.ans.reshape(n,b)
        result.append(dict(answer=ans,status=status,hit=(status==0)&(ans==target),paid=v.cost[:,0].reshape(n,b),
              ops=np.pad(v.paths,((0,0),(0,128-v.paths.shape[1])),constant_values=-1).reshape(n,b,128)))
    return {k:np.concatenate([r[k] for r in result],axis=1) for k in result[0]}
def save(dest,result):
    with dest.with_suffix('.partial').open('wb') as f:np.savez_compressed(f,**result)
    dest.with_suffix('.partial').replace(dest)
def run(parent,ext,out,arms):
    assert __debug__ and ext.is_dir()
    assert all(out!=d and d not in out.parents for d in (parent,ext))
    read=verify(parent);p=machine(read,ext)
    panels=build(read)
    expected=Path(__file__).with_name('panels.txt').read_text('utf8').splitlines()
    for name,rr in panels.items():assert name+' '+sig(rr) in expected
    assert panels['old']==json.loads(gzip.decompress(read('sealed/primary.gz',ext).read_bytes()))
    assert len(set(arms))==len(arms) and all(a in ['DV','DH','CV','CH'] for a in arms)
    out.mkdir(parents=True,exist_ok=False)
    for key,rows in panels.items():
        (out/(key+'.json.gz')).write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode(),mtime=0))
    (out/'ops.json').write_text(json.dumps(p.OPS),encoding='utf8')
    for a in arms:
        for level in STAGES:
            tag=a+'_'+level.replace('/','_')
            net=p.load(a,read('train/'+a+'/'+level+'.pt',ext))
            assert list(net.seeds)==SEEDS
            old=evaluate(p,net,panels['old'])
            l,u=level.split('/u')
            with np.load(read('test/'+a+'/curve/'+l[1:]+'_'+str(int(u))+'_primary_64.npz',ext)) as z:
                for k in ('status','answer'):assert np.array_equal(z[k],old[k][:,:128]),(tag,k)
            if level==STAGES[-1]:
                with np.load(read('test/'+a+'/main/b64.npz',ext)) as z:
                    for k in ('status','answer'):assert np.array_equal(z[k],old[k]),(tag,k)
            save(out/(tag+'_old.npz'),old)
            new=evaluate(p,net,panels['new'])
            save(out/(tag+'_new.npz'),new)
            grid=panels['grid']
            normal=evaluate(p,net,grid);save(out/(tag+'_grid.npz'),normal)
            for flip in [False,True]:
                merged={k:np.empty_like(y) for k,y in normal.items()}
                for g in [5,6,7,8,18]:
                    use=np.array([q[0]==g for q,w,y in grid])
                    res=evaluate(p,net,[row for row,ok in zip(grid,use) if ok],True,flip)
                    for k in merged:merged[k][:,use]=res[k]
                save(out/(tag+('_rev.npz' if flip else '_pre.npz')),merged)
            print(tag,'validated; root counts',old['hit'].reshape(7,-1,4).all(2).sum(),new['hit'].reshape(7,-1,4).all(2).sum(),flush=True)
if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:4]),sys.argv[4:] or ['DV','DH','CV','CH'])
