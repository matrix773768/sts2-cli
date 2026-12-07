"""Keep the host awake during the overnight study with a thread-local request."""
import ctypes
from time import sleep,time

from capacity_study import OUT,cutoff,save

CONTINUOUS=0x80000000
SYSTEM_REQUIRED=1

if __name__=="__main__":
    set_state=ctypes.windll.kernel32.SetThreadExecutionState
    prior=set_state(CONTINUOUS|SYSTEM_REQUIRED)
    save(OUT/"wake-request.json",dict(start=time(),accepted=bool(prior),notification="system only, active while this worker runs"))
    try:
        while time()+10<cutoff("reap") and not (OUT/"controller-end.json").exists():
            sleep(10)
    finally:
        set_state(CONTINUOUS)
        save(OUT/"wake-released.json",dict(at=time(),released=True))
