"""Separate resource evidence, with an unambiguous absolute deadline from the first lock."""
from opt import *
import ctypes
def ram():
    class M(ctypes.Structure):_fields_=[('len',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(a,ctypes.c_ulonglong)for a in ['total','avail','page','unused','virtual','virtual_avail','extended']]
    a=M();a.len=ctypes.sizeof(a)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(a))
    return [a.total,a.avail,a.load]
def stamp5(k,estimate,plan,notes):
    v=dict(slot=k,at=now(),deadline=lockread()['clock']['deadline_local'],elapsed=time.monotonic()-MONO,remaining=left(),free=safe(),ram=ram(),
        forecast_s=estimate,plan=plan,notes=notes,reserve_s=estimate*1.3+1200)
    print(v,flush=True);store(f'forecast/{k}.json',v)
if __name__=='__main__':stamp5(sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4])
