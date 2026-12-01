"""Select by observable root attributes and fixed hash; never rank by realized continuation."""
from run import *
from collections import defaultdict,Counter
from statistics import mean
def rank(key):return hashlib.sha256(("rep4c/"+str(key)).encode()).hexdigest()
def options(d,probs,cat):
    menu=d["menu"]; phys=d["phys"]
    def choose(ids):return max(ids,key=lambda i:probs[i],default=None)
    if cat=="gold":
        indexes=[i for i,s in d["rewards"] if s.startswith("Gold/")]
        if not indexes or len(d["rewards"])!=1:return
        labels=[f"{op} {{ idx: {indexes[0]} }}" for op in ("TakeReward","SkipReward")]
        if not all(l in menu for l in labels):return
        pair=[menu.index(l) for l in labels]
    elif cat=="rest":
        i=d["rest"].index("Rest")
        k=next(k for k,s in enumerate(d["rest"]) if "Smith" in s and "true" in s)
        if any(f"RestOption {{ idx: {j} }}" not in menu for j in (k,i)):return
        pair=[menu.index(f"RestOption {{ idx: {j} }}") for j in (k,i)]
    elif cat=="card":
        pair=[choose([i for i,s in enumerate(menu) if s.startswith("PickCardReward { idx: Some(")]),menu.index("PickCardReward { idx: None }")]
    elif cat=="shop":
        pair=[choose([i for i,s in enumerate(menu) if s.startswith("ShopBuy")]),menu.index("LeaveShop")]
    else:
        pair=[choose([i for i,b in enumerate(d["blood"]) if b]),choose([i for i,b in enumerate(d["blood"]) if not b and not menu[i].startswith("DiscardPotion")])]
    if any(i is None for i in pair):return
    return [phys[i] for i in pair],[menu[i] for i in pair]
def collect():
    fights=defaultdict(list);observed=defaultdict(list);pool=defaultdict(list);manual=[]
    for group in ("homogeneous","greedy"):
        for r in rows(group):
            if r["sample"]:continue
            seed=r["seed"];arm=r["arm"]
            if group=="homogeneous" and (arm!="BB" or seed not in (84700000,84700012)):continue
            tape=[t[0] for t in r["trace"]]
            if group=="greedy":
                observed[arm].append(r["floor"])
                if arm in ("BB","FF"):
                    for t,act,enc,tier,boss,hp,_,_,_ in r["fights"]:
                        key=(act,tier,enc,boss)
                        fights[key].append(dict(seed=seed,origin=arm,prefix=tape[:t],act=act,enc=enc,tier=tier,boss=boss,hp=hp))
            if arm!="BB":continue
            for d in r["diag"]:
                t=d["t"]
                for cat in d["tags"]:
                    pair=options(d,r["trace"][t][2],cat)
                    if not pair:continue
                    ids,labels=pair
                    root=dict(seed=seed,prefix=tape[:t],category=cat,t=t,floor=d["floor"],act=d["act"],
                         hp=d["hp"],max_hp=d["max"],gold=d["gold"],ids=ids,labels=labels,menu=d["menu"],physical=d["phys"],
                         behavior=r["trace"][t][2],critic=r["trace"][t][3],chosen=d["chosen"],source=group)
                    if group=="homogeneous":
                        if (seed,t+1,cat) in {(84700000,75,"rest"),(84700000,71,"rest"),(84700012,60,"gold"),(84700012,174,"gold"),(84700012,39,"blood"),(84700000,26,"shop"),(84700000,17,"card")}:
                            manual.append(root)
                    else:pool[cat].append(root)
    reference=max(("BB","BF","FB","FF"),key=lambda k:mean(observed[k]))
    assert reference=="FF"
    roots=[]
    for cat,goal in [("gold",24),("rest",24),("card",24),("blood",8),("shop",8)]:
        picked=[r for r in manual if r["category"]==cat]
        seen={r["seed"] for r in picked}
        candidates=sorted(pool[cat],key=lambda r:rank((r["seed"],r["t"],cat)))
        # Balance full, near-full (1..5 missing), and more damaged campsites where available.
        def band(r):return min(2,0 if r["max_hp"]==r["hp"] else 1 if r["max_hp"]-r["hp"]<=5 else 2)
        while len(picked)<goal:
            counts=Counter(band(r) for r in picked)
            eligible=[r for r in candidates if r["seed"] not in seen]
            if not eligible:break
            r=min(eligible,key=lambda r:counts[band(r)]) if cat=="rest" else eligible[0]
            seen.add(r["seed"]);picked.append(r)
        for r in picked:r["id"]=len(roots);roots.append(r)
    combat=[]
    for key,items in sorted(fights.items()):
        seen=set()
        for r in sorted(items,key=lambda r:rank((r["seed"],r["origin"],len(r["prefix"])))):
            if r["seed"] in seen:continue
            seen.add(r["seed"]);r.update(id=len(combat),population=len(items));combat.append(r)
            if len(seen)==10:break
    save(HERE/"roots.json",dict(continuation=reference,greedy_selection={k:mean(v) for k,v in observed.items()},actions=roots,combat=combat))
    return reference,roots,combat
if __name__=="__main__":
    ref,roots,fights=collect()
    stage("common-combat",[job(r["seed"],arm,prefix=r["prefix"],fight=True,root_id=r["id"],audit=True,compact=True) for r in fights for arm in ("BB","FF")])
    jobs=[]
    for r in roots:
        for rep in range(16):
            for arm in ("BB",ref,"CC"):
                for action in r["ids"]:
                    jobs.append(dict(seed=r["seed"],arm=arm,prefix=r["prefix"],sample=True,rng=731000000+r["id"]*100+rep,
                        forced=action,root_id=r["id"],rep=rep,compact=True,audit=rep==0))
    stage("continuations",jobs)
