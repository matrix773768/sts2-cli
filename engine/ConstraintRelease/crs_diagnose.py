"""Common-root menus, independent candidate certificates and offline attribution."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from math import exp, log1p, sqrt
from statistics import mean

from contract import ASSET, OUT, PREV, PREV_BUILD, RAW, bindings, check_worlds, read, sha, write
from crs_runtime import Policy, endpoint_signature, p
from crs_panel import clustered

ARMS = ('A','K','J','R')


def previous_packet(name):
    index = read(PREV / (name + ".json"))
    pointer = index["artifact"]
    file = ASSET / pointer["path"]
    assert sha(file) == pointer["sha256"]
    return p.load(file)


def root_job(row, prefix):
    q = p.full(row["world"], task="C", pct=0, act=1, floor=row["floor"], room=row["room"],
               enc=row["enc"],boss=int(row["room"]=="Boss"),prefix=prefix,measure_prefix=True)
    check_worlds([q])
    return q


def source_roots():
    output={}
    for tag in ('general','divergence'):
        name='diagnostic-candidates'+('' if tag=='general' else '-divergence')
        packet=previous_packet(name)
        output[tag]=[(root_job(r,r["prefix"]),r["label"]) for r in packet["roots"]]
    return output


def failure_cases():
    output=[]
    for tag in ('diagnostic-case-index','diagnostic-case-index-D'):
        for case in previous_packet(tag):
            a=case["arms"]["A"]
            floor=a["states"][0]["floor"]
            q=root_job(dict(case,floor=floor),case["native_prefix"])
            output.append((q,dict(entry=case["entry_hp"],prior_arm=case["challenger"],prior_A_hp=a["hp"])))
    assert len(output)==18
    return output


def parallel(function,items,size=8,workers=12):
    with ThreadPoolExecutor(min(workers,max(1,(len(items)+size-1)//size))) as pool:
        return [record for result in pool.map(function,[items[i:i+size] for i in range(0,len(items),size)]) for record in result]


def certify(routes):
    """Check every distinct route at the archived root, even when it is ineligible for deployment."""
    if not routes:
        return []
    def block(chunk):
        jobs=[dict(q,force=list(tape),open=True,search=False,one_step=False,detail=False) for q,tape,_ in chunk]
        check_worlds(jobs)
        worlds=p.sim(jobs,p.wire.TEACH)
        result=[]
        for (q,tape,ends),w in zip(chunk,worlds,strict=True):
            f,=w["settled"]
            physical=[a[1] for a in f["actions"]]
            if physical[:len(tape)] != list(tape):
                raise AssertionError(dict(world=q["seed"],prefix=len(q["prefix"]),tape=tape,physical=physical))
            actual=next((b for step,b in f["cs"] if step+1==len(tape)),None)
            match=[]
            for before in ends:
                matched=len(physical)==len(tape) and f["hp"]==before["hp"] if before.get("terminal") else actual==before
                if not matched:
                    dst=OUT/f"failed-endpoint-{q['seed']}-{len(q['prefix'])}-{endpoint_signature(tape)[:8]}.json"
                    write(dst,dict(job=q,tape=tape,expected=before,actual=actual,actual_tape=physical,hp=f["hp"]))
                    raise AssertionError(dst)
                match.append(matched)
            result.append(dict(tape=list(tape), hp=f["hp"], win=f["win"], resources=f["after"],potions=f["potions"],
                               boundaries=len(match),actual_C=actual,actions=physical))
        return result
    return parallel(block,routes,10,16)


def bind_tapes(cases):
    """Use original physical instance labels in independent diagnostics only."""
    def block(chunk):
        jobs=[dict(seed=q["seed"],native_tape=q["prefix"]+list(tape)) for q,tape in chunk]
        check_worlds(jobs)
        out=[]
        results=p.wire.simulate(jobs,PREV_BUILD/'teacher-full.exe')
        for (q,tape),result in zip(chunk,results,strict=True):
            prefix=len(q["prefix"])
            public=[row for row in result["obs"] if row[0]>=prefix]
            assert len(public)==len(tape) and tuple(row[3] for row in public)==tuple(tape)
            root=public[0][4]
            played=[]
            for step,_,_,action,view in public:
                _,card,target=next(x for x in view["legal"] if x[0]==action)
                if card>=0:
                    played.append((view["uids"][card],view["enemy_ids"][target] if target>=0 else None,step-prefix))
            out.append(dict(known_cards=root["uids"][:len(root["board"]["hand"])],known_enemies=root["enemy_ids"],played=played))
        return out
    return parallel(block,cases,10,12)


def confirm_constraints(changes,tape,binding):
    first={}
    for card,target,step in binding["played"]:first.setdefault(card,(target,step))
    for change in changes:
        name, value = next(iter(change.items()))
        if name=='Use':
            card, use=value;assert (card in first)==use
        elif name=='Swap':
            dropped,added=value;assert dropped not in first and added in first
        elif name=='Target':
            card,target=value;assert first[card][0]==target
        elif name=='Before':
            a,b=value;assert first[a][1]<first[b][1]
        elif name=='Native':
            prefix,action=value;assert list(tape[:len(prefix)+1])==prefix+[action]
        else:
            assert name=='Unlock'


def actor_support(record, binding):
    """Compare frozen actor scores with actually deployed benchmark routes after the fact."""
    query,actor=record
    hand=binding["known_cards"]
    foes=binding["known_enemies"]
    played={}
    for card,target,step in binding["played"]:played.setdefault(card,(target,step))
    intended=set(hand)&set(played)
    signs=[]
    use_loss=[]
    expected=[]
    greedy=[]
    for slot,card in enumerate(hand):
        adjustment=lambda s: sum(a*b for a,b in zip(actor["joint"][slot],s))/sqrt(max(1,slot))
        label=1 if card in intended else -1
        condition=actor["use_score"][slot]+adjustment(signs)
        proposal=actor["use_score"][slot]+adjustment(greedy)
        expected.append(proposal)
        greedy.append(1 if proposal>=0 else -1)
        signs.append(label)
        miss=-label*condition
        use_loss.append(max(miss,0)+log1p(exp(-abs(miss))))
    slots=[i for i,c in enumerate(hand) if c in intended]
    known={c:i for i,c in enumerate(hand)}
    live=[i for i,e in enumerate(query["organize"]["board"]["enemies"]) if e["hp"]>0]
    order_values=[]
    target_values=[]
    dot=lambda a,b: sum(x*y for x,y in zip(a,b))
    for c,(target,step) in played.items():
        if c not in known:continue
        i=known[c]
        order_values.extend(actor["order"][i][known[d]] for d,(_,following) in played.items() if d in known and step<following)
        if len(live)<=1 or target not in foes or foes.index(target) not in live:continue
        scores=[]
        for j in live:
            t=actor["target"][i][j]
            t+=0.2*mean(dot(actor["set_key"][slot],actor["enemy_key"][j]) for slot in slots)
            for d,(other,earlier) in played.items():
                if earlier>=step or other!=foes[j] or d not in known:continue
                t+=0.23*(dot(actor["previous_query"][i],actor["previous_card"][known[d]])+
                         dot(actor["previous_query"][i],actor["previous_enemy"][j]))
            scores.append((j,t))
        actual=dict(scores)[foes.index(target)]
        target_values.append(max(t for _,t in scores)-actual)
    return dict(use_loss=mean(use_loss) if use_loss else 0, exact_set=all(x==y for x,y in zip(signs,greedy)),
                intended=sorted(intended),used_after_root=sorted(set(played)-set(hand)),conditional_margins=expected,
                conditional_target_gaps=target_values,learned_order_margins=order_values)


def menus_at(sc,jobs,arms=ARMS,cap=40):
    result={}
    for arm in arms:
        def one(chunk):
            outcomes,_,views=sc.run_arm(arm,chunk,cap,True)
            if arm in ('J','R'):
                assert len(views)==len(chunk)
                return list(zip(outcomes,views,strict=True))
            return [(w,None) for w in outcomes]
        result[arm]=parallel(one,jobs,10)
    return result


def same_root(sc, tagged, tag):
    jobs=[dict(q,one_step=True,detail=True) for q,_ in tagged]
    outputs=menus_at(sc,jobs)
    positions=[]
    trials=[]
    archive=[]
    for i,(q,(_,role)) in enumerate(zip(jobs,tagged,strict=True)):
        union={}
        arms={}
        public=outputs['A'][i][0]["rows"][0]["board"]
        for arm in ARMS:
            w,response=outputs[arm][i]
            assert w["rows"][0]["board"]==public
            m,=w["search_log"]
            candidates=m["options"]
            deployment=m.get("chosen")
            picked=tuple(candidates[deployment]["actions"]) if deployment is not None else (w["rows"][0]["native"],)
            union.setdefault(picked,[])
            scores=m.get("scored",{}).get("raw",[])
            for c in candidates:
                possible=union.setdefault(tuple(c["actions"]),[])
                if c["end"] not in possible:possible.append(c["end"])
            arms[arm]=dict(menu=m, scores=scores, physical_pick=picked, deployed=deployment is not None, root_actor=response)
        for tape,ends in union.items():
            positions.append(i)
            trials.append((q,tape,ends))
        archive.append(dict(q=q, role=role, public=public, arms=arms, proof=[]))
    for i,result in zip(positions,certify(trials),strict=True):
        archive[i]["proof"].append(result)
    bind_cases=[]
    bind_index=[]
    for i,record in enumerate(archive):
        for arm in ('A','K'):
            selected=record["arms"][arm]
            if selected["deployed"]:
                bind_cases.append((record["q"],selected["physical_pick"]))
                bind_index.append((i,arm))
    for (i,arm),binding in zip(bind_index,bind_tapes(bind_cases),strict=True):
        record=archive[i]
        support=actor_support(record["arms"]["R"]["root_actor"],binding)
        record.setdefault("reference_labels",{})[arm]=dict(binding=binding,actor=support)
    path=RAW/("menus-"+tag+".json.gz")
    write(path,archive)
    write(OUT/("menus-"+tag+".json"),dict(summary(archive),artifact=bindings(path)))
    print(tag,len(archive),len(trials),flush=True)


def summary(archive):
    counters={k:Counter() for k in ARMS}
    errors=defaultdict(list)
    exact=defaultdict(list)
    deployment_gaps=defaultdict(list)
    best_pairs=defaultdict(list)
    priors=defaultdict(list)
    for root in archive:
        common={tuple(m["tape"]):m["hp"] for m in root["proof"]}
        best={}
        projected={}
        for base,current in root.get("reference_labels",{}).items():
            support=current["actor"]
            baseline=tuple(root["arms"][base]["physical_pick"])
            known=support["intended"]
            static=root["arms"]["J"]["menu"]
            attempted={t["trial"] for t in static["trace"]}
            proposals=[s["trial"] for s in static["hypotheses"] if s["static_members"]==known]
            priors[base].append(dict(support,static_subset_proposed=bool(proposals),
                 static_subset_tried=any(x in attempted for x in proposals),
                 static_exact_closed=any(tuple(c["actions"])==baseline for c in static["options"]),
                 recursive_exact_closed=any(tuple(c["actions"])==baseline for c in root["arms"]["R"]["menu"]["options"])))
        for k,run in root["arms"].items():
            m=run["menu"]
            count=counters[k]
            rows=[tuple(c["actions"]) for c in m["options"]]
            cs={endpoint_signature(c["end"]) for c in m["options"] if not c["end"].get("terminal")}
            projected[k]=cs
            count.update(queries=1,full_routes=len(rows),native_C=len(cs),distinct_terminal=sum(bool(c["end"].get("terminal")) for c in m["options"]),
                         deployed=int(run["deployed"]),no_candidates=int(not rows),no_reference=int(not m.get("has_reference")),
                         unavailable_with_candidates=int(len(rows)>=2 and not m.get("has_reference")))
            count.update(m["stats"])
            count.update({"exit_"+tag:value for tag,value in m.get("exits",{}).items()})
            for base in ('A','K'):
                if root["arms"][base]["deployed"]:
                    size = root["arms"][base]["menu"]["options"][root["arms"][base]["menu"]["chosen"]]["end"]
                    route = tuple(root["arms"][base]["physical_pick"])
                    count[base+"_deploy_roots"]+=1
                    count[base+"_same_physical_route"]+=route in rows
                    count[base+"_same_public_endpoint"]+=any(c["end"]==size for c in m["options"])
                    count[base+"_same_first_action"]+=any(tape[0]==route[0] for tape in rows)
            if rows:
                values=[common[tape] for tape in rows]
                best[k]=max(values)
                actual=common[tuple(run["physical_pick"])]
                if run["deployed"]:errors[k].append(max(values)-actual)
                if run["scores"]:
                    assert len(values)==len(run["scores"])
                    guessed=m["chosen"] if run["deployed"] else m["score_only"]
                    exact[k].append(max(values)-values[guessed])
                    if not run["deployed"]:deployment_gaps[k].append(values[guessed]-actual)
                    for i,(hp,score) in enumerate(zip(values,run["scores"],strict=True)):
                        for before,estimated in zip(values[:i],run["scores"][:i],strict=True):
                            if before != hp:
                                count["ordered_pairs"]+=1
                                count["order_correct"]+=(hp-before)*(score-estimated)>0
        if 'J' in best and 'R' in best:best_pairs['R-J'].append((root["q"]["seed"],best['R']-best['J']))
        counters['J']["unique_vs_other"]+=len(projected['J']-projected['R'])
        counters['R']["unique_vs_other"]+=len(projected['R']-projected['J'])
    return dict(roots=len(archive), routes=sum(len(r["proof"]) for r in archive),
        all_native=True, arms={k:dict(counts=dict(v),deployed_shortfall=mean(errors[k]) if errors[k] else None,
                 score_argmax_shortfall=mean(exact[k]) if exact[k] else None,
                 blocked_prediction_advantage=mean(deployment_gaps[k]) if deployment_gaps[k] else None)
                for k,v in counters.items()},
        menu_ceiling={k:clustered([w for w,_ in v],[hp for _,hp in v]) for k,v in best_pairs.items()},
        prior_support={k:dict(roots=len(rows),conditional_use_loss=mean(r["use_loss"] for r in rows),
            roots_with_generated=sum(bool(r["used_after_root"]) for r in rows),
            selected_target_slots=sum(len(r["conditional_target_gaps"]) for r in rows),
            target_is_actor_top=sum(g<=1e-6 for r in rows for g in r["conditional_target_gaps"]),
            selected_order_pairs=sum(len(r["learned_order_margins"]) for r in rows),
            soft_conflicting_orders=sum(g<=-0.7 for r in rows for g in r["learned_order_margins"]),
            **{field:sum(r[field] for r in rows) for field in ('exact_set','static_subset_proposed','static_subset_tried','static_exact_closed','recursive_exact_closed')})
            for k,rows in priors.items()},
        oracle="One realized frozen U5313 continuation per certified action tape. Used after scoring for retrospective diagnosis only.")
