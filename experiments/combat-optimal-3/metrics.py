import ctypes as ct,time
from ctypes import wintypes as win
class MEM(ct.Structure):
    _fields_=[('cb',win.DWORD),('faults',win.DWORD)]+[(k,ct.c_size_t)for k in 'peak rss pp p np n page peakpage'.split()]
def meter(p=None):
    h=win.HANDLE(-1 if p is None else int(p._handle))
    m=MEM();m.cb=ct.sizeof(m)
    assert ct.windll.psapi.GetProcessMemoryInfo(h,ct.byref(m),m.cb)
    a=[ct.c_ulonglong()for j in range(4)]
    assert ct.windll.kernel32.GetProcessTimes(h,*(ct.byref(x)for x in a))
    return (a[2].value+a[3].value)*100,m.peak
def tick(p=None):return time.perf_counter_ns(),meter()[0]+(meter(p)[0]if p else 0)
def elapsed(s,p=None):
    wall,cpu=tick(p)
    return dict(wall=wall-s[0],cpu=cpu-s[1],peak=meter(p)[1],hostPeak=meter()[1])
