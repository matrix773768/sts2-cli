from runtime import *
from concurrent.futures import ThreadPoolExecutor
import itertools,threading
from collections import defaultdict

def policy(label):
    if label=="A":return BASE_EXE,0.,32,False
    if label=="H":return EXE,0.,64,False
    if label.startswith("raw"):return EXE,0.,int(label[3:]),False
    if label=="Z":return EXE,0.,32,True
    if label=="B":return EXE,read(OUT/"formal-seal.json")["alpha"],32,True
    return EXE,float(label),32,True

def menu_records(w,judge,offset,compact):
    tally=Counter();menus=[]
    for m in w["search_log"]:
        opts=m["options"]
        assert m.get("stats",{}).get("invalid",0)==0,(w["world"],m["step"])
        tally.update(queries=1,search_steps=m["stats"]["steps"],native_generation_ns=m["generation_ns"],empty=int(not opts))
        if "chosen" not in m and "score_only" not in m:continue
        rec=judge.rows[offset];offset+=1;tally.update(rec["cost"])
        selected=m.get("chosen",m.get("score_only"));assert selected==rec["chosen"]
        deployed="chosen" in m
        tally.update(deployed=deployed,changes=deployed and selected!=rec["baseline"])
        order0=sorted(range(len(opts)),key=lambda i:-rec["raw"][i])
        order1=sorted(range(len(opts)),key=lambda i:-((1-judge.alpha)*rec["raw"][i]+judge.alpha*rec["probe"][i]))
        tally["reordered"]+=order0!=order1
        tally["corrected"]+=sum(abs(x-y)>1e-5 for x,y in zip(rec["raw"],rec["probe"]))
        record=dict(step=m["step"],turn=m["turn"],reference=m["has_reference"],deploy=deployed,chosen=selected,baseline=rec["baseline"],
                    raw=rec["raw"],probe=rec["probe"],actions=[o["actions"] for o in opts],terminal=[o["end"].get("terminal") is True for o in opts])
        if "per_candidate" in rec:record["per_candidate"]=rec["per_candidate"]
        record["scoring_ns"]=rec["cost"]["score_ns"]
        if not compact:
            record["public_hash"]=[hashlib.sha256(orjson.dumps(o["end"],option=orjson.OPT_SORT_KEYS)).hexdigest() for o in opts]
        menus.append(record)
    return dict(tally),menus,offset

def timing(fn,*args):
    start=time.perf_counter();result=fn(*args)
    return result,time.perf_counter()-start

def battle_block(stage,arm,batch,idx,sc):
    dest=LOG/stage/arm/f"{idx:04}.json.gz"
    if dest.exists():return
    exe,alpha,limit,probe=policy(arm);judge=Judge(sc,alpha)
    jobs=[dict(j,search=True,open=True,probe=probe,transition_limit=limit) for j,f in batch]
    raw,seconds=timing(sim,jobs,exe,None,judge)
    offset=0;rows=[];auditjobs=[]
    for (j,base),w in zip(batch,raw):
        f,=w["settled"]
        count,menus,offset=menu_records(w,judge,offset,False)
        assert all("approx" not in state for _,state in f["cs"])
        actions=[a[1] for a in f["actions"]]
        auditjobs.append(dict(j,search=False,open=True,force=actions))
        rows.append(dict(world=j["seed"],entry_step=len(j["prefix"]),hp=f["hp"],room=f["room"],entry=f["entry"],win=f["win"],potions=f["potions"],
                         actions=actions,menus=menus,cost=count,C=[v[0] for v in f["cs"]]))
    assert offset==len(judge.rows)
    actual,audit_seconds=timing(sim,auditjobs,wire.TEACH)
    for row,w in zip(rows,actual):
        f,=w["settled"];assert (row["hp"],row["win"],row["potions"],row["actions"],row["C"])==(f["hp"],f["win"],f["potions"],[a[1] for a in f["actions"]],[v[0] for v in f["cs"]])
    dump(dest,dict(rows=rows,seconds=seconds,audit_seconds=audit_seconds,native_verified=True))

def run_battles(stage,split,n,arms):
    if stage=="formal-battle":
        seal=read(OUT/"formal-seal.json");assert arms==seal["battle_arms"] and n==seal["battle_worlds"]
    batch=roots(split,n);assert batch and max(j["seed"] for j,_ in batch)>=SPLITS[split][0]+n-2
    for a in arms:
        start=time.time();cpu=wire.job_cpu();sc=value()
        chunks=[batch[i:i+8] for i in range(0,len(batch),8)]
        with ThreadPoolExecutor(2) as workers:list(workers.map(lambda pair:battle_block(stage,a,pair[1],pair[0],sc),enumerate(chunks)))
        write(LOG/stage/(a+"-clock.json"),dict(wall_s=time.time()-start,cpu_s=wire.job_cpu()-cpu,worlds=n,blocks=len(chunks)))
        print(stage,a,len(batch),time.time()-start,flush=True)

def run_block(stage,arm,first,num,sc,outer):
    dest=LOG/stage/arm/f"{first}.json.gz"
    if dest.exists():return
    exe,alpha,limit,probe=policy(arm);judge=Judge(sc,alpha)
    jobs=[full(i,infer=True,extended=True,search=True,open=True,probe=probe,transition_limit=limit) for i in range(first,first+num)]
    raw,seconds=timing(sim,jobs,exe,outer,judge)
    compact=[native.compact(w) for w in raw]
    checked,audit_seconds=timing(tape_audit.verify,compact,AUDIT)
    rows=[];offset=0
    for w,comp,proof in zip(raw,compact,checked):
        count,menus,offset=menu_records(w,judge,offset,True);fs=w["settled"]
        rows.append(dict(world=w["world"],status=w["status"],clear=w["status"]=="Boss1Clear",reached=proof["boss_hp"] is not None,boss_hp=proof["boss_hp"],
                         elites=proof["elites"],fights=len(fs),loss=proof["loss"],potions=sum(proof["drinks"]),drinks=proof["drinks"],discarded=proof["discarded"],
                         hash=proof["hash"],actions=comp["tape"],settlements=proof["settlements"],menus=menus,cost=count))
    assert offset==len(judge.rows)
    dump(dest,dict(rows=rows,seconds=seconds,audit_seconds=audit_seconds,native_verified=True))

def run_worlds(stage,start,n,arms):
    if stage=="formal-run":
        seal=read(OUT/"formal-seal.json");assert arms==seal["run_arms"] and n==seal["run_worlds"] and start==SPLITS["run"][0]
    sc=value();local=threading.local()
    def block(task):
        if not hasattr(local,"outer"):local.outer=native.scorer()
        k,a=task;run_block(stage,a,start+k,min(n-k,4),sc,local.outer)
    # Complete short paired tranches in seed order; the visible stop decision uses time only.
    with ThreadPoolExecutor(2) as pool:
        for first in range(0,n,16):
            if stage=="formal-run" and time.time()>=END-240:break
            for a in arms:
                started=time.time();cpu=wire.job_cpu()
                list(pool.map(block,[(k,a) for k in range(first,min(first+16,n),4)]))
                path=LOG/stage/(a+"-clock.json");prior=read(path) if path.exists() else dict(wall_s=0,cpu_s=0,phases=[])
                wall=time.time()-started;used=wire.job_cpu()-cpu
                prior["wall_s"]+=wall;prior["cpu_s"]+=used;prior["phases"].append([first,min(first+16,n),started,wall,used])
                write(path,prior)
            if first%64==0:print(stage,first,n,flush=True)
if __name__=="__main__":
    if sys.argv[1]=="battle":run_battles(sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5].split(","))
    else:run_worlds(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5].split(","))

