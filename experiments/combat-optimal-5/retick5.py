"""Audit supplement. Preserve blind costs exactly, including an idle service's late tick.
The original reader and the locked planner remain byte-identical.
"""
import audit5 as a
from opt import *
import inspect
def billed(r):
    if r['arm']=='X':return strict(r)
    b=r['before'];e=r['after']
    d=[v-u for u,v in zip(b,e,strict=True)]
    if not d[2] and not d[3]:return strict(r)
    # Counter is sampled on process boundaries. No P/W invocation may bill
    # more than one delayed 1/64-second quantum per idle child here.
    assert d[2]in (0,15625000)and d[3] in (0,15625000)
    assert min(d)>=0 and d[0]==r['wall']and 0<r['first']<=d[0]and max(r['peak'])<4e9
    assert r['env_wall']>=0 and 0<=r['env']<=d[1]
    cpu=d[1]+d[2]-r['env']
    assert cpu==r['cpu']and cpu>=0
    store(f"service/tick/{r['n']}-{r['arm']}.json",dict(delta=d,billed=cpu,env=r['env'],arm=r['arm'],n=r['n']))
    return cpu
strict=a.timeline
a.timeline=billed
if __name__=='__main__':
    assert hashfile(HOME/'audit5.py')==read(J/'review-plan.json')['reader']
    # All rows, including the original successes, run again. Existing rows
    # compare byte-for-byte in store().
    ns=vars(a).copy()
    exec(inspect.getsource(a.worker).replace('if not dst.exists():store','store'),ns)
    ns['__file__']=__file__
    exec(inspect.getsource(a.review),ns)
    if len(sys.argv)==2:
        store('service/tick-policy.json',dict(at=now(),trigger='0582.gz P, idle Roll +15625000ns. No rebilling.',before=hashfile(HOME/'audit5.py'),after=hashfile(HOME/'retick5.py'),completed=source(J/'checked')))
        ns['review'](int(sys.argv[1]))
    else:ns['worker'](*map(int,sys.argv[1:]))
