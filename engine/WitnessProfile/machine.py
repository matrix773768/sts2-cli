"""Process-tree CPU, logical IO byte counters and sampled aggregate working set on Windows."""
import ctypes as c
from ctypes import wintypes as w
import os,threading,time
kernel=c.WinDLL("kernel32",use_last_error=True)
psapi=c.WinDLL("psapi",use_last_error=True)
class Memory(c.Structure):
    _fields_=[("cb",w.DWORD),("faults",w.DWORD)]+[(n,c.c_size_t) for n in ("peak","ws","pagedpeak","paged","nonpeak","non","page","pagepeak")]
class IO(c.Structure):
    _fields_=[(x,c.c_uint64) for x in ("rops","wops","other","read","write","otherbytes")]
def snap(handle):
    h=w.HANDLE(handle);ts=[w.FILETIME() for _ in range(4)];io=IO();mem=Memory();mem.cb=c.sizeof(mem)
    if not kernel.GetProcessTimes(h,*map(c.byref,ts)) or not kernel.GetProcessIoCounters(h,c.byref(io)) or not psapi.GetProcessMemoryInfo(h,c.byref(mem),mem.cb):raise c.WinError()
    cpu=sum((v.dwHighDateTime<<32)+v.dwLowDateTime for v in ts[2:])/1e7
    return cpu,io.read,io.write,mem.ws
class Monitor:
    def __init__(self,workers):
        self.handles=[-1]+[int(p._handle) for p in workers.processes]
        self.begin=[snap(h) for h in self.handles];self.stop=threading.Event();self.peak=0
        self.thread=threading.Thread(target=self.track);self.thread.start()
    def track(self):
        while not self.stop.is_set():
            self.peak=max(self.peak,sum(snap(h)[3] for h in self.handles));self.stop.wait(.04)
    def finish(self):
        self.stop.set();self.thread.join()
        delta=[[b-a for a,b in zip(x,snap(h))] for h,x in zip(self.handles,self.begin)]
        return dict(cpu_python=delta[0][0],cpu_workers=sum(x[0] for x in delta[1:]),cpus=os.cpu_count(),
                    io_read=sum(x[1] for x in delta),io_write=sum(x[2] for x in delta),peak_ws=self.peak)
