"""Synchronous batched PPO. Permutations and normalized advantages match REP-3D."""
from collections import defaultdict
from contextlib import contextmanager
from time import perf_counter

import torch
from torch.nn import functional as F
from paths import model
from capacity import Policy, MECH
from rollout import Rollout, transfer


class DevicePolicy(Policy):
    def static(self, ids, forms):
        # Recompute from current parameters. Fixed offsets avoid GPU length reads.
        identity = self.ident(self.emb.weight[:6657]).tanh()[ids]
        if self.mode == "A2":
            return identity, identity.new_zeros((len(ids),MECH))
        table = F.embedding_bag(self.mid,self.memb.weight,self.moff,mode="sum",
                                per_sample_weights=self.mw,include_last_offset=True)
        return identity, table[forms]


def network(mode, db, device):
    torch.manual_seed(3137)
    net = DevicePolicy(mode, db["rows"], 2*len(db["kinds"])).to(device)
    # Segmented normalization, ratios and value losses always consume FP32.
    for head in (net.logit, net.value):
        head.register_forward_hook(lambda module, inputs, out: out.float())
    return net


class Timers:
    def __init__(self, device):
        self.bytes, self.host_pack = 0, 0.0
        self.device, self.events = device, defaultdict(list)

    @contextmanager
    def section(self, name):
        start,end = torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
        start.record()
        yield
        end.record()
        self.events[name].append((start,end))

    def seconds(self):
        torch.cuda.synchronize()
        return {k:sum(a.elapsed_time(b) for a,b in v)/1000 for k,v in self.events.items()}


def update(net,opt,data,micro,mb,precision="fp32",resident=True,pinned=False,audit=None):
    if not 1 <= micro <= mb <= len(data):
        raise ValueError("expected micro <= minibatch <= rollout")
    device = next(net.parameters()).device
    tm = Timers(device)
    start = perf_counter()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    corpus = Rollout([d[1] for d in data],net.mode,device,False,pinned,tm)
    prepared = perf_counter()-start
    with tm.section("initial_transfer"):
        if resident:
            corpus.columns = transfer(corpus.cpu.data,device,pinned,tm)
        ix,old,val,adv = [torch.tensor([d[k] for d in data]) for k in (4,5,6,8)]
        target = val+adv
        adv = (adv-adv.mean())/adv.std().clamp_min(1e-6)
        labels=transfer(dict(ix=ix,old=old,val=val,adv=adv,target=target),device,pinned,tm)
    order = torch.arange(len(data))
    stats,errors = [],[]
    def forward(ids,train):
        with tm.section("select_and_transfer"):
            d=corpus.select(ids)
            subset=ids.to(device)
            menu=d["menu_norm"].flatten().long()
            chosen=labels["ix"][subset]+menu.cumsum(0)-menu
        with torch.autocast("cuda",dtype=torch.bfloat16,enabled=train and precision=="bf16"):
            logits,lp,v,_=net(d,direct_actor=True)
        if audit is not None and not train:
            for k,t in (("logits",logits),("policy",lp.exp()),("values",v)):
                audit[k].append(t.detach().cpu())
        entropy=lp.new_zeros(len(ids)).index_add_(0,d["action_owner"],-lp.exp()*lp)
        return subset,lp[chosen],v[:,0],entropy
    torch.backends.cuda.matmul.allow_tf32=False
    net.eval()
    with torch.no_grad(),tm.section("behavior_inclusive"):
        for ids in order.split(micro):
            sub,lp,v,_=forward(ids,False)
            errors.append(torch.stack(((lp-labels["old"][sub]).abs().max(),(v-labels["val"][sub]).abs().max())))
    parity=torch.stack(errors).amax().item()
    if not parity < 4e-5:
        raise ValueError(f"behavior replay error {parity}")
    torch.backends.cuda.matmul.allow_tf32=(precision=="tf32")
    net.train()
    steps=0
    for _ in range(2):
        for minibatch in torch.randperm(len(data)).split(mb):
            opt.zero_grad(set_to_none=True)
            for ids in minibatch.split(micro):
                with tm.section("forward_loss_inclusive"):
                    sub,lp,v,en=forward(ids,True)
                    lr=lp-labels["old"][sub]
                    ratio=lr.exp()
                    ad=labels["adv"][sub]
                    pg=-torch.minimum(ratio*ad,ratio.clamp(.8,1.2)*ad)
                    mse=(v-labels["target"][sub]).square()
                    loss=(pg+.5*mse-.006*en).sum()/len(minibatch)
                with tm.section("backward"):
                    loss.backward()
                with torch.no_grad():
                    stats.append(torch.stack([x.sum() for x in (pg,mse,en,ratio-1-lr,((ratio-1).abs()>.2).float())]))
            if audit is not None:
                audit["grad"].append(torch.cat([p.grad.flatten() for p in net.parameters() if p.grad is not None]).cpu())
            with tm.section("clip"):
                torch.nn.utils.clip_grad_norm_(net.parameters(),.7,error_if_nonfinite=True)
            with tm.section("adam"):
                opt.step()
            steps+=1
    torch.backends.cuda.matmul.allow_tf32=False
    metrics=dict(zip(("policy","value_mse","entropy","kl","clip_fraction"),
                     (torch.stack(stats).sum(0)/(2*len(data))).tolist()))
    return dict(**metrics,parity=parity,steps=steps,adv_range=[adv.min().item(),adv.max().item()],
                prepare_s=prepared,h2d_bytes=tm.bytes,host_pack_s=tm.host_pack,device_s=tm.seconds(),peak_bytes=torch.cuda.max_memory_allocated(),
                reserved_bytes=torch.cuda.max_memory_reserved(),wall_s=perf_counter()-start)
