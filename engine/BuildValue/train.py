"""Fixed FP32 BV64 optimization, resumable block commits, development-only selection."""
from argparse import ArgumentParser
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter, time
import os
import random

import numpy as np
import torch

from bv_paths import CHECKPOINT, HERE, OUT, POLICY, deadline, open_pin, pin, read, save, sha
from bv_data import Dataset, SourceSampler
from model_bv import BV64, objective

SEED=8122026
BATCH_SIZE=128
BLOCK=1024
UPDATES=32768
CHANGE_AT=16384
RATES=(.00035,.0001)
MILESTONES=(2048,4096,8192,16384,32768)
STOP_NAME="no improvement >0.002 over a retired best for 8192 steps, at or after 24576"


def portable_torch_save(path,payload):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(path.suffix+".writing")
    torch.save(payload,temporary)
    os.replace(temporary,path)


def freeze():
    cpu=read(OUT/"engineering-cpu.json")
    gpu=read(OUT/"engineering-cuda.json")
    assert cpu["passed"] and gpu["passed"] and gpu["training_smoke"]["updates"]==256
    panels={r:sha(OUT/f"plan-{r}.json.gz") for r in ("train","dev","confirm","marginal")}
    inputs={k:sha(HERE/f"{k}.py") for k in ("model_bv","bv_features","semantics","enemy_features","bv_data","train")}
    repo=HERE.parents[1]
    docs=("20-outer-0-results","20-outer-0-contract","11a-architecture","11b-results","11c-results","11d-results",
          "17-capacity-1-contract","17-capacity-1e-contract")
    sources={f"m1-rep-{s}":sha(repo/"docs"/f"m1-rep-{s}.md") for s in docs}
    freeze_doc=dict(architecture="BV64",dtype="FP32",tf32=False,amp=False,batch=BATCH_SIZE,seed=SEED,
            lr=list(RATES),switch_after=CHANGE_AT,updates=UPDATES,limits=dict(at_least=8192,early_stop=STOP_NAME),
            adamw=dict(weight_decay=.01,betas=[.9,.999],eps=1.e-8),preclip=2.,
            objective="BCE death plus survivor squared net loss divided by 20 squared",
            selected_by="min joint development loss then earliest update",interval=BLOCK,
            milestones=list(MILESTONES),architecture_parameters=gpu["params"],panels=panels,inputs=inputs,
            evidence={r:sha(OUT/f"labels-{r}-main.json.gz") for r in ("train","dev")},
            policy=sha(POLICY),native_enemy=sha(OUT/"enemy-native.json"),background_sources=sources)
    path=OUT/"training-freeze.json"
    if path.exists():
        existing=read(path)
        assert existing==freeze_doc
    else:
        save(path,freeze_doc)
    return freeze_doc


@torch.inference_mode()
def diagnostic(model,data,role,limit=None):
    selected=data.labels_by_panel[role]
    if limit is not None:
        selected=np.random.default_rng(358021).choice(selected,min(len(selected),limit),replace=False)
    queries=data.q[selected]
    z=data.z[selected]
    y=data.y[selected]
    h=data.h[queries]
    scores=data.predict(model,role)
    qi=queries.cpu().numpy()
    max_hp=torch.as_tensor([data.meta[i]["max"] for i in qi],device=data.device)
    p=torch.tensor(np.array([scores[i] for i in qi]),dtype=torch.float32,device=data.device)
    total,cost_death,cost_hp=objective(p,z,h,y)
    death=p[:,0].sigmoid()
    loss=p[:,1]*20
    expected=(1-death)*(h-loss)
    return dict(n=len(selected),joint=float(total),death_bce=float(cost_death),survivor_mse_norm=float(cost_hp),
                survival=int((1-z).sum()),terminal_rmse=float((expected-y).square().mean().sqrt()),
                death_brier=float((death-z).square().mean()),raw_negative=int((expected<0).sum()),
                raw_above_entry=int((expected>h).sum()),raw_above_max=int((expected>max_hp).sum()))


def split_audit(data):
    from collections import Counter
    paths={}
    groups={}
    for role in ("train","dev","confirm","marginal"):
        plan=read(OUT/f"plan-{role}.json.gz")["rows"]
        ids=[x["seed"] for x in plan]
        assert len(ids)==len(set(ids)) and not set(ids).intersection(groups)
        groups.update({i:role for i in ids})
        paths[role]=dict(groups=len(ids),plan=sha(OUT/f"plan-{role}.json.gz"))
    save(OUT/"dataset.json",dict(source_role=paths,joined=data.receipts,missing=dict(data.missing),
         labels={k:len(v) for k,v in data.labels_by_panel.items()},queries=Counter(x["role"] for x in data.meta),
         mechanisms=data.coverage))


def train(device="cuda"):
    frozen=freeze()
    for role in ("train","dev"):
        s=read(OUT/f"labels-{role}-main.json.gz")["summary"]
        assert s["received"]==s["assigned"]
    data=Dataset(("train","dev"),device)
    split_audit(data)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.manual_seed(SEED)
    random.seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    net=BV64().to(device)
    assert sum(p.numel() for p in net.parameters())==frozen["architecture_parameters"]
    opt=torch.optim.AdamW(net.parameters(),lr=RATES[0],weight_decay=.01,betas=(.9,.999),eps=1e-8)
    sampler=SourceSampler(data,SEED)
    progress=OUT/"training-progress.json"
    freeze_hash=sha(OUT/"training-freeze.json")
    if progress.exists():
        state=read(progress)
        resume=torch.load(open_pin(state["latest"]),map_location=device,weights_only=False)
        assert resume["freeze"]==freeze_hash and resume["step"]==state["step"]
        net.load_state_dict(resume["model"],strict=True)
        opt.load_state_dict(resume["optimizer"])
        sampler.gen.bit_generator.state=resume["sampler"]
        torch.set_rng_state(resume["torch_cpu"].cpu())
        torch.cuda.set_rng_state_all([t.cpu() for t in resume["torch_cuda"]])
        random.setstate(resume["python"])
        step=resume["step"]
        history=state["history"]
        best=state["best"]
    else:
        step,history,best=0,[],None
    begin=perf_counter()
    def check(commit,train_stats,seconds):
        net.eval()
        dev=diagnostic(net,data,"dev")
        train_probe=diagnostic(net,data,"train",2048)
        file=CHECKPOINT/f"step-{commit:05d}.pt"
        payload=dict(step=commit,freeze=freeze_hash,model=net.state_dict(),optimizer=opt.state_dict(),
                      sampler=sampler.state(),torch_cpu=torch.get_rng_state(),torch_cuda=torch.cuda.get_rng_state_all(),
                      python=random.getstate())
        portable_torch_save(file,payload)
        ref=pin(file)
        record=dict(step=commit,dev=dev,train_probe=train_probe,minibatches=train_stats,checkpoint=ref,
                    training_seconds=seconds,lr=opt.param_groups[0]["lr"],
                    elapsed_s=perf_counter()-begin,cuda_peak_bytes=torch.cuda.max_memory_allocated())
        history.append(record)
        return record
    if best is None:
        r=check(0,None,0)
        best=r
        save(progress,dict(step=0,latest=r["checkpoint"],best=r,history=history))
    stop="maximum"
    while step<UPDATES:
        if time()>deadline("training")-30:
            stop="training allocation deadline"
            break
        if step>=24576 and step-best["step"]>=8192:
            window=[r["dev"]["joint"] for r in history if r["step"]>step-8192]
            if window and min(window)>=best["dev"]["joint"]-.002:
                stop="frozen development plateau"
                break
        batches=[]
        chunk_start=perf_counter()
        n=min(BLOCK,UPDATES-step)
        net.train()
        index_hash=sha256()
        for _ in range(n):
            rate=RATES[int(step>=CHANGE_AT)]
            if rate!=opt.param_groups[0]["lr"]:
                opt.param_groups[0]["lr"]=rate
            ids=sampler.take(BATCH_SIZE)
            index_hash.update(ids.astype("<i8",copy=False).tobytes())
            x,q,z,h,y=data.mini(ids)
            opt.zero_grad(set_to_none=True)
            scores=net(x,q)
            t,death,damage=objective(scores,z,h,y)
            t.backward()
            norm=torch.nn.utils.clip_grad_norm_(net.parameters(),2.,error_if_nonfinite=True)
            opt.step()
            batches.append(torch.stack((t.detach(),death.detach(),damage.detach(),norm.detach(),(norm>2).float())))
            step+=1
        mean=torch.stack(batches).mean(0).cpu().numpy()
        seconds=perf_counter()-chunk_start
        measures=dict(zip(("loss","death","damage","preclip_norm","clipping_fraction"),map(float,mean),strict=True))
        measures["batch_sha256"]=index_hash.hexdigest()
        r=check(step,measures,seconds)
        if (r["dev"]["joint"],r["step"])<(best["dev"]["joint"],best["step"]):
            best=r
        save(progress,dict(step=step,latest=r["checkpoint"],best=best,history=history))
        print("update",step,"updates/s",round(n/seconds,2),"dev",round(r["dev"]["joint"],5),
              "best",best["step"],flush=True)
    assert step>=8192,(step,stop)
    ref=best["checkpoint"]
    selected=torch.load(open_pin(ref),map_location="cpu",weights_only=False)["model"]
    deployment=CHECKPOINT/"best-weights.pt"
    assert all(v.isfinite().all() for v in selected.values())
    portable_torch_save(deployment,dict(state=selected,step=best["step"],freeze=freeze_hash,policy=frozen["policy"]))
    save(OUT/"model-sealed.json",dict(sealed=datetime.now().astimezone().isoformat(),weights=pin(deployment),
        best=best["step"],latest=step,latest_training=history[-1]["checkpoint"],best_training=ref,
        selected_by=frozen["selected_by"],stop=stop,panels=frozen["panels"],holdout_read_during_selection=False,
        policy=frozen["policy"],freeze=freeze_hash,updates=step,history=sha(progress)))
    print("frozen end",step,best["step"],stop,flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--device",choices=["cuda"],default="cuda")
    train(cli.parse_args().device)
