"""Windows wall-clock supervisor for a single explicitly launched training run."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time

class JobLimits(ctypes.Structure):
    _fields_ = [("process_time",ctypes.c_int64),("job_time",ctypes.c_int64),
                ("flags",wintypes.DWORD),("min_ws",ctypes.c_size_t),("max_ws",ctypes.c_size_t),
                ("active",wintypes.DWORD),("affinity",ctypes.c_size_t),
                ("priority",wintypes.DWORD),("scheduling",wintypes.DWORD)]

class ExtendedLimits(ctypes.Structure):
    _fields_ = [("basic",JobLimits),("io",ctypes.c_uint64*6),
                ("process_memory",ctypes.c_size_t),("job_memory",ctypes.c_size_t),
                ("peak_process",ctypes.c_size_t),("peak_job",ctypes.c_size_t)]

def job_api():
    lib=ctypes.WinDLL("kernel32",use_last_error=True)
    signatures={
        "CreateJobObjectW":(wintypes.HANDLE,[ctypes.c_void_p,wintypes.LPCWSTR]),
        "SetInformationJobObject":(wintypes.BOOL,[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]),
        "AssignProcessToJobObject":(wintypes.BOOL,[wintypes.HANDLE,wintypes.HANDLE]),
        "CloseHandle":(wintypes.BOOL,[wintypes.HANDLE])}
    for name,(result,params) in signatures.items():
        fn=getattr(lib,name)
        fn.restype,fn.argtypes=result,params
    return lib

def launch(args,options,command=None):
    start=time.monotonic()
    kernel=job_api()
    job=kernel.CreateJobObjectW(None,None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    proc=None
    try:
        limits=ExtendedLimits()
        limits.basic.flags=0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not kernel.SetInformationJobObject(job,9,ctypes.byref(limits),ctypes.sizeof(limits)):
            raise ctypes.WinError(ctypes.get_last_error())
        args.out.mkdir(exist_ok=True,parents=True)
        marker=args.out/"timing.json"
        previous=json.loads(marker.read_bytes())["elapsed"] if marker.exists() else 0.
        if command is None:
            command=[sys.executable,"-B",Path(__file__).with_name("train.py"),args.arm,"--out",args.out,
                     "--wall-seconds",str(previous+args.wall_seconds),*options]
        proc=subprocess.Popen(command)
        if not kernel.AssignProcessToJobObject(job,int(proc._handle)):
            error=ctypes.WinError(ctypes.get_last_error())
            proc.kill()
            proc.wait()
            raise error
        reason="trainer exit"
        try:
            code=proc.wait(timeout=max(0.,args.wall_seconds-(time.monotonic()-start)))
        except subprocess.TimeoutExpired:
            reason="wall budget"
            code=0
    finally:
        # Closing this private job releases only this learner and its descendant workers.
        kernel.CloseHandle(job)
        if proc is not None:
            proc.wait()
    record=dict(reason=reason,exit_code=code,budget_s=args.wall_seconds,elapsed_s=time.monotonic()-start,
                pid=proc.pid,last_timing=json.loads(marker.read_bytes()) if marker.exists() else None)
    dest=args.out/f"invocation-{time.time_ns()}.json"
    temp=dest.with_suffix(".tmp")
    temp.write_text(json.dumps(record),encoding="utf8")
    os.replace(temp,dest)
    print(json.dumps(record),flush=True)
    return code

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False,
        epilog="Pass --start, --fork, --online-pool, --migrate-4a, --rollout, --minibatch, --microbatch, --workers, --target and --eval-every to train.py.")
    p.add_argument("arm",choices=("A","B","C"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--wall-seconds",type=float,required=True,help="hard budget for this invocation, including Python startup")
    args,options=p.parse_known_args()
    if not 0<args.wall_seconds<float("inf"):
        p.error("a positive finite wall-clock budget is required")
    archive=Path(__file__).resolve().parents[2]/"experiments/m1-rep-4a"
    if any(args.out.resolve().is_relative_to(p) for p in (archive,archive.with_name("m1-rep-4a1"))):
        p.error("choose a working directory outside the archived experiment")
    sys.exit(launch(args,options))
