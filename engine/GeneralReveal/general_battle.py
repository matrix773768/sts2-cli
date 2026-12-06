"""Common-panel frozen native shadow or offline-admitted F/D deployment."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter,time

import torch

from general_paths import FORMAT,OUT,RAW,cutoff,open_pin,read,save,sha
from general_runtime import Runtime,p
from general_cache import get_tensors
from general_model import Judge,make_model
import shared_battle
from guard import cpu

HARD_ROOMS=("Elite","Boss")


def restore_model(meta,frozen):
    state=torch.load(open_pin(meta["weight"]),map_location="cpu",weights_only=False)
    assert state["format"]==FORMAT and state["teacher"]==frozen and state["id"]==meta["arm"]
    head=make_model(meta["arm"])
    head.load_state_dict(state["model"])
    return head.eval()


def startup(meta):
    torch.set_num_threads(1)
    shared_battle.LIVE=Runtime()
    Finalize(None,shared_battle.LIVE.close,exitpriority=20)
    shared_battle.POLICY=meta
    shared_battle.HEAD=restore_model(meta["model"],shared_battle.LIVE.identity["weight"])
    shared_battle.RAW=RAW
    class Adapter(Judge):
        def __init__(self,head,threshold,admit=False):
            super().__init__(head,meta["model"]["arm"],threshold,admit)
    shared_battle.Judge=Adapter


@torch.inference_mode()
def parity(meta,cache,backbone,trace):
    head=restore_model(meta["model"],cache["frozen"])
    judge=Judge(head,meta["model"]["arm"],meta["model"]["threshold"])
    references={r["id"]:r for r in trace["roots"] if r["split"]=="dev"}
    diff=[]
    inputs=[]
    for root in cache["records"]["dev"]:
        if root["root"]["category"]!="B" or root["root"]["full_candidates"]<2:continue
        recipe=read(open_pin(references[root["root"]["id"]]["recipe"]))
        a=next(r for r in recipe["routes"] if r["id"]=="F")
        idx=root["actions"]["F"]
        values=list(root["det"].values())
        best=values.index(max(values))
        selected,raw=judge(a["context"],recipe["deck"],best,values,backbone)
        expected=a["context"]["board"]["hp"]-float(head(*get_tensors(cache,torch.tensor([idx])))[0])*8
        assert selected==best and not raw["released"]
        diff.append(abs(raw["f"]-expected))
        inputs.append(root["root"]["id"])
        if len(inputs)==64:break
    assert len(inputs)>=32 and max(diff)<=.0001,(meta,len(inputs),max(diff,default=0))
    return dict(roots=inputs,max_abs_HP=max(diff))


def evaluate(meta,panel,jobs,ref,lanes,pool):
    start=perf_counter()
    before=cpu()
    shards=[]
    for i in range(0,len(jobs),8*lanes):
        if time()+70>=cutoff():break
        work=[pool.submit(shared_battle.block,panel,j//8,jobs[j:j+8])
              for j in range(i,min(i+8*lanes,len(jobs)),8)]
        shards.extend(f.result() for f in work)
        save(OUT/f"battle-{meta['name']}-{panel}-progress.json",dict(
            model=meta,planned=len(jobs),files=shards,elapsed=perf_counter()-start))
    played=[a for file in shards for a in read(open_pin(file))["rows"]]
    rows=[a for a in played if a.get("verified")]
    bases=[ref[a["seed"],a["offset"]] for a in rows]
    if not meta["admit"]:
        for a,b in zip(rows,bases,strict=True):
            assert (a["actions"],a["hp"],a["potions"],a["aux"]["menu_digest"],a["fight"]["cs"])==(
                b["actions"],b["hp"],b["potions"],b["scores"],b["C"])
    partitions={}
    for name in (panel,*HARD_ROOMS,"Ordinary","Weak","Strong"):
        pairs=[(a,b) for a,b in zip(rows,bases,strict=True) if name==panel or a["room"]==name or
               name=="Ordinary" and a["room"] not in HARD_ROOMS]
        if not pairs:continue
        a,b=zip(*pairs)
        balanced=name=="Hard" and {r["room"] for r in a}==set(HARD_ROOMS)
        partitions[name]=shared_battle.total(a,b,balanced)
    return dict(files=shards,attempted=len(played),planned=len(jobs),verified=len(rows),partitions=partitions,
                wall=perf_counter()-start,cpu=cpu()-before)


def run(lanes=10):
    torch.set_num_threads(1)
    offline=read(OUT/"offline.json")
    trace=read(OUT/"features-main.json")
    cache=torch.load(open_pin(trace["binary"]),map_location="cpu",weights_only=False)
    with Runtime() as rt:
        backbone=p.value().model
        backbone.load_state_dict(rt.model)
    plans={}
    for arm in ("R0","R1"):
        model=offline["compare"][arm]
        meta=dict(name=arm+("-prototype" if model["admit"] else "-shadow"),admit=model["admit"],model=model)
        plans[arm]=dict(meta=meta,parity=parity(meta,cache,backbone,trace))
    save(OUT/"battle-plan.json",dict(arms=plans,selected=sha(OUT/"selection.json"),offline=sha(OUT/"offline.json"),
         acceptance="Hard gain positive with lower world-cluster interval at least zero, rescue >= added; Ordinary gain >= -0.25 HP"))
    established={panel:shared_battle.original(panel) for panel in ("Hard","Natural")}
    final={}
    started=perf_counter()
    cp=cpu()
    for arm,item in plans.items():
        meta=item["meta"]
        summary={}
        final[arm]=dict(**item,panels=summary)
        with ProcessPoolExecutor(lanes,initializer=startup,initargs=(meta,)) as pool:
            for panel,(jobs,ref) in established.items():
                summary[panel]=evaluate(meta,panel,jobs,ref,lanes,pool)
                save(OUT/"battle.json",dict(plans=plans,arms=final,wall=perf_counter()-started,cpu=cpu()-cp))
                print(arm,panel,summary[panel]["verified"],summary[panel]["partitions"].get(panel),flush=True)
        save(OUT/"battle.json",dict(plans=plans,arms=final,wall=perf_counter()-started,cpu=cpu()-cp))


if __name__=="__main__":run()
