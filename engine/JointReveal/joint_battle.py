"""Matched C-only O96 and conditionally qualified narrow R evaluation."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter,time
import traceback

import torch

from joint_paths import ARMS,OUT,RAW,SEARCH2,cutoff,open_pin,pin,read,save
from joint_cache import read_cache
from joint_metrics import predict
from joint_model import initial,restoration
import general_runtime
from general_runtime import Runtime,p
from draw_shadow import DrawJudge
from guard import cpu
from pipeline import digest
from search_census import rank
from shared_battle import original,total,verify_physical
import shared_battle

LIVE=None
POLICY=None
HEAD=None
HARD=("Elite","Boss")


def start(policy):
    global LIVE,POLICY,HEAD
    general_runtime.RAW=RAW
    torch.set_num_threads(1)
    LIVE=Runtime()
    Finalize(None,LIVE.close,exitpriority=20)
    shared_battle.LIVE=LIVE
    POLICY=policy
    if "weight" in policy:
        replacement=restoration(policy["weight"])
        LIVE.model=replacement.c.state_dict()
        HEAD=replacement.r
    else:HEAD=None


def shard(panel,seq,items):
    path=RAW/"battle"/POLICY["name"]/panel/f"{seq:04}.json.gz"
    if path.exists():return pin(path)
    results,accepted,final=[],[],[]
    for case in items:
        job=case["job"]
        try:
            if POLICY.get("observe") or POLICY["release"]:
                scorer=DrawJudge(HEAD,POLICY["threshold"],admit=POLICY["release"])
                w,menu,stamps,cost=LIVE.deployment(job,scorer)
            else:
                w,menu,cost=LIVE.run(job,engine="reference")
                stamps=[]
                assert all("released" not in m for m in w["search_log"])
            assert len(w["settled"])==1,w["status"]
            assert all(m["stats"]["steps"]<=96 and m["stats"].get("invalid",0)==0 for m in w["search_log"])
        except Exception:
            final.append(dict(seed=job["seed"],offset=len(job["prefix"]),verified=False,error=traceback.format_exc()))
            LIVE.reset()
            continue
        accepted.append(case)
        results.append((w,dict(menu_digest=digest([(a,s) for _,a,s in menu]),r=stamps,
                              queries=len(w["search_log"]),c_queries=len(menu),c_candidates=sum(len(s) for _,_,s in menu),
                              transitions=sum(m["stats"]["steps"] for m in w["search_log"]),
                              releases=sum("released" in m for m in w["search_log"])),cost))
    t=perf_counter()
    proven=verify_physical(accepted,results) if results else []
    proof=perf_counter()-t
    for case,(w,aux,cost),ref in zip(accepted,results,proven,strict=True):
        f,=w["settled"]
        verified,=ref["settled"]
        q=case["job"]
        assert (f["entry"],f["before"],f["room"],f["enc"],f["floor"])==(
                case["entry"],case["before"],q["room"],q["enc"],q["floor"])
        agrees=f==verified and w["hash"]==ref["hash"]
        final.append(dict(seed=q["seed"],offset=len(q["prefix"]),room=q["room"],enc=q["enc"],entry=f["entry"],
                          hp=f["hp"],win=f["win"],potions=f["potions"],verified=agrees,proof=digest(verified),
                          proof_mismatch=None if agrees else verified,
                          actions=[v[1] for v in f["actions"]],fight=f,aux=aux,timing=cost))
    save(path,dict(panel=panel,job=POLICY,proof_wall=proof,rows=final))
    return pin(path)


def key(x):
    return x["seed"],x["offset"]


def compare_panel(stage,panel,playlist,reference,pool,lanes):
    then=perf_counter()
    before=cpu()
    jobs=playlist
    files=[]
    for i in range(0,len(jobs),8*lanes):
        if time()+75>=cutoff():break
        work=[pool.submit(shard,panel,j//8,jobs[j:j+8]) for j in range(i,min(i+8*lanes,len(jobs)),8)]
        files.extend(f.result() for f in work)
        save(OUT/f"battle-{stage['name']}-{panel}-progress.json",dict(
             model=stage,files=files,planned=len(jobs),elapsed=perf_counter()-then))
    played=[r for x in files for r in read(open_pin(x))["rows"]]
    rows=[r for r in played if r["verified"]]
    baseline=[reference[key(x)] for x in rows]
    if stage["name"]=="J-B" or stage.get("observe",False):
        for a,b in zip(rows,baseline,strict=True):
            score=b["aux"]["menu_digest"] if stage.get("observe",False) else b["scores"]
            cs=b["fight"]["cs"] if stage.get("observe",False) else b["C"]
            assert (a["actions"],a["hp"],a["potions"],a["aux"]["menu_digest"],a["fight"]["cs"])==(
                 b["actions"],b["hp"],b["potions"],score,cs)
            assert a["aux"]["releases"]==0
    return dict(files=files,verified=len(rows),attempted=len(played),planned=len(jobs),
                wall=perf_counter()-then,cpu=cpu()-before,
                c_forward_ns=sum(r["timing"]["c_forward_ns"] if "c_forward_ns" in r["timing"] else 0 for r in rows),
                c_encoding_ns=sum(r["timing"].get("c_encode_pack_other_ns",0) for r in rows),
                c_candidates=sum(r["aux"]["c_candidates"] for r in rows),
                transitions=sum(r["aux"]["transitions"] for r in rows),
                partitions=partitions(panel,rows,baseline))


def partitions(panel,rows,baseline):
    ab={}
    for k in (panel,*HARD,"Ordinary","Weak","Strong"):
        pairs=[(a,b) for a,b in zip(rows,baseline,strict=True)
               if k==panel or a["room"]==k or k=="Ordinary" and a["room"] not in HARD]
        if not pairs:continue
        a,b=zip(*pairs)
        ab[k]=total(a,b,k=="Hard" and {r["room"] for r in a}==set(HARD))
    return ab


def all_rows(panel):
    return [a for file in panel["files"] for a in read(open_pin(file))["rows"] if a["verified"]]


def c_guard(panels):
    if any(q["verified"]!=q["planned"] for q in panels.values()):
        return dict(passed=False,reason="incomplete")
    h=panels["Hard"]["partitions"]["Hard"]
    n=panels["Natural"]["partitions"]["Natural"]
    o=panels["Natural"]["partitions"]["Ordinary"]
    deaths=all(m["counts"]["rescue"]>=m["counts"]["added"] for m in (h,n))
    passed=(h["mean"]>=0 and h["ci95"][0]>=0 and o["mean"]>=-.25 and deaths)
    return dict(passed=passed,hard=h["mean"],hard_ci=h["ci95"],ordinary=o["mean"],death_guard=deaths)


def deployment_parity(refs):
    cache,_=read_cache()
    trace={r["id"]:r for r in read(SEARCH2/"features-main.json")["roots"] if r["split"]=="dev"}
    rows=[r for r in cache["records"]["dev"] if r["root"]["category"]=="B" and r["root"]["full_candidates"]>=2][:64]
    result={}
    for arm,meta in refs.items():
        m=restoration(meta["checkpoint"])
        prediction=predict(m,cache["tensors"],rows)
        scorer=DrawJudge(m.r,0)
        delta=[]
        for root,y in zip(rows,prediction,strict=True):
            packet=read(open_pin(trace[root["root"]["id"]]["recipe"]))
            candidate=next(r for r in packet["routes"] if r["id"]=="F")
            q=candidate["context"]
            assert candidate["action"]==q["actor"]
            index,info=scorer(q,packet["deck"],0,list(y["c"].values()),m.c)
            assert index==0 and not info["released"]
            delta.append(abs(info["f"]-y["r"]["F"]))
        assert len(delta)==64 and max(delta)<=.0002,(arm,delta)
        result[arm]=dict(roots=len(delta),max_HP=max(delta))
    return result


def shadow_plan(panel,jobs):
    def hashed(q):
        r=q["job"]
        return rank("search3-shadow",panel,r["seed"],len(r["prefix"]))
    ordered=sorted(jobs,key=hashed)
    if panel=="Hard":
        return [q for room in HARD for q in [x for x in ordered if x["job"]["room"]==room][:16]]
    return ordered[:32]


def run(lanes=10):
    torch.set_num_threads(1)
    scores=read(OUT/"evaluation.json")
    cpu_r=deployment_parity(scores["arms"])
    save(OUT/"cpu-deployment.json",cpu_r)
    goals={panel:original(panel) for panel in ("Hard","Natural")}
    total_result={}
    stages=[dict(name="J-B",release=False)]
    stages.extend(dict(name=k,release=False,weight=scores["arms"][k]["checkpoint"],
                       step=scores["arms"][k]["step"]) for k in ARMS)
    for stage in stages:
        outcomes={}
        with ProcessPoolExecutor(lanes,initializer=start,initargs=(stage,)) as pool:
            for panel,(tasks,ref) in goals.items():
                outcomes[panel]=compare_panel(stage,panel,tasks,ref,pool,lanes)
                total_result[stage["name"]]=dict(policy=stage,panels=outcomes)
                save(OUT/"battle.json",dict(arms=total_result))
                print(stage["name"],panel,outcomes[panel]["verified"],outcomes[panel]["partitions"].get(panel),flush=True)
    checks={arm:c_guard(total_result[arm]["panels"]) for arm in ARMS}
    effects={}
    for panel in goals:
        rows=all_rows(total_result["R2"]["panels"][panel])
        b={key(x):x for x in all_rows(total_result["F-Joint"]["panels"][panel])}
        compare=[x for x in rows if key(x) in b]
        effects[panel]=partitions(panel,compare,[b[key(x)] for x in compare])
    r_eligible=[k for k,a in scores["arms"].items() if checks[k]["passed"] and a["offline_qualified"]]
    save(OUT/"battle.json",dict(arms=total_result,checks=checks,r_qualified=r_eligible,shared_effect=effects))
    for k in ARMS:
        spec=scores["arms"][k]
        live=k in r_eligible
        stage=dict(name=k+("+R" if live else "-R-shadow"),weight=spec["checkpoint"],step=spec["step"],
                   release=live,observe=not live,threshold=spec["threshold"] if live else 0)
        assessments={}
        if time()+(210 if live else 95)>=cutoff():break
        with ProcessPoolExecutor(lanes,initializer=start,initargs=(stage,)) as pool:
            for panel,(jobs,_) in goals.items():
                baseline={key(x):x for x in all_rows(total_result[k]["panels"][panel])}
                if not live:jobs=shadow_plan(panel,jobs)
                jobs=[q for q in jobs if (q["job"]["seed"],len(q["job"]["prefix"])) in baseline]
                assessments[panel]=compare_panel(stage,panel,jobs,baseline,pool,lanes)
        total_result[stage["name"]]=dict(policy=stage,panels=assessments)
        save(OUT/"battle.json",dict(arms=total_result,checks=checks,r_qualified=r_eligible,shared_effect=effects))


if __name__=="__main__":run()
