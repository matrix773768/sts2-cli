"""P0-B prespecified panels. No new outcomes consulted, no training rights."""
from domain5 import *
from rp_design5 import spec,DESIGN
from rp_pool5 import owners,put5,CONTROL
from collections import Counter,defaultdict
from rp_chain import FIX,stream

PLAN=DESIGN/"diagnostic.json.gz"
RES=JOB/"reserve"
TACT=JOB/"tactical"
TIERS=("won","near","weak")
def draw_reserve():
    # Allocate by historical reach. For failures the stratum uses z1 only.
    # When a world has never reached the second, its name stays unknown.
    panel=[]
    counts=Counter()
    for d in owners():
        m=d["meta"]
        for x in d["rows"]:
            a=x["marks"][0]
            g="won" if a["won"] else ("near" if a["z"]>=.5 else "weak")
            n=sum(name not in ("FairyInABottle","PotionShapedRock") for slot,name in x["public"]["potions"])
            if not n and x["public"]["potions"]:
                continue
            t=spec(x)
            t.update(tier=g,stock=min(2,n),observed=m["second"] or "unknown",family=x["mechanism"],
                     historical=z(x))
            counts[g+"-"+str(t["stock"])]+=1
            panel.append(t)
    used=set()
    by=Counter()
    last=Counter()
    first=Counter()
    rows=[]
    def choose(g,n,part):
        options=[t for t in panel if t["stock"]==n and (not n or t["tier"]==g) and t["family"] not in used]
        if not options:
            options=[t for t in panel if (t["stock"]>0)==(n>0) and t["tier"]==g and t["family"] not in used]
        def weight(t):
            return (by[t["seed"]],t["observed"]=="unknown",last[t["observed"]],first[t["enemy"]],
                    sig(["panel5",part,len(rows),t["key"]]))
        t=min(options,key=weight)
        t.update(pool=len(options),panel=part)
        rows.append(t)
        used.add(t["family"])
        by[t["seed"]]+=1
        last[t["observed"]]+=1
        first[t["enemy"]]+=1
    for i in range(12):
        # Try all 3 x 2 cells twice for independent 48-key confirmation.
        for j,g in enumerate(TIERS):
            choose(g,1+(i+j)%2,"refresh" if i<4 else "initial")
    for g in TIERS:
        choose(g,0,"negative")
    assert len(used)==39 and sum(x["panel"]=="refresh" for x in rows)==12
    assert not CONTROL.intersection(by)
    print(counts,len(by),by,last,first,flush=True)
    return dict(counts=counts,entries=rows,tags=[["rp5-b-discovery",12,"ABC"],["rp5-b-confirm",48,"AB"]],
        target="p12,z12 per assigned chain; first clears, inherited manual inventory, bidirectional switches",
        sampling="deterministic one-seed-first round robin, 3 historical tiers x 2 inventory tiers; extra 3 negatives",
        rules={"A":"original","B":"protect last non-Rock active and Fairy above 40% and not in visible lethal",
               "C":"block voluntary drinks and discards"},second="O96-SF8",refresh=12)


def z(t):
    return [r["z"] for r in t["marks"]]


def pool():
    for repo,names in [(FOUR,["main","case","fixed"]),(THREE,["main-first","main-second"])]:
        for name in names:
            for coll in old(f"chains/{name}.json.gz",repo)["folds"]["confirm"].values():
                for key,x in coll.items():
                    for t in x["rows"]:
                        if t["who"]!=FIX or len(t["bouts"])!=2:
                            continue
                        assert (int(t["key"]),t["actor"])==stream(t["tag"],t["seed"],t["index"])
                        m=t["bouts"][1]["mark"]
                        yield dict(seed=t["seed"],id=key,source=name,index=t["index"],tag=t["tag"],
                            origin=t["origin"],ref=t["ref"],trace=t["trace"],actor=t["actor"],hp=m["hp"],
                            cap=m["cap"],enemy=m["enemy"],win=t["win"],z=m["z"],rounds=m["rounds"],
                            key=t["ref"]["sha256"][:16],family=t["origin"]["sha256"])


def draw_tactical():
    panel=list(pool())
    assert len(set(t["key"] for t in panel))==len(panel)
    rows=[]
    by=Counter()
    families=Counter()
    enemies=Counter()
    def add(k,rule,n):
        for i in range(n):
            options=[t for t in panel if rule(t) and by[t["seed"]]<7 and families[t["family"]]<4]
            def weight(t):
                return (by[t["seed"]],families[t["family"]],enemies[t["enemy"]],sig([k,i,t["key"]]))
            if not options:
                break
            t=min(options,key=weight)
            rows.append(dict(t,group=k,eligible=len(options)))
            by[t["seed"]]+=1
            families[t["family"]]+=1
            enemies[t["enemy"]]+=1
            panel.remove(t)
    add("high-Queen",lambda x:x["seed"]==2041022406 and x["hp"]>=80 and x["enemy"]=="QUEEN_BOSS",6)
    add("won",lambda x:x["win"],6)
    add("close",lambda x:not x["win"] and x["z"]>=.70,16)
    add("early",lambda x:not x["win"] and x["hp"]>=.65*x["cap"] and x["z"]<.4,16)
    add("hash",lambda x:True,60-len(rows))
    print("last",len(rows),by,enemies,Counter(x["group"] for x in rows),flush=True)
    assert len(rows)>=48 and len(enemies)==3 and len(by)>=8
    return dict(entries=rows,rank="smallest world and origin counts, then enemy and seeded uniform hash",
        limits=[96,384],targets="paired second fight on unchanged prefix and actor seed; net in panel only",
        ceiling=dict(each_source=4,each_world=7))


if __name__=="__main__":
    gate(500000000)
    panel=draw_reserve()
    tactic=draw_tactical()
    print(put5(PLAN,dict(time=now().isoformat(),source=sha(HERE/"rp_panels5.py"),rule=sha(HERE/"rp_reserve5.rs"),
        reserve=panel,tactical=tactic,technical="unresolved, stop and resume same allocation",budget_h=9,
        order="paired tactical, reserve 12, reserve 48; no training or deployment")))
