"""Independent verification sidecars. Rebuild condition labels from uncondensed native payloads."""
from domain12 import *
from rp_pool5 import put5
from rp_register7 import fast
import check12 as raw
from concurrent.futures import ProcessPoolExecutor
import gc
CHECKS=JOB/'second'
def dest(g):return CHECKS/(g+'.json.gz')
def inspect(g,pool):
    f=dest(g);r=pin(JOB/'batches'/f'{g}.json.gz')
    if f.exists():
        assert raw.load(pin(f))['source']==r
        return
    t=time.time()
    items=raw.tasks(g)
    sub=[items[j:j+16] for j in range(0,len(items),16)]
    result=[]
    for i,z in enumerate(pool.map(raw.chunk,sub)):
        result.extend(z)
        if i%100==0:
            gate(0,False)
            print('replay check',g,len(result),len(items),round(time.time()-t,1),flush=True)
    assert len(result)==len(items)
    meta=dict(complete=sum(len(o[0]) for o in result if o[0]),missing=sum(o[0] is None for o in result),
              B=sum(o[1] for o in result if o[0]),C=sum(o[2] for o in result if o[0]))
    tr=fast(open_pin(r))['total']
    assert meta['complete']==tr['battles'] and meta['B']==tr['B'] and meta['C']==tr['C']
    print(g,meta,round(time.time()-t,1),flush=True)
    put5(f,dict(source=r,results=result,seconds=time.time()-t,meta=meta))
if __name__=='__main__':
    assert raw.ROOT==JOB
    gc.disable()
    gate(0,False)
    with ProcessPoolExecutor(max_workers=int(sys.argv[1])) as pool:
        for group in sys.argv[2:]:inspect(group,pool)
    print('unique',raw.registered(sys.argv[2:]),flush=True)
