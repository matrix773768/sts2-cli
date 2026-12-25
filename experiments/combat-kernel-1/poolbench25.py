"""Second-stage allocator ablation, after paired micro measurements."""
import bench25 as bench
from common25 import *
import ctypes
bench.ARMS.update(M=('N2816m28',4),RM=('N2816m28',5),CM=('N2816m28',6),RCM=('N2816m28',7))
old=bench.measure
def capture(*a,**kw):
    q,z=old(*a,**kw)
    mem=(ctypes.c_ulonglong*12)();mem[0]=80
    proc=lab.live.nv.LAB.bridge.proc
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(proc._handle)),mem,80)
    z.update(native_peak=mem[1],host_peak=health()['peak'])
    return q,z
bench.measure=capture
def qualify():
    f=K/'qualpool';meta=read(K/'build/heap/meta.json')
    if not f.exists():prep(f,meta['binary'],dict(scope='allocator correctness',code=fh(Path(__file__))))
    boot(f);pool,_=xp.roster('b2',128)
    checks=0
    for i,r in enumerate(read(K/'pilot.gz')):
        ensure()
        b=loadfight(r,pool[r['world_key']])
        orig=read(K/'replay/parts'/(r['world_key']+'.gz'))
        v=next(x for x in orig['rows']if x['i']==i)
        a=bench.arm('RCM',b,'cut',extra=24,micro=1)
        if not pair_eq(v['reference'],a):
            emit(f/'incident.gz',[i,r,v['reference'],a]);raise ValueError(i)
        assert head(a)['nplan']['micro']['checks']==v['stats']['native']
        if i<8:assert pair_eq(read(K/'legacy'/f'{i}-N.gz'),a)
        checks+=v['stats']['native'];emit(f/f'{i}.gz',a)
    emit(f/'pass.json',dict(checks=checks,n=i+1));print('pool shadow',checks)
if __name__=='__main__':
    if sys.argv[1]=='qualify':qualify()
    else:bench.run(*sys.argv[1:])
