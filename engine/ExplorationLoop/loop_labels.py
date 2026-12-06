"""One O96 snapshot per root, independent native proof for each realized label."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter,time
import sys
import traceback

from loop_paths import BUDGETS,FAST,OUT,RAW,ROOMS,cutoff,open_pin,pin,read,save,sha
from loop_select import axes,policies
from estimate import get,verify
import general_runtime
from general_runtime import Runtime,p
from pipeline import digest
from runtime_audit import parity
from search_census import rank

LIVE=None


class FrozenRoller(Runtime):
    roll=96
    meter=None

    def run(self,job,**kwargs):
        if "audit_force" not in job or "paired_sample" not in job:
            return super().run(job,**kwargs)
        ans=super().run(dict(job,transition_limit=self.roll),**kwargs)
        m=ans[0]["search_log"]
        observed=max((a["stats"]["steps"] for a in m),default=0)
        assert observed<=self.roll,(self.roll,observed)
        self.meter=dict(max_steps=observed,queries=len(m),
                        transitions=sum(a["stats"]["steps"] for a in m))
        return ans


def start():
    global LIVE
    general_runtime.RAW=RAW
    p.torch.set_num_threads(1)
    LIVE=FrozenRoller()
    a=read(FAST/"build-compact.json")["A32"]
    LIVE.a32=open_pin(dict(path=a["binary"],sha256=a["sha256"]))
    Finalize(None,LIVE.close,exitpriority=20)


def seed(root,phase,fold,i):
    return int.from_bytes(rank("loop-conditions",root["id"],phase,fold,i)[:8],"little")&((1<<63)-1)


def prepare(root,verify_native=False,legacy=False):
    t=perf_counter()
    q=dict(root["job"],one_step=True,audit_root_public=True)
    menus={}
    timers={}
    b96=None
    hold=None
    for budget in BUDGETS:
        x=dict(q,transition_limit=budget,audit_capture=budget==96)
        w,_,meter=LIVE.run(x,deck=hold["deck"] if hold else None)
        m,=w["search_log"]
        if hold is None:hold=w["audit_root_public"]
        assert hold==w["audit_root_public"]
        assert m["stats"]["steps"]<=budget
        menus[budget]=m
        timers[str(budget)]=dict(meter,native_ns=m["generation_ns"],restore_us=w["restore_us"])
        if budget==96:b96=w
    m96=menus[96]
    assert digest([m96["options"],m96["scores"],m96["chosen"]])==root["menu_identity"]
    assert root["natural_tail"][:len(m96["options"][m96["chosen"]]["actions"])]==m96["options"][m96["chosen"]]["actions"]
    hidden=[]
    if verify_native:
        for i in (42101,42103):
            w,_,_=LIVE.run(dict(q,transition_limit=96,audit_snapshot=0,paired_sample=i),deck=hold["deck"])
            assert w["audit_root_public"]==hold
            parity(w["search_log"][0],m96)
            hidden.append(i)
    old=None
    if legacy:
        try:
            legacy_w,_,_=LIVE.run(dict(root["job"],one_step=True,transition_limit=32),engine="a32",deck=hold["deck"])
            lm,=legacy_w["search_log"]
            cm=menus[32]
            detail={k:lm.get(k)==cm.get(k) for k in ("legal","actor","options","has_reference","chosen","score_only","scores")}
            old=dict(checks=detail,exact=all(detail.values()),legacy_steps=lm.get("stats",{}).get("steps"),
                     open_steps=cm["stats"]["steps"],job_path=LIVE.a32.name)
        except Exception:
            old=dict(exact=False,issue=traceback.format_exc())
    packing=perf_counter()
    p96,r96=policies(m96,96,root["id"])
    p32,r32=policies(menus[32],32,root["id"])
    lookup={r["id"]:r for r in r96+r32}
    all_paths={}
    selected={}
    alias={}
    def add(name):
        option=lookup[name]
        ident=tuple(option["path"])
        if ident in all_paths:
            known=selected[all_paths[ident]]
            assert known["endpoint"]==option["endpoint"]
            alias[name]=known["id"]
            return known["id"]
        all_paths[ident]=name
        selected[name]=option
        alias[name]=name
        return name
    for family in ("N","U","M"):p96[family]=[add(x) for x in p96[family]]
    d32=[add(x) for x in p32.get("M",[])[:2]]
    coverage={}
    for b,m in menus.items():
        coverage[str(b)]=dict(count=m["count"],steps=m["stats"]["steps"],stats=m["stats"],
                             ref=m["has_reference"],deploy="chosen" in m,options=m["options"],
                             scores=m.get("scores",m.get("diagnostic_scores")),choice=m.get("chosen"))
    compare={}
    for b in (32,64):
        native=menus[b]
        main_paths={tuple(o["actions"]):o["end"] for o in m96["options"]}
        other_paths={tuple(o["actions"]):o["end"] for o in native["options"]}
        matches=[k for k in main_paths if k in other_paths]
        assert all(main_paths[k]==other_paths[k] for k in matches)
        anchor=m96["options"][m96["chosen"]]
        extra=[o for o in m96["options"] if tuple(o["actions"]) not in other_paths]
        compare[str(b)]=dict(overlap=len(matches),only_96=len(main_paths)-len(matches),only_low=len(other_paths)-len(matches),
             anchor_in=tuple(anchor["actions"]) in other_paths,
             max_extra=sum(max((axes(anchor["end"],o["end"])[j] for o in extra),default=0.) for j in range(5)))
    return dict(root=root,public=hold,choices=selected,policies=p96,d32=d32,menu=coverage,compare=compare,
         timing=timers,assembly_s=perf_counter()-packing,prepare_s=perf_counter()-t,hidden_probes=hidden,legacy=old,
         root_hash=b96["hash"],alias=alias)


def prepare_cost(root,generation=96):
    t=perf_counter()
    w,_,meter=LIVE.run(dict(root["job"],one_step=True,audit_root_public=True,audit_capture=True,
                             transition_limit=generation))
    m,=w["search_log"]
    assert m["stats"]["steps"]<=generation
    if generation==96:
        assert digest([m["options"],m["scores"],m["chosen"]])==root["menu_identity"]
    q=perf_counter()
    orders,options=policies(m,generation,root["id"])
    if orders:
        by={r["id"]:r for r in options}
        picked=orders["M"][:2]
    else:
        # O32 fallback remains the original native action, executed on the
        # condition snapshot before a fresh search. No full route is invented.
        picked=["F"]
        by={"F":dict(id="F",family="F",path=[m["actor"]],must_act=m["actor"],endpoint={})}
    key=str(generation)
    return dict(root=root,public=w["audit_root_public"],choices={key:by[key] for key in picked},
         policies={"M":picked},menu={key:dict(count=m["count"],steps=m["stats"]["steps"],options=m["options"],
                                              reference=m["has_reference"],chosen=m.get("chosen"))},
         timing={key:dict(meter,native_ns=m["generation_ns"],restore_us=w["restore_us"])},
         assembly_s=perf_counter()-q,prepare_s=perf_counter()-t,hidden_probes=[],legacy=None,compare={})


def pending(spec,phase,draws,config=None):
    # Forced execution enters a cloned snapshot and lowers only the subsequent search budget.
    todo=[]
    skipped=Counter()
    if config is not None:
        for name in spec["policies"]["M"][:2]:
            for i in range(draws):
                todo.append((config,"primary",i,name))
    else:
        ids=set(q for p in spec["policies"].values() for q in p)
        for b in BUDGETS:
            keys=ids | (set(spec["d32"]) if b in (32,96) else set())
            for fold in ("primary","holdout") if b==96 else ("primary",):
                for i in range(draws):
                    for name in sorted(keys):
                        todo.append((b,fold,i,name))
    realized=[]
    terminal=set()
    used=set()
    for b,fold,i,n in todo:
        item=(b,fold,i,n)
        if item in used:continue
        used.add(item)
        choice=spec["choices"][n]
        if choice["endpoint"].get("terminal"):
            if n in terminal:
                skipped[str(b)+"/"+fold]+=1
                continue
            terminal.add(n)
        realized.append(item)
    assert len(realized)+sum(skipped.values())==len(used)
    # Rotate execution order on the matched cost-independent labels by public key.
    if config is None:
        realized.sort(key=lambda x:rank("loop-run-order",spec["root"]["id"],phase,*x))
    return realized,dict(skipped),len(used)


def execute(spec,phase,draws,config=None):
    a=perf_counter()
    realized,skipped,planned=pending(spec,phase,draws,config=config)
    rows=[]
    proofs=[]
    verified_s=0.
    for b,fold,i,name in realized:
        LIVE.roll=b
        key=seed(spec["root"],phase,fold,i)
        route=spec["choices"][name]
        result,proof=get(LIVE,spec["root"],route,key,spec["public"])
        rows.append(dict(result,budget=b,fold=fold,i=i,runtime=LIVE.meter,
                         terminal=route["endpoint"].get("terminal",False)))
        if proof is not None:proofs.append(proof)
        if len(rows)%40==0:
            verified_s+=verify(LIVE,rows[-40:],proofs)
            proofs=[]
    if len(rows)%40:verified_s+=verify(LIVE,rows[-(len(rows)%40):],proofs)
    return dict(rows=rows,proof_s=verified_s,wall=perf_counter()-a,planned=planned,terminal_skipped=skipped)


def collect(root,phase,draws,smoke=False,legacy=False,config=None,repetition=None,generation=96):
    start_time=perf_counter()
    folder=RAW/("cost" if config is not None else phase)
    name=root["id"].replace(":","-")
    if config is not None:
        if generation!=96:name+=f"-gen{generation}"
        name+=f"-{config}-{repetition}"
    file=folder/(name+".json.gz")
    if file.exists():
        saved=read(file)
        return saved["summary"]|{"asset":pin(file),"design":saved["design"]}
    try:
        spec=prepare(root,smoke,legacy) if config is None else prepare_cost(root,generation)
        design=folder/(name+".menu.json.gz")
        save(design,spec)
        t=perf_counter()
        result=execute(spec,phase,draws,config=config)
        result["design"]=pin(design)
        rows=result["rows"]
        timings=Counter()
        for row in rows:
            b=row["budget"]
            timings[f"{b}/executed"]+=1
            timings[f"{b}/verified"]+=row["verified"]
            timings[f"{b}/play_s"]+=row["timing"]["play_s"]
            timings[f"{b}/restore_us"]+=row["restore_us"]
            timings[f"{b}/transitions"]+=row["runtime"]["transitions"]
        brief=dict(id=root["id"],seed=root["seed"],room=root["room"],panel=root.get("panel","representative"),
                   routes=len(rows),verified=sum(r["verified"] for r in rows),planned=result["planned"],
                   skipped=result["terminal_skipped"],by_budget=timings,proof_s=result["proof_s"],
                   prepare_s=spec["prepare_s"],organization_s=spec["assembly_s"],
                   genome={k:v["native_ns"] for k,v in spec["timing"].items()},
                   comparisons=spec["compare"],legacy=spec["legacy"],hidden=len(spec["hidden_probes"]),
                   rollout_s=perf_counter()-t,config=config,generation=generation if config else None)
        result["summary"]=brief
        disk=perf_counter()
        save(file,result)
        return dict(brief,wall=perf_counter()-start_time,write_s=perf_counter()-disk,asset=pin(file),design=result["design"])
    except Exception:
        LIVE.reset()
        return dict(id=root["id"],seed=root["seed"],room=root["room"],failure=traceback.format_exc(),routes=0,verified=0)


def legacy_witness(root):
    try:
        q=dict(root["job"],one_step=True,witness=True,transition_limit=32)
        a,_,_=LIVE.run(q,engine="a32")
        b,_,_=LIVE.run(q)
        aa,bb=a["rows"][0],b["rows"][0]
        old,=a["search_log"]
        new,=b["search_log"]
        equal={k:old.get(k)==new.get(k) for k in ("legal","options","has_reference","chosen","score_only","scores")}
        return dict(root=root["id"],checks=equal,board=aa["board"]==bb["board"],
                native=[aa["native"],bb["native"]],logits=aa.get("logits")==bb.get("logits"),
                old_logged_actor="actor" in old,new_logged_actor="actor" in new,
                steps=[old["stats"]["steps"],new["stats"]["steps"]])
    except Exception:
        return dict(root=root["id"],failure=traceback.format_exc())


def prospect(phase):
    roster_path=OUT/"root-roster.json"
    roster=read(roster_path)
    path=OUT/f"{phase}-plan.json"
    roster_sha=sha(roster_path)
    if path.exists():
        frozen=read(path)
        assert frozen["phase"]==phase and frozen["roster"]==roster_sha
        return frozen["roots"],frozen["draws"]
    if phase=="pilot":
        chosen=[dict(x,panel="pilot") for group in zip(*(roster["roots"][k][:8] for k in ROOMS)) for x in group]
        n=2
    else:
        pilot=read(OUT/"pilot.json")
        good=sum("failure" not in row for row in pilot["roots"])
        assert good>=22 and pilot["verified"]>=.98*pilot["attempted"],pilot.get("failures")
        sec=max(1.,pilot["wall"])
        left=max(0.,cutoff("production")-time()-280)
        capacity=(good/sec)*left*.60/4
        formal_n=min(132,max(96,(int(capacity)-18)//3*3))
        per=formal_n//3
        chosen=[dict(x,panel="representative") for group in zip(*(roster["roots"][k][8:8+per] for k in ROOMS)) for x in group]
        assert len(chosen)>=96
        for k in ROOMS:
            targeted=sorted(roster["diagnostic"][k],key=lambda x:(-x["hint"]["near_redundant"],-x["hint"]["touches"],
                            -x["hint"]["diversity"],rank("loop-target",x["id"])))
            selected=[]
            worlds=set()
            for x in targeted:
                if x["seed"] in worlds:continue
                worlds.add(x["seed"])
                selected.append(x)
                if len(selected)==8:break
            chosen.extend(dict(x,panel="diagnostic") for x in selected)
        n=8
    save(path,dict(roots=chosen,draws=n,phase=phase,roster=roster_sha))
    return chosen,n


def run(phase):
    chosen,n=prospect(phase)
    t=perf_counter()
    trail=[]
    index=OUT/f"{phase}.json"
    with ProcessPoolExecutor(10,initializer=start) as pool:
        for j in range(0,len(chosen),10):
            if time()+100>=cutoff("production"):break
            q=[pool.submit(collect,r,phase,n,i<6 and phase=="pilot",i<12 and phase=="pilot")
               for i,r in enumerate(chosen[j:j+10],start=j)]
            for f in q:
                r=f.result()
                trail.append(r)
                if r.get("failure"):print(r["id"],r["failure"][-650:],flush=True)
            d=dict(phase=phase,wall=perf_counter()-t,roots=trail,planned=len(chosen),draws=n,
                   attempted=sum(r["routes"] for r in trail),verified=sum(r["verified"] for r in trail),
                   failures=sum("failure" in r for r in trail))
            save(index,d)
            print(phase,len(trail),d["attempted"],d["verified"],d["failures"],flush=True)
    assert index.exists()


if __name__=="__main__":
    if sys.argv[1] not in ("pilot","formal"):raise SystemExit(sys.argv[1])
    run(sys.argv[1])
