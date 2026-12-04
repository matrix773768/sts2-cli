"""Windows job host. Each experiment and all descendants share an absolute stop."""
from common import *
sys.path.insert(0,str(REPO/"tools"))
from training_manager import windows as win
def job_cpu(job=None):
    s=win.JobAccounting()
    win.checked(win.query_job(job,1,ct.byref(s),ct.sizeof(s),None))
    return sum(s.times[:2])/1e7
def host(name,args):
    assert name.isidentifier()
    deadline=(END-45) if name in ("confirm","audit","final") else (END-240) if name in ("diagnose","actor_eval") else (RESERVE-20)
    pause=OUT/"diagnostic-pause-index.json.gz"
    diagnostics={"build_cross","candidate_check","crossed","actor_eval","diagnose","reveal_timing","budget_check","rank_reasons",
                 "build_gate_diag","gate_ablations","gate_witnesses","review_mechanisms","proposal_witness","feature_probe"}
    if pause.exists():
        if name=="confirm":raise RuntimeError("REP-12D confirmation is paused")
        if name in diagnostics:deadline=min(deadline,read(pause)["diagnosis_deadline"]-180)
    if time.time()>=deadline:raise RuntimeError("phase deadline")
    begin=time.time();sensors=[]
    env=dict(os.environ,OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",PYTHONUTF8="1")
    env.pop("REP12B_QUIET",None)
    log=RAW/f"{name}-{int(begin)}.log"
    with win.process_tree() as job,log.open("wb",buffering=0) as f:
        proc=subprocess.Popen([sys.executable,"-u",HERE/(name+".py"),*args],cwd=REPO,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|4)
        try:
            win.attach(job,proc.pid)
            assert ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(proc._handle)))==0
            while proc.poll() is None and time.time()<deadline:
                sensors.append(dict(at=time.time(),**win.resources(REPO,gpu=True)))
                try:proc.wait(timeout=min(20,max(.1,deadline-time.time())))
                except subprocess.TimeoutExpired:pass
        finally:
            cpu=job_cpu(job)
            forced=proc.poll() is None
            win.drain(job);proc.wait()
    write(OUT/f"job-{name}-{int(begin)}.json",dict(begin=begin,end=time.time(),cpu=cpu,deadline=deadline,exit=proc.returncode,drained=True,forced=forced,log=log.name,sensors=sensors))
    if proc.returncode:raise SystemExit(1)
if __name__=="__main__":host(sys.argv[1],sys.argv[2:])
