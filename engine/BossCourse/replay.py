"""Public script replay, rescoring and pre-draw boundary restoration."""
from common import *
from produce import produce
from collections import defaultdict

def episode(eid):return read(WORK/"episodes"/(eid+".json.gz"))

def expanded(board,cards):
    board=dict(board)
    for zone in ("hand","discard","exhaust","play","top","bottom"):
        board[zone]=[cards[x] for x in board[zone]]
    board["bag"]=[[cards[x],n] for x,n in board["bag"]]
    return board

def script(ep,end):
    return [[s["key"],s["native"]] for s in ep["steps"][:end]]

def resume_job(root,ep,boundary,rng=None,sample=False):
    step,c=ep["boundaries"][boundary]
    if c["draw"]<0:raise ValueError("terminal boundary cannot be resumed")
    ordinal=sum(z["draw"]>=0 and s==step for s,z in ep["boundaries"][:boundary])
    j=fight(root,ep["policy"]["pct"],rng,sample,witness=True)
    j.update(script=script(ep,step+1),prune=ep["policy"]["prune"],temperature=ep["policy"]["temperature"],
             restore_c=dict(step=step,ordinal=ordinal,state=dict(c,board=expanded(c["board"],ep["cards"]))))
    return j

def study():
    roots=read(WORK/"witness-roots.json.gz")
    groups=defaultdict(list)
    for row in read(WORK/"attempts-primary.json.gz")["attempts"]:groups[row["root"]].append(row)
    tasks=[];selected=[];checks=[];cross=[]
    for rid,rows in sorted(groups.items()):
        root=roots[rid]
        base=episode(next(r["id"] for r in rows if r["source"]=="reference"))
        good=episode(next(r["id"] for r in rows if r["status"]=="BattleVictory"))
        i=next(i for i,(a,b) in enumerate(zip(base["steps"],good["steps"])) if a["native"]!=b["native"])
        assert base["steps"][i]["key"]==good["steps"][i]["key"]
        arms={}
        for arm,ep in (("base",base),("alternative",good)):
            edge=next((k for k,c in ep["boundaries"] if k>=i),len(ep["steps"])-1)
            arms[arm]=dict(ep=ep["id"],start=i,end=edge+1)
            for repeat in range(8):
                rng=root["seed"]+((101+repeat)<<32)
                j=fight(root,100,rng,True);j.update(script=script(ep,i+1),prune=False)
                tasks.append(("latest","retest-"+arm,root,j,None))
        selected.append(dict(root=rid,arms=arms))
        j=fight(root,100);j.update(script=script(good,len(good["steps"])),prune=False,witness=True)
        cross.append((good,j))
        cindex=next((k for k,(s,c) in enumerate(base["boundaries"]) if c["draw"]>=0),None)
        if cindex is not None:
            for sampled in (False,True):
                checks.append((base,cindex,sampled,resume_job(root,base,cindex,root["seed"]+(201<<32) if sampled else root["seed"],sampled)))
    write(WORK/"retest-design.json.gz",selected)
    with pool("latest","cross-score") as w:
        scored=[]
        for off in range(0,len(cross),8):
            batch=cross[off:off+8]
            for (ep,j),r in zip(batch,run(w,[a[1] for a in batch])):
                assert r["script_hits"]==len(ep["steps"]) and r["actions_hash"]==ep["hash"]
                scores=[]
                for s in r["detail"]:
                    slot=s["chosen_slot"];logit=s["logits"][slot]
                    scores.append(dict(key=s["key"],native=s["native"],logit=logit,prob=s["prob"][slot],
                                       rank=1+sum(v>logit for v in s["logits"]),logits=s["logits"],physical=s["physical"]))
                scored.append(dict(ep=ep["id"],model="latest",scores=scores))
        write(WORK/"rescored.json.gz",scored)
        reports=[]
        for off in range(0,len(checks),8):
            batch=checks[off:off+8]
            for (ep,k,sampled,j),r in zip(batch,run(w,[a[-1] for a in batch])):
                assert r["script_hits"]==len(j["script"]) and r["valid"]
                if not sampled:assert r["actions_hash"]==ep["hash"] and r["reward"]==ep["reward"]
                reports.append(dict(ep=ep["id"],boundary=k,sampled=sampled,hash=r["actions_hash"],same=r["actions_hash"]==ep["hash"],reward=r["reward"]))
        write(WORK/"c-restores.json.gz",reports)
    rows=produce(tasks,"retest")
    assert all(r["script_hits"]==len(r["policy"]["script"]) for r in rows)

def fresh():
    roots=read(WORK/"course-roots.json.gz")
    ordered=sorted((r for r in roots if r["stock"]=="9B"),key=lambda r:digest(r["id"]))
    tasks=[];selected=[]
    for stage in (2,3,4):
        seen=set()
        for origin in ("direct","assisted"):
            group=[r for r in ordered if r["boss"]==stage and (r["origin"]=="direct")== (origin=="direct")]
            picked=0
            for root in group:
                if root["seed"] in seen:continue
                seen.add(root["seed"]);selected.append(root["id"]);picked+=1
                for h in (0,(75,100)[picked%2]):
                    for sampled in (False,True):
                        j=fight(root,h,root["seed"]+((81 if sampled else 0)<<32),sampled)
                        tasks.append(("latest","fresh-sample" if sampled else "reference",root,j,None))
                if picked==24:break
    write(WORK/"fresh-design.json.gz",selected);produce(tasks,"fresh")

if __name__=="__main__":
    if sys.argv[1]=="fresh":fresh()
    else:study()
