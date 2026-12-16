"""Two disjoint sets of forward-only sibling interventions. No model used to sample X or Y."""
from domain5 import *
from rp_pool5 import put5,owners,CONTROL
from rp_design5 import DESIGN,spec
from rp_batch5 import origin
from rp_features3 import public
from rp_history5 import extract
from native22 import Proof
from collections import Counter,defaultdict

POINTS=DESIGN/"points.json.gz"
BRANCH=JOB/"growth"
TYPES=("route","shop","camp","card")
SCHEDULE=("late","ordinary","regress")
def tier(t):
    if len(t["marks"])==2 and t["marks"][1]["z"]<.5:
        return "late"
    return "regress" if (t.get("lineage") or {}).get("regress") else "ordinary"


def family(q):
    k=q["ov"]["kind"]
    return "camp" if k in ("rest","smith") else k


def options(w,t):
    return [q for q in w["rows"] if q["step"]<t["cut"] and q["ov_pre"]["act"]==3 and
            family(q) in TYPES and len(q["ov"]["candidates"])>=2 and
            q["action"] in {c["id"] for c in q["ov"]["candidates"]}]


def anchor(d,j,desire,group,prior,proof):
    seed=d["meta"]["seed"]
    pool=defaultdict(list)
    for t in d["rows"]:
        if prior and t["mechanism"]==prior["parent"]["mechanism"] and d["meta"]["mechanisms"]>1:
            continue
        pool[t["mechanism"]].append(t)
    candidates=[t for vs in pool.values() for t in vs]
    group_pool=[t for t in candidates if tier(t)==group] or candidates
    by=defaultdict(list)
    for t in group_pool:
        by[t["mechanism"]].append(t)
    order=sorted(by,key=lambda k:sig(["point5/ancestor",j,k]))
    checked=[]
    fallback=None
    for mech in order[:6]:
        t=min(by[mech],key=lambda x:sig(["point5/variant",j,x["key"]]))
        v=origin(spec(t))
        w=v["world"]
        menu=[q for q in options(w,t) if not prior or
              (w["tape"][:q["step"]]!=prior["prefix"] and q["step"]!=prior["step"])]
        sub=[q for q in menu if family(q)==desire]
        checked.append([t["key"],len(by[mech]),len(menu),len(sub)])
        if not fallback and menu:
            fallback=(t,v,menu)
        if sub:
            break
    if not sub:
        assert fallback is not None
        t,v,menu=fallback
        sub=menu
    w=v["world"]
    # Choose a menu before looking at any continuation. Use the first act-3
    # opportunity band in odd waves and a later band in even waves.
    band=[q for q in sub if (q["ov_pre"]["floor"]>=38)==(j>=25)]
    use=band or sub
    q=min(use,key=lambda a:sig(["point5/node",j,a["step"]]))
    s=q["step"]
    x=q["action"]
    alt=[c["id"] for c in q["ov"]["candidates"] if c["id"]!=x and c["id"]!=q["mask"]]
    y=min(alt,key=lambda i:sig(["point5/alternative",j,s,i]))
    assert w["tape"][s]==x and x!=y
    st=q["ov_pre"]
    trace=extract(proof,v)
    maps=[e for e in trace["rp5_map"] if e["act"]==3 and e["step"]<=s and e["map"]]
    assert maps
    visible=maps[-1]
    assert visible["step"]<=s
    name=f"node-{j:02d}"
    key=sig([q["rp_rng"],st,q["offers"],q["menu"],q["mask"]])
    assert not prior or key!=prior["state"]
    return dict(name=name,seed=seed,case=False,parent=spec(t),selection=dict(target=desire,requested=group,actual=tier(t),
        census=len(candidates),group_entries=len(group_pool),mechanisms=len(by),checked=checked,priority=len(band)),
        p_node=1/len(use),p_alt=1/len(alt),floor=st["floor"],step=s,kind=q["ov"]["kind"],group=family(q),
        state=key,prefix=w["tape"][:s],actions=dict(X=x,Y=y),menu=q["menu"],base=q["ov"]["base"],
        public=public(st,w["rows"],s),visible=visible,old_marks=t["marks"],opportunities=len(q["ov"]["candidates"]))


def freeze():
    gate(500000000)
    assert not POINTS.exists()
    worlds=sorted(owners(),key=lambda d:sig(["point5/wave",d["meta"]["seed"]]))
    assert len(worlds)==25
    proof=Proof(open_pin(read(JOB/"stage5b/backend.json")["proof3"]),False)
    prior={}
    points=[]
    try:
        for j,d in enumerate(worlds+worlds[:23]):
            seed=d["meta"]["seed"]
            totals=Counter(p["group"] for p in points)
            tier_totals=Counter(p["selection"]["actual"] for p in points)
            remaining=[k for k in TYPES if k!=prior.get(seed,{}).get("group")]
            target=min(remaining,key=lambda k:(totals[k],sig(["point5/type",j,k])))
            roles={tier(t) for t in d["rows"]}
            g=min(roles,key=lambda k:(tier_totals[k],sig(["point5/status",j,k])))
            p=anchor(d,j,target,g,prior.get(seed),proof)
            print(j,seed,target,p["kind"],g,p["selection"]["actual"],p["floor"],len(p["visible"]["map"]),flush=True)
            points.append(p)
            prior[seed]=p
            gate(240000000)
    finally:
        proof.close()
    assert len({x["state"] for x in points})==48 and not CONTROL.intersection(prior)
    subset=[]
    for i in range(12):
        picked=Counter(p["group"] for p in subset)
        options=[p for p in points if p["seed"] not in {u["seed"] for u in subset}]
        subset.append(min(options,key=lambda p:(picked[p["group"]],sig(["point5/hold",p["name"]]))))
    params=dict(family="H",arms=["X","Y"],locks=[42,84,168],cap=168,waves=[25,23],eligibility="post-cut forward only",
        schedule="first 6 hashed mechanisms, first with requested menu; fallback first eligible; seeded draw from legal alternatives",
        folds=[["discover",3,4],["refresh",1,24],["screen",1,16],["confirm",1,48]],
        refresh="also ancestor, cold X/Y; no delivery if absent. Discover alone selects direction winner.",
        main="same-world, zero if unreached; missing conditional power; 1/16 then 5/48. No model advice",
        hold=[p["name"] for p in subset],shadow="ridge by world on landed P and pairwise public Q; compare historical and uniform",
        technical="preserve faults, no replacement or labels",identity="O96-SF8")
    print(put5(POINTS,dict(points=points,params=params,at=now().isoformat(),script=sha(HERE/"rp_points5.py"))))


if __name__=="__main__":
    freeze()
