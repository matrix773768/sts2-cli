"""Natural fights, single-capture C exploration, and independent native proofs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from math import log as logarithm
from multiprocessing import set_executable
from multiprocessing.util import Finalize
import os
from time import perf_counter,time

from loop1_paths import ARMS,LANES,OUT,RAW,cutoff,open_pin,pin,read,save
from loop_labels import FrozenRoller
from loop_select import axes,menu,redundant
from search_census import rank
from estimate import get,verify
from pipeline import digest
from guard import cpu
import general_runtime
from general_runtime import p

LIVE=None
CURRENT=None


class Producer(FrozenRoller):
    snapshot=0

    def run(self,job,**kwargs):
        if "paired_sample" in job:
            job=dict(job,audit_snapshot=self.snapshot)
        return super().run(job,**kwargs)


def start():
    global LIVE
    p.torch.set_num_threads(1)
    general_runtime.RAW=RAW
    LIVE=Producer()
    Finalize(None,LIVE.close,exitpriority=20)


def pool():
    if worker:=os.environ.get("LOOP1_WORKER_PYTHON"):
        set_executable(worker)
    return ProcessPoolExecutor(LANES,initializer=start)


def load_policy(weight):
    global CURRENT
    if CURRENT==weight:return
    state=p.torch.load(open_pin(weight),map_location="cpu",weights_only=False)
    LIVE.model=state["model"]
    if hasattr(LIVE.local,"lane"):
        LIVE.local.lane.sc.model.load_state_dict(LIVE.model)
    CURRENT=weight


@lru_cache(maxsize=20)
def source(path,sha256):
    return read(open_pin(dict(path=path,sha256=sha256)))


def entrance(entry):
    if "job" in entry:
        job=entry["job"]
        return dict(entry,seed=job["seed"],offset=len(job["prefix"]))
    src=entry["source"]
    a=source(src["path"],src["sha256"])
    world=a["worlds"][entry["world_index"]]
    audit=a["proof"][entry["world_index"]]
    f=world["settled"][entry["fight_index"]]
    assert world["world"]==audit["world"]==entry["seed"] and f["entry_step"]==entry["offset"]
    q=p.full(entry["seed"],task="C",prefix=world["tape"][:f["entry_step"]],floor=f["floor"],act=1,
             enc=f["enc"],room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
    return dict(entry,job=q,entry=f["entry"],before=f["before"],deck=[world["cards"][i] for i in f["deck"]])


def action_tape(fight):
    return [a[1] for a in fight["actions"]]


def summarize_search(world,scored):
    log=world["search_log"]
    return dict(queries=len(log),scored=len(scored),
                candidates=sum(m["count"] for m in log),deploy=sum("chosen" in m for m in log),
                reference=sum(m["has_reference"] for m in log),zero=sum(m["count"]==0 for m in log),
                single=sum(m["count"]==1 for m in log),invalid=sum(m["stats"].get("invalid",0) for m in log),
                steps=sum(m["stats"]["steps"] for m in log),
                score_sha=digest([(i,s) for _,i,s in scored]))


def valid_fight(e,w,budget):
    f,=w["settled"]
    q=e["job"]
    assert w["status"] in {"BattleVictory","Boss1Clear","Death"}
    assert (f["entry"],f["before"],f["floor"],f["room"],f["enc"])==(e["entry"],e["before"],q["floor"],q["room"],q["enc"])
    assert [w["cards"][k] for k in f["deck"]]==e["deck"]
    assert all(m["stats"]["steps"]<=budget for m in w["search_log"])
    assert all("released" not in m for m in w["search_log"])
    return f


def rich(log):
    return ("chosen" in log and log["has_reference"] and log["count"]>=2 and
            any(not x["end"].get("terminal") for x in log["options"]))


def sample_root(logs,identity):
    # Select from the earliest four public eligible queries by a stable hash.
    # Opportunity and ranking never depend on the remainder of the physical fight.
    candidates=[m for m in logs if rich(m)][:4]
    return min(candidates,key=lambda m:rank("loop1-root",identity,m["step"]),default=None)


def unit(*keys):
    return (int.from_bytes(rank(*keys)[:8],"big")+.5)/(2**64)


def mixed(log,identity):
    routes,anchor=menu(log,96)
    assert anchor is not None and len({tuple(c["path"]) for c in routes})==len(routes)
    by={r["id"]:r for r in routes}
    base=by[anchor]
    eligible=[r for r in routes if r["id"]!=anchor and
              not (base["endpoint"].get("terminal") and r["endpoint"].get("terminal"))]
    if not eligible:return None
    nonredundant=[r for r in eligible if not redundant(base["endpoint"],r["endpoint"])]
    mode="broad" if int.from_bytes(rank("loop1-mode",identity)[:8],"big")%5==0 else "competitive"
    axis=int.from_bytes(rank("loop1-axis",identity)[:8],"big")%5
    ranked=sorted(nonredundant or eligible,key=lambda r:(-r["score"],r["native"]))
    allowed=ranked[:max(2,(len(ranked)+1)//2)] if mode=="competitive" and nonredundant else ranked
    def priority(row):
        d=axes(base["endpoint"],row["endpoint"])
        mechanism=(sum(v>0 for v in d)/len(d)+float(d[axis]>0))/2
        order=ranked.index(row)/max(1,len(ranked)-1)
        # Small bounded mechanism boost. Broad mode samples all eligible ranks.
        weight=(1.5-.9*order+.35*mechanism) if mode=="competitive" else (1.+.35*mechanism+.15*(1-order))
        return -logarithm(unit("loop1-explore",identity,row["native"]))/weight
    alt=min(allowed,key=priority)
    delta=axes(base["endpoint"],alt["endpoint"])
    return dict(routes=[base,alt],mode=mode,axis=axis,mechanisms=delta,
                redundancy=redundant(base["endpoint"],alt["endpoint"]),
                fallback=not nonredundant,score_gap=base["score"]-alt["score"],
                selected_rank=ranked.index(alt),eligible=len(eligible),pool=len(allowed))


def root_choice(e,w,f,policy):
    entry_id=f"{e['seed']}:{e['offset']}"
    selected=sample_root(w["search_log"],entry_id)
    if selected is None:return None,"no_natural_forkable_C_query"
    step=selected["step"]
    identity=f"{entry_id}:{step}"
    root=dict(id=identity,seed=e["seed"],room=e["room"],enc=e["job"]["enc"],step=step,
              job=dict(e["job"],prefix=e["job"]["prefix"]+action_tape(f)[:step]))
    LIVE.snapshot=step
    # O96 natural runs have already generated this exact menu. The public
    # observation call reads the same snapshot with search disabled.
    need_generate=policy["roll"]!=96
    proto=dict(root["job"],audit_snapshot=step,audit_root_public=True,one_step=True,
               search=need_generate,transition_limit=96)
    view,_,timing=LIVE.run(proto)
    if need_generate:
        log,=view["search_log"]
        if not rich(log):return None,"O96_menu_cannot_supply_two_learnable_paths"
    else:
        assert not view["search_log"]
        log=selected
    assert log["stats"]["steps"]<=96 and log["has_reference"]
    public=view["audit_root_public"]
    assert public["deck"]==e["deck"]
    mix=mixed(log,identity)
    if mix is None:return None,"no_C_bearing_pair"
    if policy["roll"]==96:
        actions=mix["routes"][0]["path"]
        assert actions==action_tape(f)[step:step+len(actions)]
    return dict(root=root,public=public,menu=log,mix=mix,gen=96,roll=policy["roll"],weight=policy["weight"],
                root_searches=1,gen_native_ns=log["generation_ns"],root_io=timing),None


def conditional(group,policy):
    root=group["root"]
    LIVE.roll=policy["roll"]
    LIVE.snapshot=root["step"]
    cases=[]
    checks=[]
    draws=policy.get("draws",4)
    namespace=policy.get("condition_namespace","loop1-conditions")
    keys=[int.from_bytes(rank(namespace,root["id"],i)[:8],"little")&((1<<63)-1) for i in range(draws)]
    assert len(set(keys))==draws
    for route in group["mix"]["routes"]:
        terminal=bool(route["endpoint"].get("terminal"))
        for i,k in enumerate(keys[:1] if terminal else keys):
            evidence,proof=get(LIVE,root,route,k,group["public"])
            cases.append(dict(evidence,i=i,runtime=LIVE.meter,deterministic_terminal=terminal))
            if proof is not None:checks.append(proof)
    return dict(group,keys=keys,nominal=2*draws,labels=cases,planned_slots_reused=2*draws-len(cases)),checks


def play(e,policy,explore):
    q=e["job"]
    budget=policy["roll"] if explore else 96
    # Native source and evaluation use the accepted production binary unless
    # snapshots are requested for research.
    w,menus,timing=LIVE.run(dict(q,transition_limit=budget,audit_capture=explore),
                           engine="research" if explore else "reference")
    f=valid_fight(e,w,budget)
    stat=summarize_search(w,menus)
    base=dict(seed=e["seed"],offset=e["offset"],room=f["room"],entry=f["entry"],hp=f["hp"],win=f["win"],
              potions=f["potions"],actions=action_tape(f),fight=f,search=stat,timing=timing)
    if explore:
        t=perf_counter()
        group,why=root_choice(e,w,f,policy)
        base["root_overhead_s"]=perf_counter()-t
        if group is not None:
            t=perf_counter()
            group,checks=conditional(group,policy)
            base["conditional_s"]=perf_counter()-t
            base["group"]=group
        else:checks=[]
        base["no_group"]=why
    else:checks=[]
    return base,dict(q,open=True,search=False,force=base["actions"]),w["hash"],checks


def shard(path,policy,inputs,explore):
    path=RAW/path
    if path.exists():
        receipt=read(path)
        assert receipt["policy"]==policy and receipt["entrances"]==digest(inputs)
        return pin(path)
    load_policy(policy["weight"])
    rows=[]
    requests=[]
    hashes=[]
    checks=[]
    tick=perf_counter()
    entrance_seconds=0.
    for token in inputs:
        entrance_start=perf_counter()
        e=entrance(token)
        entrance_seconds+=perf_counter()-entrance_start
        x,q,h,pending=play(e,policy,explore)
        rows.append(dict(x,deck=e["deck"],provenance=token if explore else None))
        requests.append(q)
        hashes.append(h)
        checks.extend(pending)
    proof_tick=perf_counter()
    ys=p.sim(requests,LIVE.physical_proof)
    for row,other,expected in zip(rows,ys,hashes,strict=True):
        proof,=other["settled"]
        row["verified"]=row["fight"]==proof and expected==other["hash"]
        row["proof"]=digest(proof)
        assert row["verified"],("physical replay",row["seed"],row["offset"])
    suffix=[r for x in rows for r in x.get("group",{}).get("labels",[])]
    if suffix:
        verify(LIVE,suffix,checks)
        for z in suffix:
            assert z["verified"] and z["runtime"]["max_steps"]<=policy["roll"],z.get("failure")
    details=dict(entrance_seconds=entrance_seconds) if policy.get("draws")==8 else {}
    record=dict(policy=policy,entrances=digest(inputs),rows=rows,proof_seconds=perf_counter()-proof_tick,
                work_seconds=perf_counter()-tick,**details)
    write_tick=perf_counter()
    save(path,record)
    ref=pin(path)
    return dict(ref,write_s=perf_counter()-write_tick) if details else ref


def process(work,key,policy,entries,explore,hard_stop,block=8,progress=None):
    tick=perf_counter()
    before=cpu()
    refs=[]
    for begin in range(0,len(entries),block*LANES):
        if time()+15>=hard_stop: break
        indices=range(begin,min(begin+block*LANES,len(entries)),block)
        jobs=[work.submit(shard,key+f"/{i//block:04}.json.gz",policy,entries[i:i+block],explore) for i in indices]
        refs.extend(f.result() for f in jobs)
        if progress is not None:
            save(progress,dict(policy=policy,inputs=len(entries),done=min(begin+block*LANES,len(entries)),
                               shards=refs,wall=perf_counter()-tick))
    return refs,dict(wall=perf_counter()-tick,cpu=cpu()-before)
