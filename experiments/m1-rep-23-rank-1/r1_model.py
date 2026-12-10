"""Public BuildEncoder with native Boss conditioning and matched objectives."""
from argparse import ArgumentParser
from copy import deepcopy
from itertools import combinations
import math
import os
from time import perf_counter

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG",":4096:8")
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

from r1_entry import ROOT, open_pin, output, pin, read, save
import rank_model as previous
from bv_features import BuildBatch

SCHEMA = "rep23-rank1-native-public-v1"
ARMS = ("Absolute","Joint")
FIELDS = ("N","E","Boss")
BOSSES = ("CEREMONIAL_BEAST_BOSS","LAGAVULIN_MATRIARCH_BOSS","SOUL_FYSH_BOSS",
          "THE_KIN_BOSS","VANTOM_BOSS","WATERFALL_GIANT_BOSS","THE_INSATIABLE_BOSS",
          "KNOWLEDGE_DEMON_BOSS","KAISER_CRAB_BOSS")
PAIRS = tuple(zip(*combinations(range(4),2),strict=True))
CONFIG = dict(seed=232301, batch=64, lr=.00035, decay=.01, clip=2., hp_scale=20., bce_weight=1.,
              lambdas=dict(Absolute=1.,Joint=4.), checkpoints=256, low_grad=8.,
              min_changes=2, hybrid_hp=1., min_steps=1024, patience=8)


class Ability(previous.Scalar):
    def __init__(self):
        super().__init__()
        self.boss_identity=nn.Embedding(len(BOSSES),previous.D)
        self.boss_win=nn.Linear(48,1)

    def forward(self,build,public,boss):
        p=public[:,None].expand(-1,len(FIELDS),-1)
        flags=self.conditions.expand(len(public),-1,-1)
        q=self.context(torch.cat((p,flags),-1))
        q=q+self.boss_identity(boss)[:,None]*self.conditions[None,:,2,None]
        h=self.read_build(self.encode_build(build),self.encode_resources(build),q)
        max_hp=100*public[:,1,None]
        hp=self.score(h).squeeze(-1).sigmoid()*max_hp
        return hp,self.boss_win(h[:,2]).squeeze(-1)


def initialized():
    seed=CONFIG["seed"]
    parent,source=previous.initialized(seed)
    torch.manual_seed(seed)
    model=Ability()
    absent,extra=model.load_state_dict(parent["Absolute"].state_dict(),strict=False)
    assert sorted(absent)==["boss_identity.weight","boss_win.bias","boss_win.weight"] and not extra
    return {arm:deepcopy(model) for arm in ARMS},dict(source,added=absent)


def loss(arm,hp,logits,y,pwin,mask,scale=1.):
    residual=(hp-y)/CONFIG["hp_scale"]
    center=residual.mean(-1)
    per_menu=center.square()+CONFIG["lambdas"][arm]*(residual-center[...,None]).square().mean(-1)
    hp_loss=(per_menu*mask).sum()/mask.sum().clamp_min(1)
    ce=F.binary_cross_entropy_with_logits(logits,pwin,reduction="none").mean(-1)
    prob_loss=(ce*mask[:,2]).sum()/mask[:,2].sum().clamp_min(1)
    return (hp_loss+CONFIG["bce_weight"]*prob_loss)/scale


class Panel:
    def __init__(self,path,device):
        with np.load(path,allow_pickle=False) as a:
            self.build=BuildBatch(tuple(torch.from_numpy(a[name]).to(device) for name in
                                        ("ids","group","tags","nums","rt","rn","res")))
            self.public=torch.from_numpy(a["context"]).to(device)
            self.boss=torch.from_numpy(a["boss"]).long().to(device)
            self.numbers=torch.from_numpy(a["indices"]).long().to(device)
            self.target=torch.from_numpy(a["hp"]).to(device)
            self.win=torch.from_numpy(a["win"]).to(device)
            self.mask=torch.from_numpy(a["mask"]).to(device)
            self.bxl=torch.from_numpy(a["bxl"]).long().to(device)

    def __len__(self):
        return len(self.bxl)

    def predict(self,model,rows):
        build=self.numbers[rows].flatten()
        hp,prob=model(self.build.builds(build),self.public[build],self.boss[build])
        return hp.reshape(-1,4,3).transpose(1,2),prob.reshape(-1,4)


def packed(name,device,role):
    ref=ROOT/name/"result.json"
    data=read(ref)
    assert data["schema"]==SCHEMA and data["role"]==role
    return Panel(open_pin(data["panel"]),device),data,pin(ref)


def choose(hp,win,bxl,hybrid=True):
    mixed=(2*hp[...,0,:]+hp[...,1,:])/3
    base=np.take_along_axis(mixed,bxl[...,None],-1)
    if hybrid:
        val=np.take_along_axis(hp[...,2,:],bxl[...,None],-1)
        prob=np.take_along_axis(win,bxl[...,None],-1)
        allow=(mixed-base>=CONFIG["hybrid_hp"])&(hp[...,2,:]>=val)&(win>=prob)
        mixed=np.where(allow,mixed,base)
    return np.where(np.take_along_axis(mixed,bxl[...,None],-1)[...,0]==mixed.max(-1),bxl,mixed.argmax(-1))


@torch.inference_mode()
def predictions(model,panel):
    indices=torch.arange(len(panel),device=panel.bxl.device)
    chunks=[panel.predict(model,x) for x in indices.split(64)]
    return tuple(torch.cat(v).cpu().numpy() for v in zip(*chunks,strict=True))


def paired_changes(data,pick,bxl):
    rows=np.arange(len(bxl))
    return data[rows,...,pick]-data[rows,...,bxl]


def metrics(hp,logits,panel):
    base=panel.bxl.cpu().numpy()
    truth=panel.target.cpu().numpy()
    win=panel.win.cpu().numpy()
    wp=(1/(1+np.exp(-np.clip(logits,-40,40))))
    hybrid=choose(hp,wp,base)
    pure=choose(hp,wp,base,False)
    effect={}
    for name,pick in (("hybrid",hybrid),("pure",pure)):
        gain=paired_changes(truth,pick,base)
        boss=paired_changes(win,pick,base)
        m=(2*gain[:,:,0]+gain[:,:,1])/3
        error=m.mean(1)
        split_b=sorted(boss.mean(0).tolist())
        effect[name]=dict(changes=int((pick!=base).sum()),m=float(error.mean()),folds=m.mean(0).tolist(),
                          components=gain.mean((0,1)).tolist(),p_b=float(boss.mean()),p_b_folds=split_b)
    delta=truth.mean(1)
    known=truth[...,PAIRS[0]]-truth[...,PAIRS[1]]
    predicted=hp[...,PAIRS[0]]-hp[...,PAIRS[1]]
    clear=((known>1.).all(1)|(known< -1.).all(1))
    true_diff=known.mean(1)
    effect.update(abs_rmse=np.sqrt(((hp-delta)**2).mean((0,2))).tolist(),
                  pair_rmse=np.sqrt(((predicted-true_diff)**2).mean((0,2))).tolist(),
                  direction=(((np.sign(predicted)==np.sign(true_diff))&clear).sum((0,2))/clear.sum((0,2)).clip(1)).tolist(),
                  clear=clear.sum((0,2)).tolist(),
                  brier=float(((wp-win.mean(1))**2).mean()))
    primary=effect["hybrid"]
    primary["boss_clear_harm"]=bool(
         (primary["components"][2] < 0 and (paired_changes(truth,hybrid,base)[:,:,2].mean(0)<0).all()
          and paired_harm(paired_changes(truth,hybrid,base)[:,:,2].mean(1)))
         or (primary["p_b"]<0 and max(primary["p_b_folds"])<0 and paired_harm(paired_changes(win,hybrid,base).mean(1))))
    return effect


def paired_harm(effect):
    rng=np.random.default_rng(CONFIG["seed"])
    return bool(np.percentile(effect[rng.integers(len(effect),size=(8192,len(effect)))].mean(1),97.5)<0)


def optimization_step(arm,model,panel,idx,optimizer,scale):
    optimizer.zero_grad(set_to_none=True)
    hp,logits=panel.predict(model,idx)
    objective=loss(arm,hp,logits,panel.target[idx].mean(1),panel.win[idx].mean(1),panel.mask[idx],scale)
    objective.backward()
    grad=torch.nn.utils.clip_grad_norm_(model.parameters(),CONFIG["clip"],foreach=True)
    optimizer.step()
    return float(objective.detach()),float(grad)


def priority(row):
    info=row["hybrid"]
    safe=info["changes"]>=CONFIG["min_changes"] and not info["boss_clear_harm"]
    return (safe,info["m"],info["components"][2],-row["step"])


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("train")
    cli.add_argument("--dev")
    cli.add_argument("--steps",type=int,default=4096)
    cli.add_argument("--probe",action="store_true")
    args=cli.parse_args()
    start=perf_counter()
    assert torch.cuda.is_available()
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.use_deterministic_algorithms(True)
    device="cuda"
    train,manifest,train_ref=packed(args.train,device,"train")
    models,origin=initialized()
    for model in models.values():
        model.to(device)
    sampler=np.random.default_rng(CONFIG["seed"])
    batch=torch.as_tensor(sampler.integers(len(train),size=CONFIG["batch"]),device=device)
    measures={}
    for arm,model in models.items():
        hp,logits=train.predict(model,batch)
        truth=train.target[batch].mean(1)
        if arm=="Absolute":
            original=(((hp-truth)/CONFIG["hp_scale"]).square().mean(-1)*train.mask[batch]).sum()/train.mask[batch].sum()
            derived=loss(arm,hp,logits,truth,train.win[batch].mean(1),train.mask[batch])
            p=F.binary_cross_entropy_with_logits(logits,train.win[batch].mean(1),reduction="none").mean(-1)
            adjust=(p*train.mask[batch,2]).sum()/train.mask[batch,2].sum().clamp_min(1)
            assert torch.allclose(original,derived-adjust,atol=1e-5,rtol=1e-5)
        objective=loss(arm,hp,logits,truth,train.win[batch].mean(1),train.mask[batch])
        grads=torch.autograd.grad(objective,tuple(model.parameters()))
        norm=float(torch.sqrt(sum(torch.linalg.vector_norm(g)**2 for g in grads)))
        assert math.isfinite(norm) and 0<norm<1000.
        measures[arm]=dict(loss=float(objective.detach()),gradient=norm)
    scale=max(1.,max(z["gradient"] for z in measures.values())/CONFIG["low_grad"])
    report=dict(schema=SCHEMA,origin=origin,plan=manifest["plan"],train=train_ref,step_audit=measures,
                model_capacity=sum(p.numel() for p in models["Absolute"].parameters()),
                configuration=CONFIG,scale=scale,device=torch.cuda.get_device_name())
    if args.probe:
        save(output()/"result.json",dict(report,passed=True,seconds=perf_counter()-start))
        print("training probe",measures,scale,flush=True)
        return
    assert args.dev and args.steps%CONFIG["checkpoints"]==0
    dev,manifest_dev,dev_ref=packed(args.dev,device,"dev")
    assert manifest_dev["plan"]==manifest["plan"]
    best={}
    curve=[]
    elapsed_last=0
    opts={arm:torch.optim.AdamW(net.parameters(),lr=CONFIG["lr"],weight_decay=CONFIG["decay"],foreach=True)
          for arm,net in models.items()}
    for arm in ARMS:
        (output()/arm).mkdir()
    save(output()/"config.json",dict(report,dev=dev_ref,steps=args.steps))
    totals={a:np.zeros(2) for a in ARMS}
    primary=None
    for step in range(args.steps+1):
        if step:
            idx=torch.as_tensor(sampler.integers(len(train),size=CONFIG["batch"]),device=device)
            for arm in ARMS:
                totals[arm]+=optimization_step(arm,models[arm],train,idx,opts[arm],scale)
        if step%CONFIG["checkpoints"]:
            continue
        row=[]
        for arm,model in models.items():
            hp,logit=predictions(model,dev)
            result=metrics(hp,logit,dev)
            path=output()/arm/f"step-{step:05}.pt"
            torch.save(dict(schema=SCHEMA,weights=model.state_dict(),step=step,arm=arm,
                            optimizer=opts[arm].state_dict(),generator=sampler.bit_generator.state),path)
            sample=dict(result,step=step,arm=arm,checkpoint=pin(path),
                        training=(totals[arm]/CONFIG["checkpoints"]).tolist())
            totals[arm][:]=0
            row.append(sample)
            if step and (arm not in best or priority(sample)>priority(best[arm])):
                best[arm]=sample
        curve.append(row)
        save(output()/"curve.json",curve)
        if best:
            candidate=max(best.values(),key=priority)
            if primary is None or priority(candidate)>priority(primary):
                primary,elapsed_last=candidate,step
        print("train",step,[(a["arm"],round(a["hybrid"]["m"],3),a["hybrid"]["changes"]) for a in row],round(perf_counter()-start,2),flush=True)
        if step>=CONFIG["min_steps"] and step-elapsed_last>=CONFIG["patience"]*CONFIG["checkpoints"]:
            break
    assert best and primary
    guard_reason=("development_boss_harm" if primary["hybrid"]["boss_clear_harm"] else
                  "too_few_real_changes" if primary["hybrid"]["changes"]<CONFIG["min_changes"] else "eligible")
    rule=dict(short_hp=CONFIG["hybrid_hp"],require_boss_hp_nondecreasing=True,require_boss_win_nondecreasing=True)
    save(output()/"result.json",dict(report,frozen=True,dev=dev_ref,steps=step,chosen=primary,best=best,
          admission=guard_reason,rule=rule,curve=pin(output()/"curve.json"),elapsed=perf_counter()-start,
          matched_final=[dict(arm=r["arm"],step=r["step"],checkpoint=r["checkpoint"]) for r in curve[-1]]))


if __name__=="__main__":
    main()
