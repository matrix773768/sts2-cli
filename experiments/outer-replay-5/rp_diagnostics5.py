"""Preserve ancestor-paired outcomes. No tactical resampling and no model tuning."""
from domain5 import *
from rp_tables5 import *
from rp_panels5 import PLAN,TACT,RES
from rp_history5 import OUT,tail
from rp_features3 import metrics
from rp_labels5 import condensed

def past():
    orig=read(OUT/"correction.json.gz")
    hist=read(OUT/"mechanisms.json.gz")
    current=[read_ref(r) for r in hist["rows"]]
    targets=read(OUT/"targeting.json.gz")
    grouped={e["ref"]["sha256"]:e["detail"] for e in targets["replay"]}
    ledger=[]
    queens=[]
    discards=[]
    for t,r in zip(current,hist["rows"],strict=True):
        swaps=[m for m in t["resources"] if m["gained"]]
        assert all(m["card"][0]=="Alchemize" and not m["lost"] and len(m["gained"])==1 for m in swaps)
        assert all(len(m["lost"])==1 for m in t["resources"] if "credit" in m)
        assert len(t["board"])+len(swaps)==t["drinking"]+t["discard"]+len(t["carried"])
        assert t["initial_tail"]=="absent"
        if t["over"]:
            assert not t["carried"] and not t["belt"] and not swaps
        ledger.append({k:t.get(k) for k in ("seed","arm","id","index","first","over","last","hp_pre","hp_first",
            "hp_settled","hp_last","start","board","drinking","discard","carried","last_board","initial_tail","spent",
            "end_tail","z","end","won","binding")}|dict(generated=len(swaps),source=t["ref"]["sha256"]))
        for m in t["resources"]:
            if not m["action"].startswith("Discard"):
                continue
            c=m["credit"]
            rec=dict(seed=t["seed"],id=t["id"],index=t["index"],step=m["step"],round=m["round"],reached=t["over"],
                before=m["belt"],after=m["after"],lost=m["lost"],action=m["action"],baseline=c["baseline"],
                engine=c["kind"],offset=c["offset"],alternatives=c.get("root_actions"),values=c.get("levels"),
                quote=c.get("quote"),chosen=c.get("score"),rest=[(k["step"],k["action"],k["lost"]) for k in t["resources"] if k["step"]>m["step"]])
            if t["over"]:
                assert rec["offset"]==0 and rec["engine"]=="chance_override" and rec["chosen"]>rec["quote"]+1
            discards.append(rec)
        if "queen" in t:
            a=t["queen"]
            hits=grouped[r["sha256"]]
            assert all(y["swap"] for y in hits)
            queens.append(dict(seed=t["seed"],id=t["id"],index=t["index"],hp=t["hp_last"],z=t["z"],died=t["end"],
                phase=a["phase"],head_end=a["head_end"],body_end=a["body_end"],hp_phase=a["hp_unlock"],
                body_phase=a["body_unlock"],start_draw=a["draw"],min_draw=a["low"],turns=a["rounds"],
                shuffles=len(a["cycles"]),cards=a["played"],targets=len(hits),head=sum(q["target"]==0 for q in hits),
                minion_queued=sum(q["target"]==0 and not q["direct"] for q in hits),
                minion_missing_body=sum(q["target"]==0 and q["first"] is False for q in hits),
                minion_with_body=sum(q["target"]==0 and q["first"] is True for q in hits)))
    table("history/resources",ledger)
    table("history/discards",discards)
    table("history/queen",queens)
    qsum=[]
    for k,sub in [("all",queens),("high",[v for v in queens if v["seed"]==2041022406 and v["hp"]>=80])]+[
                   (str(s),[v for v in queens if v["seed"]==s]) for s in sorted(set(v["seed"] for v in queens))]:
        qsum.append(dict(group=k,n=len(sub),worlds=len(set(x["seed"] for x in sub)),
            **{name:avg(x[name] for x in sub) for name in ("hp","z","died","hp_phase","body_phase","start_draw","min_draw","cards")},
            head_down=sum(t["head_end"]==0 for t in sub),enraged=sum(bool(x["phase"]) for x in sub),
            reshuffle_proxy=sum(x["shuffles"]>0 for x in sub),**{name:sum(x[name] for x in sub) for name in
                ("targets","head","minion_queued","minion_missing_body","minion_with_body")}))
    table("history/queen_summary",qsum)
    orig.pop("rows")
    old_data=read(OUT/"all.json.gz")
    rolls=[]
    for k in ("qualify","screen","confirm"):
        group=[t for t in old_data if t["over"] and t["fold"]==k]
        rolls.append(dict(fold=k,over=len(group),had=sum(bool(t["start"]) for t in group),
             first_rocks=sum(t["first_belt"].count("PotionShapedRock") for t in group),
             inherited=sum(len(t["belt"]) for t in group),last_rocks=sum(t["last_belt"].count("PotionShapedRock") for t in group)))
    small("history/correction.json",dict(**orig,full=hist["full"],clears=hist["hit"],rolls=rolls,
            alchemize=sum(t["generated"] for t in ledger)))
    print("history",qsum[1],flush=True)


def tactical():
    rows=[]
    targets={e["ref"]["sha256"]:e["targets"] for e in read(OUT/"targeting.json.gz")["panel"]}
    for file in read(TACT/"complete.json.gz")["refs"]:
        obj=read_ref(file)
        t=obj["assignment"]
        a,b=obj["pair"]
        assert a["opening"]==b["opening"] and t["win"]==a["mark"]["won"]
        row={k:t[k] for k in ("seed","enemy","id","source","index","group","hp","cap")}
        row.update(cut=obj["cut"],first_difference=b["diverge"],witness=file["sha256"])
        for i,v in enumerate([a,b]):
            mark=v["mark"]
            x=dict(won=int(mark["won"]),z=mark["z"],stage=mark["stage"],turn=mark["rounds"],left=mark["live"],
                 end=mark["end"],cpu=v["cost"],tr=v["profile"]["transitions"],file=v["ref"]["sha256"])
            if t["enemy"]=="QUEEN_BOSS":
                y=targets[file["sha256"]][i]
                x.update(head_aim=sum(e["target"]==0 for e in y),body_aim=sum(e["target"]==1 for e in y),
                    head_left=next((hp for k,hp,m in mark["live"] if k=="TorchHeadAmalgam"),0),
                    first_phase=next((e["round"] for e in v["actions"] if any("OFF_WITH_YOUR_HEAD" in m for k,g,m in e["ai"] if k=="Queen")),None))
            row.update({k+str(v["level"]):u for k,u in x.items()})
        row.update({k:row[k+"384"]-row[k+"96"] for k in ("won","z","turn","cpu","tr")})
        row.update(changed=int(bool(b["diverge"])))
        rows.append(row)
    assert len(rows)==60
    table("tactical/frozen",rows)
    lines=[]
    for key in ["all"]+sorted(set(t["enemy"] for t in rows))+sorted(set(t["group"] for t in rows)):
        s=[t for t in rows if key=="all" or key in (t["enemy"],t["group"])]
        lines.append(dict(group=key,n=len(s),worlds=len(set(t["seed"] for t in s)),rescued=sum(t["won"]>0 for t in s),
           lost=sum(t["won"]<0 for t in s),larger=sum(t["tr"]>0 for t in s),changed=sum(t["changed"] for t in s),
           **{name:sum(t[name] for t in s) for name in ("won96","won384","tr96","tr384","cpu96","cpu384")},
           **{name:avg(t[name] for t in s) for name in ("turn96","turn384","z96","z384")}))
    table("tactical/summary",lines)
    table("tactical/worlds",trend(rows,["won","z","turn","tr","cpu","changed"]))
    print("tactical",lines[0],flush=True)


def outcome(r):
    a=r["bouts"][0]
    b=r["bouts"][1] if len(r["bouts"])==2 else None
    portable=lambda pots:sum(v not in ("FairyInABottle","PotionShapedRock") for v in pots)
    return dict(p1=int(bool(b)),p12=int(r["win"]),z1=a["mark"]["z"],z12=b["mark"]["z"] if b else 0.,
        z2=b["mark"]["z"] if b else None,enemy=a["mark"]["enemy"],last=b["mark"]["enemy"] if b else None,
        hp=a["mark"]["hp"],hp_after=a["after"]["hp"],hp_last=b["mark"]["hp"] if b else None,
        start=portable(a["before"]["potions"]),drank=a["drink"],discard=a["discard"],
        inherited=portable(b["entry"]["potions"]) if b else 0,carried=int(bool(b and b["entry"]["potions"])),
        actual=len(b["actual"]["potions"]) if b else None,tail=tail(a["entry"]),reached_tail=tail(b["entry"]) if b else None,
        denied=r.get("rp5_rule",{}).get("denied",r.get("replaced")),cpu=r["cpu"],proof=r["proof"],n=r["profile"]["transitions"],
        board=a["actual"]["signature"],keys=[r["key"],r["actor"]],witness=r["ref"]["sha256"])


FOLD=["p1","p12","z1","z12","inherited","carried","hp_last","z2","cpu","proof","n","drank","discard","denied"]
def compare(mode):
    face=mode=="target"
    meta=read(PLAN)["reserve"] if not face else read(JOB/"design/queen.json.gz")
    entries={t["ref"]["sha256"]:t for t in meta["entries"]}
    data=[]
    cases=[]
    worlds=[]
    summaries=[]
    for part in (["complete"] if face else ["initial","refresh"]):
        base=JOB/"face" if face else RES
        book=read(base/(part+".json.gz"))
        panel=defaultdict(dict)
        for ref in book["refs"]:
            r=read_ref(ref)
            t=entries[r["origin"]["sha256"]]
            arm=r["target"] if face else r["arm"]
            key=t["key"]
            label="test" if face else t["panel"]
            item=dict(seed=t["seed"],id=key,arm=arm,part=part,panel=label,index=r["index"],
                      tier=t.get("tier"),stock=t.get("stock"),**outcome(r))
            assert arm not in panel[(key,r["index"])]
            panel[(key,r["index"])][arm]=item
            data.append(item)
        arms="AQ" if face else "ABC" if part=="initial" else "AB"
        assert all(set(q)==set(arms) and len(set(x["board"] for x in q.values()))==1 and
                   len(set(tuple(x["keys"]) for x in q.values()))==1 for q in panel.values())
        groups=["study"]+(["negative"] if not face and part=="initial" else [])
        for subset in groups:
            picked=[v for v in panel.values() if (v["A"]["panel"]=="negative")==(subset=="negative")]
            for arm in arms:
                rows=[p[arm] for p in picked]
                info=dict(part=part,subset=subset,arm=arm)
                for key in sorted(set(x["id"] for x in rows)):
                    xs=[r for r in rows if r["id"]==key]
                    cases.append(dict(**info,seed=xs[0]["seed"],id=key,tier=xs[0]["tier"],stock=xs[0]["stock"],
                                    first=xs[0]["enemy"],nkeys=len(xs),**{f:avg(x[f] for x in xs) for f in FOLD}))
                both=[p for p in picked if p[arm]["p1"] and p["A"]["p1"]]
                diffs=[dict(seed=p["A"]["seed"],**{f:delta(p[arm][f],p["A"][f]) for f in FOLD}) for p in picked]
                worlds.extend(trend(diffs,FOLD,**info))
                denom=len(rows)
                summaries.append(dict(**info,assigned=denom,worlds=len(set(x["seed"] for x in rows)),
                  **{f:avg(x[f] for x in rows) for f in FOLD},both=len(both),first=sum(x["p1"] for x in rows),
                  won=sum(x["p12"] for x in rows),extra_per100=100*avg(x["inherited"] for x in diffs),
                  deaths_per100=-100*avg(x["p1"] for x in diffs),saved=sum(x["p12"]>0 for x in diffs),
                  lost=sum(x["p12"]<0 for x in diffs),first_lost=sum(x["p1"]<0 for x in diffs),
                  first_saved=sum(x["p1"]>0 for x in diffs),second_delta=avg(p[arm]["z2"]-p["A"]["z2"] for p in both),
                  hp_delta=avg(p[arm]["hp_last"]-p["A"]["hp_last"] for p in both)))
        print(mode,part,[(t["arm"],t["first"],t["won"],round(t["z12"],3),round(t["extra_per100"],2)) for t in summaries if t["part"]==part])
    table(mode+"/entry",cases)
    table(mode+"/overall",summaries)
    table(mode+"/paired",worlds)
    small(mode+"/chains.json.gz",data)


if __name__=="__main__":
    gate(150000000,False)
    for stage in sys.argv[1:]:
        if stage=="history":
            past()
            tactical()
        else:
            assert stage in ("reserve","target")
            compare(stage)
