"""One REP-3B on-policy update per new architecture. No training scheduler."""
import ctypes
import gzip
import io
import json
import random
import subprocess
import sys
import time
from unittest.mock import patch

import numpy as np
import torch

from verify_capacity import MODES, FORMS, WORK, EXP, batch, model, load_data, reference
from inputs import INPUT_KEY
import ppo as prior

EXE=WORK.parent/"rep0-probe-build/target/release/rep3c.exe"


def collect(directory,jobs):
    prior.save(directory/"jobs.json",jobs)
    subprocess.run([EXE,"collect",EXP.parent,directory],check=True)
    return json.loads((directory/"episodes.json").read_bytes())


def resume_check(net,opt,path,db,directory,rng,chooser,next_seed):
    # Restore policy, optimizer, generators and a real native deterministic trajectory.
    net.export(directory,db)
    digest=prior.digest(directory/"capacity.bin")
    jobs=[dict(seed=91300000,rng=91300000,sample=False)]
    before=collect(directory,jobs)
    seal=[net.mode,INPUT_KEY,db["key"],db["graph_key"],prior.digest(EXE),prior.digest(prior.HERE/"ppo.py")]
    prior.atomic(path,dict(model=net.state_dict(),optimizer=opt.state_dict(),torch=torch.get_rng_state(),
                           rng=rng.getstate(),chooser=chooser.getstate(),seal=seal,completed=1,
                           next_seed=next_seed,effective=prior.COUNT))
    expected=(torch.rand(3),rng.getrandbits(63),chooser.random())
    cp=torch.load(path,map_location="cpu",weights_only=False)
    assert cp["seal"]==seal and cp["completed"]==1
    restored=model(net.mode,db)
    restored.load_state_dict(cp["model"])
    resumed_opt=torch.optim.Adam(restored.parameters(),lr=.002)
    resumed_opt.load_state_dict(cp["optimizer"])
    for k,state in opt.state_dict()["state"].items():
        for name,v in state.items():
            assert torch.equal(v,resumed_opt.state_dict()["state"][k][name])
    assert opt.param_groups[0]["lr"]==resumed_opt.param_groups[0]["lr"]
    torch.set_rng_state(cp["torch"]);rng.setstate(cp["rng"]);chooser.setstate(cp["chooser"])
    assert torch.equal(expected[0],torch.rand(3)) and expected[1:]==(rng.getrandbits(63),chooser.random())
    restored.export(directory,db)
    assert prior.digest(directory/"capacity.bin")==digest and collect(directory,jobs)==before
    next_job=dict(seed=next_seed,rng=expected[1],sample=True)
    next_episode=collect(directory,[next_job])[0]
    return restored,dict(weights=digest,seed=jobs[0]["seed"],trajectory=before[0],adam_slots=len(opt.state),
                         next_episode=next_episode,
                         checkpoint_sha256=prior.digest(path),seal=seal)


def main():
    from performance import Memory
    affinity=prior.cores()[0]
    prior.pin(affinity)
    torch.set_num_threads(1)
    db,rec=load_data()
    mask=np.asarray([x[1] for x in db["rows"]])
    result={}
    for mode in MODES:
        work=WORK/("smoke-"+mode)
        net=model(mode,db)
        opt=torch.optim.Adam(net.parameters(),lr=.002)
        rng=random.Random(301051);chooser=random.Random(99317)
        net.export(work,db)
        initial=prior.digest(work/"capacity.bin")
        t=time.perf_counter();pool=[];runs=[]
        while len(pool)<prior.COUNT:
            count=max(2,min(12,(prior.COUNT-len(pool)+99)//100))
            jobs=[dict(seed=90100000+len(runs)+i,rng=rng.getrandbits(63),sample=True) for i in range(count)]
            rows=collect(work,jobs)
            runs.extend(rows)
            pool.extend(prior.episodes(work,rows,mask))
        t1=time.perf_counter()
        train=[pool[j] for j in chooser.sample(range(len(pool)),prior.COUNT)]
        with patch.object(prior,"collate",lambda records,_:batch(records,mode,FORMS)):
            metrics=prior.update(net,opt,train,mode)
        net.export(work,db)
        t2=time.perf_counter()
        assert prior.digest(work/"capacity.bin")!=initial
        targets=np.asarray([row[6]+row[8] for row in train])
        assert np.isfinite(targets).all() and all(np.isfinite(list(metrics.values())))
        restored,recovery=resume_check(net,opt,work/"updated.pt",db,work,rng,chooser,90100000+len(runs))
        if mode=="C+2":
            reference(restored,db,rec,WORK/"updated")
            subprocess.run([EXE,"post",EXP.parent,WORK],check=True)
            archived=EXP/"Cplus2-smoke.pt.gz"
            archived.write_bytes(gzip.compress((work/"updated.pt").read_bytes(),compresslevel=6,mtime=0))
            recovery["archive_sha256"]=prior.digest(archived)
        mem=Memory();mem.cb=ctypes.sizeof(mem)
        assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(mem),mem.cb)
        result[mode]=dict(complete_updates=1,optimizer_steps=4,effective=len(train),collected=len(pool),
            learner_process_peak_bytes=mem.peak,affinity=affinity,
            train=prior.summarize(runs),selected_combat=sum(row[0][0]==prior.COMBAT for row in train),
            target_range=[targets.min(),targets.max()],collection_s=t1-t,update_and_export_s=t2-t1,
            wall_s=t2-t,metrics=metrics,initial_weights=initial,recovery=recovery)
        print(mode,result[mode]["wall_s"],metrics,flush=True)
        prior.save(EXP/"smoke.json",result)
    subprocess.run([sys.executable,"-B",__file__,"restore"],check=True)


def restore():
    """Cold-start the published checkpoint and compare a new on-policy episode."""
    torch.set_num_threads(1)
    archived=EXP/"Cplus2-smoke.pt.gz"
    record=json.loads((EXP/"smoke.json").read_bytes())["C+2"]["recovery"]
    assert prior.digest(archived)==record["archive_sha256"]
    raw=gzip.decompress(archived.read_bytes())
    cp=torch.load(io.BytesIO(raw),map_location="cpu",weights_only=False)
    db=json.loads((WORK/"dataset.json").read_bytes())
    mode=cp["seal"][0]
    assert cp["seal"][1:4]==[INPUT_KEY,db["key"],db["graph_key"]]
    assert cp["seal"][-1]==prior.digest(prior.HERE/"ppo.py") and cp["effective"]==prior.COUNT
    net=model(mode,db);net.load_state_dict(cp["model"])
    opt=torch.optim.Adam(net.parameters(),lr=.002);opt.load_state_dict(cp["optimizer"])
    assert len(opt.state)==record["adam_slots"]
    torch.set_rng_state(cp["torch"])
    chooser=random.Random();chooser.setstate(cp["chooser"])
    rng=random.Random();rng.setstate(cp["rng"])
    work=WORK/"restored"
    net.export(work,db)
    assert prior.digest(work/"capacity.bin")==record["weights"]
    jobs=[dict(seed=record["seed"],rng=record["seed"],sample=False),
          dict(seed=cp["next_seed"],rng=rng.getrandbits(63),sample=True)]
    assert collect(work,jobs)==[record["trajectory"],record["next_episode"]]
    print("Restored C+2 Adam, export, greedy and next sampled native episode.",flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["restore"]:
        restore()
    else:
        main()
