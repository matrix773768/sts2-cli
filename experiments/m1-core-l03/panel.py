import gzip
import json
import os
import subprocess
import sys
from pathlib import Path
from campaign import E, HERE, L0, Planner
from collections import Counter

def main():
    exe=Path(sys.argv[1]).resolve()
    actor=Planner(json.loads(subprocess.check_output([exe.with_name("l03.exe"),"ids"])),8)
    work=HERE.parents[1]/"logs/core-l03"
    work.mkdir(exist_ok=True,parents=True)
    for panel in ("6b2","6a"):
        jobs=json.load(gzip.open(HERE.parent/f"m1-core{panel}/evidence/confirm.gz"))
        path=work/f"{panel}.json"
        path.write_text(json.dumps(jobs))
        for arm in sys.argv[2:]:
            t=__import__("time").perf_counter()
            rows=[];notes=[];support=None
            with subprocess.Popen([exe,L0,path,"0","0","off"],env=os.environ|dict(L03_PANEL_ARM=arm),
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
                def send(x):
                    proc.stdin.write((json.dumps(x)+"\n").encode());proc.stdin.flush()
                def rpc(q):
                    send(q);r=json.loads(proc.stdout.readline())
                    if "Err" in r:raise ValueError(r["Err"])
                    return r["Ok"]
                for line in proc.stdout:
                    f=json.loads(line)
                    if "family" in f:
                        rows.append(f|dict(notes=notes,support=support));notes=[];support=None
                    else:
                        if f["opening"]:support=f["support"]
                        if arm=="v2":
                            i,n=actor.choose_search(f,rpc)
                            if "mode" in n:notes.append(n|dict(i=i))
                        else:i=actor.choose(arm,f)[0]
                        send(i)
                assert proc.wait()==0
            assert len(rows)==len(jobs)
            with gzip.open(E/f"panel-{panel}-{arm}.gz","xt") as f:json.dump(rows,f,separators=(",",":"))
            print(panel,arm,len(rows),Counter(r["status"] for r in rows),__import__("time").perf_counter()-t,flush=True)
if __name__=="__main__":main()

