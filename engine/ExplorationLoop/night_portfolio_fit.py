"""Three matched CombatValue fits using only independently replayed C-start labels."""
from collections import Counter
from time import perf_counter,time
import os
import site
import subprocess
import sys

import numpy as np
import torch

from loop1_fit import CData, model_values, setup, tensorize, write_tensor
from night_portfolio_diagnosis import read_cases
from night_portfolio_paths import ASSET, B, JB, NAMES, OUT, RAW, REPO, checked, cutoff, digest, read, save
from pipeline import Lane, p
from scale_portfolio_stats import Design

LR=.00035
DECAY=.01
SCALE=8.
DOSES=(1,2,4,8)
BATCH=60
SCHEMA="sts2.rep15.portfolio3.combatvalue.v1"


def container(archive):
    bank=CData()
    rows=[]
    for v in archive:
        ids=[bank.add(x["endpoint"],v["deck"]) for x in v["labels"]]
        assert any(i>=0 for i in ids)
        labels=np.asarray([x["values"] for x in v["labels"]],dtype=np.float32)
        assert labels.shape==(2,3,32)
        for i,c in enumerate(v["labels"]):
            if ids[i]<0:
                assert np.all(labels[i]==c["endpoint"]["hp"])
        rows.append(dict(id=v["id"],seed=v["seed"],room=v["room"],encounter=v["encounter"],
                         ids=ids,labels=labels.tolist()))
    return dict(rows=rows,tensors=bank.tensors())


def label_quality(roots):
    named={}
    for room in ("All","Ordinary","Elite","Boss"):
        use=[r for r in roots if room=="All" or r["room"]==room]
        if not use:
            continue
        a=np.asarray([[z["values"] for z in r["labels"]] for r in use],dtype=np.float64)
        active=np.array([[not z["endpoint"].get("terminal") for z in r["labels"]] for r in use])
        values=a[active]
        sel=Counter(z["teacher"] for r in use for z in r["labels"] if not z["endpoint"].get("terminal"))
        delta_a=a[:,0]-a[:,1]
        diagnostic=dict(roots=len(use),nonterminal_C=int(active.sum()),selected=sel)
        for i,tag in enumerate(("portfolio-J","portfolio-B")):
            v=values[:,2]-values[:,i]
            other=delta_a[:,i].mean(axis=-1)
            chosen=delta_a[:,2].mean(axis=-1)
            contrast=(v>0)&(values[:,i]==0)
            loss=(v<0)&(values[:,2]==0)
            diagnostic[tag]=dict(mean_gain=float(v.mean()),rms_paired_se=float(np.sqrt(v.var(axis=1,ddof=1).mean()/32)),
                                 CC_order_flips=int(((other>0)&(chosen<0) | (other<0)&(chosen>0)).sum()),
                                 rescued=int(contrast.sum()),added=int(loss.sum()))
        named[room]=diagnostic
    return named


def build():
    prod=read(OUT/"training-production.json")
    branch=read(OUT/"branch.json")
    assert not prod["fatal"] and prod["completed"]>0 and prod["branch"]==branch
    train=[]
    files=[]
    for wave in prod["waves"]:
        for ref in wave["artifacts"].get("labels",[]):
            rows=read(checked(ref)[0])
            assert rows["branch"]==branch["path"]
            train.extend(rows["roots"])
            files.append(ref)
    src={r["seed"] for r in train}
    assert len(src)==len(train)==prod["completed"]
    a=read(OUT/"diagnosis.json")
    pool=read(OUT/"diagnosis-plan.json")["roots"]
    assert not src.intersection(r["seed"] for r in read(OUT/"scout-entries.json")["entries"])
    roots,cases,stat,failed,excluded=read_cases(a["files"],pool)
    assert len(roots)==a["roots"] and a["excluded"]==excluded
    if not (OUT/"diagnosis-details.json").exists():
        from night_portfolio_details import describe
        save(OUT/"diagnosis-details.json",describe(roots,cases))
    dev=[]
    for r,c in zip(roots,cases,strict=True):
        sel=np.array(c[0])[:,:,:branch["selection"],0].mean(axis=-1)
        chosen=sel.argmax(axis=1) if branch["path"]=="P" else [NAMES.index(r["entry_teacher"])]*2
        h=np.array(c[1])[...,0]
        labels=[dict(endpoint=route["endpoint"],values=h[i,[NAMES.index(JB),NAMES.index(B),chosen[i]]].tolist())
                for i,route in enumerate(r["routes"])]
        dev.append(dict(r,labels=labels))
    if not (OUT/"training-label-diagnostics.json").exists():
        save(OUT/"training-label-diagnostics.json",label_quality(train))
    return container(train),container(dev),files


def payload(model,tensor,rows,arm):
    labels=np.asarray([r["labels"] for r in rows],dtype=np.float32)[:,:,arm]
    means=labels.mean(axis=2)
    target=torch.from_numpy(means.reshape(-1)).to(tensor["rows"].device)
    diff=torch.from_numpy((labels[:,0]-labels[:,1]).mean(axis=1)).to(tensor["rows"].device)
    ids=[v for row in rows for v in row["ids"]]
    h=model_values(model,tensor,ids,target).reshape(-1,2)
    return h,target.reshape(-1,2),diff


def optimize(model,opt,tensors,rows,arm):
    opt.zero_grad(set_to_none=True)
    h,y,d=payload(model,tensors,rows,arm)
    a=((h-y)/SCALE).square().mean()
    b=((h[:,0]-h[:,1]-d)/SCALE).square().mean()
    loss=a+b
    if not torch.isfinite(loss):
        raise ValueError("non-finite portfolio value loss")
    loss.backward()
    g=torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True)
    opt.step()
    return [float(t.detach()) for t in (loss,a,b,g)]


@torch.inference_mode()
def evaluate(model,tensor,all_):
    rows=all_["rows"]
    if not rows:
        return {}
    predicted=[]
    for i in range(0,len(rows),BATCH):
        r=rows[i:i+BATCH]
        yp,_,_=payload(model,tensor,r,0)
        predicted.append(yp.cpu().numpy())
    h=np.concatenate(predicted)
    labels=np.asarray([r["labels"] for r in rows],dtype=np.float32)
    valid=np.array([r["ids"] for r in rows])>=0
    assert all((label[:,0]==label[:,2]).all() for label in labels[~valid])
    selected=(h[:,1]>h[:,0]).astype(int)
    diff=h[:,0]-h[:,1]
    ix=np.arange(len(rows))
    d=Design(rows,n=2048,seed=15321) if all("encounter" in r for r in rows) else None
    out=[]
    for m in range(3):
        observed=labels[:,:,m]
        data=observed.mean(axis=-1)
        absolute=(h-data)[valid]
        true=data[:,0]-data[:,1]
        err=diff-true
        nonzero=(diff!=0)&(true!=0)
        close=(np.abs(true)<=2)&nonzero
        picked=observed[ix,selected]
        left=observed[:,0]
        gains=(picked-left).mean(axis=1)
        out.append(dict(absolute_rmse=float(np.sqrt(np.mean(absolute**2))),absolute_mae=float(np.mean(np.abs(absolute))),
                 absolute_bias=float(np.mean(absolute)),cc_rmse=float(np.sqrt(np.mean(err**2))),
                 near_rmse=float(np.sqrt(np.mean(err[close]**2))) if np.any(close) else None,
                 agree=int(((diff*true>0)&nonzero).sum()),nonzero=int(nonzero.sum()),
                 near_agree=int(((diff*true>0)&close).sum()),near_count=int(close.sum()),
                 changed=int(selected.sum()),held_gain=d.summary(gains) if d else float(gains.mean()),
                 rescued=int(((picked>0)&(left==0)).sum()),added=int(((picked==0)&(left>0)).sum())))
    return out


@torch.inference_mode()
def deployment_parity(model,tensors,rows,arm):
    plan={r["id"]:r for r in read(OUT/"diagnosis-plan.json")["roots"]}
    cases=rows[:12]
    lane=Lane("O96","compact")
    lane.sc.model.load_state_dict({k:v.detach().cpu() for k,v in model.state_dict().items()})
    expected,_,_=payload(model,tensors,cases,arm)
    actual=[]
    for item in cases:
        root=plan[item["id"]]
        lane.clock=Counter()
        menu=[dict(actions=r["path"],end=r["endpoint"]) for r in root["routes"]]
        _,scores=lane.score(dict(c_menu=menu,deck=root["deck"]))
        actual.append(scores)
    test=expected.cpu().numpy()
    native=np.asarray(actual)
    return dict(candidates=int(native.size),max_abs_hp=float(np.max(np.abs(test-native))),
                near_disagreements=int((native.argmax(axis=1)!=test.argmax(axis=1)).sum()))


def run():
    t=perf_counter()
    setup()
    branch=read(OUT/"branch.json")
    prod=read(OUT/"training-production.json")
    if not prod["completed"] or prod["fatal"] or branch["path"]=="STOP":
        return
    train,dev,assets=build()
    arms=("J","B",branch["path"])
    device="cuda" if torch.cuda.is_available() else "cpu"
    if device=="cuda":
        torch.cuda.reset_peak_memory_stats()
    data=tensorize(train["tensors"],device)
    dec=tensorize(dev["tensors"],device)
    roots=train["rows"]
    assert len(roots)>=16
    plan_rng=np.random.default_rng(15307)
    seq=[plan_rng.permutation(len(roots)).tolist() for _ in range(DOSES[-1])]
    identity=dict(schema=SCHEMA,train_files=assets,training_ids=digest([r["id"] for r in roots]),
                  evaluation_ids=digest([r["id"] for r in dev["rows"]]),tape_sha=digest(seq),batch=BATCH,
                  learning_rate=LR,weight_decay=DECAY,scale=SCALE,arm_order=arms,state_count=len(data["hp"])-1,
                  device=device)
    path=RAW/"3c"/"learning-cache.pt"
    if not path.exists():
        write_tensor(path,dict(train=train,dev=dev,sequence=seq,identity=identity))
    else:
        assert torch.load(path,map_location="cpu",weights_only=False)["identity"]==identity
    save(OUT/"learning-plan.json",dict(identity,roots=len(roots),dev_roots=len(dev["rows"]),
                   cache=runtime_pin(path),epochs=DOSES,sequence_rng=plan_rng.bit_generator.state))
    base=read(OUT/"teachers.json")["policies"][JB]["weight"]
    base_model=torch.load(checked(base)[0],map_location="cpu",weights_only=False)["model"]
    outcomes={}
    initial=p.value().model.to(device)
    initial.load_state_dict(base_model)
    assert sum(t.numel() for t in initial.parameters())==154673
    anchor=dict(train=evaluate(initial,data,train),dev=evaluate(initial,dec,dev))
    save(OUT/"fit-baseline.json",anchor)
    for i,arm in enumerate(arms):
        model=p.value().model.to(device)
        model.load_state_dict(base_model)
        opt=torch.optim.AdamW(model.parameters(),lr=LR,weight_decay=DECAY)
        points=[]
        curve=[]
        prev=0
        checkpoint_dir=RAW/"3c"/"weights"/arm
        for epoch in reversed(DOSES):
            file=checkpoint_dir/f"dose-{epoch:02}.pt"
            ledger=OUT/f"fit-{arm}-{epoch:02}.json"
            if file.exists() and ledger.exists():
                state=torch.load(file,weights_only=False,map_location=device)
                assert state["identity"]==digest(identity) and state["arm"]==arm and state["epoch"]==epoch
                model.load_state_dict(state["model"])
                opt.load_state_dict(state["optimizer"])
                curve=state["curve"]
                torch.set_rng_state(state["torch_rng"].cpu())
                if device=="cuda" and state.get("cuda_rng") is not None:
                    torch.cuda.set_rng_state(state["cuda_rng"].cpu())
                prev=epoch
                points=[read(OUT/f"fit-{arm}-{k:02}.json") for k in DOSES if k<=prev]
                break
        for epoch in range(prev+1,DOSES[-1]+1):
            if time()+120>=cutoff("evaluation"):
                break
            partial=[]
            tick=perf_counter()
            for start in range(0,len(roots),BATCH):
                order=seq[epoch-1][start:start+BATCH]
                partial.append(optimize(model,opt,data,[roots[k] for k in order],i))
            curve.append(dict(epoch=epoch,updates=len(partial),presentations=len(roots),
                              mean=np.asarray(partial).mean(axis=0).tolist(),elapsed=perf_counter()-tick,
                              clipped=sum(a[-1]>10 for a in partial)))
            if epoch in DOSES:
                state={k:v.detach().cpu() for k,v in model.state_dict().items()}
                assert all(v.dtype==torch.float32 and torch.isfinite(v).all() for v in state.values())
                ref=write_tensor(checkpoint_dir/f"dose-{epoch:02}.pt",dict(model=state,optimizer=opt.state_dict(),
                          rng=plan_rng.bit_generator.state,torch_rng=torch.get_rng_state(),tape_sha=identity["tape_sha"],
                          identity=digest(identity),epoch=epoch,arm=arm,curve=curve,schema=SCHEMA,
                          cuda_rng=torch.cuda.get_rng_state() if device=="cuda" else None))
                fit_train=evaluate(model,data,train)
                fit_dev=evaluate(model,dec,dev)
                parity=deployment_parity(model,dec,dev["rows"],i)
                item=dict(arm=arm,dose=epoch,weight=ref,curve=curve.copy(),training=fit_train,
                          development=fit_dev,deployment_parity=parity)
                points.append(item)
                save(OUT/f"fit-{arm}-{epoch:02}.json",item)
                print("3C",arm,"dose",epoch,"roots",len(roots),flush=True)
        outcomes[arm]=points
        save(OUT/"fit-index.json",dict(arms=outcomes,baseline=anchor,roots=len(roots),
             device=device,elapsed=perf_counter()-t,gpu_peak=torch.cuda.max_memory_allocated() if device=="cuda" else None))


def runtime_pin(path):
    from night_portfolio_paths import pin
    return pin(path)


def launch():
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG",":4096:8")
    other=REPO.parent/"rep3e-build/venv/Scripts/python.exe"
    if not torch.cuda.is_available() and other.is_file() and sys.argv[1:]!=["--fit-inner"]:
        env=dict(os.environ,TEMP2B_COMPAT_SITE=site.getsitepackages()[-1],CUBLAS_WORKSPACE_CONFIG=":4096:8")
        probe="import torch; assert torch.cuda.is_available(); print(torch.__version__,torch.cuda.get_device_name(0))"
        check=subprocess.run([str(other),"-c",probe],env=env,cwd=REPO,capture_output=True,text=True,timeout=30)
        save(OUT/"learning-device-probe.json",dict(exit=check.returncode,stdout=check.stdout,stderr=check.stderr))
        if check.returncode==0:
            raise SystemExit(subprocess.run([str(other),"-X","utf8",__file__,"--fit-inner"],
                                           env=env,cwd=REPO).returncode)
    run()


if __name__=="__main__":
    launch()
