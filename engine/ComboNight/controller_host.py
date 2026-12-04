"""Independent owner of the recovered controller tree, its true CPU accounting and dispatch heartbeat."""
from supervisor import *

def recover(label,cause):
    old=read(LOG/"controller-quiet.json")
    assert win.process_identity(old["pid"])!=old,old
    stop=read(LOG/"stop-quiet");dest=LOG/"controller-recovery"/label
    dest.mkdir(exist_ok=False,parents=True);stopped=[];roots=[]
    for active in sorted(QUEUE.glob("*.active")):
        r=read(active);ident=win.process_identity(r["pid"])
        if ident and abs(ident["created"]/1e7-11644473600-r["start"])<8:raise RuntimeError(("old root still alive",active.stem))
        done=active.with_suffix(".done")
        if done.exists():
            d=read(done)
            if d["exit"]==0 or d["end"]<stop["epoch"]-2:continue
            sharing_retry(os.rename,done,dest/done.name)
        elif not (LOG/"failed-attempts"/active.stem).exists():
            write(dest/(active.stem+".interrupted"),dict(reason="host containment terminated task",stop=stop))
        sharing_retry(os.rename,active,dest/active.name);stopped.append(active.stem);roots.append(r["pid"])
    for name in ("stop-quiet","complete-quiet.json","controller-quiet.json","dispatcher-heartbeat"):
        p=LOG/name
        if p.exists():sharing_retry(os.rename,p,dest/name)
    if (LOG/"failed-attempts/q-v1-main/1.json").exists() and not (QUEUE/"q-v1-main.done").exists():
        write(LOG/"retry-owners/q-v1-main.json",dict(tag="q-v1-main-r2"))
    epoch=time.time()
    write(OUT/(label+"-recovery.json"),dict(cause=cause,epoch=epoch,old_controller=old,old_roots_dead=roots,resume=stopped,
          last_sensor=(LOG/"quiet-sensors.json").stat().st_mtime,committed_g1_shards=len(list((DATA/"g1-index/train").glob("*.json"))),
          latest_aux_step=read(OUT/"v1-auxprefix-curve.json")["rows"][-1]["step"],gate=GATE,deadline=END))

def host():
    write(LOG/"controller-host.json",win.process_identity(os.getpid()))
    iteration=2
    while time.time()<END-15:
        label=f"quiet-controller-v{iteration}";started=time.time();last=0;forced=False;cause=None
        with win.process_tree() as job,(LOG/(label+".log")).open("ab",buffering=0) as out:
            proc=subprocess.Popen([sys.executable,"-X","utf8",str(HERE/"supervisor.py"),"recovered","quiet-envelope-v"+str(iteration)],
                cwd=WORK,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|4)
            try:
                win.attach(job,proc.pid);win.checked(ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(proc._handle)))==0)
                while proc.poll() is None:
                    now=time.time();heartbeat=LOG/"dispatcher-heartbeat"
                    touched=max(started,heartbeat.stat().st_mtime if heartbeat.exists() else 0)
                    if now>=END-10:
                        forced=True;win.drain(job);break
                    if now-last>=30:
                        last=now;stats=win.JobAccounting()
                        win.checked(win.query_job(job,1,ct.byref(stats),ct.sizeof(stats),None))
                        try:append("aggregate-cpu.jsonl",dict(epoch=now,controller=label,user_s=stats.times[0]/1e7,kernel_s=stats.times[1]/1e7,
                            active_processes=stats.active,total_processes=stats.total,dispatcher_lag_s=now-touched))
                        except OSError as exc:print("accounting sample deferred",repr(exc),flush=True)
                    stop=LOG/"stop-quiet"
                    if not stop.exists() and now-touched>180:
                        cause="dispatcher heartbeat expired";write(stop,dict(epoch=now,recovery=cause))
                    if stop.exists() and now-stop.stat().st_mtime>35:
                        win.drain(job);break
                    time.sleep(1)
                proc.wait(timeout=8)
            finally:
                win.drain(job)
                if proc.poll() is None:proc.kill()
                proc.wait()
        if cause is None and proc.returncode!=0 and not (LOG/"stop-quiet").exists() and time.time()<GATE:
            cause="controller exited unexpectedly";write(LOG/"stop-quiet",dict(epoch=time.time(),recovery=cause))
        if cause and time.time()<END-180 and not (LOG/"resource-stop").exists():
            recover(label,cause);iteration+=1;continue
        write(LOG/"host-final.json",dict(epoch=time.time(),deadline=END,controller=label,exit=proc.returncode,forced_deadline=forced,tree_drained=True))
        return

if __name__=="__main__":
    if sys.argv[1]=="prepare":
        recover("quiet-controller-v1","Transient Windows sharing violation replacing the resource snapshot. The dispatch thread exited; existing worker monitors and independent clock guard continued. All old jobs were drained before replacement.")
    else:host()
