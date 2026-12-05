"""Recover full open-search evidence while retaining both 12J policies verbatim."""
import argparse
from collections import Counter
import math

from review_paths import ARMS,FAST,LEARN,NEW,OLD,OUT,PINS,RAW,pinned,read,save,sha

POLICY=(
    "Read only the two completed 12J Hard histories and the associated sealed entrance list.",
    "In order: Boss rescue, Boss new death, Elite improvement, Elite degradation, both dead.",
    "For Elite categories require at least 10 HP difference.",
    "Prefer a previously unselected encounter, then largest absolute terminal HP gap, then increasing world and entrance offset.",
    "For both dead require physically different traces and a verified nonterminal C with player HP > 0 and summed positive enemy HP <= 15.",
    "Both-dead uses unused encounter first, then lower enemy HP, then increasing world and entrance offset.",
    "Key roots include first real divergent action, earlier commitment when present, strongest actual no-reference root with complete alternatives, later same-menu disagreement, late opportunity if both die, and the observed DeathBlow and delayed Shriek mechanisms."
)


def choose_cases():
    from assess import compile_rows
    panel=LEARN/"confirm-hard-panel.json.gz"
    seal=read(LEARN/"confirmation-seal.json")
    panel_hash=sha(panel)
    assert seal["panels"]["confirm-hard"]["sha256"]==panel_hash
    sources=[read(LEARN/f"confirm-hard-{a}.json") for a in ARMS]
    assert all(x["identity"]["panel"]==panel_hash and x["pending"]==0 for x in sources)
    first,second=[compile_rows(x["files"])[0] for x in sources]
    assert set(first)==set(second) and len(first)==512
    selected=[]
    quota=Counter()
    used=set()
    groups={i:[] for i in range(5)}
    for key,a in first.items():
        b=second[key]
        assert all(a[k]==b[k] for k in ("seed","offset","room","enc","entry","deck"))
        assert a["verified"] and b["verified"]
        d=b["hp"]-a["hp"]
        boss=a["room"]=="Boss"
        z=[]
        if boss and not a["win"] and b["win"]:
            z.append(0)
        if boss and a["win"] and not b["win"]:
            z.append(1)
        if not boss and d>=10:
            z.append(2)
        if not boss and d<=-10:
            z.append(3)
        opportunities=[]
        if not a["win"] and not b["win"] and a["actions"]!=b["actions"]:
            for arm,armrow in zip(ARMS,(a,b),strict=True):
                for step,c in armrow["C"]:
                    remain=sum(max(0,e["hp"]) for e in c["enemies"])
                    if c["hp"]>0 and 0<remain<=15 and step+1<len(armrow["actions"]):
                        opportunities.append(dict(arm=arm,step=step+1,boundary=step,enemy_hp=remain,hp=c["hp"]))
            if opportunities:
                z.append(4)
        for i in z:
            groups[i].append((key,a,b,d,opportunities))
    for group,items in groups.items():
        def rank(x):
            key,a,_,d,op=x
            return a["enc"] in used, min(t["enemy_hp"] for t in op) if group==4 else -abs(d),key
        key,a,b,d,op=min(items,key=rank)
        selected.append(dict(case=f"{group+1:02}",key=list(key),enc=a["enc"],selection=group,
                             candidates=len(items),first=next((i for i,(x,y) in enumerate(zip(a["actions"],b["actions"])) if x!=y),None),
                             hp=[a["hp"],b["hp"]],opportunities=op))
        used.add(a["enc"])
    assert len(used)==5 and all(x["first"] is not None for x in selected)
    return dict(base="2a9b6cd",source=panel_hash,rules=list(POLICY),cases=selected,
                evaluations=[sha(LEARN/f"confirm-hard-{a}.json") for a in ARMS]),(first,second)


def format_runtime():
    from pipeline import Lane,Native,p
    import pipeline
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    old=Lane("O96","compact")
    new=Lane("O96","compact")
    pins=read(LEARN/"confirmation-seal.json")["arms"]
    weight=next(x["weight"] for x in pins if x["name"]==NEW)
    oldpin=PINS["value"]
    pinned(oldpin)
    new.sc.model.load_state_dict(p.torch.load(pinned(weight),map_location="cpu",weights_only=False)["model"])
    engine=read(FAST/"build-compact.json")["O64"]
    assert sha(old.exe)==engine["sha256"] and old.exe==new.exe
    proof=pinned(PINS["greedy"])
    return p,dict(zip(ARMS,(old,new),strict=True)),Native(old.exe,True),proof,dict(
         old=oldpin,new=weight,compact=dict(path=engine["binary"],sha256=engine["sha256"]),
         independent=PINS["greedy"],actor=PINS["combat"])


def step_rank(row):
    # Rust uses total_cmp, descending, then input order. Signed zero is explicit.
    def key(i):
        value=row["logits"][i]
        assert math.isfinite(value)
        return (-value,-math.copysign(1.,value) if value==0 else 0,i)
    order=sorted(range(len(row["logits"])),key=key)
    return [dict(index=row["physical"][i][2],logit=row["logits"][i],prob=row["prob"][i]) for i in order]


def annotate(p,lane,worker,job,scorers):
    for scorer in scorers.values():
        scorer.clock=Counter()
    answers=[]
    def choose(q):
        if "c_menu" not in q:
            raise AssertionError("Fight only")
        public_menu={"c_menu":q["c_menu"],"deck":q["deck"]}
        scored={name:scorers[name].score(public_menu) for name in ARMS}
        values={name:v for name,(_,v) in scored.items()}
        ans={name:i for name,(i,_) in scored.items()}
        answers.append(dict(values=values,choice=ans,deck=q["deck"],future=q.get("future_packets",[])))
        return ans[lane.label],values[lane.label]
    w,menus,_=worker.run(job,choose,lane.outer,lane.clock)
    inbox=iter(answers)
    for m in w["search_log"]:
        if "chosen" in m or "score_only" in m:
            m["scoring"]=next(inbox)
    assert next(inbox,None) is None
    assert len(w["rows"])==w["steps"]
    return w,menus


def confirmed(p,w,menus,entry,archived,source,proof_exe):
    from pipeline import digest
    f,=w["settled"]
    action=[a[1] for a in f["actions"]]
    job=entry["job"]
    original,=p.sim([dict(job,open=True,search=False,witness=True,force=action,detail=False)],proof_exe)
    assert original["settled"]==w["settled"]
    assert original["hash"]==w["hash"]
    assert [x["board"] for x in original["rows"]]==[x["board"] for x in w["rows"]]
    assert [x["full_menu"] for x in original["rows"]]==[x["full_menu"] for x in w["rows"]]
    assert [w["cards"][k] for k in f["deck"]]==entry["deck"]==archived["deck"]
    assert (f["hp"],f["entry"],f["before"],f["win"],f["potions"],f["after"],f["cs"],f["actions"],w["status"])==(
        archived["hp"],entry["entry"],entry["before"],archived["win"],archived["potions"],archived["after"],archived["C"],archived["steps"],archived["status"])
    assert digest([(i,v) for _,i,v in menus])==archived["scores"]
    assert archived["offset"]==len(job["prefix"]) and w["world"]==job["seed"]
    assert len(w["rows"])==len(action)
    assert all((r["native"],r["action"])==(a[1],a[2]) and r["full_menu"][a[1]]==a[2]
               for r,a in zip(w["rows"],f["actions"],strict=True))
    return dict(native_hash=w["hash"],independent_hash=original["hash"],scores=archived["scores"],
                raw=source,fight=f,actions=action,verified=True)


def origins(w,at):
    for m in reversed(w["search_log"]):
        if m["step"]>at:
            continue
        if m["step"]==at:
            return m
        if "chosen" in m and at<m["step"]+len(m["options"][m["chosen"]]["actions"]):
            return m
    return None


def key_roots(case,full):
    first=case["first"]
    selected={}
    def add(arm,step,reason):
        path=tuple(full[arm]["verified"]["actions"][:step])
        if path not in selected:
            selected[path]=dict(arm=arm,step=step,reasons=[])
        if reason not in selected[path]["reasons"]:
            selected[path]["reasons"].append(reason)
    add(OLD,first,"first_divergence")
    earlier=[]
    for a in ARMS:
        root=origins(full[a]["run"],first)
        if root and root["step"]<first:
            earlier.append((root["step"],a))
    for n,a in sorted(set(earlier)):
        add(a,n,"commitment")
    barriers=[]
    value=[]
    for a in ARMS:
        for m in full[a]["run"]["search_log"]:
            if not m["has_reference"] and m["count"] and any(v.get("reference") for v in m["prefixes"]):
                barriers.append((-m["count"],m["step"],a))
            if m["step"]>first and "chosen" in m and m["scoring"]["choice"][OLD]!=m["scoring"]["choice"][NEW]:
                v=m["scoring"]["values"]
                i,j=(m["scoring"]["choice"][x] for x in ARMS)
                value.append((-(v[NEW][j]-v[NEW][i]+v[OLD][i]-v[OLD][j]),m["step"],a))
    if barriers:
        _,idx,a=min(barriers)
        add(a,idx,"reference_barrier")
    if value:
        _,idx,a=min(value)
        add(a,idx,"later_value_difference")
    if case["opportunities"]:
        o=min(case["opportunities"],key=lambda z:(z["enemy_hp"],z["step"],z["arm"]))
        add(o["arm"],o["step"],"late_bound")
    if case["enc"]=="WATERFALL_GIANT_BOSS":
        for arm in ARMS:
            rows=full[arm]["run"]["rows"]
            at=next(i for i,r in enumerate(rows) if any(e["intent"]=="DeathBlow" for e in r["board"]["enemies"]))
            add(arm,at,"death_blow")
    if case["enc"]=="TERROR_EEL_ELITE":
        rows=full[NEW]["run"]["rows"]
        at=next(i for i,r in enumerate(rows) if r["board"]["enemies"][0]["intent"]=="Stun")
        round_num=rows[at]["board"]["round"]
        at=next(i for i,r in enumerate(rows) if r["board"]["round"]==round_num)
        add(NEW,at,"shriek")
    return [dict(x,prefix=list(path),scene=f"S{i:02}") for i,(path,x) in enumerate(selected.items(),1)]


def trace_jobs(p,exe,base,options,barriers):
    """Use physical replay only to name the deterministic path and the blocked next action."""
    paths={tuple(o["actions"]):False for o in options}
    for v in barriers:
        if "prefix" in v:
            paths[tuple(v["prefix"])+(v["reveal_action"],)]=True
    jobs=[]
    for path,blocked in paths.items():
        if blocked:
            jobs.append(dict(base,prefix=base["prefix"]+list(path[:-1]),force=[path[-1]],witness=True,
                             search=False,open=True,one_step=True,detail=False))
        else:
            jobs.append(dict(base,force=list(path),witness=True,search=False,open=True,one_step=False,detail=False))
    worlds=p.sim(jobs,exe) if jobs else []
    traces={}
    accepted={}
    for (path,blocked),w in zip(paths.items(),worlds,strict=True):
        if blocked:
            # Recover exact pre-action bindings of preparation actions separately
            # using prefixes of the unaltered physical world.
            row,=w["rows"]
            assert row["native"]==path[-1]
            accepted[path]=[dict(board=row["board"],menu=row["full_menu"],action=row["action"],native=row["native"])]
        else:
            rows=w["rows"][:len(path)]
            assert [r["native"] for r in rows]==list(path)
            f=w["settled"][0] if w["settled"] else None
            cs=f["cs"] if f else w.get("unsettled_cs",[])
            end=next(x["end"] for x in options if tuple(x["actions"])==path)
            if end.get("terminal"):
                assert f and len(f["actions"])==len(path) and f["hp"]==end["hp"]
            else:
                assert [len(path)-1,end] in cs
            accepted[path]=[dict(board=r["board"],menu=r["full_menu"],action=r["action"],native=r["native"]) for r in rows]
    preceding={path[:k] for path,blocked in paths.items() if blocked for k in range(1,len(path))}
    out=p.sim([dict(base,prefix=base["prefix"]+list(x[:-1]),force=[x[-1]],witness=True,search=False,open=True,
                    one_step=True,detail=False) for x in sorted(preceding)],exe) if preceding else []
    for path,w in zip(sorted(preceding),out,strict=True):
        r,=w["rows"]
        assert r["native"]==path[-1]
        traces[path]=dict(board=r["board"],menu=r["full_menu"],action=r["action"],native=r["native"])
    return [dict(path=list(s),blocked=blocked,steps=([traces[s[:i]] for i in range(1,len(s))]+accepted[s]
                if blocked else accepted[s])) for s,blocked in paths.items()]


def restored(p,root,job,lane,worker,scorers,proof,full):
    ref=full[root["arm"]]["run"]["rows"][root["step"]]
    assert len(job["prefix"])>=full[root["arm"]]["verified"]["fight"]["entry_step"]
    fresh=dict(job,open=True,search=True,transition_limit=96,witness=True,one_step=True,detail=False)
    simple,_=annotate(p,lane,worker,fresh,scorers)
    packet,_=annotate(p,lane,worker,dict(fresh,future_features=True),scorers)
    a,=simple["search_log"]
    b,=packet["search_log"]
    row,=simple["rows"]
    assert row["board"]==ref["board"] and row["full_menu"]==ref["full_menu"] and row["logits"]==ref["logits"]
    assert packet["rows"][0]["board"]==row["board"] and packet["rows"][0]["native"]==row["native"]
    assert {k:v for k,v in a.items() if k not in ("generation_ns","scoring")}=={
        k:v for k,v in b.items() if k not in ("generation_ns","scoring")}
    if "scoring" in b:
        assert a["scoring"]["values"]==b["scoring"]["values"] and a["scoring"]["choice"]==b["scoring"]["choice"]
        futures=b["scoring"]["future"]
    else:
        futures=[]
        full_deck=full[root["arm"]]["entry"]["deck"]
        values={arm:scorers[arm].sc.values([x["end"] for x in a["options"]],full_deck) for arm in ARMS}
        a["offline_small_menu"]=values
    bound=trace_jobs(p,proof,job,a["options"],a["prefixes"])
    actual={}
    for name in ARMS:
        w=full[name]["run"]
        at=root["step"]
        if full[name]["verified"]["actions"][:at]==root["prefix"] and at<len(w["rows"]):
            r=w["rows"][at]
            assert (r["board"],r["full_menu"],r["logits"])==(row["board"],row["full_menu"],row["logits"])
            m=origins(w,at)
            if m and m["step"]==at:
                keys=("options","stats","has_reference","prefixes")
                assert all(m[k]==a[k] for k in keys)
            actual[name]=dict(step=at,native=r["native"],binding=r["action"],origin=m["step"] if m else None,
                              origin_chosen=m.get("chosen") if m else None,original_query=bool(m and m["step"]==at))
    return dict(root,board=row["board"],menu=row["full_menu"],actor=step_rank(row),search=a,
                futures=futures,traces=bound,actual=actual,fresh_old=row["native"],physical_recovery=True)


def without_timing(scene):
    clean={**scene,"search":{k:v for k,v in scene["search"].items() if k!="generation_ns"}}
    clean["futures"]=[{k:v for k,v in q.items() if k!="times"} if q is not None else None for q in scene["futures"]]
    return clean


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--case",choices=("01","02","03","04","05"))
    cli.add_argument("--reverify",action="store_true",help="Replay a saved witness and verify its deterministic fields")
    cli.add_argument("--refresh-scenes",action="store_true",help="Append new diagnostic scenes after replay verification")
    opt=cli.parse_args()
    plan,rows=choose_cases()
    p,lanes,worker,proof,ident=format_runtime()
    from engine_eval import new_entries
    entries,panel=new_entries("confirm-hard")
    assert panel==plan["source"]
    entries={(r["job"]["seed"],len(r["job"]["prefix"])):r for r in entries}
    for n,lane in lanes.items():
        lane.label=n
    locators={}
    for n in ARMS:
        for pin in read(LEARN/f"confirm-hard-{n}.json")["files"]:
            for index,r in enumerate(read(pinned(pin))["records"]):
                locators[n,r["seed"],r["offset"]]=dict(pin=pin,row=index)
    if (OUT/"selection.json").exists():
        prior=read(OUT/"selection.json")
        assert prior==plan or (opt.refresh_scenes and {**prior,"rules":plan["rules"]}==plan)
        if prior!=plan:
            save(OUT/"selection.json",plan)
    else:
        save(OUT/"selection.json",plan)
    try:
        for case in plan["cases"]:
            case_id=case["case"]
            if opt.case and case_id!=opt.case:
                continue
            target=OUT/f"case-{case_id}"
            evidence=target/"witness.json.gz"
            saved=read(evidence) if evidence.exists() else None
            if saved:
                assert saved["case"]==case
                if not (opt.reverify or opt.refresh_scenes):
                    continue
            key=tuple(case["key"])
            entry=entries[key]
            full={}
            for arm,history in zip(ARMS,rows,strict=True):
                q=dict(entry["job"],open=True,search=True,transition_limit=96,witness=True,
                       future_history=True,detail=False)
                run,menus=annotate(p,lanes[arm],worker,q,lanes)
                certified=confirmed(p,run,menus,entry,history[key],locators[(arm,)+key],proof)
                full[arm]=dict(run=run,verified=certified,entry=entry)
            roots=key_roots(case,full)
            scenes=[]
            for root in roots:
                q=dict(entry["job"],prefix=entry["job"]["prefix"]+root["prefix"])
                scenes.append(restored(p,root,q,lanes[OLD],worker,lanes,proof,full))
            if saved:
                assert saved["identity"]==ident and saved["entry"]==entry
                assert all(saved["full"][arm]["verified"]==full[arm]["verified"] for arm in ARMS)
                current=scenes[:len(saved["scenes"])] if opt.refresh_scenes else scenes
                for before,after in zip(saved["scenes"],current,strict=True):
                    assert without_timing(before)==without_timing(after)
                if len(current)!=len(scenes):
                    save(evidence,{**saved,"scenes":[*saved["scenes"],*scenes[len(current):]]})
            else:
                save(evidence,dict(case=case,identity=ident,entry=entry,full=full,scenes=scenes,
                                   panel_sha256=plan["source"]))
            print(case_id,case["key"],"scenes",len(scenes),[len(full[arm]["run"]["rows"]) for arm in ARMS],flush=True)
    finally:
        worker.close()


if __name__=="__main__":
    main()
