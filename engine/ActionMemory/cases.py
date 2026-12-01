"""Replay only prespecified alternative card sequences and compare native transitions."""
import gzip
from diagnose import *
def examine():
    root,tape=next(x for x in manual() if x[0]["seed"]==84700000)
    dest=WORK/"cases";dest.mkdir(exist_ok=True)
    setup("REP4B",dest);w=Workers(EXE,EXP.parent,dest,1)
    trials=[("turn3_two_strikes",9,False,[("PommelStrike",0),("StrikeIronclad",0),("StrikeIronclad",0)]),
            ("turn4_rage_first",12,False,[("RageCard",None),("PommelStrike",0)]),
            ("five_recover_slam",0,True,[("Bloodletting",None),("Impervious",None),("Headbutt",0),
             ("choice:BodySlam",None),("ShrugItOff",None),("BodySlam",0)])]
    outputs=[]
    try:
        w.publish()
        for label,pos,fx,prescription in trials:
            job={**root,"prefix":root["prefix"]+tape[:pos],"fixture":fx,"task":"C","rng":2,"sample":False,
                 "eval":True,"prune":False,"detail":True}
            forced=[];missing=None
            for card,target in prescription:
                rows,_=run_jobs(w,[{**job,"force":forced}])
                if len(rows[0]["detail"])<=len(forced):
                    missing="encounter ended";break
                at=rows[0]["detail"][len(forced)];b=at["board"]
                if card.startswith("choice:"):
                    opts=b["choice"]["options"] if b["choice"] else []
                    slots=[i for i,x in enumerate(opts) if card.split(":")[1] in str(x)]
                    legal=[f"CombatResolveChoice {{ option: Some({i}) }}" for i in slots]
                else:
                    slots=[i for i,x in enumerate(b["hand"]) if x["kind"]==card]
                    tar="None" if target is None else f"Some({target})"
                    legal=[f"PlayCard {{ hand_idx: {i}, target: {tar} }}" for i in slots]
                ix=next((i for i,x in enumerate(at["menu"]) if x in legal),None)
                if ix is None:
                    missing=dict(card=card,possible=at["menu"]);break
                forced.append(at["physical"][ix][2])
            row=run_jobs(w,[{**job,"force":forced}])[0][0]
            for step in row["detail"]:step["future"]=None
            outputs.append(dict(case=label,prescribed=prescription,forced=forced,missing=missing,episode=row))
    finally:w.close()
    compact(OUT/"mechanisms.json.gz",outputs)
if __name__=="__main__":examine()
