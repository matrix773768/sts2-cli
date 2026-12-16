"""Read-only, deterministic CPU choices. Model parameters are stored as plain numeric arrays."""
from risk7 import *
from time import perf_counter

ROOT=HERE/'results'
def load_table(p):
    import zlib
    return json.loads(zlib.decompress(Path(p).read_bytes(),31))

def from_archive(name='progress',root=ROOT):
    net=Risk64(name=='resource')
    with np.load(root/'models.npz',allow_pickle=False) as z:
        state={k:torch.from_numpy(z[name+'/'+k]) for k in net.state_dict()}
    net.load_state_dict(state,strict=True)
    return net.eval()

def evaluator(name='progress',root=ROOT):
    return Evaluator(from_archive(name,root),load_table(root/'training.json.gz')['meta']['atlas'])

def evaluate(build,resources,encounters):
    return evaluator().evaluate(build,resources,encounters)

def encode_queries(tasks,sources,atlas):
    idx=[]
    items=[]
    for t in tasks:
        u=sources[t['id']]
        ix=[]
        for m in t['moves']:
            ix.append(len(items))
            items.append((inputs(assemble(u,m),t['hp']),t['enemy']))
        idx.append(ix)
    return idx,Batch7(items,atlas,'cpu')

def predict_table(nets,tasks,sources,atlas):
    ids,x=encode_queries(tasks,sources,atlas)
    scores={a:predict(net,x) for a,net in nets.items()}
    table=[]
    for t,ix in zip(tasks,ids,strict=True):
        p={a:v[ix].tolist() for a,v in scores.items()}
        picks={a:int(v[ix,1].argmin()) for a,v in scores.items()}
        if not all(np.isfinite(v[ix]).all() for v in scores.values()):
            raise ArithmeticError('nonfinite choice')
        table.append(dict(t=t,p=p,choice=picks))
    return table

@torch.inference_mode()
def speed(net,state,atlas):
    net.eval()
    items=[(state,e) for e in atlas]
    t=perf_counter()
    x=Batch7(items,atlas,'cpu')
    prepare=perf_counter()-t
    b,r,q=x.get([0])
    queries=tuple(t[None] for t in x.core.queries(x.queries))
    cache=net.cache(b,r)
    out=net.score7(cache,queries)
    np.testing.assert_allclose(net.multi(b,r,queries).numpy(),out.numpy(),rtol=1e-4,atol=1e-4)
    stats=dict(queries=len(items),preparation_s=prepare)
    for k,fn in [('builds',lambda:net.cache(b,r)),('cached_queries',lambda:net.score7(cache,queries)),
                 ('uncached_queries',lambda:net.multi(b,r,queries)),('single_query',lambda:net(b,r,q))]:
        fn()
        t=perf_counter()
        for _ in range(128):
            fn()
        stats[k+'_per_cpu_thread_second']=128*(len(items) if k.endswith('_queries') else 1)/(perf_counter()-t)
    return stats
