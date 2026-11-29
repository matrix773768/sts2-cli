"""Read the Windows peak working set while the process handle is still open."""
import ctypes
from ctypes import wintypes

class Counters(ctypes.Structure):
    _fields_=[("cb",wintypes.DWORD),("faults",wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in (
        "peak","current","peak_paged","paged","peak_nonpaged","nonpaged","pagefile","peak_pagefile")]
def peak_mib(handle=None):
    handle=handle if handle is not None else ctypes.windll.kernel32.GetCurrentProcess()
    stats=Counters();stats.cb=ctypes.sizeof(stats)
    ok=ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(handle),ctypes.byref(stats),stats.cb)
    if not ok:raise OSError("GetProcessMemoryInfo")
    return stats.peak/(1024**2)
