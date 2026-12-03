"""Freeze the preselected weights, then run disjoint shards for each common-world panel."""
import subprocess
import sys
import time
from scale import ARMS, DEADLINE, HERE, OUT, REPO, read

def launch(kind,first,n,workers):
    path=REPO.parent/f"rep11b-{kind}-{first}.log"
    with path.open("ab") as log:
        return subprocess.Popen([sys.executable,HERE/"collect_scale.py",kind,str(first),str(n),str(workers),"8"],
                                cwd=REPO,stdout=log,stderr=subprocess.STDOUT)

def run_panel(kind,first,n):
    share=n//4
    processes=[launch(kind,first+i*share,share,3) for i in range(4)]
    exits=[p.wait() for p in processes]
    if any(exits):
        raise RuntimeError(f"{kind} worker exits {exits}")
    subprocess.run([sys.executable,HERE/"live_stats.py",kind],check=True,cwd=REPO)

def main():
    while not all((OUT/(a+"-curve.json")).exists() and read(OUT/(a+"-curve.json"))[-1]["step"]==8192 for a in ARMS):
        if time.time()>DEADLINE-900:
            raise TimeoutError("Training did not finish inside the reserved panel window")
        time.sleep(8)
    from train_scale import seal
    seal()
    print("sealed",time.time(),flush=True)
    with (REPO.parent/"rep11b-diagnose.log").open("ab") as log:
        diag=subprocess.Popen([sys.executable,HERE/"diagnose.py"],cwd=REPO,stdout=log,stderr=subprocess.STDOUT)
    run_panel("confirm",4140000000,8192)
    print("confirmed",time.time(),flush=True)
    run_panel("milestone",4150000000,1024)
    print("milestones complete",time.time(),flush=True)
    if diag.wait():raise RuntimeError("Offline diagnostics failed")
if __name__=="__main__":main()
