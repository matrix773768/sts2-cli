"""Trace the actual expansion of the shop branch using only archived inventory deltas."""
from collections import Counter
from rp_features3 import digest


def project(d,w):
    purchases=[]
    events=[]
    fights=[]
    for v in w["settled"]:
        if 33<=v["floor"]<=46:
            fights.append({k:v[k] for k in ("floor","enc","room","entry","hp","win")})
    for row,next_row in zip(w["rows"],w["rows"][1:]):
        x,y=row["ov_pre"],next_row["ov_pre"]
        if not 33<=x["floor"] or row["step"]>=d["cut"]:
            continue
        added=sorted({r[0] for r in y["relics"]}-{r[0] for r in x["relics"]})
        coins=y["gold"]-x["gold"]
        def cards(state):
            return Counter(digest(c) for c in state["deck"])
        def names(state):
            return Counter(c["kind"] for c in state["deck"])
        if coins<0 or added or x["potions"]!=y["potions"] or cards(x)!=cards(y):
            v=dict(floor=x["floor"],step=row["step"],action=row["menu"][row["action"]],gold=coins,
                  relics=added,before=x["potions"],after=y["potions"],acquired=list((names(y)-names(x)).elements()),
                  lost=list((names(x)-names(y)).elements()))
            events.append(v)
            if x["floor"]==33 and coins<0:
                purchases.append(v)
    return dict(original=d["file"],entrance=d["entrance"],fights=fights,purchases=purchases,events=events)


def extract():
    from domain3 import HERE,read
    from rp_audit3 import load
    from rp_publish3 import write
    src=read(HERE/"results/neighbors/owners/H-1813772708.json.gz")
    parent,child=[src["rows"][i] for i in [73,88]]
    cut=child["prefix"]
    assert child["origin"]==73 and child["back"]==[3,33,"shop"] and cut==370
    x,y=[load(v["file"])["world"] for v in [parent,child]]
    assert x["tape"][:cut]==y["tape"][:cut] and x["tape"][cut]!=y["tape"][cut]
    records=[project(parent,x),project(child,y)]
    assert [q["purchases"][0]["acquired"] for q in records]==[["Cinder"],["Cinder"]]
    assert records[0]["purchases"][1]["after"]==["SkillPotion"]
    assert records[1]["purchases"][1]["acquired"]==["ShrugItOff"]
    assert [[f["floor"] for f in case["fights"] if f["room"]=="Elite"] for case in records]==[[],[37,42]]
    write("learning/shop-branch.json",dict(cut=cut,parent=records[0],child=records[1]))


if __name__=="__main__":
    extract()
