"""Generate once, commit the chosen prefix in the allocation."""
from net import *
if __name__=='__main__':
    guard()
    start=time.perf_counter()
    v=Dataset(verify=True)
    rows={}
    for s in SEEDS:
        ids=order(v,s,32768)
        rows[s]=put_np(R/'draw'/f'{s}.npz',ids=ids)
        print(s,rows[s],time.perf_counter()-start,flush=True)
    print(put(R/'orders.json',dict(refs=rows,loader=sha(PREV/'dataset.py'),numpy=np.__version__,
              seconds=time.perf_counter()-start)),flush=True)
