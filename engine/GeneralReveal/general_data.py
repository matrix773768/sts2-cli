"""Prospective public roots and independent native labels for SEARCH-2."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter,time
import traceback

from general_paths import FORMAT,OUT,RAW,ROOMS,cutoff,open_pin,pin,read,room,save,sha
from general_runtime import Runtime
from shared_source import materialize
from runtime_audit import digest,parity
from search_census import rank
from estimate import get, verify
from pipeline import selected

WORKER=None
N=8
MAIN_CLASSES=("A","B","C")


def start():
    global WORKER
    WORKER=Runtime()
    Finalize(None,WORKER.close,exitpriority=20)


def tag(m):
    return "A" if m["has_reference"] else "B" if m["count"] else "C"


def random_paths(m):
    return [b for b in m["prefixes"] if b.get("event") and b["binding"]["kind"] in ("card","potion","end_turn")]


def choose_menus(slates,q,tape,current,split):
    """Choose by public properties, without using the original terminal result."""
    ordered=sorted(slates,key=lambda m:rank("general-menu",q["seed"],len(q["prefix"]),m["step"]))
    preferred=MAIN_CLASSES[int.from_bytes(rank("general-kind",q["seed"],len(q["prefix"]))[:2],"little")%3]
    eligible=[]
    for m in ordered:
        barriers=random_paths(m)
        typ=tag(m)
        if typ=="A" and not barriers and m["step"]%4!=0:
            continue
        immed=sum(not b["prefix"] for b in barriers)
        later=any(b["prefix"] for b in barriers)
        # A bounded per-battle sample. D and later-barrier coverage break ties for the
        # second paired root, and category preference rotates without using labels.
        eligible.append((typ==preferred,immed>=2,later,m))
    first=max(eligible,key=lambda s:s[:3],default=None)
    paired=[]
    if first: paired.append(first[-1])
    rest=[x for x in eligible if not paired or x[-1]["step"]!=paired[0]["step"]]
    if split=="dev" or current["paired"]:
        alt=max(rest,key=lambda s:(s[1],s[2],s[-1]["has_reference"]!=paired[0]["has_reference"]),default=None)
        if alt:paired.append(alt[-1])
    naturals=[]
    if split=="train" and current["natural"]:
        occupied={m["step"] for m in paired} if current["paired"] else set()
        pool=[m for m in ordered if m["step"] not in occupied and "chosen" not in m and m["actor"]==tape[m["step"]]]
        def nkey(m):
            action=next(a for a in m["s1_context"]["actions"] if a["native"]==m["actor"])
            return bool(action["event"] and action["binding"]["kind"]!="end_turn"), tag(m)==preferred
        top=sorted(pool,key=nkey,reverse=True)
        if top:naturals=[top[0]]
    return (paired if current["paired"] or split=="dev" else []),naturals


def action_pack(ctx,a):
    binding=next(q for q in ctx["actions"] if q["native"]==a)
    return dict(context=ctx,action=a,kind=binding["binding"]["kind"],card=binding["binding"]["card"],
                event=binding["event"],target=binding["target"])


def source_root(entry,f,m):
    q=entry["job"]
    tape=[a[1] for a in f["actions"]]
    step=m["step"]
    return dict(id=f"{q['seed']}:{len(q['prefix'])}:{step}",job=dict(q,prefix=q["prefix"]+tape[:step]),
                tape=tape[step:],seed=q["seed"],enc=q["enc"],room=room(q["room"]),category=tag(m),
                turn=m["turn"],full_candidates=m["count"],node=m["step"],native_reference=m["has_reference"])


def candidates(rt,entry,root,m,enabled_dr):
    ctx=m["s1_context"]; f=root["tape"][0]
    base=dict(id="F",family="BASE",path=[f],must_act=f,**action_pack(ctx,f))
    options=m["options"]
    scores=m.get("scores",m.get("diagnostic_scores",[]))
    routes=[base]
    if options:
        top=selected(scores,[o["end"] for o in options])
        other=[i for i,o in enumerate(options) if i!=top and o["actions"]!=options[top]["actions"]]
        near=min(other,key=lambda i:(abs(scores[i]-scores[top]),i),default=None)
        for i in [top]+([near] if near is not None and rank("s2-near",root["id"])[0]<96 else []):
            routes.append(dict(id=f"D{i}",family="D96",path=options[i]["actions"],endpoint=options[i]["end"],
                               score=scores[i],index=i,best=i==top))
    barriers=random_paths(m)
    immediately=[b for b in barriers if not b["prefix"]]
    direct=[]
    # Retain a nonbaseline alternative and, on genuine multi-action roots,
    # a second different immediate reveal. Rotate severity without terminal labels.
    candidates=sorted(immediately,key=lambda z:(z["binding"]["kind"]=="end_turn",
                           rank("s2-active",root["id"],z["event"],z["reveal_action"])))
    for b in candidates:
        a=b["reveal_action"]
        if [a] in [v["path"] for v in routes]:continue
        fct=action_pack(ctx,a)
        if len(direct)==1 and (fct["card"],fct["kind"],fct["event"])==(
                direct[0]["card"],direct[0]["kind"],direct[0]["event"]):
            continue
        row=dict(id=f"R{len(direct)}",family="R",path=[a],**fct)
        direct.append(row)
        routes.append(row)
        if len(direct)==(2 if not options or rank("s2-double",root["id"])[0]<135 else 1):break
    late=[z for z in barriers if z["prefix"]]
    related={r["card"] for r in direct+[base] if r["event"] and r["card"]}
    if late and enabled_dr and (rank("s2-delay",root["id"])[0]<162 or not direct and not options):
        for b in sorted(late,key=lambda z:(z["binding"]["card"] not in related,
                             z["binding"]["kind"]=="end_turn",len(z["prefix"]),
                             rank("s2-late",root["id"],z["prefix"],z["reveal_action"])))[:2]:
            a=b["reveal_action"]
            prefix=b["prefix"]
            path=prefix+[a]
            if path in [u["path"] for u in routes]:continue
            q=dict(root["job"],prefix=root["job"]["prefix"]+prefix,s1_input=True,one_step=True)
            probed,_,_=rt.run(q,deck=entry["deck"])
            if not probed["search_log"]:continue
            reb=probed["search_log"][0]["s1_context"]
            if a not in {z["native"] for z in reb["actions"]}:continue
            fct=action_pack(reb,a)
            if fct["kind"]!=b["binding"]["kind"] or fct["card"]!=b["binding"]["card"]:continue
            reveal=b["event"]
            if not fct["event"]:
                fct["context"]={**reb,"actions":[dict(x,event=reveal) if x["native"]==a else x for x in reb["actions"]]}
                fct["event"]=reveal
            # Match on an unambiguous public card fact and legal target. This is a
            # public action equivalence diagnostic; the engine tape is the identity.
            early=[r for r in direct+[base] if r["card"] and r["card"]==fct["card"] and r["target"]==fct["target"]
                   and r["event"]==reveal]
            same=False
            for r in early:
                slot0=next(x["hand_slot"] for x in ctx["actions"] if x["native"]==r["action"])
                slot1=next(x["hand_slot"] for x in reb["actions"] if x["native"]==a)
                if slot0 is None or slot1 is None:continue
                card=ctx["board"]["hand"][slot0]
                same=(card==reb["board"]["hand"][slot1] and ctx["board"]["hand"].count(card)==1 and
                      reb["board"]["hand"].count(card)==1)
                if same:break
            routes.append(dict(id="DR",family="DR",path=path,paired_delay=same,**fct))
            break
    return routes,dict(multiple_immediate=len(immediately)>=2,any_later=bool(late),
                       same_action_after_prefix=any(r.get("paired_delay") for r in routes))


def labels(rt,root,paths,public,split):
    rows,checks=[],[]
    for i in range(N):
        seed=int.from_bytes(rank("search2-condition",root["id"],split,i)[:8],"little")&((1<<63)-1)
        for a in paths:
            out,proof=get(rt,root,a,seed,public)
            rows.append(dict(out,i=i))
            if proof is not None: checks.append(proof)
    seconds=verify(rt,rows,checks)
    return rows,seconds


def battle(spec,split,flags):
    now=perf_counter()
    entry=materialize(spec["ref"],spec)
    q=entry["job"]
    world,_,meter=WORKER.run(dict(q,s1_input=True),deck=entry["deck"])
    if len(world["settled"])!=1:
        return dict(roots=[],failure=world["status"])
    f,=world["settled"]
    assert (f["entry"],f["before"],f["enc"])==(entry["entry"],entry["before"],q["enc"])
    assert [world["cards"][i] for i in f["deck"]]==entry["deck"]
    tape=[a[1] for a in f["actions"]]
    slates=world["search_log"]
    paired,natural=choose_menus(slates,q,tape,flags,split)
    roots=[]
    proof_id=None
    if natural:
        check=WORKER.verify_original(dict(q,open=True,search=False,force=tape))
        assert check["settled"]==world["settled"] and check["hash"]==world["hash"]
        proof_id=digest(check["settled"][0])
    for m in natural:
        root=source_root(entry,f,m)
        a=root["tape"][0]
        route=dict(id="F",family="BASE",path=[a],**action_pack(m["s1_context"],a))
        roots.append(dict(root=root,kind="natural",routes=[route],end=dict(hp=f["hp"],win=f["win"],potions=f["potions"]),
                          native_verified=True,proof=proof_id,deck=entry["deck"],coverage=dict(
                              multiple_immediate=sum(not b["prefix"] for b in random_paths(m))>=2,
                              any_later=any(b["prefix"] for b in random_paths(m)),same_action_after_prefix=False)))
    for m in paired:
        root=source_root(entry,f,m)
        restored,_,_=WORKER.run(dict(root["job"],s1_input=True,one_step=True,audit_capture=True,audit_root_public=True),
                                deck=entry["deck"])
        got,=restored["search_log"]
        parity(dict(got,step=m["step"]),m)
        assert got["s1_context"]==m["s1_context"]
        public=restored["audit_root_public"]
        routes,flags_=candidates(WORKER,entry,root,got,True)
        if len(routes)<2:continue
        recipe=RAW/"roots"/split/(root["id"].replace(":","-")+".recipe.json.gz")
        doc=dict(root=root,routes=routes,deck=entry["deck"],coverage=flags_,public=public,split=split,schema=FORMAT)
        if recipe.exists():assert digest(read(recipe))==digest(doc)
        else:save(recipe,doc)
        phases={}
        proof_s=0.
        for fold in (("primary","holdout") if split=="dev" else ("primary",)):
            path=recipe.with_name(recipe.name.replace(".recipe.",f".{fold}."))
            if path.exists():
                sample=read(path)
                assert sample["recipe"]==sha(recipe)
            else:
                rows,duration=labels(WORKER,root,routes,public,fold)
                sample=dict(recipe=sha(recipe),rows=rows,time=duration)
                save(path,sample)
            proof_s+=sample["time"]
            phases[fold]=pin(path)
        proofs={}
        for fold,asset in phases.items():
            sample=read(open_pin(asset))["rows"]
            proofs[fold]=dict(routes=len(sample),verified=sum(x["verified"] for x in sample))
        if any(v["verified"]!=v["routes"] for v in proofs.values()):
            passed=False
        else:passed=True
        roots.append(dict(root=root,kind="paired",recipe=pin(recipe),phases=phases,native_verified=passed,
                          proofs=proofs,proof_s=proof_s,coverage=flags_))
    return dict(roots=roots,source=entry["source"],natural_fight=f if natural else None,meter=meter,wall=perf_counter()-now)


def produce(spec,split,flags):
    out=RAW/"battles"/split/f"{spec['seed']}-{spec['offset']}.json.gz"
    if out.exists():data=read(out)
    else:
        try:
            data=battle(spec,split,flags)
        except Exception:
            data=dict(roots=[],failure=traceback.format_exc())
            WORKER.reset()
        save(out,data)
    compact=[]
    for row in data["roots"]:
        brief={k:row[k] for k in ("kind","coverage","native_verified")}
        brief.update({k:row["root"][k] for k in ("id","seed","room","category","enc")})
        brief["verified"]=sum(z["verified"] for z in row.get("proofs",{}).values())
        brief["attempted"]=sum(z["routes"] for z in row.get("proofs",{}).values())
        compact.append(brief)
    return dict(file=pin(out),split=split,rows=compact,failure=data.get("failure"),wall=data.get("wall"))


def run(stage,processes):
    out=OUT/f"production-{stage}.json"
    source={k:read(OUT/f"{k}-entrances.json")["rooms"] for k in ("train","dev")}
    used=Counter()
    refs=[]
    roots=[]
    accepted=Counter()
    seen=set()
    failures=Counter()
    t=perf_counter()
    if stage=="pilot":
        cap={("train","paired",r):10 for r in ROOMS}|{("train","natural",r):7 for r in ROOMS}|{("dev","paired",r):7 for r in ROOMS}
    else:
        plan=read(OUT/"allocation.json")
        cap={(z["split"],z["kind"],z["room"]):z["max"] for z in plan["quotas"]}
    def progress():
        d=dict(stage=stage,files=refs,roots=roots,
               accepted={f"{s}/{k}/{r}":v for (s,k,r),v in accepted.items()},
               scanned={f"{s}/{r}":v for (s,r),v in used.items()},failures=failures,
               attempted=sum(z["attempted"] for e in refs for z in e["rows"]),
               verified=sum(z["verified"] for e in refs for z in e["rows"]),
               wall=perf_counter()-t)
        save(out,d)
        return d
    with ProcessPoolExecutor(processes,initializer=start) as pool:
        while time()+120<cutoff("production_stop"):
            batch=[]
            for s in ("dev","train"):
                for r in ROOMS:
                    flags={k:accepted[s,k,r]<cap.get((s,k,r),0) for k in ("paired","natural")}
                    remaining=sum(max(cap.get((s,k,r),0)-accepted[s,k,r],0) for k in flags)
                    if not remaining:continue
                    n=min(8 if s=="dev" else 15,remaining+2)
                    start_at=used[s,r]
                    jobs=source[s][r][start_at:start_at+n]
                    used[s,r]+=len(jobs)
                    batch.extend(pool.submit(produce,e,s,flags) for e in jobs)
            if not batch:break
            for f in batch:
                rec=f.result()
                refs.append(rec)
                if rec["failure"]:failures[rec["failure"].strip().splitlines()[-1]]+=1
                for z in rec["rows"]:
                    key=rec["split"],z["kind"],z["room"]
                    if z["id"] in seen or not z["native_verified"] or accepted[key]>=cap.get(key,0):continue
                    seen.add(z["id"])
                    accepted[key]+=1
                    roots.append(dict(z,split=rec["split"],file=rec["file"]))
            p=progress()
            print(stage,p["accepted"],p["verified"],round(p["wall"],1),"errors",sum(failures.values()),flush=True)
    p=progress()
    if stage=="pilot":
        assert sum(accepted.values())>=54 and p["verified"]>=.97*p["attempted"]
        # Reserve measured time for fit, full native play and archive. Counts
        # include the 1,024 verified old training roots as an explicit stratum.
        work=max(0,cutoff("production_stop")-time()-120)
        effective=len(roots)/max(1,p["wall"])*work*.86
        new_total=max(3072,min(5120,int(effective)-512))
        n_natural=round(new_total*.32)
        nq=[round(n_natural*.22),round(n_natural*.39)]
        nq.append(n_natural-sum(nq))
        tot=new_total-n_natural
        cq=[round(tot*.23),round(tot*.385)]
        cq.append(tot-sum(cq))
        allocated=[]
        for i,r in enumerate(ROOMS):
            allocated += [dict(split="train",kind="natural",room=r,max=nq[i]),
                          dict(split="train",kind="paired",room=r,max=cq[i]),
                          dict(split="dev",kind="paired",room=r,max=(104,204,204)[i])]
        save(OUT/"allocation.json",dict(pilot=sha(out),quotas=allocated,maximum_total=new_total+1024,
                                        pilot_roots=len(roots),rate=len(roots)/p["wall"],predicted=effective,draws=N))


if __name__=="__main__":
    a=ArgumentParser()
    a.add_argument("stage",choices=("pilot","main"))
    a.add_argument("--processes",type=int,default=10)
    args=a.parse_args()
    run(args.stage,args.processes)
