"""Check the actual ownership identities after both independent controllers have drained."""
from identity import *
sys.path.insert(0,str(REPO/"tools"))
from training_manager import windows as win

result={}
for phase,completion,owner in [("queue","complete.json","controller.json"),("queue-quiet","complete-quiet.json","controller-quiet.json")]:
    closed=read(LOG/completion);ctl=read(LOG/owner);assert closed["alive"]==0
    active=[];reused=[];checked=0
    for f in (LOG/phase).glob("*.active"):
        r=read(f);checked+=1;now=win.process_identity(r["pid"])
        if not now:continue
        stamp=now["created"]/1e7-11644473600
        if abs(stamp-r["start"])<7:active.append((f.stem,now))
        else:reused.append(f.stem)
    assert not active and win.process_identity(ctl["pid"])!=ctl,(phase,active)
    result[phase]=dict(receipt=closed,controller=ctl,root_pid_receipts=checked,reused_pids=reused,live_owned_roots=active)
host=read(LOG/"controller-host.json");final=read(LOG/"host-final.json")
assert final["tree_drained"] and win.process_identity(host["pid"])!=host
write(OUT/"shutdown-proof.json",dict(verified=time.time(),deadline=END,controllers=result,host=host,host_final=final,
    recovered=[read(p) for p in sorted(OUT.glob("quiet-controller-v*-recovery.json"))],kill_on_job_close_test=read(OUT/"watchdog-proof.json")["descendant_dead"]))
