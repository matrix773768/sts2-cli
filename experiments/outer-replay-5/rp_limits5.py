"""Read-only diagnostics of unpaid labels, charged overrun, recovery and the pre-action shop quotes."""
from rp_tables5 import *
from rp_proof5 import tracked
from rp_check4 import accounted
from rp_points5 import POINTS
from rp_context5 import RULE


def review():
    gate(200000000,False)
    tags=sorted(read(JOB/"growth/all.json.gz")["studies"])+["supplement"]
    logs=[]
    issues=[]
    for tag in tags:
        gate(200000000,False)
        for source in read(JOB/"study"/tag/"done.json")["files"]:
            a=tracked(source)
            meta=dict(section="fresh" if tag=="supplement" else "growth",group=tag,seed=a["seed"],arm=a["method"])
            rows=[tracked(t) for t in a["receipts"]]
            charged=[t for t in rows if t["inside"]]
            unknown=[]
            for i,r in enumerate(rows):
                assert i==r["index"] and r["inside"]==(r["cpu"]<=a["cap"])
                if r["status"] not in ("Death","Victory"):
                    obs=tracked(r["file"])
                    assert obs["status"]==r["status"]
                    if obs["verified"]:
                        accounted(obs["search"],obs)
                    issues.append(dict(**meta,index=i,inside=r["inside"],status=r["status"],verified_prefix=obs["verified"],
                                 floor=r.get("floor"),depth=r.get("prefix"),fights=r.get("fights"),cpu=r["increment"],
                                 evidence=r["file"]["sha256"],receipt=a["receipts"][i]["sha256"]))
                    unknown.append(r)
            logs.append(dict(**meta,source=source["sha256"],attempts=len(rows),within=len(charged),
                 reached=sum(bool(t.get("marks")) and t["status"] in ("Death","Victory") for t in charged),
                 late=sum(len(t.get("marks") or [])>1 and t["status"] in ("Death","Victory") for t in charged),
                 eligible_wins=sum(t["status"]=="Victory" for t in charged),spent=a["spent"],cap=a["cap"],
                 reason=a["reason"],censored=len(rows)-len(charged),censored_cpu=sum(t["increment"] for t in rows if not t["inside"]),
                 overrun=max(0,a["spent"]-a["cap"]),unresolved=len(unknown),paid_unknown=sum(t["inside"] for t in unknown),
                 unknown_s=sum(t["increment"] for t in unknown),prior=a["prior"],recovered_charge=a["recovered_charge"]))
    table("cost/attempts",logs)
    table("cost/technical",issues)
    print("technical",Counter((t["section"],t["seed"],t["status"],t["inside"]) for t in issues),flush=True)
    print("attempts",[(g,sum(t["attempts"] for t in logs if t["section"]==g),
               round(sum(t["unknown_s"] for t in logs if t["section"]==g),3)) for g in ("growth","fresh")])
    post=read(RESULTS/"growth/changes.json.gz")
    actions=read(RULE)["actions"]
    shops=[]
    for p in read(POINTS)["points"]:
        if p["group"]!="shop":
            continue
        for arm in ("X","Y"):
            a=actions[p["name"]][arm]
            b=post[p["name"]][arm+"0"]
            assert a["choice"]==b["choice"]["action"]
            paid=p["public"]["gold"]-b["post"]["gold"]
            shops.append(dict(name=p["name"],seed=p["seed"],arm=arm,choice=a["choice"],quote=a["price"],
                     net_spend=paid,mismatch=a["price"]!=paid,
                     member=any(t[0]=="MembershipCard" for t in p["public"]["relics"])))
    table("growth/shop_quotes",shops)
    print("different",[(r["name"],r["choice"],r["quote"],r["net_spend"]) for r in shops if r["mismatch"]])


if __name__=="__main__":
    import gc
    gc.disable()
    review()
