"""Natural ACT2-1 FULL engineering probe in a new scratch space. No confirmation."""
from night import *
from rp_trace import Trace,same
from multiprocessing.util import Finalize
from concurrent.futures import ProcessPoolExecutor
import native_eval as nv

def engines():
    a=read(D/'native-v1/artifact.json')
    assert a['binary']['sha256']=='9838f5b67a97ec0365e03b661b2efb7a7eb75040afe88d15db9a0306b220db06'
    assert a['proof']['sha256']=='84b2c9ae08b801ce53ab47269bd4284204fd800fc86917c2800cb60be1b6ee2d'
    return open_pin(a['binary']),open_pin(a['proof'])
def runtime():
    out=X/'runtime'/f'{os.getpid()}-{time.time_ns()}'
    out.mkdir(parents=True)
    return out
def setup():
    global TR
    nv.LAB=nv.AdaptLab(runtime(),*engines(),None)
    Finalize(None,nv.LAB.close,exitpriority=25)
    TR=Trace();Finalize(None,TR.close,exitpriority=30)
def single(s):
    gate(1800000000)
    out=X/'engineering'/f'{s}.json.gz'
    if out.exists():return pin(out)
    t=time.perf_counter()
    rec=nv.acquisition(s,'source-same-root')
    d=rec['data'];w=d['world']
    if not d['verified']:
        put(out.with_name(str(time.time_ns())+'.failed.gz'),rec)
        raise RuntimeError(d.get('error'))
    assert d['verification']=='FULL' and not d['scoring']['adapted']
    if d['status'] in ('Death','Boss2Clear'):
        x=TR.run(s,w['tape']);same(w,x)
    ref=put(out,rec)
    print(s,d['status'],len(rec['entries']),len(rec['roots']),ref['bytes'],round(time.perf_counter()-t,2),flush=True)
    return ref
def run(n,w):
    start=time.perf_counter()
    seeds=obj(X/'design/partition.json.gz')['roles']['probe'][:n]
    with ProcessPoolExecutor(w,initializer=setup) as pool:
        refs=list(pool.map(single,seeds))
    print(put(X/'engineering'/f'probe{n}.json',dict(seeds=seeds,w=w,duration=time.perf_counter()-start,refs=refs)))
if __name__=='__main__':run(*map(int,sys.argv[1:]))
