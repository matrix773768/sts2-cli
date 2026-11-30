"""One NV-SMI sampler per short run. CPU is host-wide busy percentage."""
import ctypes
import subprocess
import threading
from time import perf_counter


def cpu_times():
    idle,kern,user=(ctypes.c_ulonglong() for _ in range(3))
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kern),ctypes.byref(user)):
        raise ctypes.WinError()
    return idle.value,kern.value+user.value


class Monitor:
    def __enter__(self):
        self.rows=[]
        self.start=perf_counter()
        fields="utilization.gpu,memory.used,power.draw,power.limit,temperature.gpu,clocks.sm,clocks.mem"
        self.process=subprocess.Popen(["nvidia-smi","--query-gpu="+fields,"--format=csv,noheader,nounits","-lms","500"],
                                      stdout=subprocess.PIPE,text=True)
        self.thread=threading.Thread(target=self.read,daemon=True)
        self.thread.start()
        return self

    def read(self):
        idle,total=cpu_times()
        for line in self.process.stdout:
            values=[float(x) if x.strip() not in ("[N/A]","N/A") else None for x in line.split(",")]
            new_idle,new_total=cpu_times()
            busy=100*(1-(new_idle-idle)/(new_total-total)) if total!=new_total else None
            self.rows.append([perf_counter()-self.start,busy,*values])
            idle,total=new_idle,new_total

    def __exit__(self,*args):
        self.process.terminate()
        self.process.wait()
        self.thread.join()
        self.process.stdout.close()
