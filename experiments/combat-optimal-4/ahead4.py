"""Borrow idle memory for the PP prefix while batch 2 handles PR and II.
Hand back at the first II checkpoint. Never write to a live PP shard.
"""
from stream4 import *
def ahead(a=18):
    assert a in (18,24)
    f=curve(7,a)
    def handover():return any(curve(7,13).glob('d*.json'))or (curve(7,19)/'stop.json').exists()
    if handover()or f.exists():return
    last=None
    for t in range(3,28,2):
        while avail()<3.6e9 and not handover():time.sleep(15)
        if handover():break
        tag=ctag(a,t);reset=int(tag!=last)
        if reset:
            if last:z.close()
            z=DP(tag);last=tag
        y=layer(z,7,a,t,reset)
        guard(6e9)
        path=f/f'd{t:02}.json';passed=any(curve(7,13).glob('d*.json'))
        put(K/f'overlap/{a}-{t}.json'if passed else path,dict(y,i=7,a=a,at=now(),engine=tag,reset=reset))
        print(t,round(y['wall']/1e9),float(gap(y)),now(),flush=True)
        if passed:break
        if not gap(y) or y['peak']>6.5e9 or y['stats'][9]>4e6:
            put(f/'stop.json',dict(reason='equal'if not gap(y)else 'memory',t=t,at=now()));break
    if last:z.close()
if __name__=='__main__':ahead(int(sys.argv[1])if len(sys.argv)>1 else 18)
