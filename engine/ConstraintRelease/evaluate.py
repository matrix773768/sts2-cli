"""Run the engineering gate, predeclared diagnostic roots and paired capability panels."""

import argparse
from collections import Counter

from contract import ASSET, EXE, OUT, RAW, bindings, freeze, read, sha, write
from crs_runtime import Policy, archived_dev, endpoint_signature, new_roots
from crs_panel import panel
from crs_diagnose import bind_tapes, certify, confirm_constraints, failure_cases, parallel, same_root, source_roots

GRID=[('A32','A',32),('K','K',32),('J24','J',24),('R24','R',24),('R40','R',40),('J40','J',40),('J64','J',64),('R64','R',64)]


def smoke():
    policy=Policy()
    for arm in ('J','R'):
        cases=archived_dev()[:5]
        outputs, clock, views = policy.run_arm(arm,[dict(q,one_step=True,detail=True) for q,_ in cases],40,True)
        print(arm, len(outputs),[w["search_log"][0]["stats"] for w in outputs],flush=True)


def gate():
    ex=read(OUT/'build.json')["executable"]
    assert sha(EXE)==ex["sha256"]
    base=new_roots('gate',20)
    sample=base[::max(1,len(base)//54)][:54]
    cases=[]
    for q,f in sample:
        acts=[a[1] for a in f["actions"]]
        for offset in sorted({0,min(5,len(acts)-1)}):
            cases.append(dict(q,prefix=q["prefix"]+acts[:offset],one_step=True,detail=True))
    extra=source_roots()['divergence']
    cases.extend(dict(q,one_step=True,detail=True) for q,_ in extra[::7])
    policy=Policy()
    records=[]
    certificates=[]
    traced=[]
    coverage=Counter()
    witnesses={}
    references={}
    for name in ('J','R'):
        for cap in (24,40,64):
            rows=cases if cap==40 else cases[::4]
            tasks=[dict(q,private_challenge=mode) for q in rows for mode in ('base','order','rng')]

            def run(chunk):
                waves,_,views=policy.run_arm(name,chunk,cap,True)
                assert len(waves)==len(views)==len(chunk)
                return list(zip(waves,views,strict=True))

            executed=parallel(run,tasks,12,12)
            counts=Counter()
            for i,q in enumerate(rows):
                variants=executed[i*3:i*3+3]
                raw=[w["search_log"][0] for w,_ in variants]
                physical=[w["rows"][0]["native"] for w,_ in variants]
                root_status=[view for _,view in variants]
                clean=[{k:v for k,v in m.items() if k not in ('generation_ns','scored')} for m in raw]
                assert clean[0]==clean[1]==clean[2] and root_status[0]==root_status[1]==root_status[2], (name,cap,q["seed"],len(q["prefix"]))
                assert physical[0]==physical[1]==physical[2]
                log=raw[0];st=log["stats"];limits=log["limits"]
                assert st["invalid"]==0 and st["steps"]<=limits["physical"] and st["logic_nodes"]<=limits["logical"]
                assert st.get("hypotheses_generated",0)<=limits["generated"] and st["hypotheses_attempted"]<=limits["attempted"]
                assert st["actor_forwards"]==1 and "actual_reveal" not in log and "committed_replan" not in log
                assert all(f["reason"] in ('rep12-draw','rep12-chance') for f in log["prefixes"])
                assert log["has_reference"]==any(c["reference"] for c in log["options"])
                assert st["candidate_C"]==sum(not c["end"].get("terminal") for c in log["options"])
                assert st["candidate_terminal"]==sum(bool(c["end"].get("terminal")) for c in log["options"])
                assert ("chosen" in log)==(log["has_reference"] and len(log["options"])>=2)
                query,answer=root_status[0]
                assert "uids" not in query["organize"] and "enemy_ids" not in query["organize"]
                changed=sum(n for _,n in query["organize"]["board"]["bag"])>=2
                counts.update(roots=1, hidden_order_opportunity=changed, candidate_routes=len(log["options"]),
                              rng_barrier=bool(log["prefixes"]),reference_missing=not log["has_reference"],
                              ref_failed_but_candidates=not log["has_reference"] and bool(log["options"]))
                counts.update(st)
                coverage.update(st)
                table={r["trial"]:r for r in log["trace"]}
                refkey=(cap,q["seed"],tuple(q["prefix"]))
                reference=(table[0]["path"],table[0]["exit"],log["has_reference"])
                if name=='J':references[refkey]=reference
                else:assert reference==references[refkey], refkey
                parents={r["trial"]:r for r in log["hypotheses"]}
                closed_shallow={tuple(t["path"]) for t in table.values() if len(t["changes"])<=1 and t["exit"] in ('terminal','boundary')}
                for c in log["options"]:
                    certificates.append((q,tuple(c["actions"]),[c["end"]]))
                    attempt=table[c["rank"]]
                    guard=parents.get(c["rank"],{}).get("identity_origin",[])
                    assert c["actions"][:len(guard)]==guard
                    if guard and not c.get("constraint_exit") and 'guarded_closed_route' not in witnesses:
                        witnesses['guarded_closed_route']=dict(q=q,guard=guard,trace=attempt,candidate=c,public=query["organize"])
                    deep=not c.get("constraint_exit") and attempt["cross_dimension"] and tuple(c["actions"]) not in closed_shallow
                    if deep:
                        counts.update(deep_unique_routes=1)
                        chain=[];ptr=attempt["trial"]
                        while ptr is not None:
                            node=parents[ptr];chain.append(node);ptr=node["parent"]
                        chain.reverse()
                        assert len(chain)>=3 and chain[-1]["changes"][:-1]==chain[-2]["changes"]
                        if 'recursive_different_route' not in witnesses or (attempt["anchor"] and not witnesses['recursive_different_route']["trace"]["anchor"]):
                            witnesses['recursive_different_route']=dict(q=q,chain=chain,trace=attempt,candidate=c,
                                public=query["organize"],shallow_routes=list(closed_shallow),actor=answer)
                for key in ('dynamic_add','dynamic_delete','nonroot_anchors','cache_hits','identity_guards','identity_origin_conflict','explicit_constraint_conflict','order_cycle',
                            'chance','no_C','required_card_missing','required_native_action_missing'):
                    count=st.get(key,0)+log["exits"].get(key,0)
                    if count and key not in witnesses:
                        witnesses[key]=dict(q=q,arm=name,cap=cap,log=log,public=query["organize"])
                traced.append(dict(arm=name,cap=cap,world=q["seed"],prefix=q["prefix"],
                                   hash=endpoint_signature(clean[0]),menus=len(log["options"]),physics=st["steps"],stats=st))
            records.append(dict(arm=name,cap=cap,stats=dict(counts)))
            print(name,cap,{k:counts[k] for k in ('roots','deep_unique_routes','dynamic_add','dynamic_delete','cache_hits','chance')},flush=True)
    # Across arms and caps, a physical tape and endpoint must always have the same meaning.
    unique={}
    for q,route,ep in certificates:
        key=(q["seed"],tuple(q["prefix"]),route)
        if key not in unique:unique[key]=(q,route,ep)
        else:
            expected=unique[key][2]
            if ep[0] not in expected:expected.append(ep[0])
    proof=certify(list(unique.values()))
    for key in ('recursive_different_route','guarded_closed_route'):
        if key in witnesses:
            record=witnesses[key];tape=record["candidate"]["actions"]
            physical,=bind_tapes([(record["q"],tape)])
            confirm_constraints(record["trace"]["changes"],tape,physical)
            record['physical_bindings']=physical
    path=RAW/'engineering-witnesses.json.gz'
    write(path,dict(witnesses=witnesses,checks=traced,forced=proof))
    seen=set(witnesses)
    required={'recursive_different_route','dynamic_add','dynamic_delete','nonroot_anchors','cache_hits','chance'}
    missing=required-seen
    passed=not missing and any(k in seen for k in ('explicit_constraint_conflict','order_cycle','required_card_missing','required_native_action_missing'))
    write(OUT/'engineering.json',dict(passed=passed,missing=sorted(missing),panels=records,certified_routes=len(proof),
         shared_reference_roots=len(references),required_witnesses=sorted(required),witnesses=sorted(seen),raw=bindings(path),native_exe=ex))
    assert passed, (missing,seen)


def run(task):
    freeze()
    if task=='smoke':smoke();return
    if task=='gate':gate();return
    evidence=read(OUT/'engineering.json')
    assert evidence["passed"] and evidence["native_exe"]["sha256"]==sha(EXE)
    if task=='diagnosis':
        sc=Policy()
        for tag,roots in source_roots().items():same_root(sc,roots,tag)
        panel('failure-cases',failure_cases(),[x for x in GRID if x[0] in ('A32','K','J40','R40')],True)
    elif task=='developer':
        panel('developer',archived_dev(),GRID)
    elif task=='supplement':
        # The size and configurations are fixed independently of developer outcomes.
        panel('supplement',new_roots('supplement',96),GRID)
    elif task=='open-curve':
        from open_curve import run as extra
        extra()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('task',choices=['smoke','gate','diagnosis','developer','supplement','open-curve'])
    run(parser.parse_args().task)
