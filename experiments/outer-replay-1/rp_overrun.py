"""Check a one-input full-HP finish against the unmodified native tape. No tree write-back."""
from cradle import *
from rp_run import *
from rp_readback import decode


def evidence(lab,src,old):
    raw=decode(src)
    d=raw["record"] if old else raw
    w=d["world"]
    assert d["verified"] and w["status"]=="Truncated"
    entry=w["ov_fights"][-1]
    cap=w["ov_end"]["max"]
    rows=[]
    possible=0
    for v in w["search_log"]:
        if v["step"]<entry["step"] or not v.get("options") or "chosen" not in v:
            continue
        possible+=1
        finish=[i for i,x in enumerate(v["options"]) if x["end"].get("terminal") and x["end"]["hp"]==cap]
        if not finish:
            continue
        i=min(finish,key=lambda i:(len(v["options"][i]["actions"]),v["options"][i]["actions"]))
        c=v["chosen"]
        planned=v["options"][c]
        assert not v.get("ending_recovery") and w["tape"][v["step"]]==planned["actions"][0]
        rows.append(dict(step=v["step"],chosen=c,plan=planned["actions"],score=v["scores"][c],
            selected_end=planned["end"].get("terminal",False),terminal=i,win=v["options"][i]["actions"],
            win_score=v["scores"][i],n=len(finish),actor=v["actor"]))
    instant=[x for x in rows if len(x["win"])==1 and x["score"]>cap and not x["selected_end"]]
    examples=[]
    for x in (instant[0],instant[-1]):
        prefix=w["tape"][:x["step"]]
        def replay(suffix):
            return dict(seed=d["seed"],act2_replay=prefix+suffix)
        before,chosen,after=lab.audit_extra.check([replay([]),replay(x["plan"][:1]),replay(x["win"])])
        assert before["end"]["phase"]=="Combat" and chosen["end"]["phase"]=="Combat"
        assert after["end"]["phase"]!="Combat" and not after["death"] and after["end"]["hp"]==cap
        assert before["rp_end"]["enc"][0]==entry["enc"] and after["steps"]==x["step"]+1
        options=dict(before["rr_legal"])
        examples.append(dict(row=x,branch=options[x["win"][0]],selected=options[x["plan"][0]],
             before=before["end"]["hp"],then=chosen["end"]["hp"],hp=after["end"]["hp"],
             phase=after["end"]["phase"],root=sig(prefix),out=sig(after)))
        print(entry["enc"],examples[-1],flush=True)
    return dict(source=src,enemy=entry["enc"],seed=d["seed"],cap=cap,frames=possible,offers=rows,examples=examples)


def run(tag):
    check()
    h=JOB/"overrun"/tag
    early=read(PREV/"results/learning/technical.json")["incomplete"][0]["file"]
    here=pin(JOB/"seek/learn/L/1814451841/0062.json.gz")
    lab=ReplayLab(VERSION,h/"runtime")
    try:
        result=[evidence(lab,source,old) for source,old in [(here,False),(early,True)]]
        print(put(h/"summary.json.gz",result))
    finally:
        lab.close()


if __name__=="__main__":
    run(sys.argv[1])
