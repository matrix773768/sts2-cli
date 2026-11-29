"""Validate frozen splits and Rust receipts, with a deterministic kernel replay."""
from collections import Counter,defaultdict
import subprocess
import time
import numpy as np
from data import E,BUILD,EXE,W,MP,ENCS,HERE,read,save,sha,json,gzip,seed
from fit import TOKEN_INDEX,encode
from score import score

def deck(spec):
    return tuple(sorted((c["id"],c["upgrade"]) for c in spec["deck"]))

def near_audit(train,others):
    # Independent of upgrades: reject families separated only by upgrading a card.
    keys={tuple(k for k,u in deck(r["spec"])) for r in train}
    one_removed={k[:i]+k[i+1:] for k in keys for i in range(len(k))}
    out={}
    for split,rs in others.items():
        exact=near=0
        for r in rs:
            k=tuple(x for x,u in deck(r["spec"]))
            edits={k[:i]+k[i+1:] for i in range(len(k))}
            exact+=k in keys
            near+=bool(k in one_removed or edits&keys or edits&one_removed)
        out[split]=dict(exact_ignoring_upgrades=exact,one_insert_delete_replace_or_closer=near)
    return out

def main():
    start=time.perf_counter();prot=read(E/"freeze.json");assert sha(EXE)==prot["exe"]
    roots={s:read(E/(s+"-roots.gz")) for s in ("train","dev","confirm","ood")}
    for a,b in [("train","dev"),("dev","confirm"),("train","confirm")]:
        assert not ({r["family"] for r in roots[a]}&{r["family"] for r in roots[b]})
    hist={deck(x["spec"]) for tag in ("6a","6b2") for x in read(HERE.parent/("m1-core"+tag)/"evidence/confirm.gz")}
    assert not hist&{deck(r["spec"]) for r in roots["train"]}
    assert not {r["spec"]["encounter"] for r in roots["ood"]}&{r["spec"]["encounter"] for r in roots["train"]}
    seen=set();info={};cases=[];expected=[]
    for tag in ("broad","mixed","repeated","dev","confirm","ood"):
        rs=roots.get(tag,roots["train"]);cost=read(E/(tag+"-cost.json"));hands=defaultdict(set);counts=Counter()
        actual=Counter();losses=[];steps=0;endstats=Counter()
        with gzip.open(E/(tag+".jsonl.gz"),"rt") as f:
            for line in f:
                r=json.loads(line);i=r["root"];s=rs[i]["spec"];j=counts[i]
                assert r["seed"]==seed(tag,i,j) and r["seed"] not in seen
                counts[i]+=1;seen.add(r["seed"]);actual[r["status"]]+=1;steps+=r.get("steps",0)
                if r["terminal"]:
                    assert r["status"] in ("Victory","Defeat") and r["end"] is not None
                    assert r["opening"]==s["hp"] and r["opening_max"]==s["max_hp"]
                    assert not MP.intersection(k for k,u in deck(s))
                    for k in ("end_gold","end_potions","end_relics","scaled_stat_delta","end_max"):assert k in r
                    endstats["gold_changed"]+=r["end_gold"]!=99
                    endstats["max_hp_changed"]+=r["end_max"]!=s["max_hp"]
                    endstats["potion_changed"]+=bool(r["end_potions"])
                    if r["status"]=="Victory":losses.append(s["hp"]-r["end"])
                    hands[i].add(r["hand_hash"])
                    if i==0 and j==0:
                        cases.append(dict(spec=s|dict(seed=r["seed"]),family=str(i)));expected.append(r)
                else:assert r["status"] not in ("Victory","Defeat")
        assert steps==cost["steps"] and actual==cost["status"]
        assert len(counts)==cost["roots"] and set(counts.values())=={cost["reps"]}
        assert min(losses)>=-96 and max(losses)<=95
        info[tag]=dict(status=actual,loss_range=[min(losses),max(losses)],negative=sum(x<0 for x in losses),
                      unique_hands_min=min(map(len,hands.values())),resources=endstats,steps=steps)
    path=BUILD/"verify.json";path.write_text(json.dumps(cases))
    for x,r in zip(subprocess.check_output([EXE,W,path,"0","0","off"]).splitlines(),expected,strict=True):
        out=json.loads(x)
        for k in ("status","end","steps","end_gold","end_potions","scaled_stat_delta"):assert out[k]==r[k]
    # Scoring unit witnesses: a sure death and a sure 4-HP win.
    h=np.zeros((2,193),int);h[0,0]=20;h[1,101]=20
    m=score(h/20,h)
    assert m["w1"][1]==0 and np.isnan(m["w1"][0]) and m["crps"][1]==0 and max(m["nll"])==0
    for name in ("train","dev","confirm","ood"):
        d,c=encode(roots[name]);assert np.allclose(d.sum(1).numpy(),1) and np.isfinite(c.numpy()).all()
    save("audit.json",dict(seconds=time.perf_counter()-start,near=near_audit(roots["train"],{k:v for k,v in roots.items() if k!="train"}),
         historical_train_deck_intersection=0,replays=len(expected),unique_seeds=len(seen),arms=info))
if __name__=="__main__":main()
