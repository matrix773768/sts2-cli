"""Construct replayable paired entrances and evaluate frozen policies over the complete course."""
import time
from collections import Counter
from common import *
from exposures import ExposureLedger,LIMITS

def ancestry(r,parent):
    node=r["id"];seen=set()
    while node in parent and parent[node]:
        if node in seen:raise ValueError("ancestry cycle")
        seen.add(node);node=parent[node]
    # An undocumented link is conservatively pooled in one family per world.
    return str(r["seed"])+"/"+(node if node in parent else "unresolved")

def build_roots():
    parent=read(WORK/"parents.json.gz")
    rows=[]
    for r in old("roots"):
        if r["boss"]>=2:
            origin="legal-continuation" if r.get("donor_parent") else "direct"
            rows.append(dict(r,origin=origin,assist=False,history=[],ancestor=ancestry(r,parent),stock="9A"))
    new=[];cost=0.;status=Counter()
    for path in sorted((WORK/"donors").glob("*.json.gz")):
        batch=read(path);cost+=batch["seconds"]
        for donor in batch["worlds"]:
            status[donor["status"]]+=1;new.append(donor["job"]["seed"])
            rows.extend(dict(r,stock="9B") for r in donor["entries"])
    assert len(new)==len(set(new)) and len({r["id"] for r in rows})==len(rows)
    assert set(new).isdisjoint(r["seed"] for r in rows if r["stock"]=="9A")
    write(WORK/"course-roots.json.gz",rows)
    write(WORK/"donor-cost.json.gz",dict(worlds=len(new),seconds=cost,status=status))
    return rows

def measures(r,root):
    enc=root["enc"]
    trace=r["trace"]
    dead=r["status"]=="Death"
    def enemies():return (item for _,en in trace for item in en)
    def moves():return (item for t,h,b,p,ai in r["turns"] for item in ai)
    if enc=="TEST_SUBJECT_BOSS":
        second=not dead or any(k=="TestSubject" and m>=212 for k,h,m in enemies())
        late=not dead or any(k=="TestSubject" and m==313 for k,h,m in enemies())
    elif enc=="QUEEN_BOSS":second=None;late=any(k=="Queen" and c>=1 for k,c,m in moves())
    elif enc=="AEONGLASS_BOSS":second=None;late=any(m=="INCREASING_INTENSITY_MOVE" for k,c,m in moves())
    elif enc=="KNOWLEDGE_DEMON_BOSS":second=None;late=any(k=="KnowledgeDemon" and c>=3 for k,c,m in moves())
    elif enc=="THE_INSATIABLE_BOSS":second=None;late=any(m=="SALIVATE" for k,c,m in moves())
    elif enc=="KAISER_CRAB_BOSS":second=None;late=not dead or any(k in ("Crusher","Rocket") and h==0 for k,h,m in enemies())
    else:raise ValueError(enc)
    return dict(win=not dead,late=late,second=second,reward=r["reward"],hash=r["actions_hash"],turn=r["mapped"][2] if dead else r["turns"][-1][0],
                hp=r["resources"]["hp"],run_hp=r["resources"]["run_hp"],max_hp=r["resources"]["max"],build=r["resources"]["build"],
                settled=r["settled"][0]["hp"],potions=r["potions_used"])

def evaluate(roots):
    summary=[];tick=time.monotonic()
    with pool("latest","census") as w:
        for h in (0,75,100):
            dest=WORK/f"census-{h}.json.gz"
            if dest.exists():
                summary+=read(dest);continue
            stats=[]
            for i in range(0,len(roots),64):
                batch=roots[i:i+64];jobs=[fight(r,h) for r in batch]
                for root,r in zip(batch,run(w,jobs)):
                    assert r["valid"] and r["interventions"]==root["history"]
                    stats.append(dict(root=root["id"],hp_floor=h,**measures(r,root)))
            write(dest,stats);summary+=stats;print(h,len(stats),time.monotonic()-tick,flush=True)
    index={(r["root"],r["hp_floor"]):r for r in summary}
    catalog=[];entrances=[]
    for root in roots:
        rid=root["id"];base=index[rid,0]
        catalog.append(dict(stage=root["boss"],world=root["seed"],root=rid,ancestor=root["ancestor"],build=base["build"]))
        for h in (75,100):
            m=index[rid,h]
            assert m["run_hp"]==max(base["run_hp"],(h*m["max_hp"]+99)//100) and m["build"]==base["build"]
            entrances.append(dict(id=rid+f"/H{h}",root=rid,pct=h,entry_hp=m["hp"],entry_max=m["max_hp"],origin=root["origin"],artificial=True))
    write(WORK/"catalog.json.gz",catalog);write(WORK/"entrances.json.gz",entrances)
    return catalog

def reserved(roots,catalog):
    mapping={r["id"]:r for r in roots};ledger=ExposureLedger(WORK/"exposure.sqlite",catalog,LIMITS)
    requests=[(f"pilot/{i}/{s}/{h}",s,h) for i in range(192) for s in (4,3,2) for h in (75,100)]
    planned=ledger.reserve(requests)
    assert planned==ledger.reserve(requests)
    slots=[r for r in planned if r]
    stats=[]
    with pool("latest","allocated") as w:
        for i in range(0,len(slots),64):
            batch=slots[i:i+64]
            for slot,r in zip(batch,run(w,[fight(mapping[x["root"]],x["hp"],x["rng"],True) for x in batch])):
                assert r["valid"]
                m=measures(r,mapping[slot["root"]])
                ledger.finish(slot["slot"],digest(m));stats.append(dict(slot=slot,metrics=m))
    ledger.db.close()
    write(WORK/"allocated.json.gz",stats)
    print("allocated",len(slots),len(requests),flush=True)

if __name__=="__main__":
    roots=build_roots();reserved(roots,evaluate(roots))
