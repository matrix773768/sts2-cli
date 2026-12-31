"""Native actor timing starts after the same public prefix is restored."""
import runpy
from lab3 import *
Planner=runpy.run_path(str(X/'probe3.py'))['Planner']
import ctypes
def peak(p):
    buf=(ctypes.c_size_t*12)()
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(p._handle)),buf,ctypes.sizeof(buf))
    return int(buf[1])
def clock(p):
    v=[ctypes.c_ulonglong()for _ in range(4)]
    assert ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(p._handle)),*[ctypes.byref(a)for a in v])
    return 100*(v[2].value+v[3].value)
def measure(b,q):
    guard()
    start=clock(b.p);t=time.perf_counter_ns()
    x=b.ask(q)
    duration=time.perf_counter_ns()-t;cpu=clock(b.p)-start
    mem=peak(b.p)
    assert mem<5500000000
    x.update(request=duration,worker=cpu,peak=mem)
    if 'restore'in x:
        x['online']=sum(p['time'][0] for p in x['log']if 'time'in p)+x['moves_ns']
        x['wall']=duration-x['restore']
    return x
def first(tag,series,options,n=12,check=True):
    root=W/series
    root.mkdir(exist_ok=True)
    with fac.closing(Planner(tag,root/'pilot.log'))as b:
        for j,r in enumerate(roster('dev')[:n]):
            q=port.req(r)
            z=measure(b,dict(**q,options=options,save=True,check=check))
            record(root/f'{j}.gz',dict(r=r,result=z,cfg=options,tag=tag))
            if 'error'in z:print('failure',j,z['error'],flush=True);continue
            old=fac.old('anchor/T',r)
            print(j,r['cell'],z['settled'],old['settled'],len(z['log']),round(z['online']/1e6),z['checks'],z['peak'],flush=True)
if __name__=='__main__':first('one','first',dict(cols=5,scenes=2,layers=2))
