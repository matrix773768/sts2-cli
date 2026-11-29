"""Real from-Neow runs. Every attempted run and every battle is retained."""
import argparse
import gzip
import json
import subprocess
import time
from collections import Counter
from pathlib import Path
from turn_policy import Planner
from value_rust import HERE
from actors import L0
from l02_campaign import board_sha

E = HERE/"evidence"
def run(exe, actor, arm, seed):
    start=time.perf_counter()
    battles=[];notes=[];actions=[]; previous=None; active=None; gains=Counter();drinks=Counter()
    with subprocess.Popen([exe,arm,str(seed),L0,"normal"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        def send(x):
            proc.stdin.write((json.dumps(x,separators=(",",":"))+"\n").encode())
            proc.stdin.flush()
        def rpc(q):
            send(q)
            result=json.loads(proc.stdout.readline())
            if "Err" in result:raise ValueError(result["Err"])
            return result["Ok"]
        try:
            for line in proc.stdout:
                p=json.loads(line)
                s=p["state"];b=p["board"]
                if previous:gains.update(Counter(s["potions"])-Counter(previous["potions"]))
                if active is not None and (not p["combat"] or p["opening"]):
                    active.update(status="Death" if p["stop"]=="Death" else "Victory" if p["stop"] in (None,"Victory") else "unfinished",end=s["hp"],exit_step=p["step"])
                    active=None
                if p["opening"]:
                    active=dict(s,board_sha=board_sha(b),enemies=[e["kind"] for e in b["enemies"]],step=p["step"],support=p["support"],status="unfinished")
                    battles.append(active)
                if p["stop"]:
                    status=p["stop"]
                    break
                if not p["query"]:i=p["suggested"]
                elif arm=="v2":
                    i,n=actor.choose_search(p,rpc)
                    notes.append(n|dict(i=i,battle=len(battles),turn=b["turn"],step=p["step"]))
                else:i=actor.choose(arm,p)[0]
                assert 0<=i<len(p["bindings"])
                if p["bindings"][i][0]=="drink":
                    drinks[s["potions"][p["bindings"][i][1]]]+=1
                actions.append(i);previous=s
                if p["query"]:send(i)
            else:raise RuntimeError("unexpected simulator exit")
        finally:
            proc.stdin.close()
            if proc.poll() is None:proc.terminate()
    return dict(seed=seed,arm=arm,status=status,battles=battles,actions=actions,final=s,gains=gains,drinks=drinks,notes=notes,wall=time.perf_counter()-start)

def main():
    a=argparse.ArgumentParser()
    a.add_argument("exe",type=Path);a.add_argument("stage")
    a.add_argument("start",type=int);a.add_argument("count",type=int)
    a.add_argument("arms",nargs="+");a.add_argument("--k",type=int,default=4)
    args=a.parse_args();exe=args.exe.resolve()
    ids=json.loads(subprocess.check_output([exe,"ids"]))
    actor=Planner(ids,args.k)
    E.mkdir(exist_ok=True)
    for arm in args.arms:
        path=E/f"{args.stage}-{arm}.jsonl.gz"
        with gzip.open(path,"xt",encoding="utf8") as out:
            for seed in range(args.start,args.start+args.count):
                row=run(exe,actor,arm,seed)
                out.write(json.dumps(row,separators=(",",":"),allow_nan=False)+"\n")
                out.flush()
                print(seed,arm,row["status"],len(row["battles"]),sum("samples" in n for n in row["notes"]),round(row["wall"],2),flush=True)
if __name__=="__main__":main()

