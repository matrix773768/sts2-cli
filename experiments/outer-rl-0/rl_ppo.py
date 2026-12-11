"""MC PPO on a single frozen-policy cohort, with exact full-menu diagnostics."""
from argparse import ArgumentParser
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from math import ceil
from time import perf_counter, process_time, time
import gzip
import orjson
import numpy as np
import torch
from torch.nn.utils.rnn import pad_sequence

from rl_natural import JOB, pin, open_pin, read, save, request_for
from rl_policy import ActorCritic, features, prior
from rl_lock import exclusive


def collate(items):
    states,opts,priors,old,actions,logs,values,returns = zip(*(r[:8] for r in items))
    return (torch.stack(states),pad_sequence(opts,batch_first=True),pad_sequence(priors,batch_first=True),
            pad_sequence(old,batch_first=True),torch.tensor(actions),torch.tensor(logs),
            torch.tensor(values),torch.tensor(returns))


def evaluate(model,items):
    s,o,p,old,choice,logp,old_v,target = collate(items)
    lp,value=model(s,o,p)
    picked=lp.gather(1,choice[:,None]).squeeze(1)
    lp_safe=lp.masked_fill(p==0,0)
    entropy=-(lp.exp()*lp_safe).sum(-1)
    kl=(old*(old.clamp_min(1.e-30).log()-lp_safe)).sum(-1)
    return picked,value,target,entropy,kl,picked-logp,(old.argmax(1)!=lp.argmax(1)).float(),old_v


def load_batch(block,arm,*,deadline=None):
    folder=JOB/"panels"/block
    plan=read(folder/"plan.json")
    assert read(folder/"result.json")["full"]==len(plan["seeds"]) and plan["spec"]["mode"]=="sample"
    rows=[]
    digest=sha256()
    for i,seed in enumerate(plan["seeds"]):
        if deadline is not None and i%32==0 and time()>=deadline:
            raise TimeoutError("study deadline")
        receipt=read(folder/f"{seed}.receipt.json")
        assert receipt["spec"]==plan["spec"] and receipt["full"]
        digest.update(bytes.fromhex(receipt["file"]["sha256"]))
        if not receipt["resolved"]:
            continue
        record=orjson.loads(gzip.decompress(open_pin(receipt["file"]).read_bytes()))
        assert record["verified"] and record["reward_replayed"] and record["spec"]==plan["spec"]
        rewards={r["step"]:r for r in record["reward"]["transitions"]}
        outside={r["step"]:r for r in record["world"]["rows"]}
        for r in record["model_requests"]:
            if r["reason"]!="sample":
                continue
            assert r["policy"]==plan["spec"]["checkpoint"]["sha256"]
            src=outside[r["step"]]
            s,o,b=features(request_for(record["world"],src))
            rows.append((s,o,prior(len(o),b),torch.tensor(r["probs"]),r["index"],r["logp"],r["old_v"],
                rewards[r["step"]]["G"][arm],(r["act"],r["kind"])))
    return plan,digest.hexdigest(),rows


@torch.no_grad()
def diagnostic(model,rows):
    values=defaultdict(list)
    groups=defaultdict(list)
    for start in range(0,len(rows),256):
        part=rows[start:start+256]
        lp,v,g,ent,kl,diff,changed,old_v=evaluate(model,part)
        for key,value in (("KL",kl),("entropy",ent),("ratio",diff.exp()),("V",v),("G",g),
                          ("max_logp_error",diff.abs()),("max_v_error",(v-old_v).abs()),("greedy_changed",changed)):
            values[key].extend(value.tolist())
        for i,item in enumerate(part):
            groups[str(item[8])].append([float(kl[i]),float(ent[i]),float(changed[i])])
    a={k:np.array(v) for k,v in values.items()}
    assert all(np.isfinite(v).all() for v in a.values())
    err=a["V"]-a["G"]
    return dict(kl=a["KL"].mean(),entropy=a["entropy"].mean(),clip_fraction=(abs(a["ratio"]-1)>.2).mean(),
        rmse=np.sqrt(np.mean(err**2)),explained_variance=1-err.var()/max(1.e-12,a["G"].var()),
        max_logp_error=a["max_logp_error"].max(),max_v_error=a["max_v_error"].max(),mean_G=a["G"].mean(),
        greedy_changed=a["greedy_changed"].mean(),strata={k:dict(n=len(v),kl=np.mean(v,axis=0)[0],
            entropy=np.mean(v,axis=0)[1],greedy_changed=np.mean(v,axis=0)[2]) for k,v in groups.items()})


def train(block,arm,name):
    started,cpu_start=perf_counter(),process_time()
    torch.set_num_threads(1)
    deadline=datetime.fromisoformat(read(JOB/"start.json")["deadline"]).timestamp()
    plan,digest,rows=load_batch(block,int(arm=="G"),deadline=deadline)
    parent=plan["spec"]["checkpoint"]
    src=torch.load(open_pin(parent),map_location="cpu",weights_only=False)
    model=ActorCritic()
    model.load_state_dict(src["model"])
    opt=torch.optim.Adam(model.parameters(),lr=.0005)
    opt.load_state_dict(src["optimizer"])
    torch.set_rng_state(src["rng"])
    baseline=diagnostic(model,rows)
    assert baseline["max_logp_error"]<3.e-5 and baseline["max_v_error"]<3.e-5,baseline
    advantage=torch.tensor([r[7]-r[6] for r in rows])
    advantage=(advantage-advantage.mean())/advantage.std(unbiased=False).clamp_min(1.e-8)
    count=max(1,ceil(len(plan["seeds"])*32/256))
    stats=[]
    for epoch in (1,2):
        if time()>=deadline:
            raise TimeoutError("study deadline")
        norms=[]
        for indices in torch.randperm(len(rows)).tensor_split(count):
            batch=[rows[i] for i in indices.tolist()]
            lp,v,g,ent,_,diff,_,_=evaluate(model,batch)
            ratio=diff.exp()
            adv=advantage[indices]
            objective=torch.minimum(ratio*adv,ratio.clamp(.8,1.2)*adv).mean()
            loss=-objective+.5*(v-g).square().mean()-.001*ent.mean()
            assert torch.isfinite(loss)
            opt.zero_grad()
            loss.backward()
            norms.append(float(torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)))
            opt.step()
        after=diagnostic(model,rows)
        stats.append(after|dict(epoch=epoch,mean_grad_norm=float(np.mean(norms)),max_grad_norm=max(norms)))
        if after["kl"]>.08 or after["entropy"]<.35*baseline["entropy"]:
            save(JOB/(name+"-safety-stop.json"),dict(parent=parent,experience=digest,epochs=stats))
            raise ValueError("PPO safety stop before checkpoint publication")
    dest=JOB/"checkpoints"
    dest.mkdir(exist_ok=True)
    ckpt=dest/(name+".pt")
    report=dest/(name+".json")
    if report.exists():
        assert read(report)["experience"]==digest and open_pin(read(report)["checkpoint"])==ckpt
        return
    temp=ckpt.with_suffix(".writing")
    torch.save(dict(model=model.state_dict(),optimizer=opt.state_dict(),generation=src["generation"]+1,
        rng=torch.get_rng_state(),parent=parent,experience=digest,arm=arm,schema=1),temp)
    test=torch.load(temp,map_location="cpu",weights_only=False)
    assert all(torch.equal(test["model"][k],v) for k,v in model.state_dict().items())
    temp.replace(ckpt)
    save(report,dict(checkpoint=pin(ckpt),parent=parent,experience=digest,decisions=len(rows),
         generation=src["generation"]+1,baseline=baseline,epochs=stats,updates=count*2,arm=arm,block=block,
         wall_s=perf_counter()-started,process_cpu_s=process_time()-cpu_start))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("block")
    cli.add_argument("arm",choices=("P","G"))
    cli.add_argument("name")
    a=cli.parse_args()
    with exclusive("fit-"+a.name):
        train(a.block,a.arm,a.name)
