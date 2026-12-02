"""Pure public scale estimate. Selection uses only disjoint 9D.1 learning roots."""
from collections import Counter,defaultdict
from joint import *
RULES={"narrow":(.70,.65),"center":(1.,1.),"wide":(1.35,1.4)}
def scale(board,draw):
    weighted=[(c,1.) for c in board["hand"]]
    if draw:
        rem=min(draw,max(0,10-len(weighted)))
        for card in board["top"][:rem]:weighted.append((card,1.))
        rem-=min(rem,len(board["top"]))
        bag=board["bag"];n=sum(k for _,k in bag)
        if n:weighted.extend((c,min(1.,rem/n)*k) for c,k in bag)
        rem=max(0,rem-n)
        weighted.extend((c,1.) for c in board["bottom"][:rem]);rem=max(0,rem-len(board["bottom"]))
        if rem and board["discard"]:weighted.extend((c,min(1.,rem/len(board["discard"]))) for c in board["discard"])
    strength=dict(board["powers"]).get("Strength",0);attack=cost=0.
    for c,w in weighted:
        if c["card_type"]=="Attack":
            attack+=w*max(0,c["damage"]+strength)
            cost+=w*max(.5,c["cost"])
    energy=board["energy"];gross=attack*min(1.,max(0,energy)/max(1.,cost))
    living=[e for e in board["enemies"] if e["hp"]>0]
    hp=sum(e["hp"] for e in living)
    pressure=sum(max(0,e["attack"][0])*max(0,e["attack"][1]) for e in living if e["attack"])
    block=min((e["block"] for e in living),default=0)
    return dict(attack=max(4.,gross-block),pressure=max(3.,pressure-board["block"]),enemy_hp=hp,player_hp=board["hp"],
                extra_bars=any(e["hp"]<e["max_hp"] for e in living))

def grid(scale_,name):
    at,loss=RULES[name];a=scale_["attack"]*at;l=scale_["pressure"]*loss
    aa=[max(0,min(scale_["enemy_hp"],round(a*q))) for q in (.35,.8,1.25)]
    ll=[min(max(0,scale_["player_hp"]-1),round(l*q)) for q in (0,.4,1.)]
    return [[v,b] for b in ll for v in aa]

def draw_count(s):return s["job"]["restore_c"]["state"]["draw"] if s["kind"]=="C" else 0

def prepare():
    by=defaultdict(list)
    for path in sorted((OLD/"shards/learning").glob("*.gz")):
        for g in gz(path)["groups"]:
            s=g["spec"]; assert s["part"]=="learning";r=g["attempts"][0]
            b=g["pool"]["boards"][r["start"]]
            s["public"]=b
            outcomes=[(q["alive"],q["effects"]["damage"],q["effects"]["player_hit_loss"]) for q in g["attempts"]]
            by[s["source"],s["kind"]].append((s,outcomes,str(path.relative_to(OLD))))
    dev=[];cal=[];scores=Counter()
    for (source,kind),xs in sorted(by.items()):
        xs.sort(key=lambda v:stable("9d2a-select",v[0]["world"]))
        n=24 if kind=="B" else 72
        for s,ys,_ in xs[:n]:
            z=scale(s["public"],draw_count(s));cal.append(s["world"])
            for name in RULES:
                vals=[]
                for a,l in grid(z,name):
                    p=sum(live and damage>=a and loss<=l for live,damage,loss in ys)/len(ys)
                    vals.append(4*p*(1-p))
                scores[name]+=sum(vals)/9
        for s,_,path in xs[n:n+(16 if kind=="B" else 48)]:
            s["prior_shard"]=path;dev.append(s)
    rule=max(scores,key=scores.get);dev.sort(key=lambda s:stable("2a-order",s["world"]))
    assert len(dev)==128 and len(cal)==192 and not set(cal)&{s["world"] for s in dev}
    zipout(OUT/"dev.json.gz",dev)
    save(RESULT/"grid-lock.json",dict(rule=rule,scales=RULES,calibration_worlds=cal,
        mean_discrimination={k:v/len(cal) for k,v in scores.items()},dev_worlds=[s["world"] for s in dev],
        formula="See goals2.py; maximize mean 4*p*(1-p) of observed learning witnesses; no confirmation outcomes",
        source_sha256=assets.sha(Path(__file__)),confirmation=TARGET,confirm_seed_start=START,
        arms={"A":"Latest greedy","B":"Latest sample","C":"fixed greedy","D":"fixed sample","E":"adaptive greedy","F":"adaptive sample","G":"9D.0 neutral residual sample; fixed targets, constant [0,0] input"},
        rng="Same 9D.1 seed_for(source, world, rep) for B/D/F/G. Frozen native game world. T=1.5.",
        primary="A..F combined alive frontier separately for C/win. G benchmark projected onto this frontier; ABC and ABCDEFG also computed.",
        mixture="Six ordinary + three guided slots or three ordinary + six guided, D or F. Offsets Latin grid diagonals by world hash. Choose most novel A-F frontier cells on development; ties by routes then fixed order.",
        freeze="2b569c12c04d9c008094aad38ec2097d9a56f465"))
if __name__=="__main__":prepare()
