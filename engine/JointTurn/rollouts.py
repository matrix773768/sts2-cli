"""Frozen arm execution, native tape audit and resource-complete compact receipts."""
from common import *
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
from collections import Counter
import shutil,tempfile
p,study,runtime_gate=attach_runtime()
from joint_organizer import Organizer
import orjson as j
OPEN=p.BASE_EXE;ORIGINAL_PROBE=p.EXE
SPLITS={"gate":(4291000000,32),"dev":(4291100000,80),"pilot":(4291200000,128),"formal_battle":(4291300000,128),"formal_run":(4291400000,8192)}
p.worlds.DATA=RAW/"roots";p.worlds.SPLITS=SPLITS
P10_EXE=ASSET/"engine-builds/rep12d-probe-v1/target/release/rep12d_probe.exe"

class Scorer:
    def __init__(self,checkpoint=None,reveal_margin=1.1,order_margin=.4):
        self.value=p.value();self.outer=p.native.scorer()
        self.organizer=Organizer(checkpoint,reveal_margin,order_margin) if checkpoint else None
        self.k=None
    def policy(self,arm):
        if arm in ("A","B","C","D","S","T","U","E","F"):
            exe={"A":OPEN,"E":ORIGINAL_PROBE,"F":P10_EXE,"U":p.wire.TEACH}.get(arm,EXE)
            return exe,self.outer,self.value,self.organizer
        if self.k is None:
            self.k=study.Policy("K1");runtime_gate.apply(self.k,read(study.OUT/"final-seal.json"))
        return self.k.exe,self.outer,self.k.value,self.k.actor
    def run(self,arm,jobs,limit=32,detail=False,alpha=None):
        exe,outer,value,organize=self.policy(arm)
        judge=p.Judge(value,(.1 if arm=="E" else 0.) if alpha is None else alpha,detail)
        if arm=="F":
            from revised_probe import ProbeJudge
            judge=ProbeJudge(value,.1 if alpha is None else alpha,detail)
        jobs=[dict(q,open=True,search=arm!="U",combo=arm=="K",probe=arm in ("E","F"),transition_limit=32,limit=limit,
                   **({"rep12d":arm} if arm in ("B","C","D","S","T") else {})) for q in jobs]
        clocks=Counter();receipts=[];views=[]
        with tempfile.TemporaryDirectory(dir=RAW) as folder:
            wd=Path(folder)
            for key in ("capacity.bin","capacity.json"):shutil.copyfile(p.native.W/key,wd/key)
            (wd/"jobs.json").write_bytes(j.dumps(jobs))
            with (wd/"stderr").open("wb") as err, subprocess.Popen([exe,"collect",REPO/"experiments",wd],cwd=REPO,env=dict(os.environ,REP6B_OUTSIDE=str(p.native.OUTSIDE)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
                try:
                    for line in proc.stdout:
                        if not line.startswith(b"{"):continue
                        quest=j.loads(line)
                        if "organize" in quest:
                            t=time.perf_counter_ns();c=time.thread_time_ns()
                            ans=organize(quest["organize"],quest)
                            clocks.update(actor_calls=1,actor_ns=time.perf_counter_ns()-t,actor_cpu_ns=time.thread_time_ns()-c,public_request_bytes=len(line),actor_entity_inputs=len(quest["organize"].get("board",{}).get("hand",[])))
                            if isinstance(organize,Organizer):
                                clocks.update(actor_encode_ns=organize.local.encode_ns,actor_forward_ns=organize.local.forward_ns,
                                    actual_public_board_builds=1,actor_refresh_calls=quest["mode"]=="refresh")
                            if detail:views.append([quest,ans])
                        elif "c_menu" in quest:
                            t=time.perf_counter_ns()
                            ans=judge(quest);row=judge.rows[-1];row["rpc_candidates"]=len(quest["c_menu"])
                            clocks.update(C_rpc=1,C_wall_ns=time.perf_counter_ns()-t,C_request_bytes=len(line))
                            receipts.append(row)
                            if detail and arm in ("E","F"):views.append([quest,ans])
                        else:ans=outer(quest);clocks.update(outer_rpc=1)
                        proc.stdin.write(j.dumps(ans)+b"\n");proc.stdin.flush()
                    if proc.wait():
                        dst=RAW/"failures"/f"native-{arm}-{time.time_ns()}.json"
                        write(dst,dict(jobs=jobs,stderr=(wd/"stderr").read_text(errors="replace")[-12000:]))
                        raise RuntimeError(dst)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait()
            worlds=j.loads((wd/"episodes.json").read_bytes())
        it=iter(receipts)
        for w in worlds:
            for m in w["search_log"]:
                if "chosen" in m or "score_only" in m:
                    row=next(it)
                    if arm in ("B","C","D","S","T"):
                        indices=list(range(len(m["options"]))) if m["has_reference"] else [i for i,o in enumerate(m["options"]) if o["actions"][0]==m["actor_witness"]["first"]]
                        assert len(indices)==row["rpc_candidates"] and indices[row["chosen"]]==m["chosen"]
                        m["scored_indices"]=indices
                    else:assert row["chosen"]==m.get("chosen",m.get("score_only"))
                    m["scored"]=row
        assert next(it,None) is None
        return worlds,dict(clocks),views

def menu_data(w,compact=False):
    tally=Counter();menus=[];pending=None
    for m in w.get("search_log",[]):
        stats=m["stats"];tally.update(queries=1,generation_ns=m["generation_ns"],menu_C=len(m["options"]),zero_candidates=int(not m["options"]),**stats)
        if pending:
            turn,step,card=pending
            if turn==m["turn"]:
                tally.update(replanned=1,replan_candidates=len(m["options"]),replan_transitions=stats.get("steps",0),replan_nonempty=bool(m["options"]))
                m["after_reveal_step"]=step
                m["after_reveal_card"]=card
            pending=None
        if "actual_reveal" in m:
            pending=(m["turn"],m["step"],m.get("revealed_card"))
            tally["reveal_checks"]+=stats.get("steps",0)
            if m.get("revealed_card")=="ShrugItOff":tally["shrug_reveals"]+=1
        if "proposals" in m:
            for dim,n in m["proposals"].items():tally["proposed_"+dim]+=n
        for t in m.get("trace",[]):
            dim=t.get("dimension")
            if dim:
                tally["attempted_"+dim]+=1;tally["physical_"+dim]+=t["steps"]
                if t["exit"] in ("terminal","boundary"):tally["completed_"+dim]+=1
                if t["refreshed"]:tally["refreshed_paths"]+=1
        if "reference_exit" in m:tally["reference_"+m["reference_exit"]]+=1
        if m.get("comparable",len(m["options"]) if m.get("has_reference") else 0)>=2:
            tally["comparable"]+=1
        if "chosen" in m:
            tally["deployed"]+=1
            selected=m["options"][m["chosen"]]
            tagged=next((t.get("dimension") for t in m.get("trace",[]) if t["trial"]==selected["rank"]),None)
            if tagged:tally["deployed_"+tagged]+=1
            if not m.get("has_reference"):tally["no_reference_deployed"]+=1
            elif not m["options"][m["chosen"]].get("reference"):tally["interventions"]+=1
        if m.get("fallback"):tally["fallbacks"]+=1
        if "committed_replan" in m:tally["committed_replan"]+=1
        score=m.get("scored")
        if score:tally.update(score["cost"])
        if compact:
            q={k:v for k,v in m.items() if k not in ("options","scored","plans")}
            q["candidates"]=[o["actions"] for o in m["options"]]
            if score:q["scores"]=[score["raw"],score["probe"]]
            menus.append(q)
        else:menus.append(m)
    return tally,menus

def run_block(arm,first,n,stage,sc,limit):
    start=time.perf_counter()
    jobs=[p.full(i,infer=True,extended=True) for i in range(first,first+n)]
    worlds,clock,_=sc.run(arm,jobs,limit)
    simulation=time.perf_counter()-start;t=time.perf_counter()
    trajectories=[p.native.compact(w) for w in worlds]
    checked=p.tape_audit.verify(trajectories,p.AUDIT)
    audit=time.perf_counter()-t
    rows=[]
    for w,c,proof in zip(worlds,trajectories,checked):
        assert w["status"]==proof["status"] or proof["status"]=="Open" and w["status"] not in ("Boss1Clear","Death"),(arm,w["world"],w["status"],proof["status"])
        counts,menus=menu_data(w,True)
        for m in menus:
            if "chosen" in m:
                plan=m["candidates"][m["chosen"]]
                actual=c["tape"][m["step"]:m["step"]+len(plan)]
                if actual!=plan:
                    # The collector can stop at its frozen 2,500-action run cap
                    # with a legal queued suffix. Every executed step must still
                    # match the selected plan and the independent native tape.
                    cap=(w["status"]=="Truncated" and proof["status"]=="Open" and len(c["tape"])==2500)
                    assert cap and 0<len(actual)<len(plan) and actual==plan[:len(actual)],(arm,w["world"],m["step"])
                    assert m["step"]+len(actual)==2500
                    counts["censored_candidate_suffix"]+=1
                    m["censored_actions"]=len(plan)-len(actual)
            if "actual_reveal" in m:assert c["tape"][m["step"]]==m["actual_reveal"]
            if "committed_replan" in m:assert c["tape"][m["step"]]==m["committed_replan"]
        f=w["settled"]
        rows.append(dict(world=w["world"],clear=w["status"]=="Boss1Clear",reached=proof["boss_hp"] is not None,boss_hp=proof["boss_hp"],
            elites=proof["elites"],loss=proof["loss"],potions=sum(proof["drinks"]),status=w["status"],cost=dict(counts),
            fights=len(f),hash=proof["hash"],actions=c["tape"],settlements=proof["settlements"],menus=menus,
            permanent=[dict(entry_deck=[w["cards"][i] for i in r["deck"]],
                settled_deck=[w["cards"][i] for i in r["after_deck"]] if "after_deck" in r else None,
                settlement=r["after"],entry=r["before"]) for r in f],
            resources_at_last_settlement=dict(max_hp=f[-1]["after"][0],gold=f[-1]["after"][1],relics=len(f[-1]["after"][2]),
                potions=len(f[-1]["after"][3]),battle_entry_deck=len(f[-1]["deck"])) if f else None,
            drinks=proof["drinks"],discarded=proof["discarded"]))
    p.dump(RAW/stage/arm/f"{first}.json.gz",dict(seconds=simulation,audit_seconds=audit,clock=clock,rows=rows,native_verified=True,
      policy=dict(arm=arm,limit=limit)))

def battle_block(arm,batch,chunk,stage,sc,limit):
    t=time.perf_counter();jobs=[x[0] for x in batch];worlds,clock,_=sc.run(arm,jobs,limit);execution=time.perf_counter()-t
    restore=[];rows=[]
    for w,(q,base) in zip(worlds,batch):
        f,=w["settled"];assert f["entry"]==base["entry"] and f["enc"]==base["enc"]
        actions=[a[1] for a in f["actions"]]
        restore.append(dict(q,force=actions,search=False,open=True))
        counts,menus=menu_data(w,True)
        for m in menus:
            if "chosen" in m:
                plan=m["candidates"][m["chosen"]]
                assert actions[m["step"]:m["step"]+len(plan)]==plan
            if "actual_reveal" in m:assert actions[m["step"]]==m["actual_reveal"]
            if "committed_replan" in m:assert actions[m["step"]]==m["committed_replan"]
        rows.append(dict(world=w["world"],entry_step=len(q["prefix"]),floor=q["floor"],room=f["room"],enc=f["enc"],hp=f["hp"],entry=f["entry"],
            win=f["win"],potions=f["potions"],cost=dict(counts),actions=actions,C=[x[0] for x in f["cs"]],menus=menus,source=q["prefix"],after=f["after"]))
    t=time.perf_counter();actual=p.sim(restore,p.wire.TEACH)
    for row,w in zip(rows,actual):
        f,=w["settled"]
        assert (row["hp"],row["win"],row["potions"],row["actions"],row["C"])==(f["hp"],f["win"],f["potions"],[x[1] for x in f["actions"]],[x[0] for x in f["cs"]])
    p.dump(RAW/stage/arm/f"{chunk:04}.json.gz",dict(rows=rows,native_verified=True,seconds=execution,audit_seconds=time.perf_counter()-t,clock=clock,policy=dict(arm=arm,limit=limit)))
