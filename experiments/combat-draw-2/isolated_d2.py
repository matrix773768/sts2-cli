"""Resume transport only. Unique paths per process, unchanged locked solver, panels and pricing."""
import points_d2 as pt
import checkset_d2 as held
from checkset_d2 import *
import time as clock
class Names:
    def time_ns(self):
        # Used only for the file stem of the diagnostic JSONL and H stderr.
        return f"{clock.time_ns()}-{os.getpid()}"
    def __getattr__(self,k):return getattr(clock,k)
def verified_restart():
    lock()
    fail=read(OUT.parent/'jobs/1798557150361684600.json')
    assert fail['args']==['checkset_d2','run']and fail['result']==1
    old=OUT/'runtime/1798557148324352400.jsonl'
    z=list(map(orjson.loads,old.read_bytes().splitlines()))
    assert len(z)==3 and [v['book'] is not None for v in z]==[False,False,True]
    # Require the independently re-run price result, and check the two clean records.
    for row,key in zip(z,['c1Weak-4-open','c1Weak-4-mid','c1Weak-4-open']):
        cfg='prices'if row['book']else'test'
        other=get('trial/'+cfg+'/'+key+'.gz')['trace']
        assert all(row[k]==other[k] for k in ('idx','menu','pre','post','work','counter','book'))
    if not (OUT/'transport.json').exists():
        save('transport.json',dict(at=now(),raw=digest(old),receipt=digest(OUT.parent/'jobs/1798557150361684600.json'),
             check='pre/post, all quotes, work, book matched repeated price process. Use pid only in filenames.',source=digest(__file__)))
if __name__=='__main__':
    if sys.argv[1]=='one':
        pt.time=Names()
        pt.hp.live.time=Names()
        held.evaluate(sys.argv[2])
    else:
        verified_restart()
        partition(['test','b','fixed','shift','changed','share','focus'],lambda v:['one',v])
        summary(analyze('confirm',HELD,TICKETS))
