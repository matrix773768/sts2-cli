"""Ordered world IDs, disjoint per-worker receipts, P2 always under parent resource job."""
from p2_8 import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
def take(group,lo,hi,n):
    verify();assert 1<=n<=6
    ranges=[(lo+(hi-lo)*i//n,lo+(hi-lo)*(i+1)//n)for i in range(n)]
    save(f'batches/{time.time_ns()}.json',dict(group=group,ranges=ranges,code=pins(),clock=now()))
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'))as pool:
        futures=[pool.submit(base,group,a,b) for a,b in ranges]
        for f in futures:f.result()
    files=[digest(OUT/f'p2/{group}/{i:04}.gz')for i in range(lo,hi)]
    save(f'p2/{group}/block-{lo}-{hi}.json',dict(files=files,n=len(files),group=group))
if __name__=='__main__':take(sys.argv[1],*map(int,sys.argv[2:]))
