"""Time-bounded PPO entry. Every published generation can be regenerated from latest.pt."""
import argparse
import ctypes
import shutil
import subprocess
from night_inputs import *
from inventory import Inventory
from panels import evaluate,panel
from night_learner import Learner,base,torch,parity,restore
from supply import generate
from checkpoint import writer

def export_to_workers(s):
    os.environ["REP6B_OUTSIDE"]=str(OUTSIDE)
    w=Workers(EXE,REPO/"experiments",MODEL,8);w.publish();return w

def point(s,w):
    p=evaluate(w,"dev",str(s.u),s.weight); rank=p["rank"]
    if s.initial_rank is None:s.initial_rank=rank
    baseline=s.initial_rank
    s.streak=s.streak+1 if rank["natural"][0]<baseline["natural"][0]-.15 and rank["full"][1]<baseline["full"][1]-4 else 0
    names=[]
    for k,v in rank.items():
        if k not in s.bests or v>s.bests[k]["rank"]:
            s.bests[k]=dict(rank=v,u=s.u,weights=s.weight);names.append(k+"-best")
    return names

def deadline_guard(limit,margin):
    return time.time()+margin<limit

def report_memory():
    class Counters(ctypes.Structure):
        _fields_=[("cb",ctypes.c_ulong),("PageFaultCount",ctypes.c_ulong)]+[(k,ctypes.c_size_t) for k in ("peak","rss","p1","p2","p3","p4","p5","p6")]
    out=Counters();out.cb=ctypes.sizeof(out)
    ok=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(out),out.cb)
    return dict(peak_learner_rss_bytes=out.peak if ok else None,peak_cuda_bytes=torch.cuda.max_memory_allocated())

def run(mode):
    pilot=mode=="pilot";resume=mode!="pilot"
    if not pilot and mode!="restore" and not (LOG/"accepted.json").exists():raise RuntimeError("missing startup acceptance")
    limit=deadline("accept_by" if mode in ("pilot","restore") else "train_stop")
    if not deadline_guard(limit,30):raise TimeoutError("startup or training cutoff")
    start=time.perf_counter()
    with writer(MODEL):
        s=Learner(resume or (pilot and (MODEL/"latest.pt").exists())); stock=Inventory(); w=export_to_workers(s)
        try:
            if pilot:
                assert s.u==0
                p=panel("development_donors")
                jobs=[fight(r,sample=True) for r in p["natural"][:40]]
                values=parity(w,jobs,s.h,s.mask)
                assert not s.opt.state
                aliases=point(s,w);s.save(aliases+["start"])
                save(LOG/"initial.json",dict(parity=values,optimizer_states=0,groups=s.groups,weights=s.weight,resources=report_memory(),stock=stock.report()))
            if mode=="restore":
                pre=read(LOG/"pilot.json")
                assert s.u==pre["u"] and s.weight==pre["weights"] and len(s.opt.state)>0
                cp=restore(MODEL/"latest.pt")
                assert s.rng.getstate()==cp["rng"] and s.aux.getstate()==cp["aux"] and torch.equal(s.sd.cpu(),cp["sd"])
                from night_learner import np
                assert all(torch.equal(v.cpu(),cp["model"][k]) for k,v in s.h.net.state_dict().items())
                # A killed writer left temporary bytes; the committed file still loads.
                from tempfile import TemporaryDirectory
                with TemporaryDirectory(dir=LOG) as d:
                    f=Path(d)/"latest.pt";copyfile(MODEL/"latest.pt",f)
                    proc=subprocess.run([sys.executable,"-c","import os,sys;open(sys.argv[1],'wb').write(b'interrupted');os._exit(17)",str(f.with_suffix(".writing"))])
                    assert proc.returncode==17 and assets.sha(f)==assets.sha(MODEL/"latest.pt") and restore(f)["weights"]==s.weight
                assert not deadline_guard(time.time()-1,0)
                stat=s.generation(w,stock);s.save(["restored-pilot"])
                save(LOG/"restored.json",dict(update=stat,resources=report_memory(),elapsed=time.perf_counter()-start))
                return
            while deadline_guard(limit,60):
                if (LOG/"stop.request").exists():break
                stat=s.generation(w,stock);due=s.u%CFG["development_every_updates"]==0
                names=point(s,w) if due and deadline_guard(limit,95) else []
                if s.u%512==0:names.append(f"period-{s.u}")
                if pilot:names.append("pilot")
                s.save(names)
                if pilot:
                    if len([v for v in stat["frames"].values() if v])!=6:raise ValueError("missing curriculum stratum")
                    save(LOG/"pilot.json",dict(u=s.u,weights=s.weight,stat=stat,resources=report_memory(),elapsed=time.perf_counter()-start))
                    return
                if due:
                    save(LOG/"inventory"/f"{s.u:06}.json",stock.report()|report_memory())
                print(s.u,round(stat["wall"],2),stat["ppo"]["parity"],flush=True)
                if s.streak>=3:break
                # Reserve fresh sources continuously, including the current checkpoint as donor.
                if s.u%4==0 and deadline_guard(limit,75):
                    offset=CFG["training_worlds"][0]+32*len(list((LOG/"supply/training_worlds").glob("*.json.gz")))
                    if offset+31<=CFG["training_worlds"][1]:generate(w,"training_worlds",offset,32,s.weight)
            if pilot:raise TimeoutError("pilot missed its acceptance window")
            save(LOG/"training-end.json",dict(u=s.u,bests=s.bests,weights=s.weight,streak=s.streak,finished=time.time(),stock=stock.report()))
        finally:w.close();stock.db.close()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("pilot","restore","train"))
    run(p.parse_args().mode)
