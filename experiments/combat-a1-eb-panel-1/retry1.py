"""Retry only unwritten slots. Preserve any future timing assertion's actual clocks and proof."""
from siteeb import *
import reference1,reference2
def resume():
    m=get('manifest.json');p=digest(native.LOCK)
    done=sorted((OUT/'reference').glob('*.gz'))
    assert [f.stem for f in done]==[r['slot']for r in m['rows'][:len(done)]]
    seen={f.stem:digest(f)for f in done}
    writeout(f'resumptions/{time.time_ns()}.json',dict(count=len(done),manifest=p,complete=seen,at=now(),rule='Unchanged P, unchanged clocks8, first unwritten original slot'))
    fun=reference1.WithEvidence.execute
    def extra(self,r):
        try:return fun(self,r)
        except Exception:
            tb=sys.exc_info()[2];timings={}
            while tb:
                if tb.tb_frame.f_code.co_name=='battle':
                    timings.update({k:v for k,v in tb.tb_frame.f_locals.items()if k in ('timing','start','finish')})
                tb=tb.tb_next
            writeout(f'resumptions/error-{time.time_ns()}.gz',dict(at=now(),manifest=p,public=r['public'],
               times=timings,last=self.p.last,engine=self.last['wall']if self.last else None,
               proof=self.last['proof']if self.last and 'proof'in self.last else None))
            raise
    reference1.WithEvidence.execute=extra
    reference2.start()
    assert all(digest(native.baseline_file(s))==h for s,h in seen.items())
if __name__=='__main__':resume()
