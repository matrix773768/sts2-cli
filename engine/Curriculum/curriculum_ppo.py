"""Strict FP32 task-conditioned PPO on a resident REP-3E rollout."""
import numpy as np
import torch
from rollout import Rollout

def diagnostics(data):
    groups = {}
    for row in data:
        phase = "combat" if row[0][0] == COMBAT else "outside"
        for key in (row[9], row[9]+"/"+phase):
            groups.setdefault(key, []).append((row[8], row[6]))
    result = {}
    for key, rows in groups.items():
        adv, value = np.asarray(rows).T
        target = value + adv
        result[key] = dict(n=len(rows), advantage_mean=adv.mean(), advantage_sd=adv.std(),
            prediction=value.mean(), target=target.mean(), mse=np.mean(adv**2),
            ev=float(1-adv.var()/target.var()) if target.var()>1e-14 else None)
    return result

from paths import prior
COMBAT = prior.COMBAT

def update(net, opt, data, mb, micro):
    for row in data:
        r = row[1]
        roles = r.act[:,:2]
        missing = np.iinfo(np.int32).min
        # A masked physical action leaves a gap in the increasing native indices.
        physical = r.act[:,2]
        if (not 0 <= row[4] < r.m or physical[0] < 0 or (np.diff(physical) <= 0).any()
                or ((roles != missing) & ((roles < 0) | (roles >= r.n))).any()):
            raise ValueError("invalid native menu or entity binding")
        if row[9] not in ("A","B","C") or not np.isfinite([row[5],row[6],row[8]]).all():
            raise ValueError("invalid task or nonfinite behavior data")
    corpus = Rollout([d[1] for d in data], net.mode, "cuda", True, False)
    act, old, value, adv = [torch.tensor([d[k] for d in data],device="cuda") for k in (4,5,6,8)]
    head = torch.tensor([int(d[9]=="C") for d in data],device="cuda")
    target = value+adv
    weights = torch.where(head==1, .4, 1.)
    for mask in (head==0, head==1):
        group = adv[mask]
        if len(group)>1:
            adv[mask] = (group-group.mean())/group.std().clamp_min(1e-6)
    def forward(ids):
        d = corpus.select(ids)
        sub = ids.cuda()
        menu = d["menu_norm"].flatten().long()
        chosen = act[sub]+menu.cumsum(0)-menu
        logits, lp, v, _ = net(d,direct_actor=True,ordered_pool=True)
        if not net.training and not (logits.isfinite().all() & lp.isfinite().all() & v.isfinite().all()).item():
            raise ValueError("nonfinite replay menu or value")
        entropy = lp.new_zeros(len(ids)).index_add_(0,d["action_owner"],-lp.exp()*lp)
        return sub, lp[chosen], v.gather(1, head[sub,None]).flatten(), entropy
    errors = []
    net.eval()
    with torch.no_grad():
        for ids in torch.arange(len(data)).split(micro):
            sub, lp, v, _ = forward(ids)
            errors.append(torch.stack(((lp-old[sub]).abs().amax(),(v-value[sub]).abs().amax())))
    parity = torch.stack(errors).amax().item()
    if not parity < 4e-5:
        raise ValueError(f"native replay parity {parity}")
    net.train()
    stats, grads = [], []
    for _ in range(2):
        for batch in torch.randperm(len(data)).split(mb):
            opt.zero_grad(set_to_none=True)
            for ids in batch.split(micro):
                sub, lp, v, entropy = forward(ids)
                logratio = lp-old[sub]
                ratio = logratio.exp()
                pg = -torch.minimum(ratio*adv[sub], ratio.clamp(.8,1.2)*adv[sub])
                mse = (v-target[sub]).square()
                loss = ((pg+.5*mse-.006*entropy)*weights[sub]).sum()/len(batch)
                loss.backward()
                with torch.no_grad():
                    stats.append(torch.stack([x.sum() for x in
                        (pg,mse,entropy,ratio-1-logratio,((ratio-1).abs()>.2).float())]))
            grads.append(torch.nn.utils.clip_grad_norm_(net.parameters(),.7,error_if_nonfinite=True))
            opt.step()
            if not torch.stack([p.isfinite().all() for p in net.parameters()]).all().item():
                raise FloatingPointError("nonfinite parameter after Adam")
    metrics = dict(zip(("policy","mse","entropy","kl","clip_fraction"),
                       (torch.stack(stats).sum(0)/(2*len(data))).tolist()))
    if not np.isfinite(list(metrics.values())).all():
        raise FloatingPointError("nonfinite PPO diagnostics")
    return dict(**metrics, gradient_norms=torch.stack(grads).tolist(), parity=parity)
