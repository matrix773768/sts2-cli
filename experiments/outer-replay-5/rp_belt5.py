"""Do not merge actual inventory, generated rocks, usable potions and passive revives."""
from rp_diagnostics5 import *


def counts(pots):
    r=pots.count("PotionShapedRock")
    f=pots.count("FairyInABottle")
    return dict(manual=len(pots)-r-f,rock=r,fairy=f,all=len(pots))


def summarize():
    data=[]
    aggregate=[]
    changes=[]
    worlds=[]
    by=defaultdict(dict)
    entries={t["ref"]["sha256"]:t for t in read(PLAN)["reserve"]["entries"]}
    for fold in ("initial","refresh"):
        gate(180000000,False)
        for ref in read(RES/(fold+".json.gz"))["refs"]:
            r=read_ref(ref)
            t=entries[r["origin"]["sha256"]]
            a=r["bouts"][0]
            b=r["bouts"][1] if len(r["bouts"])==2 else None
            pots=a["before"]["potions"]
            manual=counts(pots)["manual"]
            opened=a["actual"]["potions"]
            if t["panel"]=="negative":
                assert not pots
                category="empty-rock" if opened else "empty"
            else:
                category="manual" if manual else "automatic"
            inventories=dict(stock=pots,move=a["entry"]["potions"],first=opened,settled=a["after"]["potions"],
                      passed=b["entry"]["potions"] if b else [],last=b["actual"]["potions"] if b else [])
            k=(t["seed"],t["key"],fold,r["index"])
            score=outcome(r)
            y=dict(seed=t["seed"],id=t["key"],fold=fold,arm=r["arm"],index=r["index"],tier=t["tier"],
                category=category,win1=score["p1"],win12=score["p12"],z12=score["z12"],z2=score["z2"],
                first_enemy=score["enemy"],second_enemy=score["last"],policy_steps=r["rp5_rule"]["steps"],
                blocked=r["rp5_rule"]["denied"],fingerprint=r["trace"],cpu=score["cpu"],
                **{f"{prefix}_{col}":value for prefix,items in inventories.items() for col,value in counts(items).items()})
            assert k not in by or y["arm"] not in by[k]
            by[k][y["arm"]]=y
            data.append(y)
    for (seed,key,fold,i),arms in by.items():
        x=arms["A"]
        for arm,z in arms.items():
            assert z["category"]==x["category"]
            changes.append(dict(seed=seed,id=key,fold=fold,arm=arm,index=i,category=x["category"],
                 tier=x["tier"],both=x["win1"]*z["win1"],one_lost=int(x["win1"]>z["win1"]),
                 one_saved=int(x["win1"]<z["win1"]),chain_lost=int(x["win12"]>z["win12"]),
                 chain_saved=int(x["win12"]<z["win12"]),different=int(x["fingerprint"]!=z["fingerprint"]),
                 win1=z["win1"]-x["win1"],win12=z["win12"]-x["win12"],z12=z["z12"]-x["z12"],
                 z2_both=delta(z["z2"],x["z2"]),cpu=z["cpu"]-x["cpu"],
                 saved=z["passed_manual"]-x["passed_manual"],all_slots=z["passed_all"]-x["passed_all"],
                 rocks=z["passed_rock"]-x["passed_rock"]))
    for fold in ("initial","refresh"):
        for channel in ("A","B","C"):
            selected=[x for x in data if x["arm"]==channel and x["fold"]==fold]
            paid=[x for x in changes if x["arm"]==channel and x["fold"]==fold]
            for kind in sorted({y["category"] for y in selected}):
                base=[r for r in selected if r["category"]==kind]
                d=[r for r in paid if r["category"]==kind]
                info=dict(fold=fold,arm=channel,category=kind)
                totals=dict(**info,n=len(d),seeds=len({r["seed"] for r in d}),roots=len({r["id"] for r in d}),
                    **{k:sum(r[k] for r in base) for k in ("win1","win12","passed_manual","passed_all","passed_fairy",
                        "passed_rock","last_manual","last_rock","blocked")},
                    **{k:sum(r[k] for r in d) for k in ("different","one_lost","one_saved","chain_lost","chain_saved","both")},
                    added_manual=100*avg(r["saved"] for r in d),added_any=100*avg(r["all_slots"] for r in d),
                    extra_deaths=-100*avg(r["win1"] for r in d),z12=avg(r["z12"] for r in base))
                if kind=="empty":
                    assert totals["different"]==0
                print(fold,kind,channel,len(d),totals["different"],totals["win1"],totals["win12"],
                      totals["passed_manual"],totals["passed_rock"],flush=True)
                aggregate.append(totals)
                for seed in sorted({r["seed"] for r in d}):
                    a=[r for r in d if r["seed"]==seed]
                    worlds.append(dict(**info,seed=seed,n=len(a),**{k:avg(r[k] for r in a)
                        for k in ("win1","win12","z12","saved","rocks","all_slots","cpu","different","z2_both")}))
    table("reserve/belt",aggregate)
    table("reserve/by_world",worlds)
    small("reserve/slots.json.gz",dict(data=data,changes=changes))


if __name__=="__main__":
    summarize()
