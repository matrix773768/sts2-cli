"""Conditional enemy assays, independent from natural execution. No write-back to the driver."""
from rp_lab import *
from tp8_validate import validate_policy
import runtime20

ELITES = {
    "HIVE":["DECIMILLIPEDE_ELITE","ENTOMANCER_ELITE","INFESTED_PRISMS_ELITE"],
    "Overgrowth":["BYGONE_EFFIGY_ELITE","BYRDONIS_ELITE","PHROG_PARASITE_ELITE"],
    "Underdocks":["PHANTASMAL_GARDENERS_ELITE","SKULKING_COLONY_ELITE","TERROR_EEL_ELITE"]
}


def enemies(state, boss=None):
    if state["act"]==3:
        return ["KNIGHTS_ELITE","MECHA_KNIGHT_ELITE","SOUL_NEXUS_ELITE",boss]
    return ELITES["HIVE" if state["act"]==2 else state["region"]]+[boss or state["boss"]]


def inspect(lab,seed,w,row):
    if row["ov_pre"]["act"]==3:
        info,=lab.audit_extra.check([dict(seed=seed,act2_replay=w["tape"][:row["step"]])])
        assert info["end"]==row["ov_pre"] and info["glory"] in ("AEONGLASS_BOSS","QUEEN_BOSS","TEST_SUBJECT_BOSS")
        return enemies(row["ov_pre"],info["glory"])
    r,=lab.inspector.check([p.full(seed,outer_inspect=w["tape"][:row["step"]])])
    x=r["outer_inspect"]
    state=row["ov_pre"]
    assert all(state[k]==x["source"][k] for k in ("hp","max","gold","deck","instances","native_counters","floor","act"))
    catalog=enemies(state,x["pool"]["boss"])
    assert sorted(catalog[:3])==sorted(x["pool"]["elite"]) and catalog[-1] and catalog[-1]==x["source"]["boss"]
    return catalog


def keys(seed, act, enemy, index, fold):
    # Common keys across builds from this ancestor. Neither stream is the physical world.
    domain=["rp0-measure-v1",seed,act,enemy,index,fold]
    return int(sig(domain+["battle"])[:16],16),int(sig(domain+["actor"])[:8],16)


def measure(lab,seed,w,row,enemy,index=0,fold="guide",hp="full"):
    check()
    then=perf_counter()
    cpu=lab.cpu()
    state=row["ov_pre"]
    assert enemy and (enemy in enemies(state) or (state["act"]>=2 and enemy.endswith("_BOSS")))
    key,actor=keys(seed,state["act"],enemy,index,fold)
    assert actor!=seed and key!=actor
    q=dict(act2_standard=state["act"]>=2,rp_glory=state["act"]==3,prefix=w["tape"][:row["step"]],enc=enemy,hp=hp,key=key)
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
    return dict(label=label,proof=proof,offers=world["tp8_offers"])


if __name__=="__main__":
    version,tag,source=sys.argv[1:]
    home=JOB/"query"/tag
    lab=ReplayLab(version,home/"runtime")
    try:
        r=read(JOB/source)
        w=r["world"]
        runs=[]
        for act in [1,2,3]:
            rows=[x for x in w["rows"] if x["ov_pre"]["act"]==act and x["ov"]["kind"]=="route"]
            if not rows:
                continue
            row=rows[-1]
            print(act,row["ov_pre"]["boss"],row["ov_pre"]["region"],flush=True)
            for enemy in inspect(lab,r["seed"],w,row):
                item=measure(lab,r["seed"],w,row,enemy)
                runs.append(item["label"])
                save(home/f"{act}-{enemy}.json.gz",item)
                print(enemy,runs[-1]["exit"],runs[-1]["wall"],flush=True)
        save(home/"summary.json",runs)
    finally:
        lab.close()
