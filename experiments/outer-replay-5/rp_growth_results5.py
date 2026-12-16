"""Separate origin -> cold, cold -> selected, X -> Y and shadow prediction effects."""
from domain5 import *
from rp_tables5 import *
from rp_context5 import pvector,qvector,shadow,RULE,fixed_inputs
from rp_context4 import observe
from rp_points5 import POINTS,BRANCH
from rp_harvest5 import ROSTER
from rp_select3 import stable
from rp_batch5 import old_record,public

VAL=("p1","p12","z1","z12","reach")
ROLES=("old","X0","Y0","X","Y")
def metric(key,scores):
    if not key:
        # Only allocated delivery, never a negative label for unseen fight strength.
        return {f:0. for f in VAL}|dict(hp_last=None,z2=None,first=None,wins=None)
    m=scores[key]["metrics"]
    return {k:m[k] for k in ("p1","z1","p12","z12","z2","hp_last","first","wins")}|dict(reach=1.)


def read_inputs():
    spec=read(RULE)
    assert spec["source"]==pin(POINTS)
    assert spec["code"]==sha(HERE/"rp_context5.py")
    roster=read(ROSTER)["groups"]
    refresh=read(BRANCH/"refresh/complete.json.gz")
    picked=read_ref(refresh["plan"])["mapping"]
    screen,final=[read(BRANCH/f"{s}/complete.json.gz") for s in ("screen","confirm")]
    held=read(POINTS)["params"]["hold"]
    records=[]
    sides=[]
    visits=[]
    timing=[]
    details={}
    for p in read(POINTS)["points"]:
        gate(150000000,False)
        name=p["name"]
        reg=roster[name]
        s=p["seed"]
        info=dict(seed=s,name=name,kind=p["kind"],group=p["group"],tier=p["selection"]["actual"],
                  hp=p["public"]["hp"],cap=p["public"]["cap"],gold=p["public"]["gold"],floor=p["floor"],step=p["step"])
        record={**info}
        details[name]={}
        for role in ROLES:
            ks=picked[name][role]
            ident=ks[0]["key"] if ks else None
            label=metric(ident,refresh["scores"])
            v=dict(**info,arm=role,chosen=ident,**label)
            if role=="old":
                obs=observe(reg["parent"]["ref"],p,"H")
                details[name]["old"]=obs
                record[role]=label
            elif role.endswith("0"):
                a=role[0]
                k=reg["arms"][a]
                initial=read_ref(k["cold_record"])
                # Index 0 alone is the cold continuation. A later unresolved descendant
                # consumes budget but supplies no label and cannot invalidate the cold row.
                if 0 in k["technical"]:
                    raise RuntimeError(("unresolved cold continuation",name,a,k["technical"]))
                v.update(unresolved_descendants=k["technical"])
                assert initial["verified"]
                q=next(t for t in initial["world"]["rows"] if t["step"]==p["step"])
                assert q["action"]==p["actions"][a] and q["ov_pre"]["floor"]==p["floor"]
                obs=observe(k["cold_record"],p,a)
                details[name][role]=obs
                record[role]=label
                timing.extend(dict(**info,arm=a,point=int(stamp),end=k["cause"],paid=k["paid"],
                      **{c:w[c] for c in ("n","raw_wins","reach","mechanisms")}) for stamp,w in k["windows"].items())
            else:
                k=reg["arms"][role]
                obs=observe(ks[0]["ref"],p,role) if ks else None
                details[name][role]=obs
                action=spec["actions"][name][role]
                cold=details[name][role+"0"]
                assert action["choice"]==cold["choice"]["action"]
                record[role]={**label,"Q":qvector(p["public"],action),
                              "P":pvector(cold["post"],action["remaining"],cold["phase"])}
                v.update(role=action["role"],visible=action["content"],price=action["price"],
                        route=action["remaining"],finish=k["cause"],cost=k["paid"],unspent=max(0,168-k["paid"]),
                        panel=name in held)
                if name in held:
                    ident16=read_ref(screen["plan"])["mapping"][name][role]
                    ident48=read_ref(final["plan"])["mapping"][name][role]
                    assert ks==ident16==ident48
                    for key,block in [("16",screen),("48",final)]:
                        val=metric(ident,block["scores"])
                        v.update({op+"_"+key:u for op,u in val.items()})
                    v["stable"]=int(bool(ks) and stable(screen["scores"][ident]["metrics"],final["scores"][ident]["metrics"]))
                record[role].update(stable=v.get("stable"),held_z=v.get("z12_48"),held_p=v.get("p12_48"))
            if obs:
                tline=obs["timeline"]
                v.update(landed=obs["before"],handoff=obs["after"],delta=obs["ultimate"],elites=obs["elites"],
                     elite_names=[f["enc"] for f in obs["fights"] if f["room"]=="Elite"],
                     rest_actions=sum(z["kind"] in ("rest","smith") for z in tline),
                     final_relics=obs["ultimate"].get("relics"),last_fight=obs["fights"][-1] if obs["fights"] else None,
                     status=obs["status"])
            if role!="old":
                v.update(action=p["menu"][p["actions"][role[0]]])
            visits.append(v)
        records.append(record)
        print(name,record["X"]["z12"],record["Y"]["z12"],flush=True)
    return records,visits,timing,details


def report():
    records,visits,timing,details=read_inputs()
    assert len(records)==48
    table("growth/roles",visits)
    table("growth/budget",timing)
    small("growth/changes.json.gz",details)
    contrasts=[]
    summary=[]
    for a,b in [("X0","old"),("Y0","old"),("X","X0"),("Y","Y0"),("Y0","X0"),("Y","X"),("X","old"),("Y","old")]:
        for row in records:
            contrasts.append(dict(seed=row["seed"],name=row["name"],group=row["group"],tier=row["tier"],pair=a+"-"+b,
                 **{k:row[a][k]-row[b][k] for k in VAL},both=int(row[a]["reach"] and row[b]["reach"])))
    for key in sorted({v["pair"] for v in contrasts}):
        group=[t for t in contrasts if t["pair"]==key]
        summary.extend(trend(group,VAL,pair=key,subset="all",n=len(group)))
        reached=[t for t in group if t["both"]]
        summary.extend(trend(reached,VAL,pair=key,subset="reached",n=len(reached)))
        for kind in ("card","route","camp","shop"):
            values=[t for t in group if t["group"]==kind]
            summary.extend(trend(values,VAL,pair=key,subset=kind,n=len(values)))
    table("growth/paired",contrasts)
    table("growth/effects",summary)
    estim=shadow(records)
    qstats=[]
    readings=[]
    for t in records:
        item=estim[t["name"]]
        pick=item["q_pick"]
        x,y=t["X"],t["Y"]
        row=dict(seed=t["seed"],name=t["name"],group=t["group"],**item,
                 actual=y["z12"]-x["z12"],changed=pick=="Y",altered_random=pick!=item["random"],
                 p_mae=avg([abs(item["x_p"]-x["z12"]),abs(item["y_p"]-y["z12"])]),
                 p_order=(item["y_p"]-item["x_p"])*(y["z12"]-x["z12"])>0 if x["z12"]!=y["z12"] else None,
                 q_order=item["q_diff"]*(y["z12"]-x["z12"])>0 if x["z12"]!=y["z12"] else None)
        for field in VAL+("held_z","held_p","stable"):
            if x[field] is None:
                continue
            row[field+"_vs_X"]=t[pick][field]-x[field]
            row[field+"_vs_random"]=t[pick][field]-t[item["random"]][field]
            row[field+"_vs_uniform"]=t[pick][field]-.5*(x[field]+y[field])
        readings.append(row)
    cols=list(dict.fromkeys(k for t in readings for k in t if "_vs_" in k))
    qstats.extend(trend(readings,cols+["q_order","p_order","p_mae","changed"]))
    table("growth/shadow",readings)
    table("growth/shadow_effects",qstats)
    print("node counts",Counter(t["group"] for t in records),Counter(t["finish"] for t in visits if t["arm"] in "XY"))
    print("Q",sum(t["changed"] for t in readings),explain(readings,"z12_vs_X"))


if __name__=="__main__":
    report()
