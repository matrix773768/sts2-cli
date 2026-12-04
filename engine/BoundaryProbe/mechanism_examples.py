"""Find public, mechanistically explicit examples in the existing 48 development worlds."""
from diagnostics import *
def run():
    alpha=read(OUT/"formal-seal.json")["alpha"];sc=value();result={};sidecars={}
    for j,f in roots("dev",48):
        candidates=[]
        for step,b in f["cs"]:
            powers=dict(b["powers"]);gap=incoming(b)
            if "retain_power" not in result and powers.get("RetainHand",0)>0 and b["hand"]:candidates.append(("retain_power",step))
            if "ongoing_growth" not in result and powers.get("DemonForm",0)>0:candidates.append(("ongoing_growth",step))
            if "deferred_block" not in result and powers.get("BlockNextTurn",0)>0:candidates.append(("deferred_block",step))
            if "block_prevents_damage" not in result and gap>=10:candidates.append(("block_prevents_damage",step))
        if not candidates:continue
        seq=[a[1] for a in f["actions"]]
        w,=sim([dict(j,open=True,force=seq,history_probe=True)],EXE)
        actual,=w["settled"]
        assert actual["hp"]==f["hp"] and [a[1] for a in actual["actions"]]==seq
        for key,absolute in candidates:
            if key in result:continue
            local=absolute-f["entry_step"];ix=next(i for i,(s,b) in enumerate(actual["cs"]) if s==local)
            b=actual["cs"][ix][1];p=w["history_probes"][ix]
            if "missing" in p:continue
            witness=None
            if key=="block_prevents_damage":
                pool=b["hand"]+b["top"]+b["bottom"]+b["discard"]+[c for c,n in b["bag"]]
                printed={c["kind"] for c in pool if c["block"]>0}
                method,delta=p["pass"]
                if delta is None:continue
                hp0=delta.get("hp",b["hp"])
                for g in p["groups"]:
                    if g["card"] not in printed:continue
                    for t,m,out in g["outcomes"]:
                        if out is not None and m==method and m in ("native_next_c","announced_only") and out.get("hp",b["hp"])>hp0:
                            witness=dict(card=g["card"],target=t,method=m,pass_hp=hp0,card_hp=out.get("hp",b["hp"]));break
                    if witness:break
                if not witness:continue
            result[key]=dict(world=j["seed"],floor=j["floor"],world_step=absolute,physical=seq[:local+1],witness=witness,**details(b,f["deck_def"],p,sc,alpha))
            sidecars[key]=dict(approximate_scoring_only=True,input=b,deck=f["deck_def"],packet=p)
        if len(result)==4:break
    write(OUT/"mechanism-examples.json",dict(rule="first eligible existing development case; additional defense case requires a priced block at matched settlement method",cases=result))
    dump(LOG/"mechanism-probe-sidecars.json.gz",sidecars)
if __name__=="__main__":run()

