"""Independent equal-dose capacity-by-data factorial on new natural entrances."""
from argparse import ArgumentParser
from collections import Counter
from time import time

from e_paths import ARMS,CONFIRM,OUT,RAW,cutoff,read,save,seal,sha,verify_asset
from e_evaluate import bind
from native_eval import checkpoint,evaluate,frozen_assets,key
from confirmation import holm,matched_native,world_ci
import source_worlds as sources
from optimize import settings

CONTRASTS=(("B40","A40"),("B256","A256"),("A256","A40"),("B256","B40"))


def roots(role, size, lanes):
    file=OUT/f"confirmation-{role}-panel.json"
    if file.is_file():
        result=read(file)
        assert len(result["entries"])==size
        return result["entries"]
    sources.OUT,sources.RAW,sources.SPECS=OUT,RAW,CONFIRM
    exe=verify_asset(frozen_assets()["independent"])
    rows,pins,c= [],[],Counter()
    for i in range(CONFIRM[role][1]//sources.WAVE):
        if time()+180>=cutoff("eval_stop"):
            return None
        sample=sources.wave(role,i,lanes,exe)
        rows.extend(sample["entries"])
        pins.extend(sample["sources"])
        c.update(sample["rooms"])
        if role=="natural" and len(rows)>=size or role=="hard" and all(c[r]>=size//2 for r in ("Elite","Boss")):
            break
    if role=="natural":
        selected=sorted(rows,key=lambda e:sources.rank("CAP1E",role,key(e)))[:size]
    else:
        by_room=[sorted([e for e in rows if e["job"]["room"]==r],
                        key=lambda e:sources.rank("CAP1E",role,r,key(e)))[:size//2] for r in ("Elite","Boss")]
        selected=[e for pair in zip(*by_room,strict=True) for e in pair]
    assert len(selected)==size and len({key(e) for e in selected})==size
    seal(file,dict(role=role,locked=sha(OUT/"confirmation-lock.json"),pool=dict(c),sources=pins,entries=selected))
    return selected


def ordered_raw(note):
    return {(r["seed"],r["offset"]):r for r in read(verify_asset(note["raw"])) if r["verified"]}


def interaction(notes,hard):
    a,b,c,d=(ordered_raw(notes[k]) for k in ("A40","A256","B40","B256"))
    keys=sorted(a.keys()&b.keys()&c.keys()&d.keys())
    rows=[(a[k],b[k],c[k],d[k]) for k in keys]
    for group in rows:
        assert len({(x["seed"],x["offset"],x["entry"],x["room"]) for x in group})==1
    result={}
    domains={"Hard":rows} if hard else {"Natural":rows,"Ordinary":[x for x in rows if x[0]["room"] not in ("Elite","Boss")]}
    for label,part in domains.items():
        for metric in ("hp","win","potions"):
            by_model=[(x[0]["seed"],x[0]["room"] if label=="Hard" else "",
                       (float(x[3][metric])-float(x[2][metric]))-(float(x[1][metric])-float(x[0][metric]))) for x in part]
            result.setdefault(label,{})[metric]=world_ci(by_model)
    return dict(metrics=result,missing=notes["A40"]["attempted"]-len(rows))


def choose_size(chosen):
    t=OUT/"confirmation-quota.json"
    if t.is_file():
        return read(t)["hard"]
    throughput=[]
    for arm,x in chosen["points"].items():
        path=OUT/"development-battle"/"screen"/f'{x["step"]:06}'/f"{arm}.json"
        if path.is_file():
            throughput.append(read(path)["entries"]["Hard"]["proof"]["battles_s"])
    conservative=min(throughput) if throughput else 4.
    estimate=2560*5/conservative*1.25+45*60
    size=2048 if time()+estimate<cutoff("eval_stop") else 1024
    seal(t,dict(hard=size,natural=512,basis="conservative development throughput, plus 45 minutes reserve",
                rate=conservative,estimate_s=estimate))
    return size


def main(lanes):
    settings()
    bind()
    selected=OUT/"selection.json"
    choose=read(selected)
    assert read(OUT/"development-end.json")["selected"]==sha(selected)
    shared=choose["shared"]
    models={a:checkpoint(a,shared) for a in ARMS}
    models["J_B_2048"]=frozen_assets()["J_B_2048"]
    size=choose_size(choose)
    seal(OUT/"confirmation-lock.json",dict(common=shared,weights=models,
        chosen_Hard_points=sha(selected),route_model=choose["route_candidate"],quota=sha(OUT/"confirmation-quota.json"),
        comparisons=[list(x) for x in CONTRASTS]+["interaction: (B256-B40)-(A256-A40)"],
        basis="all four compared at the common dose; room weights equal on Hard; Holm five Hard hypotheses"))
    complete={}
    for role,n in (("hard",size),("natural",512)):
        panel=roots(role,n,lanes)
        if panel is None:
            return
        notes={}
        for arm,pin in models.items():
            done=evaluate("independent",role,panel,arm,pin,lanes)
            if done is None:
                return
            notes[arm]=done
        h=role=="hard"
        pairs={f"{a}-{b}":matched_native(notes[a],notes[b],hard=h) for a,b in CONTRASTS}
        extra=interaction(notes,h)
        if h:
            family={k:v["Hard"]["HP"] for k,v in pairs.items()}
            family["interaction"]=extra["metrics"]["Hard"]["hp"]
            holm(family)
        complete[role]=dict(common=shared,pairs=pairs,interaction=extra,proof=notes,
                            vs_JB={a:matched_native(notes[a],notes["J_B_2048"],hard=h) for a in ARMS})
        save(OUT/"independent-confirmation.json",complete)
    save(OUT/"confirmation-end.json",dict(common=shared,complete=True,hard=size,natural=512))
    print("CAPACITY-1E independent factorial complete",size,512,flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--lanes",type=int,default=4)
    main(cli.parse_args().lanes)
