"""Development-only counterfactual continuations, restricted to signed curriculum files ≤ L3."""
from lab import *
import types,math
H=D/'history'
STEPS=(0,32,64,128,256,512,1024,2048)
ARMS={'base':(.004,'old'),'small':(.0008,'old'),'floor':(.00016,'old'),'recent':(.004,'recent'),'balanced':(.004,'balanced')}
FILES=['parent.npz','train/DV/L3/u00000.pt','train/DV/L3/u00256.json','train/DV/L3/u00256.pt']+['curriculum/'+k+str(i)+'.gz' for k in ('train','dev')for i in range(4)]
MODULES=['machine','policy','mentor','driver']
def pins():
    assert js('base.json')['base']==protected()
    m=js(S/'MANIFEST.json')
    for k in FILES:assert fh(P/k)==m['external'][k][1]
    for k in MODULES:assert fh(S/(k+'.py'))==m['local'][k+'.py'][1]
    return dict(parent=MAN,code=fh('history_run.py'),inputs={k:fh(P/k)for k in FILES},modules={k:fh(S/(k+'.py'))for k in MODULES})
def engine():
    assert 'base5' not in sys.modules
    b=types.ModuleType('base5')
    b.np=np;b.SEEDS=[7739,21833,39079,50147,62819,73237,91331]
    b.time=time;b.math=math;b.sha=sha;b.sig=lambda x:sha(raw(x));b.io=io;b.ctypes=ctypes
    sys.modules['base5']=b
    sys.modules['world']=types.ModuleType('world') # mentor only needs machine on this training domain
    for name in MODULES:
        f=S/(name+'.py');m=types.ModuleType(name);m.__file__=str(f)
        sys.modules[name]=m;exec(compile(f.read_bytes(),str(f),'exec'),m.__dict__)
        if name=='machine':
            with np.load(P/'parent.npz',allow_pickle=False)as z:
                assert z['seeds'].tolist()==b.SEEDS and np.all(z['best']==z['best'][:,:1])
                m.Batch.cat=z['best'][:,0].copy();m.Batch.vectors=z['vec'].astype('f')
    return m
def course(name,level):
    k=f'curriculum/{name}{level}.gz';assert k in FILES
    return unpack(P/k)
def v2(q,w):
    g=q[0];vals=[]
    for face,prog,n,cost,reward,live,other,grammar,ex in w:
        block=reward*int(live and (grammar,other)in ((0,0),(1,1)))
        hits=n if prog==6 else prog
        vals.append({5:face*hits,6:block,7:(face+q[3])*hits,8:face*hits+block,18:block*hits}[g])
    return (max,min)[q[1]-1](vals)
def panels(n=256):
    d=course('dev',2)
    rows=[]
    for q,w,y in d[4096:4096+n]:
        for g in (5,6,7,8,18):
            for r in (1,2):
                question=[g,r,-1,*q[3:]]
                rows.append((question,w,v2(question,w)))
    return [rows,d[:384],course('dev',3)[:1024]]
def expose(p,groups):
    rows=sum(groups,[])
    data=p.Batch(rows)
    return data,data.visible(list(range(7)),True)
def restore(p):
    model,opt,meta=p.restore((P/'train/DV/L3/u00000.pt').read_bytes())
    assert meta['counter']==[3,0] and model.arm=='DV'
    return model,opt
def prepare(p):
    cur=course('train',3);n=len(cur)
    a,b,c=[course('train',j)for j in range(3)]
    count=2046
    hist=dict(old=a[:682]+b[:682]+c[:682],recent=c[:count])
    # Two thirds uniformly balanced g5 max/min and held columns on trained sum, one third ordinary.
    pairs=defaultdict(list)
    for q,w,y in c:pairs[tuple(q[:2])].append((q,w,y))
    targets=[(5,1),(5,2),(6,3),(7,3),(8,3),(18,3)]
    assert all(not pairs[(g,r)]for g in (6,7,8,18)for r in (1,2))
    hist['balanced']=c[:682]+[pairs[targets[i%6]][200+i//6]for i in range(1364)]
    assert all(len(v)==count for v in hist.values())
    rows=cur+hist['old']+hist['recent']+hist['balanced']
    parts=[p.material(rows[i:i+1024])for i in range(0,len(rows),1024)]
    h=max(v.shape[1]for v in parts)
    memo=np.concatenate([np.pad(z,((0,0),(0,h-z.shape[1]),(0,0)))for z in parts])
    return n,cur,hist,memo
def select(p,items,key):
    n,cur,hist,memo=items
    i=['old','recent','balanced'].index(key)
    data=p.Batch(cur+hist[key])
    z=np.concatenate([memo[:n],memo[n+2046*i:n+2046*(i+1)]],axis=0)
    return data,data.visible(list(range(7)),True),z
def probe(p,model,data,split):
    out,perf=p.evaluate(model,*data)
    hits=p.matches(data[0].y,out['answer'],out['status'])
    grid,old,new=np.split(hits,np.cumsum(split)[:-1],axis=1)
    grid=grid.reshape(7,-1,5,2)
    return dict(grid=grid,old=old,new=new,answer=out['answer'],status=out['status'],paid=out['cost'][:,:,0])
def one(p,items,rows,name,rate,rev,limit=2048,ratio=1.):
    net,opt=restore(p)
    bank=select(p,items,rev)
    data=expose(p,rows)
    opt.param_groups[0]['lr']=rate
    result=[];trajectory=[];start=time.time();last=0
    v=H/name
    for stop in [u for u in STEPS if u<=limit]:
        for u in range(last,stop):
            hz=bool(np.random.default_rng(76201+u//256*256).permutation(256)[u%256]>=round(256*ratio))if ratio!=1. else False
            trajectory.append(p.runstep(net,opt,bank,3,u,items[0],.25,ratio,24,hz))
        if name=='base' and stop==256:
            truth=js(P/'train/DV/L3/u00256.json')
            assert p.digest(net)==truth['finger']['DV']
            assert sha(raw([float(x[-1])for x in trajectory]))==truth['block'][0]['stream']
            teacher,optim,info=p.restore((P/'train/DV/L3/u00256.pt').read_bytes())
            assert p.digest(net)==p.digest(teacher)
            for i,x in optim.state_dict()['state'].items():
                assert all(p.torch.equal(z,opt.state_dict()['state'][i][k])for k,z in x.items())
            put('historic-reproduction.json',dict(parameters=p.digest(net),optimizer='all tensor entries',sampling=truth['block'][0]['stream']))
        if (v/f'{stop}.npz').exists():
            z=get_np(v/f'{stop}.npz')
            if stop:
                old_model=p.restore((v/f'{stop}.pt').read_bytes())[0]
                assert p.digest(old_model)==p.digest(net)
        else:
            z=probe(p,net,data,list(map(len,rows)))
        if stop:
            f=v/f'{stop}.pt'
            if not f.exists():put(f,p.serialize(p.checkpoint(net,opt,3,stop,dict(name=name,review=rev))))
        if not (v/f'{stop}.npz').exists():save_np(v/f'{stop}.npz',**z)
        result.append(dict(arm=name,step=stop,lr=rate,review=rev,seed_order=list(net.seeds),old=z['old'].mean(),new=z['new'].mean(),both=z['grid'][:,:,1:,:].all(-1).mean(),maxmin=z['grid'][:,:,1:,:].mean(),digest=p.digest(net)))
        last=stop
        safety()
        if stop in (0,256,1024,2048):print(name,stop,*[round(result[-1][k],4) for k in ('old','new','both')],flush=True)
    put(v/'trace.gz',trajectory);put(v/'summary.json',result)
    print(name,'seconds',round(time.time()-start,2),flush=True)
if __name__=='__main__':
    with job('history-'+sys.argv[1]):
        inputs=pins();p=engine();items=prepare(p);rows=panels()
        put('historic-inputs-v2.json',inputs)
        put(H/'panels.gz',rows)
        for arm in sys.argv[1:]:
            if not (H/arm/'summary.json').exists():one(p,items,rows,arm,*ARMS[arm])
