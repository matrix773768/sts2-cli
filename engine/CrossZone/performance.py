"""Repeated single-core release panel, with a separate output path from the acceptance gate."""
import ctypes
import json
import shutil
import subprocess
import time
import numpy as np
from ppo import WORK,EXP,EXE,cores,pin
from verify import save

class Memory(ctypes.Structure):
    _fields_=[("cb",ctypes.c_uint32),("faults",ctypes.c_uint32),("peak",ctypes.c_size_t),("rest",ctypes.c_size_t*7)]
def repeat():
    mask=cores()[0];pin(mask)
    root=WORK/"performance-repeat"
    (root/"m1-rep-0").mkdir(parents=True,exist_ok=True)
    (root/"m1-rep-3b").mkdir(exist_ok=True)
    shutil.copyfile(EXP.parent/"m1-rep-0/panel.json",root/"m1-rep-0/panel.json")
    trials=[];peaks=[]
    for _ in range(7):
        p=subprocess.Popen([EXE,"verify",root,WORK])
        mem=Memory();mem.cb=ctypes.sizeof(mem);peak=0
        while p.poll() is None:
            if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(p._handle)),ctypes.byref(mem),mem.cb):
                peak=max(peak,mem.peak)
            time.sleep(.025)
        assert p.returncode==0 and peak>0
        trials.append(json.loads((root/"m1-rep-3b/native.json").read_bytes()));peaks.append(peak)
    def median(x):
        if isinstance(x[0],dict):return {k:median([r[k] for r in x]) for k in x[0]}
        if x[0] is None:return None
        return np.median(x,axis=0).tolist()
    summary=median(trials)
    for m in ("A","B","C","P1","P2"):
        for scene in ("stress","frozen"):
            v=summary[m][scene]
            # The old C has the local attention participants only.
            active,hubs,edges,entities,focus=v.pop("mean_participants_hubs_incidence_entities_focus")
            v["participants"]=focus if m=="C" else active
            v["channel_count"]=hubs;v["directed_incidence"]=edges;v["entity_count"]=entities
            v["free_focus"]=focus if m not in ("A","B") else 0
    save(EXP/"performance.json",dict(repetitions=len(trials),affinity=mask,native_process_peak_bytes=max(peaks),
         median_of_run_quantiles=summary,decision_p50_per_run={m:[r[m]["decision_ns"][0] for r in trials] for m in summary}))
if __name__=="__main__":repeat()
