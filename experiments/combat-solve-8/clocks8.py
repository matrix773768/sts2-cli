"""One supervised Windows job, including worker, persistent children and exited helpers."""
import time, ctypes as ct
from ctypes import wintypes as wt
class Times(ct.Structure):
    _fields_=[('elapsed',ct.c_longlong*4),('counts',wt.DWORD*4)]
job=ct.WinDLL('kernel32',use_last_error=True).QueryInformationJobObject
job.argtypes=[wt.HANDLE,wt.DWORD,ct.c_void_p,wt.DWORD,ct.c_void_p]
job.restype=wt.BOOL
def stamp():
    q=Times()
    if not job(None,1,ct.byref(q),ct.sizeof(q),None):raise ct.WinError(ct.get_last_error())
    return (time.perf_counter_ns(),100*(q.elapsed[0]+q.elapsed[1]),q.counts[2])
def duration(v,z):
    assert z[0]>v[0] and z[1]>=v[1] and min(z[2],v[2])>0
    return dict(start=v,end=z,wall=z[0]-v[0],cpu=z[1]-v[1])
