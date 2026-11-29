"""Run from a new output directory. First three arguments are binary, evidence, temporary directory."""
import ctypes
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import torch
from train import Network, gae, optimize, read_batch

exe, out, tmp = map(lambda s: Path(s).resolve(), sys.argv[1:4])
if (out/"production.json").exists() or (out/"w0.f32").exists():
    raise FileExistsError("Choose a fresh experiment directory")
out.mkdir(exist_ok=True, parents=True)
tmp.mkdir(exist_ok=True, parents=True)
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.manual_seed(71129)
def dump(name, obj):
    (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding="utf8")
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def usage(handle):
    if os.name != "nt":
        return {}
    from ctypes import wintypes as w
    h = w.HANDLE(handle)
    # PROCESS_MEMORY_COUNTERS has two DWORD fields followed by eight SIZE_T fields.
    class Memory(ctypes.Structure):
        _fields_ = [("cb",w.DWORD),("faults",w.DWORD),("peak",ctypes.c_size_t),("rest",ctypes.c_size_t*7)]
    mem = Memory()
    ctypes.windll.psapi.GetProcessMemoryInfo(h,ctypes.byref(mem),ctypes.sizeof(mem))
    stamps = (ctypes.c_ulonglong*4)()
    assert ctypes.windll.kernel32.GetProcessTimes(h,*[ctypes.byref(stamps,i*8) for i in range(4)])
    return {"peak_bytes":mem.peak,"cpu_s":(stamps[2]+stamps[3])/1e7}
start=time.perf_counter()
def elapsed():
    return time.perf_counter()-start
net=Network()
opt=torch.optim.Adam(net.parameters(),lr=.0003)
def save(i):
    t=elapsed()
    net.export(out/f"w{i}.f32")
    torch.save(dict(model=net.state_dict(),opt=opt.state_dict(),rng=torch.get_rng_state()),tmp/"resume.pt")
    return elapsed()-t
def restore():
    ck=torch.load(tmp/"resume.pt",weights_only=True)
    net.load_state_dict(ck["model"])
    opt.load_state_dict(ck["opt"])
    torch.set_rng_state(ck["rng"])
calls=[]
def produce(name,mode,i,seed,n,budget,rng,trace=False):
    prefix=tmp/name
    w=out/f"w{i}.f32"
    before=elapsed()
    p=subprocess.Popen(list(map(str,[exe,mode,w,prefix,seed,n,budget,rng,int(trace)])),stdout=subprocess.PIPE)
    try:
        stdout,_=p.communicate(timeout=max(1,1650-elapsed()))
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
        raise
    if p.returncode: raise RuntimeError(name)
    record=json.loads(stdout.decode().splitlines()[-1])
    record.update(name=name,weight=sha(w),process_wall=elapsed()-before,**usage(p._handle if os.name=="nt" else None))
    rows=[json.loads(s) for s in prefix.with_suffix(".jsonl").read_text().splitlines()]
    for suffix in (["jsonl","trace"] if trace else ["jsonl"]):
        with prefix.with_suffix("."+suffix).open("rb") as src,gzip.open(out/f"{name}.{suffix}.gz","wb") as dst: shutil.copyfileobj(src,dst)
    calls.append(record)
    dump("production.json",calls)
    return rows,prefix.with_suffix(".bin")

assert abs(gae([.2,.4],1.)[0]-.77)<1e-6
save(0)
rows,path=produce("check","train",0,510000,4,128,101,True)
data,_=read_batch(path)
with gzip.open(out/"check.trace.gz","rt") as f:
    trace=json.load(f)
assert trace["root"]["reward"] is not None
assert len(trace["decisions"]) == trace["root"]["steps"]
maxerr=0.
with torch.no_grad():
    for item,ref in zip(data[:len(trace["decisions"])],trace["decisions"],strict=True):
        logits,v=net([item])
        assert logits.shape[1]==len(ref["menu"])==len(item[2])
        maxerr=max(maxerr,(logits.flatten()-torch.tensor(ref["logits"])).abs().max().item(),abs(v.item()-ref["v"]))
for r in rows:
    if r["status"] in ("Victory","Death"):
        y=0 if r["status"]=="Death" else 1+.5*r["hp"][1]/r["max_hp"][1]
        assert abs(y-r["reward"])<1e-6
assert maxerr<3e-5
smoke=optimize(net,opt,path)
save(-1)
restore()
net.export(tmp/"reloaded.f32")
assert sha(tmp/"reloaded.f32")==sha(out/"w-1.f32")!=sha(out/"w0.f32")
_,path=produce("redeploy","train",-1,510010,4,128,102)
smoke2=optimize(net,opt,path)
dump("checks.json",dict(full_logit_value_max_abs=maxerr,tolerance=3e-5,first=smoke,after_restore=smoke2,updated_sha=sha(out/"w-1.f32")))
# Start formal experiment from the original initialization, excluding all smoke experience.
torch.manual_seed(71129)
net=Network()
opt=torch.optim.Adam(net.parameters(),lr=.0003)
save(0)
curve=[]
dev=[]
def evaluate(i):
    rows,_=produce(f"dev{i}","greedy",i,620000,22,96,9001)
    dev.append(dict(update=i,n=len(rows),wins=sum(r["status"]=="Victory" for r in rows),selection_score=sum(r["reward"] or 0 for r in rows)/len(rows)))
    dump("development.json",dev)
evaluate(0)
for i in range(1,26):
    if elapsed()>1350: break
    rows,path=produce(f"train{i}","train",i-1,520000+32*i,32,4096,7700+i,i==1)
    t=elapsed()
    stats=optimize(net,opt,path)
    learn=elapsed()-t
    deploy=save(i)
    curve.append(dict(update=i,decisions=calls[-1]["valid"],weight=sha(out/f"w{i}.f32"),optimize_s=learn,export_checkpoint_s=deploy,**stats))
    dump("curve.json",curve)
    print(i,curve[-1]["decisions"],elapsed(),flush=True)
    if i in [3,6,12,18,25]: evaluate(i)
if not curve:
    raise RuntimeError("Time budget ended before the first formal update")
if curve[-1]["update"] != dev[-1]["update"]:
    evaluate(curve[-1]["update"])
chosen=max(dev[1:],key=lambda row:row["selection_score"])["update"]
dump("freeze.json",dict(update=chosen,weight=sha(out/f"w{chosen}.f32"),mode="first legal argmax",seed=730000,donors=64,root_shuffle=19113,limit=256))
for name,mode,i in [("initial","greedy",0),("final","greedy",chosen),("lightweight","light",0)]:
    produce(name,mode,i,730000,64,256,19113)
shutil.copyfile(tmp/"resume.pt",out/"resume.pt")
dump("runtime.json",dict(wall_s=elapsed(),trainer_cpu_s=time.process_time(),trainer=usage(-1),torch=torch.__version__,threads=1,device="cpu",parameters=sum(p.numel() for p in net.parameters()),resume_update=curve[-1]["update"]))
