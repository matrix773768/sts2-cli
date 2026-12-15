"""Independent paired proof for each final boss, starting at one real map prefix.
The exchange follows the frozen rp_query protocol. Only rr_last and the progress
receipt extend it. Neither query resumes the main tree after battle.
"""
from cradle import *
from rp_query import *
from rp_marks import progress
from rp_run import put
from rp_probe import world,fixed,label

def measure(lab,seed,w,row,enemy,index=0,fold="guide",hp="full",stage=3):
    check()
    then=perf_counter()
    cpu=lab.cpu()
    state=row["ov_pre"]
    assert enemy and (enemy in enemies(state) or (state["act"]>=2 and enemy.endswith("_BOSS")))
    key,actor=keys(seed,state["act"],enemy,index,fold)
    assert actor!=seed and key!=actor
    assert state["act"]==3 and stage in (3,4)
    q=dict(rr_last=stage==4,act2_standard=state["act"]>=2,rp_glory=state["act"]==3,prefix=w["tape"][:row["step"]],enc=enemy,hp=hp,key=key)
    # Set the scheduler's key namespace separately. The actual restoration seed is unchanged.
    job=p.full(actor,infer=True,extended=True,outer_query=q,act2_chance=True)
    stream=lab.begin_exchange(job,ARM)
    req,score,extra,clocks=next(stream)
    try:
        result=lab.bridge.run(dict(req,seed=seed),score,extra,clocks)
    except RuntimeError:
        lab.bridge.err.flush()
        failure=(lab.bridge.work/"stderr").read_text(errors="replace")
        save(JOB/"query-rejections"/f"{time.time_ns()}.json.gz",dict(seed=seed,query=q,actor=actor,stderr=failure))
        raise
    try:
        stream.send(result)
    except StopIteration as done:
        world,data=done.value
    else:
        raise RuntimeError("unexpected second exchange")
    after=lab.cpu()
    lab.check=lab.glory_proof if state["act"]==3 else lab.outer_proof
    try:
        proof=runtime20.Lab.prove_battle(lab,seed,q,ARM,world,data)
    finally:
        lab.check=lab.outer_proof
    assert proof["verified"] and not proof["invalid"],proof["status"]
    src=proof["entry"]["source"]
    assert all(state[k]==src[k] for k in src), (src,state)
    tier="Boss" if proof["entry"]["room"]=="Boss" else "E"
    counts=validate_policy(dict(act=state["act"],tier=tier),
        dict(proof=dict(proof,seed=actor),search_offers=world["tp8_offers"]),"o96")
    f=proof["fight"]
    assigned=proof["entry"]["entry_hp"]
    assert assigned==proof["actual_proof"]["outer_root"]["entry_hp"]==proof["entry"]["entered"]["hp"]
    # Automatic start-of-combat effects can spend HP before the first player decision.
    assert f["entry"]==proof["entry"]["initial"]["board"]["hp"]==proof["actual_proof"]["entry"]
    assert f["entry"]==proof["actual_proof"]["outer_root"]["initial"]["board"]["hp"]
    label=dict(enemy=enemy,act=state["act"],step=row["step"],index=index,fold=fold,key=key,actor=actor,
        hp=hp,assigned=assigned,setup_loss=assigned-f["entry"],entry=f["entry"],
        exit=f["hp"],win=f["win"],loss=f["entry"]-f["hp"],total_loss=assigned-f["hp"],
        potions=f["potions"],physical=len(proof["actions"]),search=dict(counts),
        cpu_run=after-cpu,cpu_proof=lab.cpu()-after,wall=perf_counter()-then)
    assert proof["entry"]["rr_stage"]==stage
    board=proof["entry"]["initial"]["board"]
    first=[[x["kind"].split('"')[1],x["hp"],x["max_hp"]] for x in board["enemies"]]
    step,who,idx,units=world["rr_entries"][0]
    assert step==0 and all(x in units for x in first) and idx==stage and who==enemy
    last=None
    if not f["win"]:
        last=proof["actual_proof"]["ov_enemies"]
        assert last==world["rr_dead"] and proof["actual_proof"]["rr_round"]==world["rr_round"]
    mark=progress(enemy,first,last,f["win"])
    label.update(mark=mark,stage=stage,remaining=last,rounds=world.get("rr_round"))
    return dict(label=label,proof=proof,offers=world["tp8_offers"])



def study(tag):
    check()
    panel=read(JOB/"probe/old2/evidence.json.gz")["results"]
    for x in panel:
        start=next(y[6] for y in x["frames"] if y[2]==4)
        x["mark"]=progress(x["enemy"],start,x["dead"],False)
    roots=[max((x for x in panel if x["enemy"]==e),key=lambda x:x["mark"]["z"])
           for e in sorted({x["enemy"] for x in panel})]
    h=JOB/"assay"/tag
    lab=ReplayLab(VERSION,h/"runtime")
    rows=[]
    try:
        for a in roots:
            w=world(a)
            r=fixed(lab,a["seed"],w)
            duel=label(r)
            assert len(duel)==2 and duel[1]["z"]==a["mark"]["z"]
            link=put(h/f'{a["seed"]}-root.json.gz',r)
            print("root",a["seed"],duel[1]["z"],flush=True)
            near=[v for v in w["rows"] if v["ov_pre"]["act"]==3 and v["ov"]["kind"]=="route"
                 and v["step"]<duel[0]["step"]]
            for stage,m in enumerate(duel,3):
                for idx in range(3):
                    item=measure(lab,a["seed"],w,near[-1],m["enemy"],idx,"probe",stage=stage)
                    t=item["label"]
                    proof=put(h/f'{a["seed"]}-{stage}-{idx}.json.gz',item)
                    rows.append(dict(seed=a["seed"],root=link,ref=proof,**t))
                    print("assay",t["enemy"],idx,t["win"],t["mark"]["z"],flush=True)
        print(put(h/"summary.json",rows))
    finally:
        lab.close()


if __name__=="__main__":
    study(sys.argv[1])
