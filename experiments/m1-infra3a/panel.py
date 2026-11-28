"""Sequential panels of concurrent independent Rust processes. Python handles files only."""
import argparse
import ctypes
import hashlib
import json
import pathlib
import platform
import subprocess
import time
from ctypes import wintypes

def usage(proc):
    times = [ctypes.c_ulonglong() for _ in range(4)]
    handle = wintypes.HANDLE(int(proc._handle))
    if not ctypes.windll.kernel32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
        raise ctypes.WinError()
    class Memory(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in ("peak", "rss", "pp", "p", "np", "n", "page", "peakpage")]
    mem = Memory()
    mem.cb = ctypes.sizeof(mem)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(mem), mem.cb):
        raise ctypes.WinError()
    return {"cpu_s": sum(t.value for t in times[2:]) / 1e7, "peak_rss": mem.peak,
            "lifetime_s": (times[1].value-times[0].value)/1e7}

def panel(binary, output, mode, workers, count, first, probe):
    folder = output / f"{mode}-{workers}"
    folder.mkdir(parents=True)
    group = []
    start = time.perf_counter()
    for i in range(workers):
        begin = first + count*i//workers
        n = count*(i+1)//workers-count*i//workers
        trace = folder / f"trace{i}.jsonl"
        summary = folder / f"runs{i}.jsonl"
        with summary.open("xb") as dst, (folder / f"stderr{i}.txt").open("xb") as err:
            proc = subprocess.Popen([binary, mode, str(begin),str(n),trace]+(["probe"] if probe else []), stdout=dst,stderr=err)
        group.append((proc,trace,summary,begin,n))
    for p,*_ in group:
        p.wait()
    wall = time.perf_counter()-start
    runs, processes = [], []
    for p,trace,summary,begin,n in group:
        rows = {r["seed"]:r for line in summary.read_bytes().splitlines() if (r:=json.loads(line))}
        runs.extend(rows.get(i, {"seed":i,"reason":"missing"}) for i in range(begin,begin+n))
        processes.append(dict(exit=p.returncode,trace_bytes=trace.stat().st_size,
                              sha256=hashlib.file_digest(trace.open("rb"),"sha256").hexdigest() if hasattr(hashlib,"file_digest") else hashlib.sha256(trace.read_bytes()).hexdigest(),**usage(p)))
    return dict(mode=mode,workers=workers,attempts=count,wall_s=wall,processes=processes,runs=runs)

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("binary",type=pathlib.Path)
    parser.add_argument("output",type=pathlib.Path)
    parser.add_argument("--count",type=int,default=128)
    parser.add_argument("--first",type=int,default=1000)
    parser.add_argument("--modes",default="ABC")
    parser.add_argument("--workers",default="1,2,4")
    parser.add_argument("--probe",action="store_true")
    a=parser.parse_args()
    for mode in (a.modes.split(",") if "," in a.modes or a.modes.startswith("L2") else a.modes):
        for w in map(int,a.workers.split(",")):
            r=panel(a.binary.resolve(),a.output,mode,w,a.count,a.first,a.probe)
            (a.output/f"{mode}-{w}.json").write_text(json.dumps(r,separators=(",",":")))
            print(mode,w,r["wall_s"],{k:sum(x["reason"]==k for x in r["runs"]) for k in set(x["reason"] for x in r["runs"])},flush=True)
