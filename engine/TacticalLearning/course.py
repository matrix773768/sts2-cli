"""Reserve disjoint worlds and harvest genuine later encounter entries with frozen REP-5."""
import argparse
import gzip
import json
import random
import shutil
import time
from collections import Counter,defaultdict
from contract import OUT,ROOT,assets
from policy import base,parent
from with_rare import enriched
from roots import load
from rare import OBS
from deploy import run_jobs
from train_support import root_key

def groups_for(state,extra=True,extension=True,final_bank=False):
    groups=enriched(state)
    splits=base.read(OUT/"library.json")["worlds"]
    held=set(splits["dev"]+splits["confirm"])|{84700000,84700012}
    for by in groups.values():
        for rows in by.values():assert not any(r["seed"] in held for r in rows)
    for name in ("course.json","course-extension.json","course-final.json") if extra else ():
        if name=="course-extension.json" and not extension:continue
        if name=="course-final.json" and not final_bank:continue
        if (OUT/name).exists():
            for r in json.load(gzip.open(assets.verify(base.read(OUT/name)["file"]))):
                assert r["seed"] not in held
                groups[root_key(r)][r["enc"]].append(r)
    return groups

def capacity(groups,state):
    cnt={}
    for k,enc in groups.items():
        rows=[r for xs in enc.values() for r in xs]
        assert len({r["id"] for r in rows})==len(rows)
        cnt[k]=dict(roots=len(rows),worlds=len({r["seed"] for r in rows}),
                    remaining=sum(max(0,64-state["exposures"].get(r["id"],0)) for r in rows))
    return cnt

def harvest(seconds,extension=False):
    state=parent()["state"];g=groups_for(state,extension)
    prior=[r for enc in g.values() for xs in enc.values() for r in xs]
    boss=[r for r in prior if r["boss"] in (3,4)]
    late=[r for r in prior if r["act"]==3 and r["boss"]==0]
    mid=[r for r in prior if r["boss"]==2]
    stage3=[r for r in boss if r["boss"]==3]
    second=[r for r in prior if r["act"]==2 and not r["boss"]]
    first=[r for r in prior if r["boss"]==1]
    targets={"3/boss3":450,"3/boss4":1400,"3/elite":2200,"3/regular":2000,"2/boss2":1500,"2/elite":3400}
    source_rows=[r for r in prior if root_key(r) in targets] if extension else boss
    counts=Counter()
    seen=set();ids={r["id"] for r in prior}
    fresh=[];rng=random.Random(72187 if extension else 72186);attempts=0
    work=assets.resolve("experiment-logs/rep7b-course-"+("v2" if extension else "v1")+"-"+str(time.time_ns()));work.mkdir(parents=True,exist_ok=False)
    for n in ("capacity.bin","capacity.json"):shutil.copyfile(base.OUTSIDE/n,work/n)
    sha=assets.sha(work/"capacity.bin")
    assert sha==base.deploy.initial()["state"]["weights"]
    w=base.Workers(OBS,base.EXP.parent,work,6);w.publish();start=time.perf_counter()
    def jobs(roots):
        return [dict(r,task="A",sample=True,record_roots=True,donor=True,prune=True,temperature=1.5,eval=True,rng=rng.getrandbits(62)) for r in roots]
    excluded=set()
    def entry(root,episode):
        for _ in range(3):
            if episode["valid"] and episode.get("entries"):return episode["entries"][0]
            retry,_=run_jobs(w,jobs([root]));episode=retry[0]
        return None
    try:
        for i in range(0,len(source_rows),48):
            part=source_rows[i:i+48]
            obs,_=run_jobs(w,jobs(part))
            for r,o in zip(part,obs):
                e=entry(r,o)
                if e is None:
                    excluded.add((r["seed"],r["enc"]));continue
                assert e["pos"]==0 and e["enc"]==r["enc"]
                seen.add((r["seed"],r["enc"],e["public"]))
        while time.perf_counter()-start<seconds:
            pools,weights=([stage3,late,mid,second,first],[.43,.16,.10,.17,.14]) if extension else ([stage3,late,mid],[.46,.40,.14])
            chunk=[rng.choice(rng.choices(pools,weights)[0]) for _ in range(72)]
            rows,_=run_jobs(w,jobs(chunk));attempts+=len(rows)
            for j,r in zip(chunk,rows):
                if not r["valid"]:continue
                for e in r.get("entries",[]):
                    if e["pos"]==0 or (not extension and e["boss"] not in (3,4)):continue
                    stratum=root_key(e)
                    if extension and (stratum not in targets or counts[stratum]>=targets[stratum]):continue
                    key=(j["seed"],e["enc"],e["public"])
                    if key in seen or key[:2] in excluded:continue
                    info={k:e[k] for k in ("act","floor","room","boss","enc")}
                    root=base.online_pool.identify(dict(info,seed=j["seed"],prefix=j["prefix"]+r["tape"][:e["pos"]]),sha)
                    seen.add(key)
                    if root["id"] in ids:continue
                    ids.add(root["id"]);root.update(public_signature=e["public"],donor_parent=j["id"])
                    fresh.append(root);counts[stratum]+=1
                    if root["boss"]==3:stage3.append(root)
        # Independently replay every new prefix. Keep the exact encounter and public-state match.
        checked=[]
        for i in range(0,len(fresh),48):
            xs=fresh[i:i+48];obs,_=run_jobs(w,jobs(xs))
            for r,o in zip(xs,obs):
                e=entry(r,o)
                if e is None:continue
                assert e["pos"]==0 and (e["enc"],e["public"])==(r["enc"],r["public_signature"])
                checked.append(r)
    finally:w.close()
    path=work/"new-roots.json.gz"
    with gzip.open(path,"xt") as f:json.dump(checked,f,separators=(",",":"))
    report=dict(before=capacity(g,state),file=assets.entry(path),frozen=sha,attempts=attempts,seconds=time.perf_counter()-start,
                added=Counter(root_key(r) for r in checked),worlds=len({r["seed"] for r in checked}),excluded_world_encounters=len(excluded))
    for r in checked:g[root_key(r)][r["enc"]].append(r)
    report["after"]=capacity(g,state);base.save(OUT/("course-extension.json" if extension else "course.json"),report)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seconds",type=int,default=240);p.add_argument("--extension",action="store_true")
    a=p.parse_args();harvest(a.seconds,a.extension)
