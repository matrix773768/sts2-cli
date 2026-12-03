"""Whole-run single-action forks and same-menu rollback diagnostics, with physical tapes retained."""
from itertools import combinations
from cases import choose_cases, compact_board
from collect import *
from reading import action, snap, stage_move

def whole_forks():
    d=zipped(LOG/"donor-observed.json.gz")
    # Earliest policy divergence; first real elite; last act-1 camp; first boss; final boss.
    sites=[("first-greedy-divergence",3)]
    for label,fl in [("first-elite",7),("boss1",16),("boss4",46)]:
        sites.append((label,next(e["pos"] for e in d["entries"] if e["floor"]==fl)))
    sites.append(("last-act1-camp",next(x["i"] for x in d["detail"] if x["floor"]==15 and x["action"].startswith("RestOption"))))
    with worker("u4096",count=1) as w:
        witness=rows(w,[dict(CAP["job"],witness=True)])[0]
    assert witness["tape"]==d["tape"] and len(witness["detail"])==623
    prefix=[[v["key"],v["native"]] for v in witness["detail"]]
    result=[]
    for label,pos in sites:
        ref=d["detail"][pos];v=witness["detail"][pos]
        idx=sorted(range(len(v["physical"])),key=lambda j:-v["logits"][j])
        options=[a for a in dict.fromkeys([v["native"]]+[v["physical"][j][2] for j in idx])][:3]
        if len(options)<2:continue
        with worker("u4096",count=3) as w:
            jobs=[dict(CAP["job"],script=prefix[:pos]+[[v["key"],i]]) for i in options]
            outcomes=rows(w,jobs)
        group=[]
        for i,r in zip(options,outcomes):
            assert r["tape"][:pos]==d["tape"][:pos] and r["tape"][pos]==i and r["script_hits"]==pos+1 and not r["interventions"]
            if i==ref["native"]:assert r["tape"]==d["tape"] and r["status"]=="Victory"
            settle=next((s for s in r["settled"] if s["floor"]==ref["floor"]),None)
            next_fight=next((s for s in r["settled"] if s["floor"]>ref["floor"]),None)
            group.append(dict(physical=i,action=ref["menu"][i],readable=action(ref,ref["menu"][i]),original=i==ref["native"],
                  status=r["status"],floor=r["floor"],pass_bosses=r["pass"],steps=r["steps"],hash=r["actions_hash"],
                  same_floor_settlement=settle,next_fight=next_fight))
            save(LOG/"single-action-full"/f"{label}-{i}.json.gz",r)
        result.append(dict(site=label,step=pos+1,floor=ref["floor"],world=SEED,public_key=v["key"],pre=snap(ref),outcomes=group))
    pretty(OUT/"single-action-full.json",result)

def decision_sweep():
    report=[]
    for label,tag,row,fl in choose_cases():
        root=next(x for x in row["entries"] if x["floor"]==fl)
        root=dict(root,seed=row["seed"],prefix=row["tape"][:root["pos"]])
        job=fight(root)
        if label.startswith("donor"):obs=zipped(LOG/"donor-observed.json.gz")
        elif label.startswith("same"):obs=zipped(LOG/"same-observed/u4096/00.json.gz")
        else:obs=zipped(LOG/"dev-observed/u5313"/f"{row['seed']-WORLDS[0]:03}.json.gz")
        combat=[v for v in obs["detail"] if v["floor"]==fl and "board" in v]
        positions=list(range(min(len(combat),24)))
        base=[dict(job,fixture_walk=row["tape"][root["pos"]:root["pos"]+i]) for i in positions]
        record=[];plans=[]
        with worker(tag) as w:
            obs1=runs(w,[dict(j,one_step=True,witness=True) for j in base])
            for i,(j,r) in enumerate(zip(base,obs1)):
                st=r["detail"][0];ordered=sorted(range(len(st["logits"])),key=lambda p:-st["logits"][p])
                raw=st["full_menu"]
                assert raw==combat[i]["menu"] and r["entry_hp"]==combat[i]["hp"]
                assert r["resources"]["hp"]==root_hp(obs,fl)
                actual=combat[i]["native"]
                choices=list(dict.fromkeys([actual,st["native"]]+[st["physical"][p][2] for p in ordered]))[:3]
                if len(choices)<2:continue
                for a in choices:
                    plans.append(dict(j,script=[[st["key"],a]]))
                    record.append(dict(depth=i,physical=a,original=a==actual,greedy=a==st["native"],
                        desc=action(combat[i],raw[a]),key=st["key"]))
            outcomes=runs(w,plans)
            for rec,r in zip(record,outcomes):
                assert r["script_hits"]==1 and not r["interventions"]
                rec.update(status=r["status"],hp=r["final_hp"],potions=r["potions_used"],round=r["round"])
            # Select for detailed replay only after storing all tested substitutions.
            def rank(i):
                seen=[x for x in record if x["depth"]==i]
                return (len({x["status"] for x in seen}),max(x["hp"] for x in seen)-min(x["hp"] for x in seen),-i)
            pick=max({x["depth"] for x in record},key=rank)
            detailed=[]
            for j,rec in zip(plans,record):
                if rec["depth"]!=pick:continue
                run=rows(w,[dict(j,witness=True)])[0]
                assert run["status"]==rec["status"] and run["final_hp"]==rec["hp"]
                first=run["boundaries"][0] if run["boundaries"] else None
                boundary=None if not first else dict(after_action=first[0],draw=first[1]["draw"],board=compact_board(first[1]["board"]))
                detailed.append(dict(**rec,boundary=boundary))
        report.append(dict(case=label,model=tag,seed=row["seed"],floor=fl,enc=root["enc"],entry=snap(combat[0]),
              selected_depth=pick,selected_pre=compact_board(obs1[pick]["detail"][0]["board"]),
              selected=detailed,trials=record))
    pretty(OUT/"action-sweep.json",report)

def root_hp(row,fl):
    return next(s["entry"] for s in row["settled"] if s["floor"]==fl)

def exposure():
    result={}
    for tag in DEV:
        groups={}
        for i in range(len(WORLDS)):
            r=zipped(LOG/"dev-observed"/tag/f"{i:03}.json.gz")
            selected=None
            for x in r["detail"]:
                if not x["action"].startswith("Move"):continue
                moves={c:x["map"][ix][1] for c,ix in x["offers"]["map_moves"]}
                if "Elite" not in moves.values() or len(set(moves.values()))<2:continue
                selected=stage_move(x,int(x["action"].split(": ")[1].split(" ")[0])).split(" ")[-1]
                break
            key="no-choice" if selected is None else ("chose-elite" if selected=="Elite" else "chose-other")
            bucket=groups.setdefault(key,[])
            bucket.append(dict(seed=r["seed"],hp=x["hp"] if selected else None,floor=x["floor"] if selected else None,
               choice=selected,pre_boss=1 not in r["boss"],at_boss=1 in r["boss"] and 1 not in r["pass"],passed=1 in r["pass"]))
        result[tag]=groups
    pretty(OUT/"route-choices.json",result)

def pairs():
    result={}
    for a,b in combinations(MODELS,2):
        g=zipped(LOG/"same-world"/(a+".json.gz"));h=zipped(LOG/"same-world"/(b+".json.gz"))
        def pair(x,y):
            assert x["rng"]==y["rng"] and x["seed"]==y["seed"]
            pos=next((i+1 for i,(l,r) in enumerate(zip(x["tape"],y["tape"])) if l!=r),None)
            return dict(rng=x["rng"],floor=[x["floor"],y["floor"]],status=[x["status"],y["status"]],
                        first_different_step=pos,identical=x["tape"]==y["tape"])
        result[a+" / "+b]=[pair(x,y) for x,y in zip(g,h)]
    pretty(OUT/"cross-model-pairs.json",result)

if __name__=="__main__":
    whole_forks();decision_sweep();exposure();pairs()
