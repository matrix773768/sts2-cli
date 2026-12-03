"""Hard process-tree deadline. A failed generation preserves the last atomic update."""
import argparse
import subprocess
import ctypes
from ctypes import wintypes
from night_inputs import *

def verify_sources():
    accepted=read(LOG/"accepted.json")["implementation"]
    for module in ("night_inputs.py","night.py","night_learner.py","inventory.py","panels.py"):
        raw=(HERE/module).read_bytes()
        if accepted[module] not in {hashlib.sha256(data).hexdigest() for data in (raw,raw.replace(b"\r\n",b"\n"))}:
            raise ValueError(f"accepted training implementation changed: {module}")

def bounded(command,cutoff,log):
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.CreateJobObjectW.restype=wintypes.HANDLE
    job=wintypes.HANDLE(kernel.CreateJobObjectW(None,None))
    if not job:raise ctypes.WinError(ctypes.get_last_error())
    class Basic(ctypes.Structure):
        _fields_=[("per_process",ctypes.c_int64),("per_job",ctypes.c_int64),("flags",wintypes.DWORD),
                  ("minimum",ctypes.c_size_t),("maximum",ctypes.c_size_t),("active",wintypes.DWORD),
                  ("affinity",ctypes.c_size_t),("priority",wintypes.DWORD),("schedule",wintypes.DWORD)]
    class Extended(ctypes.Structure):
        _fields_=[("basic",Basic),("io",ctypes.c_uint64*6),("memory",ctypes.c_size_t*4)]
    info=Extended();info.basic.flags=0x2000
    if not kernel.SetInformationJobObject(job,9,ctypes.byref(info),ctypes.sizeof(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    with log.open("ab") as f:
        proc=subprocess.Popen(command,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|0x4)
        handle=wintypes.HANDLE(int(proc._handle))
        try:
            if not kernel.AssignProcessToJobObject(job,handle):
                proc.kill();raise ctypes.WinError(ctypes.get_last_error())
            if ctypes.windll.ntdll.NtResumeProcess(handle)!=0:raise OSError("failed to resume bounded child")
            try:return proc.wait(timeout=max(0,cutoff-time.time()))
            except subprocess.TimeoutExpired:
                if not kernel.TerminateJobObject(job,124):raise ctypes.WinError(ctypes.get_last_error())
                proc.wait(timeout=15);return 124
        finally:kernel.CloseHandle(job)

def accept():
    a=read(LOG/"initial.json");p=read(LOG/"pilot.json");b=read(LOG/"restored.json");proof=read(LOG/"reward-proof.json")
    assert a["weights"]==INDEX["best"]["files"]["weights"]["sha256"] and not a["optimizer_states"]
    assert max(a["parity"]["logit_logp_value_predictions"])<4e-5
    assert b["update"]["generation"]==p["weights"] and p["stat"]["generation"]==a["weights"]
    for x in (p["stat"],b["update"]):
        assert sum(x["frames"].values())==4096 and x["ppo"]["parity"]<4e-5 and x["ppo"]["metrics"]["grad_norm"]>0
    draws=sum([zipped(LOG/"updates"/f"{u:06}.json.gz")["draws"] for u in (1,2)],[])
    assert set(r["hp"] for r in draws if r["selected"]>0)=={0,75,100}
    assert len(proof["cases"])==2 and proof["hidden_checks"]>0
    limit=deadline("accept_by"); assert time.time()<limit
    code=bounded([sys.executable,"-c","import time;time.sleep(60)"],time.time()+.5,LOG/"deadline-test.log")
    assert code==124
    receipt=dict(passed_at=time.time(),pilot_frames=8192,hard_kill_code=code,reward_cases=len(proof["cases"][0]),
                 implementation={p.name:assets.sha(p) for p in HERE.glob("*.py")},
                 restore=b["update"]["weights"],pins={f:assets.entry(LOG/f) for f in ("initial.json","pilot.json","restored.json","reward-proof.json")})
    assert time.time()<limit
    save(LOG/"accepted.json",receipt)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=("accept","train"));a=p.parse_args()
    if a.action=="accept":accept()
    else:
        verify_sources()
        rc=bounded([sys.executable,"-u",str(HERE/"night.py"),"train"],deadline("train_stop"),LOG/"train.log")
        save(LOG/"supervisor.json",dict(exit=rc,stopped=time.time()))
        sys.exit(rc)
