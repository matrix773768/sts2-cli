"""Matched conditional entrances, frozen O96 policies and independent native replay."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import sys
from time import perf_counter,time

from pilot_portfolio_paths import ASSET, DRAWS, HERE, HISTORY, NAMES, OUT, RAW, checked, cutoff, pin, read, save
from portfolio_paths import digest as identity_digest
from runtime_audit import identity
from shared_paths import OUT as SEARCH1, pinned
from pipeline import Lane, Native, digest, p
import pipeline

SETTLED={"BattleVictory","Boss1Clear","Death"}
WORKERS=12
BLOCK=8
LIVE=None
TEMP={"TEMP-2C-N1-65536":("N1",65536),"TEMP-2C-B-16384":("B",16384)}


def freeze():
    catalog=read(HISTORY/"catalog.json")
    matrix=read(checked(catalog["matrix"])[0])
    hard=read(HISTORY/"analysis.json")["panels"]["Hard"]
    roots=read(OUT/"root-plan.json")["roots"]
    encounters=sorted({r["encounter"] for r in roots if r["room"]!="Ordinary"})
    mapping={e:min(NAMES,key=lambda n:hard["encounter"][n][e]["loss"]) for e in encounters}
    global_choice=min(NAMES,key=lambda n:hard["model"][n]["loss"])
    policies={n:catalog["policies"][n] for n in NAMES}
    for v in policies.values():
        assert v["compatible"] and v["restorable"] and not v["known_termination"]
        assert v["budget"]=="O96" and v["contract"]["actor"]=="U5313" and not v["contract"]["r_admission"]
        checked(v["weight"])
    engines=identity()
    pinned(engines["actor"])
    research=read(SEARCH1/"build.json")["binary"]
    for ref in (engines["engine"],engines["independent_conditional"],research):
        checked(ref)
    history={n:matrix["policies"][n]["performance"]["Hard"] for n in NAMES}
    overlap=[i for i in matrix["panels"]["Hard"] if all(history[n][i]["status"] in ("victory","death") for n in NAMES)]
    historic=[]
    for room in ("Elite","Boss"):
        eligible=sorted((i for i in overlap if matrix["entries"][i]["job"]["room"]==room),
                        key=lambda i:(-len({history[n][i]["tape"] for n in NAMES}),identity_digest([room,i])))
        for i in eligible[:2]:
            historic.append(dict(id=i,entry=matrix["entries"][i],policies={n:history[n][i] for n in NAMES}))
    plan=dict(names=NAMES,policies=policies,reference=engines["engine"],actor=engines["actor"],
              conditional=research,proof=engines["independent_conditional"],historical_matrix=catalog["matrix"],
              historical_entrances=historic,historical_five_map=mapping,historical_global=global_choice,
              historical_full_map=hard["routing"]["encounter"]["in_sample_map"],
              roots_sha=identity_digest(roots),workers=WORKERS,block=BLOCK)
    path=OUT/"policy-plan.json"
    if path.exists():
        assert read(path)==pipeline.j.loads(pipeline.j.dumps(plan))
    else:
        save(path,plan)
    return plan


class Session:
    def __init__(self,plan):
        pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
        p.torch.set_num_threads(1)
        self.plan=plan
        self.natives={}
        self.policies={}
        self.proof=ASSET/plan["proof"]["path"]
        self.root=None
        self.outside=p.native.scorer()

    def close(self):
        for worker in self.natives.values():
            worker.close()

    def play(self,job,name,engine="conditional"):
        if name not in self.policies:
            if name in TEMP:
                sys.path.append(str(HERE.with_name("TemporalNight")))
                from night_menu_score import LegacyScorer, TemporalScorer
                from night_paths import arm_directory
                from value_train import deploy
                arm,step=TEMP[name]
                receipt=read(arm_directory(arm)/"points"/f"{step:05}.json")
                assert receipt["deployment"]["sha256"]==self.plan["policies"][name]["weight"]["sha256"]
                model,_=deploy(arm,receipt)
                self.policies[name]=TemporalScorer(model) if arm=="N1" else LegacyScorer(model)
            else:
                lane=Lane("O96","compact")
                path=ASSET/self.plan["policies"][name]["weight"]["path"]
                lane.sc.model.load_state_dict(p.torch.load(path,map_location="cpu",weights_only=False)["model"])
                self.policies[name]=lane
        scorer=self.policies[name]
        clock=Counter()
        if isinstance(scorer,Lane):
            scorer.clock=clock
            score=scorer.score
        else:
            def score(q):
                return scorer.score(q,clock)
        if engine not in self.natives:
            self.natives[engine]=Native(ASSET/self.plan[engine]["path"],True)
        start=perf_counter()
        w,menus,_=self.natives[engine].run(dict(open=True,search=True,transition_limit=96,audit_log=False) | job,
                                           score,self.outside,clock)
        return w,menus,dict(clock,play_s=perf_counter()-start)

    def capture(self,root,public):
        if self.root==root["id"]:
            return
        job=dict(root["job"],one_step=True,audit_capture=True,audit_log=True,audit_root_public=True)
        w,_,_=self.play(job,"J-B")
        assert w["audit_root_public"]==public,root["id"]
        self.root=root["id"]

    def reset(self):
        self.root=None
        self.close()
        self.natives.clear()


def deployed(w):
    f,=w["settled"]
    assert w["status"] in SETTLED
    assert all(m["stats"]["steps"]<=96 and "released" not in m for m in w["search_log"])
    return f


def fingerprint(w,menus):
    f=deployed(w)
    logs=[{k:m[k] for k in ("step","count","has_reference","options","chosen","score_only") if k in m}
          for m in w["search_log"]]
    return dict(tape=digest([a[1] for a in f["actions"]]),score=digest([(a,s) for _,a,s in menus]),
                menus=digest(logs),physical=digest(f["actions"]),
                **{k:f[k] for k in ("hp","win","entry","potions","cs","after")})


def native_proof_matches(a,f):
    return (a["status"]=="verified" and all(a[k]==f[k] for k in ("hp","win","entry","potions","after","cs"))
            and a["actions"]==[v[2] for v in f["actions"]])


def historic_score(record,entry):
    archive=read(ASSET/record["asset"])
    rows=archive if isinstance(archive,list) else next(archive[k] for k in ("records","rows","results") if k in archive)
    job=entry["job"]
    row,=[r for r in rows if r["seed"]==job["seed"] and r["offset"]==len(job["prefix"])]
    return row.get("scores") or row.get("search",{}).get("score_sha")


def parity(plan,roots):
    rt=Session(plan)
    book=[]
    publics={}
    try:
        for i in plan["historical_entrances"]:
            entry=i["entry"]
            for n in NAMES:
                ref,menu,_=rt.play(entry["job"],n,"reference")
                trial,other,_=rt.play(entry["job"],n)
                baseline=fingerprint(ref,menu)
                archived=i["policies"][n]
                assert all(baseline[k]==archived[k] for k in ("hp","win","entry","potions","tape")), (n,i["id"],baseline,archived)
                assert baseline==fingerprint(trial,other),(n,i["id"])
                historic=historic_score(archived,entry)
                assert historic==baseline["score"],(n,i["id"],historic,baseline["score"])
                book.append(dict(root=i["id"],policy=n,exact=baseline))
                save(OUT/"historic-parity.json",book)
        for i in roots:
            native=dict(i["job"],one_step=True,audit_root_public=True)
            w,_,_=rt.play(native,"J-B")
            publics[i["id"]]=w["audit_root_public"]
        probes=[]
        for i in roots[:1]+roots[-1:]:
            key=i["conditions"]["A"][0]
            job=dict(i["job"],paired_sample=key,audit_root_public=True)
            rt.capture(i,publics[i["id"]])
            for n in NAMES:
                w,a,_=rt.play(job,n)
                v,b,_=rt.play(dict(job,audit_snapshot=0,paired_scramble_first=i["conditions"]["B"][0]),n)
                assert w["audit_root_public"]==publics[i["id"]]==v["audit_root_public"]
                assert fingerprint(w,a)==fingerprint(v,b)
                f=deployed(w)
                check=dict(job,open=True,search=False,force=[],paired_audit=[x[1] for x in f["actions"]])
                proof,=p.sim([check],rt.proof)
                assert native_proof_matches(proof,f),(n,i["id"],proof.get("status"))
                probes.append(dict(root=i["id"],policy=n,score=fingerprint(w,a)["score"],proof=digest(proof)))
        save(OUT/"public-gate.json",dict(roots=publics,hidden_perturbation=probes))
        return publics
    finally:
        rt.close()


def start():
    global LIVE
    LIVE=Session(read(OUT/"policy-plan.json"))
    Finalize(None,LIVE.close,exitpriority=20)


def conditional_trial(root,name,phase,index,public):
    key=root["conditions"][phase][index]
    job=dict(root["job"],paired_sample=key,audit_root_public=True)
    row=dict(index=index,key=key,hp=None,verified=False)
    begin=perf_counter()
    try:
        LIVE.capture(root,public)
        w,menu,timing=LIVE.play(dict(job,audit_snapshot=0),name)
    except (OSError,RuntimeError) as error:
        LIVE.reset()
        row.update(status="native_error",error=str(error),timing=dict(play_s=perf_counter()-begin))
        return row,None
    assert w["audit_root_public"]==public,root["id"]
    row.update(status=w["status"],timing=timing,steps=w["steps"],
               menu_count=len(w["search_log"]),
               transitions=sum(m["stats"]["steps"] for m in w["search_log"]),
               deployed=sum("chosen" in m for m in w["search_log"]))
    wins=[]
    for m,(_,choice,values) in zip((m for m in w["search_log"] if "chosen" in m or "score_only" in m),menu,strict=True):
        if "chosen" not in m:
            continue
        win=[c["end"]["hp"] for c in m["options"] if c["end"].get("terminal") and c["end"]["hp"]>0]
        if win and not m["options"][choice]["end"].get("terminal"):
            wins.append(dict(step=m["step"],available=max(win),predicted=values[choice]))
    row["terminal_deferrals"]=wins
    if w["status"] not in SETTLED:
        row["failure_detail"]=dict(tape=w["tape"],last_menus=w["search_log"][-3:])
        return row,None
    f=deployed(w)
    assert (f["entry"],f["before"],f["floor"],f["room"],f["enc"])==(
           root["hp"],root["before"],job["floor"],job["room"],job["enc"])
    assert [w["cards"][i] for i in f["deck"]]==root["deck"]
    assert f["win"] or f["hp"]==0
    row.update(fight=f,scores=digest([(answer,values) for _,answer,values in menu]))
    return row,dict(job,open=True,search=False,force=[],paired_audit=[v[1] for v in f["actions"]])


def execute(task):
    root,name,phase,lo,public=task
    path=RAW/"conditions"/str(root["seed"])/name/f"{phase}-{lo:02}.json.gz"
    if path.exists():
        info=read(path)
        assert (info["root"],info["policy"],info["phase"],info["first"])==(root["id"],name,phase,lo)
        assert [r["key"] for r in info["rows"]]==root["conditions"][phase][lo:lo+BLOCK]
        assert info["identity"]==LIVE.plan["policies"][name]["strategy_sha"]
        return pin(path),Counter(r["status"] if r["verified"] else "unverified:"+r["status"] for r in info["rows"])
    t=perf_counter()
    rows,checks=[],[]
    for i in range(lo,lo+BLOCK):
        row,check=conditional_trial(root,name,phase,i,public)
        rows.append(row)
        if check is not None:
            checks.append(check)
    start=perf_counter()
    if checks:
        try:
            proofs=p.sim(checks,LIVE.proof)
        except (OSError,RuntimeError):
            # Retain the failed native batch receipt and isolate individual routes.
            proofs=[]
            for q in checks:
                try:
                    a,=p.sim([q],LIVE.proof)
                except (OSError,RuntimeError) as error:
                    a=dict(status="native_proof_error",error=str(error))
                proofs.append(a)
        for row,a in zip((r for r in rows if "fight" in r),proofs,strict=True):
            f=row["fight"]
            row["proof"]=a
            row["verified"]=native_proof_matches(a,f)
            if row["verified"]:
                row.update(hp=f["hp"],win=f["win"],potions=f["potions"])
    save(path,dict(root=root["id"],seed=root["seed"],policy=name,phase=phase,first=lo,rows=rows,
                   public_sha=digest(public),identity=LIVE.plan["policies"][name]["strategy_sha"],
                   proof_s=perf_counter()-start,wall_s=perf_counter()-t))
    return pin(path),Counter(r["status"] if r["verified"] else "unverified:"+r["status"] for r in rows)


def run():
    plan=freeze()
    roots=read(OUT/"root-plan.json")["roots"]
    public=parity(plan,roots)
    print("deployment parity and public gate passed",flush=True)
    files=[]
    totals=Counter()
    termination_roots={name:set() for name in NAMES}
    stopped=set()
    start_time=perf_counter()
    # Hard encounters have equal target counts; each root gets all policy/stage pairs before advancing.
    # Rotate which strategy is submitted first, using only the frozen root identity.
    ordered=[r for r in roots if r["room"]!="Ordinary"]+[r for r in roots if r["room"]=="Ordinary"]
    batches=[[(root,n,ab,lo,public[root["id"]]) for n in sorted(NAMES,key=lambda x:identity_digest([root["id"],x]))
              for lo in range(0,DRAWS,BLOCK) for ab in ("A","B")] for root in ordered]
    with ProcessPoolExecutor(WORKERS,initializer=start) as pool:
        for i,tasks in enumerate(batches):
            if time()+65>=cutoff("production"):
                break
            active=[task for task in tasks if task[1] not in stopped]
            for task,(ref,count) in zip(active,pool.map(execute,active,chunksize=1),strict=True):
                files.append(ref)
                totals.update(count)
                root,name,*_=task
                if count["unverified:Truncated"] or count["unverified:Unresolved"]:
                    termination_roots[name].add(root["id"])
                    if len(termination_roots[name])>=2:
                        stopped.add(name)
            elapsed=perf_counter()-start_time
            save(OUT/"condition-index.json",dict(files=files,totals=totals,elapsed=elapsed,roots_attempted=i+1,
                 termination_stops={n:sorted(termination_roots[n]) for n in sorted(stopped)}))
            print(i+1,len(batches),dict(totals),f"{sum(totals.values())/elapsed:.2f}/s",flush=True)


if __name__=="__main__":
    run()
