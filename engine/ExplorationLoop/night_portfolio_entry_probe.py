"""Inspect native public boundary variants without consuming condition keys."""
from collections import Counter

import night_portfolio_runtime as runtime
from night_portfolio_paths import JB, NAMES, OUT, checked, keys, read, save


def run():
    p=read(OUT/"training-roster-00.json")["roster"]
    entries=read(checked(p)[0])["entries"][:40]
    runtime.start()
    rt=runtime.LIVE
    cases=[]
    conditional=[]
    try:
        for e in entries:
            w,_,_=rt.play(dict(e["job"],search=False,one_step=True,audit_root_public=True),JB)
            public=w["audit_root_public"]
            board=public["board"]
            cases.append(dict(id=e["id"],seed=e["seed"],encounter=e["encounter"],round=board["round"],
                              phase=board["phase"],hand=len(board["hand"]),choice=board["choice"],
                              hp=board["hp"],expected_hp=e["hp"],deck=public["deck"]==e["deck"],
                              legal=public["menu"],masked=public["masked"]))
            pending=board["choice"] or {}
            if board["phase"]=="PlayerTurnStart" and pending.get("kind")=="DiscardFromHandAndDraw":
                k,salt=keys(e["id"],"p3-entry-phase-engineering",2)
                entry=dict(e,public=public)
                for name in NAMES:
                    x,a=rt.conditional(entry,dict(id="entrance"),name,k,entry=True)
                    y,b=rt.conditional(entry,dict(id="entrance"),name,k,perturb=salt,entry=True)
                    assert a is not None and b is not None
                    rt.prove([x,y],[a,b])
                    assert x["verified"] and y["verified"] and x["fight"]==y["fight"] and x["scores"]==y["scores"]
                    conditional.append(dict(id=e["id"],teacher=name,key=k,proof=x["proof"],perturbation_proof=y["proof"]))
    finally:
        rt.close()
    save(OUT/"entry-phase-probe.json",dict(cases=cases,conditional=conditional,phases=Counter(str((r["round"],r["phase"])) for r in cases)))
    print(*[(r["seed"],r["encounter"],r["round"],r["phase"],r["hand"],r["hp"],r["expected_hp"],r["deck"])
            for r in cases],sep="\n",flush=True)


if __name__=="__main__":
    run()
