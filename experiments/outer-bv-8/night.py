"""Continue disjoint completed work under the original clock. No metrics from game outcomes are read here."""
from bv import *
import produce8 as produce
from statistics import median
def completed():
    done=sorted((U/'complete/training').glob('*.json'))
    assert [p.stem for p in done]==[f'{i*128:05d}' for i in range(len(done))]
    return done
def estimate():
    rows=[load(p) for p in completed()[-12:]]
    if not rows:return 365.
    data=[sum(v['wall'] for v in r['costs'].values()) for r in rows]
    return max(235.,median(data)*1.19+24,max(data[-4:])+20)
def main(name,limit,group='5'):
    assert name=='rolling'
    ceiling=int(limit)
    assert ceiling<=26000
    start=int(elapsed())
    dest=U/'admission'/str(time.time_ns())
    while True:
        produce.pinned()
        before=elapsed()
        first=len(completed())
        estimate_s=estimate()
        remaining=ceiling-before
        n=min(int(group),int(remaining/estimate_s),128-first)
        if n<=0:break
        put(dest/f'{first:03d}.json',dict(first=first,count=n,elapsed=before,budget=ceiling,
            predicted_per_unit=estimate_s,free=shutil.disk_usage(U).free))
        print('dispatched',first,n,round(estimate_s),stamp(),flush=True)
        produce.main('training',first,n)
        assert len(completed())==first+n
        print('finished',first,n,round(elapsed()-before),stamp(),flush=True)
    print('review budget',len(completed()),int(elapsed()),stamp(),flush=True)
if __name__=='__main__':run(main)
