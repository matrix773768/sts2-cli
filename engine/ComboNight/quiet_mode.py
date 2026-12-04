"""Process-local quiet envelope. No global power plan, clock, or fan settings are changed."""
from identity import *
import ctypes as ct,struct
from ctypes import wintypes as wt
sys.path.insert(0,str(REPO/"tools"))
from training_manager import windows as win
from contextlib import contextmanager
def affinity():
    target=win.current();allowed=ct.c_size_t();system=ct.c_size_t()
    get=win.api("GetProcessAffinityMask",wt.BOOL,wt.HANDLE,ct.POINTER(ct.c_size_t),ct.POINTER(ct.c_size_t))
    win.checked(get(target,ct.byref(allowed),ct.byref(system)))
    ids=[i for i in range(64) if allowed.value>>i&1];info={}
    try:
        sets=win.api("GetSystemCpuSetInformation",wt.BOOL,ct.c_void_p,wt.ULONG,ct.POINTER(wt.ULONG),wt.HANDLE,wt.ULONG)
        size=wt.ULONG();sets(None,0,ct.byref(size),None,0);buf=ct.create_string_buffer(size.value)
        win.checked(sets(buf,size.value,ct.byref(size),None,0));raw=buf.raw;at=0
        while at+24<=size.value:
            length,typ=struct.unpack_from("<II",raw,at)
            if length<24:break
            if typ==0 and int.from_bytes(raw[at+12:at+14],"little")==0:
                info[raw[at+14]]=(raw[at+18],raw[at+15])
            at+=length
    except (AttributeError,OSError):pass
    ids.sort(key=lambda i:(info.get(i,(0,i))[0],-i));cores=set();picked=[]
    for i in ids:
        cls,core=info.get(i,(0,i))
        if core in cores:continue
        cores.add(core);picked.append(i)
        if len(picked)==2:break
    return picked,info
@contextmanager
def envelope(label="quiet-envelope"):
    picks,info=affinity();selfh=win.current();envjob=win.checked(win.create_job(None,None))
    cap=False;cap_error=None
    try:
        try:
            # An enclosing job with no kill-on-close flag groups all experiment worker jobs.
            info_buf=(wt.DWORD*2)(5,800)
            win.checked(win.set_job(envjob,15,ct.byref(info_buf),ct.sizeof(info_buf)))
            win.checked(win.assign(envjob,selfh));cap=True
        except OSError as exc:cap_error=str(exc)
        if not cap:picks=picks[:1]
        setmask=win.api("SetProcessAffinityMask",wt.BOOL,wt.HANDLE,ct.c_size_t)
        win.checked(setmask(selfh,sum(1<<i for i in picks)))
        win.checked(win.api("SetPriorityClass",wt.BOOL,wt.HANDLE,wt.DWORD)(selfh,0x40))
        eco=(wt.DWORD*3)(1,1,1)
        eco_success=bool(win.api("SetProcessInformation",wt.BOOL,wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD)(selfh,4,ct.byref(eco),ct.sizeof(eco)))
        write(OUT/(label+".json"),dict(epoch=time.time(),processors=picks,topology=info,cpu_cap_pct=8 if cap else None,cap_error=cap_error,priority="idle",eco_qos=eco_success,gpu_updates_per_second=12))
        yield
    finally:win.close(envjob)
def pace(last):
    if os.environ.get("REP12B_QUIET")!="1":return time.perf_counter()
    now=time.perf_counter()
    if now-getattr(pace,"checked",-1e6)>10:
        pace.checked=now;pace.period=1/12
        path=LOG/"quiet-sensors.json"
        if path.exists():
            try:
                gpu=(read(path).get("gpus") or [{}])[0];temp=gpu.get("temperature_c") or 0;power=gpu.get("power_w") or 0
                if temp>=68 or power>=23:pace.period=1.0
                elif temp>=62 or power>=14:pace.period=.2
                elif not temp or time.time()-path.stat().st_mtime>100:pace.period=.2
            except (OSError,ValueError):pace.period=.2
        else:pace.period=.2
    time.sleep(max(0,last+pace.period-time.perf_counter()));return time.perf_counter()
