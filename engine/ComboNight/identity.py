"""Immutable night identity and the physical clock used by every worker."""
import os,sys,json,time,gzip,hashlib
from pathlib import Path
from datetime import datetime
if os.name=="nt" and os.getenv("REP12B_QUIET")=="1":
    # A child inherits the affinity and idle class, but Windows can leave its QoS policy automatic.
    import ctypes as _ct
    from ctypes import wintypes as _wt
    _kernel=_ct.WinDLL("kernel32",use_last_error=True)
    _set_info=_kernel.SetProcessInformation
    _set_info.argtypes=[_wt.HANDLE,_ct.c_int,_ct.c_void_p,_wt.DWORD]
    _eco=(_wt.DWORD*3)(1,1,1)
    _set_info(_wt.HANDLE(-1),4,_ct.byref(_eco),_ct.sizeof(_eco))
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1];WORK=REPO.parent
ASSET=Path(os.environ.get("STS2_ASSET_ROOT",WORK/"sts2-assets")).resolve()
OUT=REPO/"experiments/m1-rep-12b-night"
LOG=ASSET/"experiment-logs/rep12b-night-v1";DATA=ASSET/"trajectories/rep12b-night-v1";MODEL=ASSET/"checkpoints/rep12b-night-v1"
for p in (OUT,LOG,DATA,MODEL):p.mkdir(parents=True,exist_ok=True)
START=datetime.fromisoformat("2026-12-03T23:21:00+08:00").timestamp()
END=START+36000;GATE=END-45*60
def sharing_retry(operation,*args):
    for attempt in range(9):
        try:return operation(*args)
        except PermissionError:
            if os.name!="nt" or attempt==8:raise
            time.sleep(min(1.5,.05*2**attempt))
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+f".{os.getpid()}.partial")
    raw=json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    sharing_retry(tmp.write_bytes,gzip.compress(raw,1) if p.suffix==".gz" else raw);sharing_retry(os.replace,tmp,p)
def read(p):
    raw=sharing_retry(p.read_bytes);return json.loads(gzip.decompress(raw) if p.suffix==".gz" else raw)
def sha(p):
    digest=hashlib.sha256()
    with sharing_retry(p.open,"rb") as source:
        for block in iter(lambda:source.read(1<<20),b""):digest.update(block)
    return digest.hexdigest()

def job_cpu():
    import ctypes as ct
    sys.path.insert(0,str(REPO/"tools"))
    from training_manager import windows as win
    usage=win.JobAccounting()
    win.checked(win.query_job(None,1,ct.byref(usage),ct.sizeof(usage),None))
    return sum(usage.times[:2])/1e7

if os.name=="nt" and os.getenv("REP12B_QUIET")=="1":
    import atexit
    _process_started=time.time()
    @atexit.register
    def _account():
        shape=type("JobAccounting",(_ct.Structure,),{"_fields_":[("times",_ct.c_int64*4),("faults",_wt.DWORD),("total",_wt.DWORD),("active",_wt.DWORD),("terminated",_wt.DWORD)]})
        usage=shape();query=_kernel.QueryInformationJobObject
        query.argtypes=[_wt.HANDLE,_ct.c_int,_ct.c_void_p,_wt.DWORD,_ct.c_void_p]
        if query(None,1,_ct.byref(usage),_ct.sizeof(usage),None):
            write(LOG/"process-accounting"/f"{os.getpid()}-{int(_process_started*1000)}.json",
                  dict(pid=os.getpid(),parent=os.getppid(),start=_process_started,end=time.time(),process_cpu_s=time.process_time(),
                       job_user_s=usage.times[0]/1e7,job_kernel_s=usage.times[1]/1e7,job_processes=usage.total,argv=sys.argv))
