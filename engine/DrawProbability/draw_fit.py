"""Match the archived 8,192 batches and reconstruct missing frozen control points."""
from hashlib import sha256
from time import perf_counter,time

import numpy as np
import torch

from draw_paths import BASE, OUT, SCHEMA, WEIGHTS, cutoff, open_pin, pin, read, save
from draw_model import R1P, initial
from general_cache import arrays
from general_fit import LR, SEED, Sampler, gradient, predict, terms
from general_metrics import measure
from general_model import make_model

STEPS=(0,256,512,768,1024,1536,2048,4096,8192)
CONTROL=("R0","R1")


def opt(model):
    return torch.optim.AdamW(model.parameters(),lr=LR,weight_decay=.01,foreach=False,fused=False)


def state(ref,device="cpu"):
    return torch.load(open_pin(ref),map_location=device,weights_only=False)


def store(model,name,s,optimizer,sampler,trace,cov):
    file=WEIGHTS/name/f"{s:05}.pt"
    file.parent.mkdir(parents=True,exist_ok=True)
    temp=file.with_suffix(".writing")
    init={k:v.detach().cpu() for k,v in model.state_dict().items()}
    feature=cov["source"] if name in CONTROL else cov["feature"]
    torch.save(dict(format=SCHEMA,id=name,model=init,optimizer=optimizer.state_dict(),step=s,
                    sampler=sampler.bit_generator.state,cpu_rng=torch.get_rng_state(),
                    cuda_rng=torch.cuda.get_rng_state() if torch.cuda.is_available() else None,
                    trace=trace,features=feature,frozen=cov["immutable"]["frozen"]),temp)
    temp.replace(file)
    return pin(file)


def update(model,optimizer,data,targets,index):
    optimizer.zero_grad(set_to_none=True)
    l=terms(model,data,targets,index)
    sum(l).backward()
    optimizer.step()
    return torch.stack([p.detach() for p in l])


def main():
    started=perf_counter()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.use_deterministic_algorithms(True)
    device="cuda" if torch.cuda.is_available() else "cpu"
    coverage=read(OUT/"coverage.json")
    assert read(OUT/"gate.json")["passed"]
    old=read(BASE/"fit-primary.json")
    offline=read(BASE/"offline.json")
    with np.load(open_pin(offline["trace"])) as f:sequence=f["indices"].copy()
    assert sequence.shape==(8192,80)
    assert sha256(sequence.tobytes()).hexdigest()==old["batches"]
    packed=state(coverage["feature"])
    cache=packed["cache"]
    train,dev=[cache["records"][key] for key in ("train","dev")]
    assert (len(train),len(dev))==(4249,512)
    sampler=Sampler(train)
    rng=np.random.default_rng(SEED)
    torch.manual_seed(SEED)
    model,origin=initial()
    model=model.to(device)
    optimizer=opt(model)
    dev_cpu={k:cache[k] for k in ("common","resource","mapstate","weights","meta")}
    data,targets=arrays(cache,train,device)
    points,details,losses,restore,curve={}, {}, [],None, {}
    times={}
    last=perf_counter()
    for step in range(STEPS[-1]+1):
        if step in STEPS:
            saved=store(model,"R1-P",step,optimizer,rng,offline["trace"],coverage)
            cpu=R1P()
            cpu.load_state_dict(state(saved)["model"])
            predicted=predict(cpu,dev_cpu,dev)
            gpu=predict(model,data,dev[:24])
            delta=max(abs(y-predicted[i][a]) for i,vals in enumerate(gpu) for a,y in vals.items())
            assert delta<=.00025,(step,delta)
            main_metrics=measure(dev,predicted,"primary")
            points[str(step)]=saved
            ix=torch.as_tensor(sequence[min(step,8191)],device=device,dtype=torch.long)
            details[str(step)]=dict(primary={k:v for k,v in main_metrics.items() if k!="paired"},
                                   max_device_HP=delta,gradients=gradient(model,data,targets,ix))
            print("R1-P",step,{k:round(v["rmse"],3) for k,v in main_metrics["errors"]["all"].items() if isinstance(v,dict)},flush=True)
            save(OUT/"fit-progress.json",dict(points=points,details=details,curve=curve,device=device,restore=restore))
            if step==8192 or time()+90>=cutoff():break
        ix=torch.as_tensor(sequence[step],device=device,dtype=torch.long)
        assert np.array_equal(sequence[step],sampler.draw(rng)),step
        loss=update(model,optimizer,data,targets,ix)
        losses.append(loss)
        if step==2048:
            q=state(points[str(step)],device)
            clone=R1P().to(device)
            clone.load_state_dict(q["model"])
            copy=opt(clone)
            copy.load_state_dict(q["optimizer"])
            rng2=np.random.default_rng()
            rng2.bit_generator.state=q["sampler"]
            assert np.array_equal(sampler.draw(rng2),sequence[step])
            assert torch.equal(update(clone,copy,data,targets,ix),loss)
            assert all(torch.equal(v,clone.state_dict()[k]) for k,v in model.state_dict().items())
            restore=dict(step=step,all_parameters_equal=True)
        if (step+1)%128==0:
            key=str(step+1)
            curve[key]=torch.stack(losses).mean(0).cpu().tolist()
            times[key]=perf_counter()-last
            last=perf_counter()
            losses=[]
    fixed={str(s):{k:row[k]["weight"] for k in CONTROL} for s,row in
           ((int(k),v) for k,v in old["points"].items()) if str(s) in points}
    verified=[]
    if time()+100 < cutoff():
        old_cache=state(coverage["source"])
        old_data,old_targets=arrays(old_cache,old_cache["records"]["train"],device)
        for start,mark,end in ((0,256,512),(512,768,1024),(1024,1536,2048)):
            if str(mark) not in points:continue
            middle={}
            for name in CONTROL:
                saved=state(old["points"][str(start)][name]["weight"],device)
                control=make_model(name).to(device)
                control.load_state_dict(saved["model"])
                o=opt(control)
                o.load_state_dict(saved["optimizer"])
                generator=np.random.default_rng()
                generator.bit_generator.state=saved["sampler"]
                for i in range(start,end):
                    if i==mark:
                        middle[name]=store(control,name,mark,o,generator,offline["trace"],coverage)
                    idx=sequence[i]
                    assert np.array_equal(sampler.draw(generator),idx)
                    update(control,o,old_data,old_targets,torch.as_tensor(idx,device=device,dtype=torch.long))
                desired=state(old["points"][str(end)][name]["weight"],device)["model"]
                assert all(torch.equal(v,desired[k]) for k,v in control.state_dict().items()),(end,name)
                verified.append(dict(arm=name,inserted=mark,reference_step=end,bit_exact=True))
            fixed[str(mark)]=middle
            print("historical controls recovered",mark,flush=True)
    save(OUT/"fit.json",dict(points=points,controls=fixed,control_replay=verified,restore=restore,
        source_init=origin,archived_sequence=offline["trace"],steps=max(map(int,points)),details=details,
        curve=curve,times=times,device=device,seconds=perf_counter()-started))


if __name__=="__main__":main()
