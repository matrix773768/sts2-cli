"""Reproduce, validate and publish the bounded REP-4A.1 acceptance run."""
from collections import Counter
import gzip
import json
import random
import shutil
import subprocess
from acceptance import check_returns, protection
from online_pool import EXE, FIXED, OUT, LIMITS, SOURCE, Draws, eligible, fingerprint, retain, validate
from session import (BANK, DEV, EXP, NATIVE, REPO, RESULT, REWARD, Workers, boot, develop,
                     export, np, prior, read, run_jobs, save, torch)

WORK=REPO.parent/"rep4a1-build"
RUN=WORK/"accept"

def load(path):
    return torch.load(path,map_location="cpu",weights_only=False)

def deployed(cp,dest):
    db,net,shadow,_=boot("B2")
    net.load_state_dict(cp["model"])
    export(net,shadow,dest,db)
    assert prior.digest(dest/"capacity.bin")==cp["weights"]
    return np.array([r[1] for r in db["rows"]])

def native_checks(start,end,fixed):
    dest=WORK/"contracts"
    dest.mkdir(exist_ok=True)
    mask=deployed(start,dest)
    restored=end["state"]["online_roots"]
    validate(restored)
    cases=[dict(seed=96200000+i,rng=91+i,task="A",sample=True,reward=REWARD) for i in range(8)]
    gen=random.Random(422)
    for label in "BC":
        for pool in (fixed,restored):
            for r in gen.sample(eligible(pool)[label],min(12,len(eligible(pool)[label]))):
                cases.append(dict(**r,task=label,rng=len(cases)+201,sample=True,reward=REWARD))
    checks=[]
    for exe in (NATIVE,EXE):
        save(dest/"jobs.json",cases)
        subprocess.run([exe,"collect",EXP.parent,dest],check=True)
        checks.append([prior.digest(dest/f) for f in ("episodes.json","rollout.bin")])
    assert checks[0]==checks[1]
    original=read(dest/"episodes.json")
    for j in cases:
        if j["task"]=="A": j["record_roots"]=True
        else: j["measure_prefix"]=True
    save(dest/"jobs.json",cases)
    subprocess.run([EXE,"collect",EXP.parent,dest],check=True)
    with_metadata=read(dest/"episodes.json")
    assert prior.digest(dest/"rollout.bin")==checks[0][1]
    for old,new in zip(original,with_metadata):
        assert all(new[k]==v for k,v in old.items())
        if "entries" in new:
            assert new["valid"] and new["task"]=="A"
    gae=check_returns([dest],mask)
    workers=Workers(EXE,EXP.parent,dest,4)
    try:
        workers.publish()
        jobs=[dict(**r,rng=i,task="C",sample=False,audit_root=True) for i,r in enumerate(restored)]
        audited,_=run_jobs(workers,jobs)
        assert len(audited)==len(restored)
        actual=develop(workers)
        old=next(d for d in read(RESULT/"B/development.json") if d["effective"]==147456)
        assert actual["episodes"]==old["episodes"]==start["state"]["evals"][-1]["episodes"]
        deployed(end,dest)
        workers.publish()
        assert develop(workers)["episodes"]==end["state"]["evals"][-1]["episodes"]
    finally:
        workers.close()
    bad=dict(cases[-1],record_roots=True)
    save(dest/"jobs.json",[bad])
    fault=subprocess.run([EXE,"collect",EXP.parent,dest],capture_output=True)
    assert fault.returncode and b"harvest" in fault.stderr
    return dict(disabled_byte_identical=checks[0],cases=len(cases),enabled_experience_identical=True,
        gae_max_abs=gae,dynamic_replayed=len(restored),invalid_recursive_exit=fault.returncode,
        archived_source_dev_96_exact=True,endpoint_dev_96_exact=True,guards=protection())

def capacity_test():
    # Pool management only; these synthetic keys never go through the game or PPO.
    stream=[dict(id=f"{a}/{i}",act=a,boss=(a if i==0 else (4 if a==3 and i==1 else 0)))
            for a in LIMITS for i in range(2*LIMITS[a])]
    kept=retain([],stream+stream)
    assert Counter(r["act"] for r in kept)==LIMITS
    assert sorted(r["boss"] for r in kept if r["boss"])==[1,2,3,4]
    return len(kept)

def main():
    source_path=RESULT/"B/best.pt"
    assert prior.digest(source_path)==SOURCE
    old=load(source_path)
    start=load(RUN/"decisions-147456.pt")
    end=load(RUN/"latest.pt")
    inter=load(RUN/"interrupted-172032.pt")
    for k in ("model","optimizer","cpu_rng","cuda_rng","rng","choose"):
        assert fingerprint(old[k])==fingerprint(start[k])
    assert old["state"]["seed"]==start["state"]["seed"]
    assert not start["state"]["online_roots"] and start["bank"]==end["bank"]==FIXED.read_bytes()
    identity=read(RUN/"identity-42.json")
    for k in ("model","optimizer","cpu_rng","cuda_rng","rng","choose","pool_rng"):
        assert fingerprint(inter[k])==identity["hashes"][k]
    assert fingerprint(inter["state"]["online_roots"])==identity["hashes"]["roots"]
    assert identity["seed"]==inter["state"]["seed"] and inter["state"]["total"]==172032
    fixed=json.loads(gzip.decompress(start["bank"]))["roots"]
    old_fixed=json.loads(gzip.decompress(BANK.read_bytes()))["roots"]
    assert [{k:r[k] for k in old_fixed[0]} for r in fixed[:len(old_fixed)]]==old_fixed
    known={r["id"] for r in fixed}
    rows=[read(RUN/f"update-{i:06d}.json") for i in range(37,49)]
    used={}
    live=set()
    accepted=Counter()
    acts={t:Counter() for t in "ABC"}
    for r in rows:
        c=r["curriculum"]
        assert c["committed_before"]==len(live)
        assert all(sum(r["acts"][t].values())==r["goal"][t] for t in "ABC")
        accepted.update(r["goal"])
        for t in "ABC": acts[t].update(r["acts"][t])
        for k,v in c["starts"].items():
            uses=used.setdefault(k,Counter())
            assert v["n"]==sum(v["roots"].values())
            if k.endswith("dynamic"):
                assert set(v["roots"])<=live and max(v["roots"].values(),default=0)<=1
            else:
                assert set(v["roots"])<=known
            uses.update(v["roots"])
        for key,_,_,_ in c["new_entries"]:
            assert key not in live and int(key.split("/")[0])>=start["state"]["seed"]
            live.add(key)
        assert len(live)==sum(c["retained"].values())  # acceptance stays below capacity
    final_roots=end["state"]["online_roots"]
    assert live=={r["id"] for r in final_roots}
    for r in rows:
        additions={v[0] for v in r["curriculum"]["new_entries"]}
        assert all(x["policy"]==r["curriculum"]["behavior"] for x in final_roots if x["id"] in additions)
    assert accepted==dict(A=24576,B=14745,C=9831)
    assert sum(accepted.values())==end["state"]["total"]-start["state"]["total"]==49152
    assert end["state"]["update"]-start["state"]["update"]==12
    starts={}
    for k,v in used.items():
        starts[k]=dict(draws=v.total(),unique_roots=len(v),unique_worlds=len({x.split("/")[0] for x in v}),
                       max_uses=max(v.values(),default=0),reused_draws=v.total()-len(v))
    assert starts["B/dynamic"]["draws"] and starts["C/dynamic"]["draws"]
    verify=native_checks(start,end,fixed)
    invocations=[read(p) for p in sorted(RUN.glob("invocation-*.json"))]
    assert [x["exit_code"] for x in invocations]==[75,0]
    end_wall=read(RUN/"endpoint.json")["wall_s"]
    external=sum(r["elapsed_s"] for r in invocations)
    out=dict(parent=SOURCE,model="B2",start=start["state"]["total"],end=end["state"]["total"],
        frames=accepted,acts=acts,executed=sum(r["executed"] for r in rows),starts=starts,
        dynamic_roots=len(live),dynamic_worlds=len({r["seed"] for r in final_roots}),
        dynamic_act=Counter(r["act"] for r in final_roots),dynamic_boss=Counter(r["boss"] for r in final_roots),
        replay_steps=sum(r["prefix_steps"] for r in rows),replay_worker_s=sum(r["curriculum"]["replay_worker_s"] for r in rows),
        wall_s=end_wall,inclusive_process_s=external,decisions_s=49152/end_wall,inclusive_process_rate=49152/external,
        collect_s=sum(r["collect_s"] for r in rows),parity_max=max(r["ppo"]["parity"] for r in rows),
        kl_range=[min(r["ppo"]["kl"] for r in rows),max(r["ppo"]["kl"] for r in rows)],
        statuses={t:dict(sum((Counter(r["statuses"][t]) for r in rows),Counter())) for t in "ABC"},
        start_dev={k:start["state"]["evals"][-1][k] for k in ("status","mean_floor","reach","boss_seen","boss_pass")},
        end_dev={k:end["state"]["evals"][-1][k] for k in ("status","mean_floor","reach","boss_seen","boss_pass")},
        source_recovery=read(RUN/"identity-36.json"),interruption=identity,supervision=invocations,
        capacity_test=capacity_test(),native=verify,first_win=end["state"]["first_win"],checkpoints={})
    for name in ("decisions-147456.pt","interrupted-172032.pt","latest.pt"):
        src=RUN/name
        if (OUT/name).exists() and prior.digest(OUT/name)!=prior.digest(src):
            raise FileExistsError("different archived checkpoint")
        shutil.copyfile(src,OUT/name)
        out["checkpoints"][name]=prior.digest(src)
    if end["state"]["first_win"]:
        shutil.copytree(RUN/"first-natural-A",OUT/"first-natural-A",dirs_exist_ok=True)
    save(OUT/"acceptance.json",out)
    (OUT/"updates.jsonl.gz").write_bytes(gzip.compress(b"\n".join(json.dumps(r,separators=(",",":")).encode() for r in rows),mtime=0))
    print(json.dumps({k:out[k] for k in ("frames","starts","dynamic_act","decisions_s")}),flush=True)

if __name__=="__main__": main()
