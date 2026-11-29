"""One Rust Environment per run, synchronous scoring only on the actual public menu."""
from collections import Counter
import hashlib
import gzip
import json
import subprocess
import sys
import time
from pathlib import Path
from actors import Actors,E,HERE,L0,W,read,sha

ARMS=["light","l0","g2","guide"]
def save(path,data):
    with gzip.open(path,"wt",encoding="utf8") as f:json.dump(data,f,separators=(",",":"),allow_nan=False)
def board_sha(board):
    return hashlib.sha256(json.dumps(board,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def run(exe,pol,arm,seed,audit=False,trace=False,replay=None):
    start=time.perf_counter()
    proc=subprocess.Popen([exe,"replay" if replay else arm,str(seed),L0,"audit" if audit else "normal"],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    fights=[];prefix=[];trail=[];coverage=Counter();flags=Counter();previous=None;active=None;gains=Counter();used=Counter();infer=0.;score_calls=0
    pol.counts.clear()
    try:
        for line in proc.stdout:
            p=json.loads(line);s=p["state"];b=p["board"]
            if previous:
                gains.update(Counter(s["potions"])-Counter(previous["potions"]))
            else:opening=s
            if active is not None and (not p["combat"] or p["opening"]):
                outcome="Death" if p["stop"]=="Death" else ("unfinished" if p["stop"] not in (None,"Victory") else "Victory")
                active.update(status=outcome,end=s["hp"],net_loss=active["hp"]-s["hp"] if outcome!="unfinished" else None,exit_step=p["step"])
                active=None
            if p["opening"]:
                active=dict(s,board_sha=board_sha(b),step=p["step"],enemies=[x["kind"] for x in b["enemies"]],probe=p["probe"])
                fights.append(active)
            if p["stop"]:
                status=p["stop"]
                if active is not None:active.update(status="unfinished",end=None,net_loss=None)
                break
            if replay and p["step"]==replay[0]:
                assert s==replay[1] and p["opening"]
                if len(replay)>3:assert board_sha(b)==replay[3]
                status="Restored";break
            if replay:idx=replay[2][p["step"]];category="replay";scores=None
            elif p["query"]:
                t=time.perf_counter();idx,category,scores=pol.choose(arm,p);infer+=time.perf_counter()-t
                score_calls+=int(scores is not None)
            else:idx=p["suggested"];category="native" if p["combat"] else "outside";scores=None
            if not 0<=idx<len(p["menu"]):raise ValueError("invalid binding")
            if p["combat"]:
                coverage[category]+=1
                if s["relics"]:flags["with_relics"]+=1
                if s["potions"]:flags["with_potions"]+=1
                if b and b["choice"]:flags["choice"]+=1
            if p["bindings"][idx][0]=="drink":
                slot=p["bindings"][idx][1];used[s["potions"][slot]]+=1
            if trace:trail.append(dict(frame=p,index=idx,category=category,scores=scores))
            prefix.append(idx);previous=s
            if p["query"]:
                proc.stdin.write((str(idx)+"\n").encode());proc.stdin.flush()
        else:
            status="engine_exit/"+proc.stderr.read().decode(errors="replace")[-450:]
            if not previous:raise RuntimeError(status)
            s=previous
            if active is not None:active.update(status="unfinished",end=None,net_loss=None)
    finally:
        proc.stdin.close()
        if replay:proc.kill()
        proc.wait(timeout=20)
    return dict(seed=seed,arm=arm,status=status,opening=opening,final=s,steps=len(prefix),actions=prefix,battles=fights,
                gains=gains,drinks=used,coverage=coverage,flags=flags,adapter=pol.counts.copy(),wall=time.perf_counter()-start,infer_s=infer,score_calls=score_calls),trail

def main():
    exe=Path(sys.argv[1]).resolve();stage=sys.argv[2]
    W.mkdir(exist_ok=True,parents=True);E.mkdir(exist_ok=True)
    ids=json.loads(subprocess.check_output([exe,"ids"]));t=time.perf_counter();pol=Actors(ids)
    if stage=="pilot":seeds=[920000,920001,1011]
    else:
        freeze=read(E/"freeze.json");assert freeze["exe"]==sha(exe)
        assert all(sha(HERE/k)==v for k,v in freeze["sources"].items());seeds=freeze["seeds"]
    costs={}
    for arm in ARMS:
        rows=[];before=time.perf_counter()
        for seed in seeds:
            row,trace=run(exe,pol,arm,seed,stage=="pilot",seed==seeds[0])
            rows.append(row)
            if trace:save(E/f"{stage}-{arm}-trace.gz",trace)
        costs[arm]=time.perf_counter()-before
        save(E/f"{stage}-{arm}.gz",rows)
        print(arm,len(rows),costs[arm],dict(Counter(r["status"] for r in rows)),flush=True)
    (E/f"{stage}-time.json").write_text(json.dumps(dict(wall=time.perf_counter()-t,arms=costs),indent=1))
if __name__=="__main__":main()
