"""Produce a compact group from independent file receipts without rewriting source artifacts."""
from cradle import *
from rp_run import put
from rp_stats import valid
from collections import Counter
from rp_kernel import Readout


def groups():
    roster=read(JOB/"roster.json")
    extra=read(JOB/"additional.json")
    for arm in "ACGOL":
        rows=extra["pool"] if arm=="L" else roster["pool"][:roster["arms"][arm]]
        for item in rows:
            yield arm,item["seed"],extra["cap"] if arm=="L" else roster["cap"]


def pick(arm,seed):
    paths=list((JOB/"seek").glob(f"*/{arm}/{seed}/result.json"))
    assert len(paths)<=1
    return paths[0] if paths else None


def measures(r,d):
    w=r["world"]
    seq=best=0
    smith=Counter()
    for q in w["rows"]:
        if q["step"]<r["prefix"] or len(q["ov"].get("candidates",[]))<2:
            continue
        if q["ov"]["kind"]=="smith":
            for c in q["ov"]["candidates"]:
                if c["action"].startswith("SmithCard"):
                    smith["concrete"]+=1
                    smith["projected"]+=int(bool(c.get("projection")))
                else:
                    smith[c["action"]]+=1
        seq=seq+1 if q["action"]!=q["ov"]["base"] else 0
        best=max(best,seq)
    d["new_streak"]=best
    d["smith"]=dict(smith)
    assert best<=d.get("max_consecutive",best)
    if not d["marks"]:
        return
    for m in d["marks"]:
        f=next(a for a in w["settled"] if a["boss"]==m["boss"])
        assert f["enc"]==m["enemy"] and f["win"]==m["won"]
        calls=[x for x in w["search_log"] if f["entry_step"]<=x["step"]<=f["actions"][-1][0]]
        before=next(q["ov_pre"] for q in w["rows"] if q["step"]==f["entry_step"]-1)
        m.update(discard=sum(x[2].startswith("DiscardPotion") for x in f["actions"]),
            drink=sum(x[2].startswith("DrinkPotion") for x in f["actions"]),
            searches=len(calls),tried=sum(x.get("stats",{}).get("root_tried",0) for x in calls),
            legal=sum(x.get("legal",0) for x in calls),
            firsts=sum(x.get("actor")==w["tape"][x["step"]] for x in calls),
            live_plan=sum(x["step"]>=r["prefix"] for x in calls),
            cards=[[c["kind"],c["level"]] for c in before["deck"]],
            relics=before["relics"],hp_pre=before["hp"],cap_pre=before["max"])
        yield m,before


def snapshot(tag):
    check()
    h=JOB/"book"/tag
    h.mkdir(exist_ok=False,parents=True)
    model=Readout(read(open_pin(read(JOB/"model/old1/fit.json")["weights"])))
    refs=[]
    for arm,seed,cap in groups():
        file=pick(arm,seed)
        if not file:
            continue
        if any((JOB/"book").glob(f"*/{arm}-{seed}.json.gz")):
            continue
        print(arm,seed,flush=True)
        # Full binary proof ran on every admitted attempt. Reopen heavy records
        # only for terminal battles and a fixed sample for nonterminal menu audit.
        summary=read(file)
        rows=[]
        previous=0
        states=[]
        todo=[]
        for ref in summary["receipts"]:
            d=read(open_pin(ref))
            assert d["arm"]==arm and d["seed"]==seed and len(rows)==d["index"]
            assert previous<=d["cpu"] and d["inside"]==(d["cpu"]<=cap)
            d["increment"]=d["cpu"]-previous
            previous=d["cpu"]
            if valid(d) and (d["marks"] or d["index"]%20==0):
                r=read(open_pin(d["file"]))
                assert r["verified"] and sig(r["world"]["tape"])==d["trace"]
                for m,s in measures(r,d):
                    states.append(s)
                    todo.append(m)
            for q in d.get("deep",[]):
                q.pop("choices",None)
            for m in d.get("marks",[]):
                m.pop("raw",None)
            d.pop("selected",None)
            d.pop("changes",None)
            rows.append(d)
        assert previous<=summary["cpu"]
        if states:
            predictions={e:model.predict(states,e) for e in sorted(set(model.enemies))}
            for i,m in enumerate(todo):
                m["prediction"]=predictions[m["enemy"]][i]
        data=dict(seed=seed,arm=arm,cap=cap,cpu=summary["cpu"],wall=summary["wall"],
            finish=summary["finish"],source=pin(file),stats=summary["stats"],rows=rows)
        refs.append(put(h/f"{arm}-{seed}.json.gz",data))
    print(put(h/"snapshot.json",dict(items=refs,code=sha(HERE/"rp_book.py"))))


if __name__=="__main__":
    snapshot(sys.argv[1])
