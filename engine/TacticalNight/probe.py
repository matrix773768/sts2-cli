"""One instrumented generation at the frozen start. Timings exclude diagnostic gradient replays."""
import argparse
import sys
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "TacticalLearning"))
import run
import production
from auxiliary import torch
from benchmark import benchmark
from contract import OUT, TASKS, assets
from policy import base
from supervision import Bank

def now():
    torch.cuda.synchronize()
    return time.perf_counter()

def summarize(x):
    return dict(mean=float(np.mean(x)), median=float(np.median(x)), p90=float(np.quantile(x,.9)), maximum=float(np.max(x)))

def profile(name):
    times = Counter()
    counters = Counter()
    evidence = {}
    native = np.zeros(3, dtype=np.int64)
    contrast, adv, gap, centered, tv, kl, flips = [], [], [], [], [], [], []
    actual_steps = []

    def timed(label, fn):
        def call(*a, **kw):
            start = now()
            result = fn(*a, **kw)
            duration=now()-start
            times[label] += duration
            counters[label] += 1
            if label in ("workers_publish_including_start","save_including_start"):
                times[label+"_call"+str(counters[label])] = duration
            return result
        return call

    def cpu_timed(label,fn):
        def call(*args,**kwargs):
            t=time.perf_counter()
            value=fn(*args,**kwargs)
            times[label]+=time.perf_counter()-t
            return value
        return call

    jobs = production.run_jobs
    def measured_jobs(*args):
        rows, shards = jobs(*args)
        for r in rows:
            native[:] += r["profile_ns"]
            counters["native_decisions"] += r["steps"]
        return rows, shards

    original = run.update
    def learner(h,opt,batch,sd,temp,**kw):
        offset = 0
        search_loss = None
        train_outputs = None
        weight = h.net.tactical_read.weight
        params = [p for p in h.net.parameters() if p.requires_grad]
        initial = weight.detach().clone()
        advantage = torch.tensor(np.array([r[8] for r in batch],np.float32),device="cuda")
        advantage = (advantage-advantage.mean())/(advantage.std(unbiased=False)+1e-8)
        forward, loss, backward = h.forward, Bank.loss, torch.Tensor.backward
        search_active = False

        def measured_forward(d,g,t):
            nonlocal offset, train_outputs
            tick = now()
            out = forward(d,g,t)
            duration = now()-tick
            if search_active:
                return out
            if torch.is_grad_enabled():
                times["ppo_network_forward"] += duration
                train_outputs = out
            else:
                times["parity_network_forward"] += duration
                diagnostic = now()
                sizes = d["menu_norm"].flatten().long().cpu().numpy()
                cuts = np.cumsum(sizes)[:-1]
                arrays = [np.split(t.detach().cpu().double().numpy(),cuts) for t in
                          (h.pred,out[0],h.contribution.flatten())]
                for z,a,c in zip(*arrays):
                    row=batch[offset]
                    old=a-c
                    p=np.exp(a-a.max())
                    q=np.exp(old-old.max())
                    p/=p.sum()
                    q/=q.sum()
                    contrast.append(z[row[4]]-(p[:,None]*z).sum(0))
                    adv.append(float(row[8]))
                    centered.extend(abs(c-c.mean()))
                    flips.append(int(a.argmax()!=old.argmax()))
                    if len(old)>1:
                        top=np.sort(old)[-2:]
                        gap.append(top[1]-top[0])
                    tv.append(.5*abs(p-q).sum())
                    kl.append((p*(np.log(p)-np.log(q))).sum())
                    offset+=1
                times["diagnosis_during_parity"]+=now()-diagnostic
            return out

        def measured_loss(bank,*a,**k):
            nonlocal search_loss,search_active
            search_active = True
            try:
                search_loss, gradients = timed("search_forward_objective",loss)(bank,*a,**k)
            finally:
                search_active = False
            return search_loss.detach(), gradients

        candidate = kw["candidate_loss"]
        def candidate_loss(head,idx):
            if not actual_steps:
                ids=idx.numpy()
                sizes=np.array([batch[i][1].m for i in ids])
                loc=sizes.cumsum()-sizes+np.array([batch[i][4] for i in ids])
                lp=train_outputs[1][loc]
                old=lp.new_tensor([batch[i][5] for i in ids])
                ratio=(lp-old).exp()
                a=advantage[idx]
                pg=-torch.minimum(ratio*a,ratio.clamp(.8,1.2)*a).mean()
                evidence["first_policy_gradient"]=torch.autograd.grad(pg,weight,retain_graph=True)[0].flatten().tolist()
            return candidate(head,idx)

        def measured_backward(main):
            timesearch = search_loss*.12
            for label, objective in (("search_backward","search"),("ppo_online_backward","main")):
                value = timesearch if objective=="search" else main
                timed(label,torch.autograd.grad)(value,params,retain_graph=True,allow_unused=True)
            # Identical derivatives of the original combined objective. These weights are diagnostic only.
            backward(main + (timesearch-timesearch.detach()))

        train_mode = h.net.train
        parity_start = 0.
        def switch_mode(mode=True):
            nonlocal parity_start
            if not mode:
                parity_start=now()
            elif parity_start:
                times["parity_full"]=now()-parity_start-times["diagnosis_during_parity"]
                parity_start=0.
            return train_mode(mode)

        step = opt.step
        def measured_step(*a,**k):
            before=weight.detach().clone()
            grad=weight.grad.detach().clone()
            result=step(*a,**k)
            actual_steps.append(dict(clipped_gradient_norm=float(grad.norm()),delta=(weight-before).detach().flatten().tolist()))
            return result

        with ExitStack() as ctx:
            for obj,key,value in [(h,"forward",measured_forward),(Bank,"loss",measured_loss),
                                  (torch.Tensor,"backward",measured_backward),(opt,"step",measured_step),(h.net,"train",switch_mode)]:
                ctx.enter_context(patch.object(obj,key,value))
            kw["candidate_loss"]=candidate_loss
            metrics=original(h,opt,batch,sd,temp,**kw)
        evidence.update(tasks=TASKS,parameters36=initial.flatten().tolist(),parameters37=weight.flatten().tolist(),
                        steps=actual_steps, correlation=np.corrcoef(np.array(contrast).T,adv)[:-1,-1].tolist(),
                        original_top2=summarize(gap),comparable=len(gap),centered_abs=summarize(centered),
                        total_variation=summarize(tv),kl_full_to_removed=summarize(kl),flips=sum(flips),states=len(flips))
        return metrics

    with ExitStack() as ctx:
        for obj,key,val in [(run,"update",learner),(run,"EXE",assets.resolve("engine-builds/rep7b1-timing/target/release/rep4a1.exe")),
                            (production.prior.Reader,"frame",cpu_timed("decode_frames",production.prior.Reader.frame)),
                            (production,"typed",cpu_timed("typed_thread_seconds",production.typed)),
                            (production,"credit",cpu_timed("credit",production.credit)),
                            (production,"Corpus",cpu_timed("host_collate",production.Corpus)),
                            (production,"run_jobs",measured_jobs),(production,"transfer",timed("corpus_h2d_pack_copy",production.transfer)),
                            (run,"publish",timed("export",run.publish)),(run.Session,"save",timed("save_including_start",run.Session.save)),
                            (base.Workers,"publish",timed("workers_publish_including_start",base.Workers.publish))]:
            ctx.enter_context(patch.object(obj,key,val))
        benchmark(name,1,False)
    folder=assets.resolve("checkpoints/"+name)
    times["start_and_latest_save_count"]=2
    base.save(folder/"probe.json",dict(timing=times,native_worker_seconds=(native/1e9).tolist(),counters=counters,readout=evidence))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("name")
    profile(p.parse_args().name)
