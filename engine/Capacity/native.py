"""Repeat the release panel on one physical performance core."""
import ctypes
import json
import shutil
import subprocess
import time

from verify_capacity import EXP, WORK
from performance import Memory
from ppo import cores, pin, save


def main():
    mask=cores()[0]
    pin(mask)
    root=WORK/"native-panel"
    (root/"m1-rep-0").mkdir(parents=True,exist_ok=True)
    (root/EXP.name).mkdir(exist_ok=True)
    shutil.copyfile(EXP.parent/"m1-rep-0/panel.json",root/"m1-rep-0/panel.json")
    exe=WORK.parent/"rep0-probe-build/target/release/rep3c.exe"
    trials=[];peaks=[]
    for _ in range(3):
        p=subprocess.Popen([exe,"verify",root,WORK])
        m=Memory();m.cb=ctypes.sizeof(m);peak=0
        while p.poll() is None:
            if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(p._handle)),ctypes.byref(m),m.cb):
                peak=max(peak,m.peak)
            time.sleep(.025)
        assert p.returncode==0 and peak>0
        trials.append(json.loads((root/EXP.name/"native.json").read_bytes()))
        peaks.append(peak)
    def p50(t,m,cache):
        return t[m]["paired_"+cache]["project_encode_from_frame_decision_with_step_ns"][3][0]
    costs=[p50(t,"C+2","on") for t in trials]
    selected=sorted(range(len(costs)),key=costs.__getitem__)[len(costs)//2]
    result=trials[selected]
    result["repetitions"]=dict(affinity=mask,selected=selected,process_peak_bytes=peaks,
        criterion="median C+2 warm-session paired decision P50",
        paired_decision_ns={m:{k:[p50(t,m,k) for t in trials] for k in ("on","off")} for m in ("A2","B2","C+2")})
    save(EXP/"native.json",result)


if __name__=="__main__":
    main()
