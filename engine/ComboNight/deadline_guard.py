"""A second process enforces the physical deadline even if the request loop stops responding."""
from identity import *
import ctypes as ct
sys.path.insert(0,str(REPO/"tools"))
from training_manager import windows as win
def terminate(identity):
    if win.process_identity(identity["pid"])!=identity:return
    h=win.checked(win.open_process(0x1001,False,identity["pid"]))
    try:win.checked(win.kernel.TerminateProcess(ct.c_void_p(h),124))
    finally:win.close(h)
if __name__=="__main__" and sys.argv[1]=="parent":
    write(LOG/"controller-quiet.json",win.process_identity(os.getppid()))
elif __name__=="__main__":
    controller=read(LOG/"controller-quiet.json");tracked={};forced=False
    while win.process_identity(controller["pid"])==controller and not (LOG/"complete-quiet.json").exists():
        now=time.time()
        if now>=END-12:
            terminate(controller);forced=True;break
        for p in (LOG/"queue-quiet").glob("*.active"):
            if p.with_suffix(".done").exists():continue
            spec=read(p);tag=p.stem;log=LOG/(tag+".log");size=log.stat().st_size if log.exists() else 0
            ident=win.process_identity(spec["pid"])
            if not ident or (spec.get("identity") and ident!=spec["identity"]):continue
            if not spec.get("identity") and abs(ident["created"]/1e7-11644473600-spec["start"])>10:continue
            old=tracked.setdefault(tag,[ident,size,now])
            if size!=old[1]:old[1:]=[size,now]
            # The work runner also has individual bounded runtimes. Progress-aware jobs emit checkpoints.
            cmd=" ".join(spec["command"])
            if any(n in cmd for n in ("production.py","train_actor.py","fit_value.py","natural_runs.py")) and now-old[2]>1200:
                terminate(old[0]);write(LOG/(tag+"-stall.json"),dict(epoch=now,last_heartbeat=old[2],identity=old[0]))
            if now>=spec["cutoff"]-5:terminate(old[0])
        time.sleep(2)
    write(LOG/"guard-final-quiet.json",dict(epoch=time.time(),forced=forced,controller=controller))
