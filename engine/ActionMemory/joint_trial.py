"""Bounded combination of the two leading survey hypotheses, with isolated fresh samples."""
import sys,time,gc
from pathlib import Path
from types import SimpleNamespace
from pipeline_trial import run
from deploy import *
def joint(arm):
    group=[]
    for n,mb in [(8192,1536),(16384,2048)]:
        rows=[run(arm,4,0,n,mb),run(arm,8,2,n,mb)]
        assert all(rows[0][k]==rows[1][k] for k in ("native_trajectories","corpus","targets","epochs"))
        group.extend(rows);save(OUT/("joint-"+arm+".json"),group);gc.collect()
if __name__=="__main__":
    if len(sys.argv)>1:joint(sys.argv[1])
    else:
        sys.path.insert(0,str(HERE.parent/"Curriculum"))
        from night import launch
        start=read(OUT/"survey.json")["started"];records=[]
        for script,arm in (("resident_trial","R0"),("resident_trial","R3"),("joint_trial","R0"),("joint_trial","R3")):
            remaining=start+22.5*60-time.time()
            if remaining<25:break
            dest=WORK/"survey"/f"bounded-{script}-{arm}"
            code=launch(SimpleNamespace(out=dest,wall_seconds=min(180,remaining)),[],
                        [sys.executable,"-B",HERE/(script+".py"),arm])
            records.append(dict(script=script,arm=arm,code=code,run=read(max(dest.glob("invocation-*.json")))))
            save(OUT/"survey-completion.json",dict(started=start,elapsed_s=time.time()-start,records=records))
