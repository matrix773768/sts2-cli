"""Separate failure to nominate the cold continuation from loss at the four-key screen."""
from rp_tables5 import *
from rp_points5 import BRANCH
from rp_compare5 import read_csv


def run():
    gate(70000000,False)
    memo=read(BRANCH/"roster.json.gz")["groups"]
    choices=read(BRANCH/"discover/complete.json.gz")
    refresh=read(BRANCH/"refresh/complete.json.gz")["scores"]
    backup={(t["name"],t["arm"]):t for t in read_csv("controls")}
    rows=[]
    for name,q in sorted(memo.items()):
        for a,r in sorted(q["arms"].items()):
            k=choices["winners"][name][a]
            keys=[t["key"] for t in r["nominated"]]
            x=r["cold"]["key"] if r["cold"] else None
            assert (not k and not keys) or k in keys
            if not x:
                status="unreached"
            elif x==k:
                status="retained"
            elif x in keys:
                status="screened_out"
            else:
                status="not_nominated"
            info=dict(seed=q["seed"],name=name,arm=a,cold=x,selected=k,case=status,slate=keys)
            for col in ("first","wins","z12"):
                old=choices["scores"][x]["metrics"][col] if x and x in keys else None
                new=choices["scores"][k]["metrics"][col] if k else None
                u=refresh[x]["metrics"][col] if x else 0.
                v=refresh[k]["metrics"][col] if k else 0.
                info.update({col+"_cold4":old,col+"_chosen4":new,col+"_cold24":u,col+"_chosen24":v,
                          col+"_delta24":v-u})
                if (name,a) in backup:
                    c,d=[float(backup[name,b][col+"_48"]) for b in (a+"0",a)]
                    info.update({col+"_cold48":c,col+"_chosen48":d,col+"_delta48":d-c})
            rows.append(info)
    table("growth/retention",rows)
    stats=[]
    for a in "XY":
        for stage in ("retained","screened_out","not_nominated","unreached"):
            group=[t for t in rows if t["arm"]==a and t["case"]==stage]
            if not group:
                continue
            stats.extend(trend(group,["z12_delta24","z12_delta48"],arm=a,case=stage,n=len(group)))
            print(a,stage,len(group),[(d,sum(t.get(d,0)>0 for t in group),
                 sum(t.get(d,0)<0 for t in group)) for d in ("z12_delta24","z12_delta48")])
    table("growth/retention_summary",stats)


if __name__=="__main__":
    run()
