"""Reproduce frozen-panel, cache-lifetime and gradient checks on one CPU thread."""
import gzip
import hashlib
import io
import json
import time
from types import MethodType

import numpy as np
import torch

from capacity import Policy, batch
from inputs import EXP, HERE, REPO, WORK, semantics
import verify as old

MODES = ("A2", "B2", "C+2")
FORMS = semantics()


def load_data():
    db = json.loads((WORK / "dataset.json").read_bytes())
    mask = np.array([r[1] for r in db["rows"]])
    return db, [old.record(r, mask) for r in db["records"]]


def model(mode, db):
    torch.manual_seed(3137)
    return Policy(mode, db["rows"], 2 * len(db["kinds"]))


def archived(db):
    phase = REPO / "experiments/m1-rep-3b"
    archives = json.loads((phase / "comparison.json").read_bytes())["archives"]
    for m in ("A", "B", "P2"):
        raw = gzip.decompress((phase / (m + "-checkpoint.pt.gz")).read_bytes())
        assert hashlib.sha256(raw).hexdigest() == archives[m]["raw_sha256"]
        cp = torch.load(io.BytesIO(raw), map_location="cpu", weights_only=False)
        net = old.model(m, db)
        net.load_state_dict(cp["model"])
        dest = WORK / ("old-" + m)
        old.export(net, dest, db)
        for file, key in [("weights.bin", "deployed_sha256"), ("extra.bin", "extra_sha256")]:
            if key in archives[m]:
                assert hashlib.sha256((dest / file).read_bytes()).hexdigest() == archives[m][key]


@torch.no_grad()
def reference(net, db, records, dest):
    net.eval()
    net.export(dest, db)
    results = {}
    with (dest / "reference.f32").open("wb") as stream:
        for i in range(0, len(records), 13):
            rs = records[i:i + 13]
            logits, lp, values, hidden = net(batch(rs, net.mode, FORMS))
            e = a = 0
            for j, r in enumerate(rs):
                pred = [hidden[e:e+r.n], logits[a:a+r.m], lp[a:a+r.m].exp(), values[j]]
                for v in pred:
                    v.numpy().astype("<f4", copy=False).tofile(stream)
                if r.m:
                    assert abs(pred[2].sum().item()-1) < 2e-6
                results[r.group, r.name] = pred
                e += r.n
                a += r.m
    return results


def compare(a, b):
    torch.testing.assert_close(a, b, atol=4e-6, rtol=1e-5)
    return (a-b).abs().max().item() if a.numel() else 0.


def checks(net, rec, refs):
    get = lambda n: refs["contrast", n]
    for name in ("hidden_draw", "future_rng"):
        for a,b in zip(get("visible"),get(name)):
            compare(a,b)
    for j in range(4):
        src = get("base")[j]
        compare(src.flip(0) if j in (1,2) else src, get("menu_reversed")[j])
    diffs = {}
    for a,b in [("base","block"),("base","instance"),("base","ownership"),("base","top"),
                ("base","discard"),("base","exhaust"),("reward_1","reward_2")]:
        delta = (get(a)[3]-get(b)[3]).abs().max().item()
        assert delta > 1e-8,(a,b,delta)
        diffs[b] = delta
    rs=[r for r in rec if r.name in ("shop","five","reward_2","empty_menu","stress")]
    direct = isolation = 0.
    with torch.no_grad():
        for r in rs:
            d=batch([r],net.mode,FORMS)
            x=net(d)
            y=net(d,direct_actor=True)
            direct=max(direct,*[compare(a,b) for a,b in zip(x,y)])
            for a,b in zip((x[3],x[0],x[1].exp(),x[2][0]),refs[r.group,r.name]):
                isolation=max(isolation,compare(a,b))
        d=batch(rs,net.mode,FORMS)
        x=net(d)[0].clone()
        net.ident.bias.add_(.25)
        y=net(d)[0]
        assert (x-y).abs().max().item()>1e-7
        net.ident.bias.sub_(.25)
        compare(x,net(d)[0])
    net.train()
    d=batch(rs,net.mode,FORMS)
    d["num"].requires_grad_()
    logits,_,val,_=net(d)
    (logits.square().mean()+val.square().mean()).backward()
    params=dict(net.named_parameters())
    names=["emb.weight","ident.weight","numerical.weight","residual.weight","actor_ctx.0.weight",
           "value_ctx.0.weight","source.weight","target.weight","actor.weight","critic.weight"]
    if net.mode!="A2":names.extend(["memb.weight","mechanism.weight"])
    if net.mode=="C+2":names.extend(["port.weight","gain","offset","free_scale"])
    grad={k:params[k].grad.norm().item() for k in names}
    grad["raw_input"]=d["num"].grad.norm().item()
    assert all(np.isfinite(v) and v>0 for v in grad.values()),grad
    return dict(contrast=diffs,actor_factorization=direct,batch_isolation=isolation,grad_norm=grad)


def paths(db, rec):
    rs={r.name:r for r in rec if r.group=="directed"}
    zones=json.loads((HERE.parent/"EntityInput/schema.json").read_bytes())["zones"]
    def index(r,z,name):
        return next(i for i,(zone,label,_) in enumerate(r.entities) if zone==zones.index(z) and label==name)
    net=model("C+2",db)
    def capture(self,x,d,raw):
        self.before=x
        return Policy.interact(self,x,d,raw)
    net.interact=MethodType(capture,net)
    with torch.no_grad():
        net.target.weight.zero_()
        net.global_action.weight.zero_()
    def gradient(r,src,dst,rounds,keys,use_actor=True):
        d=batch([r],"C+2",FORMS)
        if not use_actor:
            d["free_r"]=d["free_r"][:0]
            d["free_s"]=d["free_s"][:0]
        allow=torch.tensor([db["kinds"].index(k)*2 for k in keys])
        mask=torch.isin(d["gk"],allow)
        d["gr"]=d["gr"][mask[d["gr"][:,1]]]
        d["receiver_norm"]=torch.bincount(d["gr"][:,0],minlength=r.n).clamp_min(1).float().sqrt()[:,None]
        net.rounds=rounds
        logits,_,_,hidden=net(d)
        score=logits[int(np.flatnonzero(r.act[:,0]==dst)[0])] if use_actor else hidden[dst].sum()
        return torch.autograd.grad(score,net.before)[0][src].norm().item()
    r=rs["five"];src=index(r,"Discard","BodySlam")
    keys=["access/discard","arrival/top"];out={}
    for dst in ("Headbutt","ShrugItOff"):
        for rounds in (1,2):
            out[f"{dst}/{rounds}"]=gradient(r,src,index(r,"Hand",dst),rounds,keys)
    for k in keys:
        out["without/"+k]=gradient(r,src,index(r,"Hand","ShrugItOff"),2,[key for key in keys if key!=k])
    assert out["ShrugItOff/1"]==0 and out["ShrugItOff/2"]>0 and out["Headbutt/1"]>0
    assert all(out["without/"+k]==0 for k in keys)
    for case,zone,owned,suffix,port in [("synergy","Hand","PlayerPower","","event/after_exhaust"),
                                        ("deck_synergy","CardReward","Deck","Card","potential/event/after_exhaust")]:
        r=rs[case]
        for power in ("DarkEmbrace","FeelNoPain"):
            s=index(r,zone,"BurningPact");dst=index(r,owned,power+suffix)
            out[case+"/"+power]=gradient(r,s,dst,1,[port],False)
            assert out[case+"/"+power]>0
            assert gradient(r,s,dst,1,[],False)==0
    return out


def numerics(rec):
    r=next(r for r in rec if r.name=="synergy")
    idx=next(i for i,(_,name,_) in enumerate(r.entities) if name=="BurningPact")
    a=batch([r],"A2",FORMS)["num"].reshape(r.n,24,3)
    b=batch([r],"B2",FORMS)["num"].reshape(r.n,24,3)
    form=r.static[idx]
    assert FORMS[form][0]==.25 and FORMS[form+1][0]==.375
    assert b[idx,22].tolist()==[.125,1.,1.] and a[idx,22].sum()==0
    assert (b[:,:,1:].sum(2)==0).any() and ((b[:,:,1]==0)&(b[:,:,2]==1)).any()
    assert ((b[:,:,1]==1)&(b[:,:,0]==0)).any()
    return dict(BurningPact_draw=[8*FORMS[form][0],8*FORMS[form+1][0]],
                conditional_other_exhaust=8*b[idx,22,0].item(),known_unknown_na=True)


def direct_numeric(db,rec):
    r=next(r for r in rec if r.name=="five")
    zones=json.loads((HERE.parent/"EntityInput/schema.json").read_bytes())["zones"]
    def row(name,zone):
        return next(i for i,(z,n,_) in enumerate(r.entities) if n==name and z==zones.index(zone))
    head=row("Headbutt","Hand")
    body=row("BodySlam","Discard")
    result={}
    for mode in ("B2","C+2"):
        net=model(mode,db)
        net.rounds=1
        with torch.no_grad():
            net.numerical.weight.zero_()
            # Remove the menu shortcut to value. Entity embeddings now have no
            # numerical dependence until the explicit source/critic/port paths.
            net.critic.weight[:,64:128].zero_()
        d=batch([r],mode,FORMS)
        num=d["num"].requires_grad_()
        logits,_,values,hidden=net(d)
        if mode=="B2":
            i=int(np.flatnonzero(r.act[:,0]==head)[0])
            result["source_current_cost"]=abs(torch.autograd.grad(logits[i],num,retain_graph=True)[0][head,3*4].item())
            result["critic_current_cost"]=abs(torch.autograd.grad(values[0,0],num)[0][head,3*4].item())
        else:
            result["discard_count_to_hand_hidden"]=abs(torch.autograd.grad(hidden[head].sum(),num)[0][body,3].item())
    assert all(v>0 for v in result.values())
    return result


def ledger(net,rec):
    params=dict(net.named_parameters())
    total=sum(p.numel() for p in params.values())
    embed=sum(p.numel() for k,p in params.items() if k in ("emb.weight","memb.weight"))
    rows=[];nonzero=[]
    frozen=[r for r in rec if r.group=="frozen"]
    for r in frozen:
        d=batch([r],net.mode,FORMS)
        active_emb=len(torch.unique(torch.cat((d["identity"],d["ids"]))))*32
        if net.mode!="A2":
            mi=set()
            for form in set(r.static):
                mi.update(net.mid[net.moff[form]:net.moff[form+1]].tolist())
            active_emb+=len(mi)*16
        dense=total-embed
        if net.mode=="C+2":
            dense-=(len(net.gain)-len(torch.unique(d["gk"])))*128
            if not len(d["gk"]):dense-=net.port.weight.numel()
        if net.mode=="A2":dense-=net.mechanism.weight.numel()
        roles=sum(len(set(col[col>=0])) for col in r.act[:,:2].T)
        mac=r.n*(32*64+72*64+64*64)+2*(455*96+96*64)+64*96
        mac+=roles*152*96+r.m*(32*96+96*64+64)+216*64+64*2
        if net.mode=="C+2":
            mac+=32*len(r.focus)**2
            if len(r.graph[2]):mac+=r.n*88*64+net.rounds*64*(2*len(r.graph[0])+len(r.graph[1])+len(r.graph[2]))
        rows.append([active_emb,active_emb+dense,mac])
        net.zero_grad(set_to_none=True)
        logits,_,values,_=net(d)
        (logits.square().sum()+values.square().sum()).backward()
        nonzero.append(sum(int(torch.count_nonzero(p.grad)) for p in params.values() if p.grad is not None))
    return dict(total=total,embedding=embed,non_embedding=total-embed,
                observed_nonzero_derivatives=old.percent(nonzero),
                referenced_embedding_dense_upper_bound_dense_MAC_p50_p95=[old.percent(x) for x in zip(*rows)])


def speed(net,rec):
    # Frozen inputs rotate across measurements. No padded fake states.
    rs=[r for r in rec if r.group=="frozen"]
    result={}
    with torch.no_grad():
        net.eval()
        for size in (1,8,32):
            times=[]
            for k in range(24):
                sel=[rs[(k*size+j)%len(rs)] for j in range(size)]
                t=time.perf_counter_ns();d=batch(sel,net.mode,FORMS);t1=time.perf_counter_ns()
                net(d);t2=time.perf_counter_ns()
                if k>=2:times.append([(t1-t)/1e6,(t2-t1)/1e6])
            result[str(size)]=[old.percent(v) for v in zip(*times)]
    net.train()
    opt=torch.optim.Adam(net.parameters(),lr=.002)
    times=[]
    for k in range(12):
        d=batch([rs[(16*k+j)%len(rs)] for j in range(16)],net.mode,FORMS)
        opt.zero_grad(set_to_none=True)
        t=time.perf_counter_ns();lo,lp,v,_=net(d)
        loss=lo.square().mean()+v.square().mean();t1=time.perf_counter_ns()
        loss.backward();t2=time.perf_counter_ns();opt.step();t3=time.perf_counter_ns()
        if k>=2:times.append([(t1-t)/1e6,(t2-t1)/1e6,(t3-t2)/1e6])
    result["train16_forward_backward_adam_ms"]=[old.percent(v) for v in zip(*times)]
    return result


def main():
    import ppo
    mask=ppo.cores()[0]
    ppo.pin(mask)
    torch.set_num_threads(1)
    db,rec=load_data()
    archived(db)
    result=dict(cases=len(rec),pathways=paths(db,rec),direct_numeric=direct_numeric(db,rec),explicit=numerics(rec),threads=1,affinity=mask,
                torch=torch.__version__)
    for m in MODES:
        net=model(m,db)
        refs=reference(net,db,rec,WORK/m)
        result[m]=dict(checks=checks(net,rec,refs),parameters=ledger(net,rec),ms=speed(net,rec))
        print(m,result[m]["parameters"],flush=True)
    one=model("C+2",db)
    one.rounds=1
    reference(one,db,rec,WORK/"C+2-one")
    old.save(EXP/"validation.json",result)


if __name__=="__main__":
    main()
