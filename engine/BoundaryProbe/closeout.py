"""Give the post-drain archive its own absolute timer and the same local CPU envelope."""
from paths import *
import ctypes as ct,subprocess
from contextlib import nullcontext
from ctypes import wintypes as wt
sys.path.insert(0,str(HERE.parent/"ComboNight"))
import quiet_mode,training_manager.windows as win
def closeout():
    quiet_mode.OUT=OUT
    envelope=nullcontext() if (OUT/"performance-switch.json").exists() else quiet_mode.envelope("archive-envelope")
    with envelope,win.process_tree() as job:
        proc=subprocess.Popen([sys.executable,"-X","utf8",str(HERE/"archive.py")],creationflags=subprocess.CREATE_NO_WINDOW|4)
        try:
            win.attach(job,proc.pid)
            assert ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(proc._handle)))==0
            rc=proc.wait(timeout=max(1,END-time.time()-35))
            if rc:raise RuntimeError(("archive failed",rc))
        finally:
            win.drain(job);proc.wait()
if __name__=="__main__":closeout()

