"""Freeze and run construction-capability queries, with source-world grouping."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter, time
import traceback

from paths20 import OUT, RAW, deadline, open_pin, pin, read, save, sha
from official20 import ARM
from runtime20 import Lab
from sources20 import options, order

LAB=None
KINDS=("ordinary","elite","boss")
KEY_NAMESPACE="outer0-standardized-battle-v1"


def init():
    global LAB
    LAB=Lab()
    Finalize(None,LAB.close,exitpriority=20)


def chosen_query(source, group, index):
    inv=source["source"]
    pool=source["pool"]
    ordinary="weak" if inv["monster_visits"]<3 else "normal"
    select=lambda names,kind: sorted(names,key=lambda name:order("query",group,kind,name))[index%len(names)]
    return dict(ordinary=select(pool[ordinary],"ordinary"),elite=select(pool["elite"],"elite"),boss=pool["boss"])


def key(group,k):
    return int.from_bytes(order(KEY_NAMESPACE,group,k)[:8],"big")


def identity(source):
    inv=source["source"]
    keep={k:inv[k] for k in ("deck","relics","native_counters","max","potions","potion_slots","belt","gold")}
    # Instance identifiers are retained in the receipt, but are not model features.
    return order("public-build",keep).hex()


def study_build(session,packet,step,group,kind,source_ref,stage,*,suffix=()):
    tape=packet["world"]["tape"][:step]+list(suffix)
    view=session.inspect(packet["seed"],tape)
    assert "pool" in view,view
    return dict(seed=packet["seed"],prefix=tape,group=group,kind=kind,stage=stage,
                source=source_ref,natural_outcome=packet["status"],record=view,
                fingerprint=identity(view),encounters=chosen_query(view,group,0))


def next_upgrade(session,seed,tape,first=None):
    for turn in range(4):
        state=session.inspect(seed,tape)
        assert "public" in state,state
        run=state["public"]
        actions={i:name for i,name in enumerate(run["legal"]) if i!=run["mask"]}
        matches=[i for i,name in actions.items() if name.startswith(("SmithCard {","UpgradeDeckCard {"))]
        if matches:
            chosen=first if turn==0 and first in matches else min(matches,key=lambda i:order("upgrade",seed,turn,actions[i]))
        else:
            if turn==0:
                raise ValueError("smith did not open a native upgrade menu")
            if "ConfirmDeckSelection" not in actions.values():
                return tape
            chosen=next(i for i,name in actions.items() if name=="ConfirmDeckSelection")
        tape=[*tape,chosen]
    raise ValueError("smith did not settle within four native actions")


def freeze_plan(records,session,n,*,paired=True):
    records=[r for r in records if "source" in r and r["status"] in ("Boss1Clear","Death")]
    rows=[(r,read(open_pin(r["source"]))) for r in sorted(records,key=lambda r:order("inventory",r["seed"]))]
    used=set()
    builds=[]
    stages=[("initial",0,0),("early",2,4),("middle",6,9),("late",11,14)]
    for stage,low,high in stages:
        slots=n//4
        # Include natural failing runs wherever an eligible pre-death snapshot exists.
        candidates=sorted(rows,key=lambda pair:(pair[0]["status"]!="Death",order("stage",stage,pair[0]["seed"])))
        counts=Counter()
        for rec,packet in candidates:
            status=rec["status"]
            if rec["seed"] in used or status=="Death" and counts[status]>=slots//3:
                continue
            valid=[r for r in packet["world"]["rows"] if r["pre"]["phase"]=="MapChoice"
                   and r["menu"][r["action"]].startswith("Move {") and low<=r["pre"]["floor"]<=high]
            if not valid:
                continue
            row=min(valid,key=lambda r:order("position",rec["seed"],r["step"]))
            group=f'natural-{rec["seed"]}'
            builds.append(study_build(session,packet,row["step"],group,"natural",rec["source"],stage))
            used.add(rec["seed"])
            counts[status]+=1
            if sum(counts.values())==slots:
                break
    failures=[]
    for kind in (("card","rest") if paired else ()):
        count=0
        for rec,packet in rows:
            if rec["seed"] in used:
                continue
            valid=[r for r in packet["world"]["rows"] if 2<=r["pre"]["floor"]<=12 and
                   (opts:=options(r)) and opts["kind"]==kind]
            if not valid:
                continue
            row=min(valid,key=lambda r:order("alter",rec["seed"],r["step"]))
            plan=options(row)
            seed=packet["seed"]
            group=f'{kind}-{seed}-{row["step"]}'
            prefix=packet["world"]["tape"][:row["step"]]
            pair=[]
            try:
                choices=plan["actions"][:2]
                for action in choices:
                    path=[*prefix,action]
                    if kind=="rest" and "Smith" in row["offers"]["rest"][int(plan["menu"][action].split("idx: ")[1].split()[0])]:
                        path=next_upgrade(session,seed,path)
                    b=study_build(session,packet,row["step"],group,"legal_"+kind,rec["source"],
                                  "middle" if row["pre"]["floor"]<10 else "late",suffix=path[len(prefix):])
                    b.update(deployed=action==plan["deployed"],root=plan["readout"],branch=plan["menu"][action],
                             root_actions=plan["actions"],root_index=action)
                    pair.append(b)
                assert pair[0]["fingerprint"]!=pair[1]["fingerprint"] or pair[0]["record"]["source"]["hp"]!=pair[1]["record"]["source"]["hp"]
                assert pair[0]["encounters"]==pair[1]["encounters"]
            except (AssertionError,ValueError) as failure:
                failures.append(dict(seed=seed,step=row["step"],kind=kind,failure=repr(failure)))
                continue
            builds.extend(pair)
            used.add(seed)
            count+=1
            if count==8:
                break
    for i,b in enumerate(builds):
        b["id"]=i
    return builds,failures


def tasks(builds,dose,engineering=False):
    jobs=[]
    for b in builds:
        for field,enc in b["encounters"].items():
            depth=dose*2 if not engineering and b["kind"].startswith("legal_") else dose
            for i in range(depth):
                switches=[(ARM,"full")]
                if i<4 or engineering:
                    switches.append(("B2-NB","full"))
                if not engineering and i<4 and field in {"elite","boss"} and b["kind"]=="natural" and b["stage"]=="late":
                    switches.append(("J0","full"))
                # Actual entrance calibration is frozen independently of battle results.
                if engineering or i<8 and b["id"]%3==0:
                    switches.append((ARM,"actual"))
                for arm,hp in switches:
                    jobs.append(dict(build=b["id"],seed=b["seed"],group=b["group"],class_=field,replicate=i,
                         arm=arm, query=dict(prefix=b["prefix"],enc=enc,hp=hp,key=key(b["group"],i))))
    return jobs


def label(case):
    path=RAW/"labels"/case["panel"]/f'{case["build"]:03d}'/f'{case["class_"]}-{case["replicate"]}-{case["arm"]}-{case["query"]["hp"]}.json.gz'
    if path.exists():
        data=read(path)
        assert all(data[k]==case[k] for k in ("seed","arm","query"))
    else:
        try:
            data=LAB.battle(case["seed"],case["query"],case["arm"])
        except Exception:
            data=dict(seed=case["seed"],arm=case["arm"],query=case["query"],
                      status="EngineeringFailure",verified=False,error=traceback.format_exc())
            LAB.lab.close()
            LAB.check.close()
            from runtime20 import Native, Proof
            LAB.lab=Native(LAB.lab_exe,True)
            LAB.check=Proof(LAB.check_exe,False)
        save(path,data)
    keep=("status","verified","seconds","proof_s","win","hp","invalid","longest","short_verified","error")
    out={**{k:case[k] for k in ("build","seed","group","class_","replicate","arm")},
         "fold":case["replicate"]//8,
         "hp_kind":case["query"]["hp"],"key":case["query"]["key"],"file":pin(path),
         **{k:data[k] for k in keep if k in data}}
    if data["verified"]:
        fight=data["fight"]
        src=data["entry"]["source"]
        end=data["after"]
        out.update(start=data["entry"]["entry_hp"],before_board_hp=data["entry"]["initial"]["board"]["hp"],
            start_max=src["max"],after_max=end["max"],pots=fight["potions"],gold_delta=end["gold"]-src["gold"],
            after_relics=end["native_counters"],after_potions=end["potions"],
            changed_deck=src["deck"]!=end["deck"],steps=len(data["actions"]),
            b_roots=len(data["conditional_B"]),c_roots=len(data["conditional_C"]),
            unsupported=sum("failure" in s for k in ("conditional_B","conditional_C")
                            for q in data[k] for s in q["samples"]))
    return out


def engineering(session,records):
    builds,_=freeze_plan(records,session,8,paired=False)
    builds=[b for b in builds if b["kind"]=="natural"]
    assert len(builds)>=6
    cases=tasks(builds,2,True)
    for b in builds:
        cases.append(dict(build=b["id"],seed=b["seed"],group=b["group"],class_="ordinary",replicate=0,
                          arm=ARM,query=dict(prefix=b["prefix"],enc=b["encounters"]["ordinary"],hp=1,
                                             key=key(b["group"],0))))
    boundary=[]
    a=builds[0]
    job=__import__("runtime20").p.full(a["seed"],outer_query=dict(prefix=a["prefix"],enc=a["encounters"]["boss"],
            hp=0,key=key(a["group"],0)),task="C",paired_audit=[],open=True)
    for enc, hp in ((a["encounters"]["boss"],0),(a["encounters"]["boss"],999),
                   ("NOT_A_REAL_ENCOUNTER","full"),
                   (a["record"]["pool"]["normal"][0] if a["record"]["source"]["monster_visits"]<3
                     else a["record"]["pool"]["weak"][0],"full")):
        job["outer_query"].update(enc=enc,hp=hp)
        reply,=session.check.check([job])
        assert reply["status"]=="UnsupportedEntry",reply
        boundary.append(dict(enc=enc,hp=hp,reason=reply["reason"]))
    save(OUT/"native-negatives.json",boundary)
    return builds,cases


def execute(panel,count,workers):
    source_domain=panel
    inventories=OUT/f"sources-{source_domain}.json.gz"
    records=read(inventories)["rows"]
    phase={"engineering":"pilot","inventory":"formal","coverage":"extra"}[panel]
    lock=OUT/f"build-plan-{phase}.json.gz"
    if lock.exists():
        plan=read(lock)
        builds,cases=plan["builds"],plan["cases"]
    else:
        session=Lab()
        try:
            if panel=="engineering":
                builds,cases=engineering(session,records)
                failures=[]
            elif panel=="coverage":
                builds,failures=freeze_plan(records,session,count,paired=False)
                assert len(builds)==count
                base=read(OUT/"build-plan-formal.json.gz")["builds"]
                coverage=Counter(e for b in base for e in b["encounters"].values())
                for b in builds:
                    state=b["record"]
                    pool=state["pool"]
                    tier="weak" if state["source"]["monster_visits"]<3 else "normal"
                    for room,eligible in (("ordinary",pool[tier]),("elite",pool["elite"])):
                        enc=min(eligible,key=lambda e:(coverage[e],order("coverage",b["group"],e)))
                        b["encounters"][room]=enc
                        coverage[enc]+=1
                cases=[j for j in tasks(builds,8) if j["arm"]==ARM or
                       (j["arm"]=="B2-NB" and j["class_"]=="ordinary")]
            else:
                prior=read(OUT/"build-results-pilot.json.gz")
                assert prior["passed"] and not any(not r["verified"] for r in prior["rows"])
                builds,failures=freeze_plan(records,session,count)
                assert len(builds)>=48, (len(builds),failures)
                cases=tasks(builds,8)
            save(lock,dict(source=sha(inventories),builds=builds,cases=cases,plan_failures=failures,
                 panel=phase,seed_domain=source_domain,key_namespace=KEY_NAMESPACE))
        finally:
            session.close()
    begin=perf_counter()
    rows=[]
    with ProcessPoolExecutor(workers,initializer=init) as pool:
        for i in range(0,len(cases),48):
            if time()>deadline("allocation"):
                break
            batch=list(pool.map(label,[dict(x,panel=phase) for x in cases[i:i+48]]))
            rows.extend(batch)
            passed=len(rows)==len(cases) and all(r["verified"] for r in rows)
            save(OUT/f"build-results-{phase}.json.gz",dict(plan=sha(lock),rows=rows,
                 assigned=len(cases),passed=passed,wall_s=perf_counter()-begin))
            print(phase,len(rows),len(cases),Counter(r["status"] for r in rows),flush=True)
            if any(r["status"]=="EngineeringFailure" for r in batch):
                break
