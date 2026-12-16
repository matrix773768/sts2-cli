"""Descriptive growth contrasts. Observed later actions are never covariates for Q or P."""
from rp_tables5 import *

def items(a,b,part):
    def delta(obs):
        cs=obs["ultimate"].get(part,{})
        return Counter(cs.get("add",[]))-Counter(),Counter(cs.get("drop",[]))-Counter()
    x,y=delta(a)
    u,v=delta(b)
    return dict(plus=sorted(((x+v)-(u+y)).elements()),minus=sorted(((u+y)-(x+v)).elements()))


def count_rests(obs):
    visits=Counter()
    for e in obs["timeline"]:
        k=e["kind"]
        if k in ("smith","rest"):
            visits[k]+=1
            if "Smith" in e["action"]:
                visits["smith_menu"]+=1
            if e["kind"]=="rest" and "hp" in e["change"]:
                visits["hp_gain"]+=max(0,e["change"]["hp"][1]-e["change"]["hp"][0])
    return visits


def pairs():
    with (RESULTS/"growth/roles.csv").open(encoding="utf-8-sig",newline="") as f:
        data={(r["name"],r["arm"]):r for r in csv.DictReader(f)}
    details=read(RESULTS/"growth/changes.json.gz")
    assert len(data)==240
    rows=[]
    for name,info in sorted(details.items()):
        gate(80000000,False)
        for a,b in (("Y0","X0"),("X","X0"),("Y","Y0"),("Y","X"),("X","old"),("Y","old")):
            x,y=info[a],info[b]
            p,q=data[name,a],data[name,b]
            t=dict(seed=int(p["seed"]),name=name,group=p["group"],tier=p["tier"],pair=a+"-"+b,
                 a=p["chosen"],b=q["chosen"],left_choice=p["action"],right_choice=q["action"],
                 delta_reach=int(float(p["reach"])-float(q["reach"])),
                 z12=float(p["z12"])-float(q["z12"]),p12=float(p["p12"])-float(q["p12"]),
                 p1=float(p["p1"])-float(q["p1"]),boss_both=bool(p["chosen"] and q["chosen"]))
            if t["boss_both"]:
                assert x["reached"] and y["reached"]
                u,v=count_rests(x),count_rests(y)
                t.update(elites_a=x["elites"],elites_b=y["elites"],elites=x["elites"]-y["elites"],
                       hp=x["after"][0]-y["after"][0],cap=x["after"][1]-y["after"][1],gold=x["after"][2]-y["after"][2],
                       hp_rest=u["hp_gain"]-v["hp_gain"],rests=u["rest"]-v["rest"],smith=u["smith"]-v["smith"],
                       **{k:items(x,y,k) for k in ("cards","relics","potions")})
                t["route"]="more" if t["elites"]>0 else "fewer" if t["elites"]<0 else "same"
                t["relic_delta"]=len(t["relics"]["plus"])-len(t["relics"]["minus"])
            else:
                t["route"]="unpaired"
            rows.append(t)
    table("growth/routes",rows)
    summary=[]
    for k in sorted({t["pair"] for t in rows}):
        for route in ("more","fewer","same","unpaired"):
            group=[t for t in rows if t["pair"]==k and t["route"]==route]
            if not group:
                continue
            summary.extend(trend(group,("z12","p12","p1","delta_reach","hp","elites","rests","smith","hp_rest","relic_delta"),
                        pair=k,route=route,n=len(group)))
    table("growth/paths",summary)
    for k in ("Y-X","X-X0","Y-Y0"):
        print(k,[(r["name"],r["route"],round(r["z12"],4)) for r in rows if r["pair"]==k and abs(r["z12"])>=.02])


if __name__=="__main__":
    pairs()
