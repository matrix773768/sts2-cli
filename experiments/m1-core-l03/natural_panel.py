"""Replay G2 donor prefixes and run each arm to combat exit on common roots."""
import gzip
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from campaign import E, L0, Planner, board_sha

def battle(exe, actor, arm, donor, root):
    prefix=donor["actions"][:root["step"]]
    args=[exe,arm,str(donor["seed"]),L0,"normal",json.dumps(prefix,separators=(",",":"))]
    start=time.perf_counter()
    notes=[];chosen=[];support=None
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        def send(x):
            proc.stdin.write((json.dumps(x)+"\n").encode());proc.stdin.flush()
        def rpc(q):
            send(q);answer=json.loads(proc.stdout.readline())
            if "Err" in answer:raise ValueError(answer["Err"])
            return answer["Ok"]
        try:
            for line in proc.stdout:
                f=json.loads(line)
                if f.get("battle_end"):
                    status=f["end"] or "Victory";hp=f["hp"];break
                if f["step"]<len(prefix):
                    assert not f["query"] and not f["stop"]
                    continue
                if not chosen:
                    assert f["opening"] and board_sha(f["board"])==root["board_sha"]
                    support=f["support"];combat_start=time.perf_counter()
                if f["stop"]:
                    status=f["stop"];hp=f["state"]["hp"];break
                if arm=="v2":
                    i,n=actor.choose_search(f,rpc);notes.append(n|dict(i=i))
                elif arm=="l0":i=f["suggested"]
                else:i=actor.choose(arm,f)[0]
                assert 0<=i<len(f["menu"])
                chosen.append(i)
                if f["query"]:send(i)
            else:raise RuntimeError("incomplete root replay")
        finally:
            proc.stdin.close()
            if proc.poll() is None:proc.terminate()
    if arm=="g2":
        assert status==root["status"] and hp==root["end"]
        assert chosen==donor["actions"][root["step"]:root["exit_step"]]
    return dict(seed=donor["seed"],root=root,arm=arm,support=support,status=status,end=hp,
                steps=chosen,notes=notes,wall=time.perf_counter()-start,combat_s=time.perf_counter()-combat_start)

def main():
    exe=Path(sys.argv[1]).resolve()
    actor=Planner(json.loads(subprocess.check_output([exe,"ids"])),8)
    donors=list(map(json.loads,gzip.open(E/"dev-g2.jsonl.gz")))
    roots=[]
    for d in donors:
        later=d["battles"][1:]
        # Stratification by entry vs later, with a deterministic seed-based index.
        j=int.from_bytes(hashlib.sha256(str(d["seed"]).encode()).digest()[:4],"big")%len(later)
        roots.extend([(d,d["battles"][0]),(d,later[j])])
    for arm in ("g2","guide","l0","v2","v2-k32"):
        actor.k=32 if arm=="v2-k32" else 8
        with gzip.open(E/f"natural-{arm}.gz","xt") as out:
            for d,r in (roots[:16] if arm=="v2-k32" else roots):
                row=battle(exe,actor,arm.split("-")[0],d,r)
                out.write(json.dumps(row,separators=(",",":"))+"\n")
        print(arm,flush=True)
if __name__=="__main__":main()

