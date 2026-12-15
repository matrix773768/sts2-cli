"""Publish local summaries from immutable receipts. Only close after every supervisor drains."""
from cradle import *
from rp_book import groups,pick
from rp_findings import diagnose,test_model,report,growth,pursue,validation
from rp_marks import label,progress
import rp_publish as publish
from rp_publish import write,csvtable
from rp_segments import segments,screen
from collections import Counter
from statistics import fmean
import re
publish.OUT=HERE/"results"


def comparison():
    rows=[]
    for arm,seed,cap in groups():
        path,=(JOB/"book").glob(f"*/{arm}-{seed}.json.gz")
        v=read(path)
        assert v["source"]==pin(pick(arm,seed)) and v["cap"]==cap
        assert v["finish"]!="budget" or v["cpu"]>=cap
        rows.append(v)
    assert len(rows)==48
    records=read(JOB/"lessons/archive/summary.json.gz")["rows"]
    means={e:fmean(t["z"] for t in records if t["enemy"]==e) for e in sorted({t["enemy"] for t in records})}
    support={}
    for k in ("Uppercut","SecondWind","DemonFormCard","Impervious","StampedeCard","TrueGrit"):
        support[k]=[]
        for n in (1,2):
            a=[r for r in records if r["boss"]==3 and sum(c["kind"]==k for c in r["source"]["deck"])>=n]
            support[k].append(dict(rows=len(a),ancestors=len({t["seed"] for t in a})))
    fit=read(JOB/"model/old1/fit.json")
    assert not set(fit["seeds"])&{t["seed"] for t in rows}
    write("search/groups.json.gz",rows)
    summary=report(rows)
    write("search/comparison.json",summary)
    csvtable("search/worlds.csv",summary["worlds"])
    write("search/diagnostics.json",diagnose(rows))
    write("search/model.json",dict(fit=fit,support=support,means=means,test=test_model(rows,means)))
    for tag,stats in summary["aggregate"].items():
        print(tag,stats["worlds"],stats["clear2"],stats["reach3"],stats["beat3"],stats["victory"])


def analysis():
    for src,key in [("stall/extra/summary.json","construct"),("resources/fan/summary.json","ranwid"),
                    ("overrun/ceiling2/summary.json.gz","overrun")]:
        path=JOB/src
        write("diagnostics/"+key+".json.gz",dict(source=pin(path),data=read(path)))
    data={}
    for tag in ("hot","companion"):
        path=JOB/"pairs"/tag/"summary.json"
        groups=read(path)
        assert not groups["rejections"]
        data[tag]=dict(source=pin(path),summary=validation(groups["rows"]),**groups)
    path=JOB/"cases/draft/summary.json"
    a=read(path)
    groups=[dict(id=t["name"],case="ready",measured=r["label"]) for t in a["results"] for r in t["probes"]]
    data["cases"]=dict(source=pin(path),summary=validation(groups),**a)
    write("diagnostics/conditions.json.gz",data)
    write("diagnostics/conditions.json",{k:v["summary"] for k,v in data.items()})
    waves={}
    for name in ("wave1","wave2"):
        f=JOB/"growth"/name/"summary.json"
        d=read(f)
        waves[name]=dict(source=pin(f),plan_detail=read(open_pin(d["plan"])),**d)
    write("diagnostics/stages.json.gz",waves)
    write("diagnostics/changes.json",{k:growth(d["groups"]) for k,d in waves.items()})
    hist=JOB/"probe/old2/evidence.json.gz"
    src=read(hist)
    legacy=[]
    for r in src["results"]:
        first=next(y[6] for y in r["frames"] if y[2]==4)
        legacy.append(dict(key=r["key"],seed=r["seed"],enemy=r["enemy"],
            mark=progress(r["enemy"],first,r["dead"],False),ref=r["ref"]))
    write("diagnostics/history.json.gz",dict(source=pin(hist),historic=legacy,stall=src["stall"],
        cutoff=src["cutoff"],assay=read(JOB/"assay/test2/summary.json")))
    for name in ("win1","win2","queen"):
        receipt=JOB/"observer/f1"/name/"records.json"
        doc=read(receipt)
        for row in doc["items"]:
            row["frames"]=read(open_pin(row["data"]))
        write(f"diagnostics/{name}.json.gz",dict(source=pin(receipt),**doc))
    write("diagnostics/rejections.json",dict(initial=pin(JOB/"diagnose/edge1/record.json.gz"),
        faults=[pin(f) for f in sorted((JOB/"seek").glob("*/*fault*.json"))],
        recovery=[dict(path=pin(f),record=read(f)) for f in sorted((JOB/"seek").glob("*/*/*/restored.json"))]))


def take(t):
    return {k:t[k] for k in ("hp","max","gold","potions","potion_slots","relics","native_counters")}


def witness(tag):
    h=JOB/"confirm"/tag
    evidence=read(h/"complete.json")
    cold=read(open_pin(evidence["ref"]))
    orig=read(open_pin(read(open_pin(evidence["plan"]))["source"]))
    w=cold["world"]
    assert cold["prefix"]==0 and cold["status"]=="Victory" and label(cold)==label(orig)
    assert w["tape"]==orig["world"]["tape"] and w["settled"]==orig["world"]["settled"]
    assert sig(w["tape"])==evidence["trace"]
    decisions=[]
    for t in w["rows"]:
        s=t["ov_pre"]
        decisions.append(dict(step=t["step"],act=s["act"],floor=s["floor"],kind=t["ov"]["kind"],
            choice=t["menu"][t["action"]],index=t["action"],event=t["offers"]["event"],cards=t["offers"]["cards"],
            reference=t["ov"].get("base"),before=take(s),deck=[[c["kind"],c["level"]] for c in s["deck"]]))
    fights=[]
    for i,f in enumerate(w["settled"]):
        x={k:f[k] for k in ("entry_step","floor","enc","boss","entry","hp","potions","win")}
        state=w["ov_fights"][i]["entry"]
        x.update(count=len(f["actions"]),discard=sum(a[2].startswith("DiscardPotion") for a in f["actions"]))
        if f["boss"]>=3:
            x.update(start=take(state),deck=[[c["kind"],c["level"]] for c in state["deck"]],
                before=f["before"],after=f["after"])
        fights.append(x)
    return dict(source=pin(h/"complete.json"),evidence=evidence,origin=read(open_pin(evidence["plan"])),
        decisions=decisions,fights=fights,marks=label(cold),final=take(w["ov_end"]))


def pursuits():
    for p in sorted((JOB/"observer/f1").glob("win*/records.json")):
        if p.parent.name in ("win1","win2","win3"):
            continue
        doc=read(p)
        for row in doc["items"]:
            row["frames"]=read(open_pin(row["data"]))
        write("diagnostics/"+p.parent.name+".json.gz",dict(source=pin(p),**doc))
    for p in sorted((JOB/"pairs").glob("*/summary.json")):
        if p.parent.name in ("hot","companion","third"):
            continue
        d=read(p)
        write("diagnostics/"+p.parent.name+".json.gz",dict(source=pin(p),data=d,summary=validation(d["rows"])))
    wins={}
    for f in sorted((JOB/"confirm").glob("*/complete.json")):
        t=witness(f.parent.name)
        assert t["evidence"]["trace"] not in wins
        wins[t["evidence"]["trace"]]=t
    write("witnesses/paths.json.gz",wins)
    write("witnesses/victories.json",[p["evidence"] for p in wins.values()])
    jobs={}
    for h in sorted((JOB/"pursuit").iterdir()):
        done=h/"complete.json"
        result=read(done)
        data=[read(open_pin(f)) for f in result["results"]]
        assert len(data)==len(list(h.glob("*.receipt.json")))
        for t in data:
            if t["status"]=="Victory":
                assert wins[t["trace"]]["origin"]["source"]==t["ref"]
            t.pop("plan",None)
        jobs[h.name]=dict(plan=result["plan"],parent=read(open_pin(result["plan"]))["anchor"],
            source=pin(done),owner_cpu=result.get("cpu"),technical=result.get("technical",False),rows=data)
    write("witnesses/branches.json.gz",jobs)
    write("witnesses/summary.json",{k:pursue(v["rows"]) for k,v in jobs.items()})


def context():
    stage_rows=list(segments(read(publish.OUT/"diagnostics/stages.json.gz")))
    csvtable("diagnostics/segments.csv",stage_rows)
    write("diagnostics/screen.json",screen(stage_rows))
    for name in ("roster","additional","start","warning","stage1/backend","observer/f1/binary"):
        path=JOB/(name+".json")
        write("source/"+name+".json",read(path))
    write("source/plans.json",{f.parent.name:dict(plan=read(f),ref=pin(f))
        for f in sorted((JOB/"seek").glob("*/plan.json"))})
    write("source/files.json",{p.name:sha(p) for p in sorted(HERE.glob("*.py"))})


def supplements():
    # The diagnostic series is separate from the registered paired panel.
    extra={}
    for key,src in (("frequency","frequency/opportunity/summary.json.gz"),
                    ("third","pairs/third/summary.json"),("belt","belt/preserve/summary.json")):
        path=JOB/src
        extra[key]=dict(ref=pin(path),data=read(path))
    extra["third"]["summary"]=validation(extra["third"]["data"]["rows"])
    write("diagnostics/followup.json.gz",extra)
    receipt=JOB/"observer/f1/win3/records.json"
    doc=read(receipt)
    for row in doc["items"]:
        row["frames"]=read(open_pin(row["data"]))
    write("diagnostics/win3.json.gz",dict(source=pin(receipt),**doc))
    write("source/revival.json", {p.parent.name:dict(source=pin(p),record=read(p))
          for p in (JOB/"revive").glob("*/complete.json")})
    write("source/adaptive.json",read(JOB/"lineage.json"))


if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="close":
        context()
        publish.close()
    else:
        {"compare":comparison,"cases":analysis,"wins":pursuits,"extra":supplements}[mode]()
