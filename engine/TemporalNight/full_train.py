"""Train only genuinely sampled outside choices in a complete native NoSL run."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import random
from statistics import mean
from time import perf_counter, sleep, time

import numpy as np
import torch
from torch.nn import functional as F

from act_native import card_family, freeze_worlds, p, source_pins
from act_train import DEV as ACT_DEV, digest, model_at, seeds
from full_native import DEV, DATA, FullWorkers, build_pins, tape_parts
from night_paths import CONTRACT, RAW, cutoff, historical, read, save, seal, sha
from value_train import write_tensor

A_PER_GENERATION=384
B_PER_GENERATION=96
MARKS=(0,2,4,8,12,16,20,24,28,32,36,40,44,48)
MINIBATCH=64


def policy_batch(choices, device):
    items=[v for f,states in choices for v in ((f,s) for s in states)]
    lengths=[len(ss) for _,ss in choices]
    return p.native.learning.packed(items,device),lengths


def summarize_logits(actor, critic, batch, sizes, anchors):
    a = actor(*batch).split(sizes)
    v = critic(*batch).split(sizes)
    logits = [res+base for res,base in zip(a,anchors,strict=True)]
    return logits,torch.stack([r.mean() for r in v])


class CardPolicy:
    """Frozen first-Act incumbent plus a learned residual, with a separate full-run Critic."""
    def __init__(self, base, actor, critic, seed, sample, prefix):
        self.base,self.actor,self.critic=base,actor,critic
        self.rng=np.random.default_rng([seed,len(prefix),220662]) if sample else None
        self.records=[]

    @torch.inference_mode()
    def __call__(self, request):
        family,states=card_family(request)
        batch,sizes=policy_batch([(family,states)],"cpu")
        stage=int(request["full_act"])
        if stage==1:
            # The frozen B-XL incumbent keeps its exact FP32 sigmoid tie behavior.
            anchor=self.base(*batch).sigmoid()*4
        else:
            anchor=torch.zeros(len(states))
            anchor[int(request["full_base"])]=2.5
        logits,expected=summarize_logits(self.actor,self.critic,batch,sizes,[anchor])
        line=logits[0]
        if self.rng is None:
            return int(line.argmax())
        prob=line.softmax(0).double().numpy()
        prob/=prob.sum()
        i=int(self.rng.choice(len(prob),p=prob))
        self.records.append(dict(public=request,action=i,logp=float(line.log_softmax(0)[i]), critic=float(expected[0]),
                                 anchor=anchor.tolist(),act=stage,earned=float(request["full_earned"])))
        return i


def zero_head(model):
    last=model.head[-1]
    torch.nn.init.zeros_(last.weight)
    torch.nn.init.zeros_(last.bias)


def state_at(base):
    torch.manual_seed(220662);torch.cuda.manual_seed_all(220662)
    actor=deepcopy(base).cuda().train()
    zero_head(actor)
    critic=p.native.learning.Value().cuda()
    zero_head(critic)
    opt=torch.optim.Adam([*actor.parameters(),*critic.parameters()],lr=.0003)
    return actor,critic,opt,random.Random(992606)


def build_jobs(generation, training_index):
    current=[dict(seed=s,course="A") for s in seeds("N6-train",(generation-1)*A_PER_GENERATION,A_PER_GENERATION)]
    if generation<=1:
        return current
    saved=read(training_index) if training_index.exists() else {}
    used={j["seed"] for gen in saved.values() for j in gen if j["course"]=="B"}
    bank=DEV/"course"
    options=[]
    frozen={int(file.stem.split("-",1)[0]):file for file in sorted(bank.glob("*.json"))}
    for generation_id in sorted(frozen,reverse=True)[:4]:
        options.extend(read(frozen[generation_id]))
    rng=random.Random(220662+generation)
    rng.shuffle(options)
    late={2:[],3:[]}
    for e in options:
        if e["seed"] not in used:
            late[min(3,e["act"])].append(e)
    pick=[]
    while len(pick)<B_PER_GENERATION and any(late.values()):
        for chapter in (3,2):
            while late[chapter]:
                w=late[chapter].pop()
                if w["seed"] in used:
                    continue
                used.add(w["seed"])
                pick.append(dict(w,course="B"))
                break
            if len(pick)==B_PER_GENERATION:
                break
    return current+pick


def seeds_for_generation(generation):
    path=DEV/"training-index.json"
    previous=read(path) if path.exists() else {}
    if str(generation) not in previous:
        previous[str(generation)]=build_jobs(generation,path)
        save(path,previous)
    return previous[str(generation)]


def capture_output(job,w,choices,timing,replay):
    act=w["full"]
    start=len(job.get("prefix",[]))
    tape,attempted=tape_parts(w)
    full_tape=job.get("prefix",[])+tape
    assert len(full_tape)==start+w["steps"]
    if attempted is not None:
        choices=[q for q in choices if q["public"]["full_step"]<w["steps"]]
    for item in choices:
        tick=start+item["public"]["full_step"]
        offset=replay["full"]["rewards_before"][start] if start else 0.
        assert abs(replay["full"]["rewards_before"][tick]-(offset+item["earned"]))<2e-5
    return dict(seed=job["seed"],course=job["course"],status=w["status"],verified=True,steps=w["steps"],
                attempted_unresolved=attempted,
                floor=act["floor"],act=act["act"],hp=act["hp"],reward=act["reward"],replay=replay,choices=choices,
                bosses=act["bosses"],passed=act["passed"],transitions=act["act_transitions"],resources=w["terminal_inventory"],
                donors=act["entries"],statistics=timing,job=job,tape=full_tape,
                settlements=[{k:f[k] for k in ("enc","room","floor","entry","hp","win","potions")} for f in w["settled"]])


def run_phase(label,jobs,backend,assets,builds,base,actor,critic,lanes,end,cp,*,sample):
    from guard import cpu
    directory=DATA/label
    start=perf_counter()
    cpu_begin=cpu()
    folder=DEV/"phases"
    contract=dict(checkpoint=cp,backend=backend["winner"],build=builds,
                  sampled_outside=sample, jobs=jobs)
    ident=seal(folder/(label+"-plan.json"),contract)
    arm=backend["winner"]
    new_model=model_at(arm,backend["candidate"])
    factory=lambda seed,job,random_:CardPolicy(base,actor,critic,seed,random_,job.get("prefix",[]))
    workers=FullWorkers(arm,assets,builds,new_model,factory)
    files=[];rows=[]

    def block(item):
        i, group=item
        fname=directory/f"{i:04}.json.gz"
        repaired=directory/f"{i:04}-recovered.json.gz"
        if repaired.exists():
            old=read(repaired)
            assert old["plan"]==ident
            return repaired,old["rows"]
        if fname.exists():
            old=read(fname)
            assert old["plan"]==ident
            rejected=directory/f"{i:04}-rejected.json.gz"
            invalid=[r for r in old["rows"] if r["status"]=="ReplayFailure"]
            if invalid and rejected.exists():
                raw=read(rejected)
                assert raw["plan"]==ident
                replayed={}
                cases=raw["world"]
                for (job,w),proof in zip(cases,workers.proof(cases),strict=True):
                    row=capture_output(job,w,[],{},proof)
                    if sample:
                        row["decisions_unavailable_after_recovery"]=True
                    replayed[(job["seed"],job["course"])]=row
                result=[replayed.get((r["seed"],r["course"]),r) if r["status"]=="ReplayFailure" else r
                        for r in old["rows"]]
                save(repaired,dict(plan=ident,rows=result,recovered_from=digest(rejected),
                                   transitions_recollected=False))
                return repaired,result
            return fname,old["rows"]
        played=[]
        original=[]
        errors={}
        for local,job in enumerate(group):
            try:
                world,q,clk=workers.play(job,sample=sample)
                original.append((local,job,world,q,clk))
                played.append((job,world))
            except Exception as e:
                errors[local]=dict(seed=job["seed"],course=job["course"],status="EngineeringFailure",
                                   reason=str(e),verified=False,job=job)
                workers.reset_native()
        proven={}
        proof_error=None
        try:
            replays=workers.proof(played) if played else []
            for (i,job,w,q,clk),proof in zip(original,replays,strict=True):
                proven[i]=capture_output(job,w,q,clk,proof)
        except Exception as e:
            proof_error=repr(e)
            save(directory/f"{i:04}-rejected.json.gz",dict(plan=ident,error=proof_error,world=played))
            for k,job,_,_,_ in original:
                errors.setdefault(k,dict(seed=job["seed"],course=job["course"],status="ReplayFailure",
                                         reason=proof_error,verified=False,job=job))
        results=[proven[k] if k in proven else errors[k] for k in range(len(group))]
        save(fname,dict(plan=ident,rows=results))
        return fname,results

    chunks=[(i//8,jobs[i:i+8]) for i in range(0,len(jobs),8)]
    try:
        with ThreadPoolExecutor(lanes) as threads:
            for first in range(0,len(chunks),lanes):
                if time()+60>=end:
                    break
                for path,result in threads.map(block,chunks[first:first+lanes]):
                    files.append(digest(path))
                    rows.extend(result)
    finally:
        workers.close()
    complete=[r for r in rows if r["verified"]]
    counts=Counter(r["status"] for r in rows)
    counts["UnattemptedAtCutoff"]=len(jobs)-len(rows)
    data=dict(files=files,status=dict(counts),allocated=len(jobs),executed=len(rows),verified=len(complete),
        A_allocated=sum(q["course"]=="A" for q in jobs), B_allocated=sum(q["course"]=="B" for q in jobs),
        decided=sum(r["status"] in ("Death","Victory") for r in complete), seconds=perf_counter()-start,cpu=cpu()-cpu_begin,
        full_wins=sum(r["status"]=="Victory" and r["course"]=="A" for r in complete),
        continuation_wins=sum(r["status"]=="Victory" and r["course"]=="B" for r in complete),
        boss_seen=[sum(b in r["bosses"] and r["course"]=="A" for r in complete) for b in range(1,5)],
        boss_pass=[sum(b in r["passed"] and r["course"]=="A" for r in complete) for b in range(1,5)],
        act_seen=[sum(r["act"]>=a and r["course"]=="A" for r in complete) for a in range(1,4)],
        mean_floor=sum(r["floor"] for r in complete if r["course"]=="A")/max(1,sum(q["course"]=="A" for q in jobs)),
        mean_final_HP=mean(r["hp"] for r in complete) if complete else 0.,
        mean_deck_size=mean(len(r["resources"]["deck"]) for r in complete) if complete else 0.,
        mean_native_reward=mean(r["reward"] for r in complete) if complete else 0., policy=cp)
    save(folder/(label+".json"),data)
    for r in complete:
        if r["status"]!="Victory":
            continue
        assert r["replay"]["status"]=="Victory"
        save(DATA/"victories"/f'{label}-{r["seed"]}-{r["course"]}.json.gz',
             dict(result=r,checkpoint=cp,plan=ident,training=sample,builds=builds,
                  role="B prefix continuation" if r["course"]=="B" else
                       "A sampled training donor" if sample else "A development new start"))
    print("N6",label,dict(wins=data["full_wins"],planned=len(jobs),verified=len(complete),
         floor=data["mean_floor"],late=data["act_seen"][2],wall=round(data["seconds"],1)),flush=True)
    return rows,data


def admit_donors(rows,generation):
    source=[]
    for r in rows:
        if not r["verified"] or r["course"]!="A":
            continue
        for chapter in (2,3):
            candidates=[e for e in r["donors"] if e["act"]==chapter]
            if not candidates:
                continue
            pick=min(candidates,key=lambda e:hashlib.sha256(f'{r["seed"]}/{e["pos"]}'.encode()).digest())
            fields={k:pick[k] for k in ("floor","act","room","enc","boss")}
            prefix=r["tape"][:pick["pos"]]
            source.append(dict(seed=r["seed"],prefix=prefix,**fields,source_proof=r["replay"]["hash"]))
    path=DEV/"course"/f"{generation:03}.json"
    if path.exists():
        old=read(path)
        if old!=source:
            by_entry={(q["seed"],q["act"]):q for q in source}
            assert all(by_entry[(q["seed"],q["act"])]==q for q in old)
            revised=path.with_name(f"{generation:03}-recovered.json")
            seal(revised,source)
    else:
        seal(path,source)
    return Counter(x["act"] for x in source)


def transitions(rows):
    items=[];part=Counter()
    for r in rows:
        if not r["verified"] or r["status"] not in ("Death","Victory"):
            continue
        future=float(r["reward"])
        next_value=0.
        gae=0.
        for q in reversed(r["choices"]):
            family,states=card_family(q["public"])
            reward=future-q["earned"]
            gae=reward+next_value-q["critic"]+.95*gae
            items.append((family,states,q["anchor"],q["action"],q["logp"],q["critic"]+gae,gae,r["course"],q["act"]))
            part[f'{r["course"]}/{q["act"]}']+=1
            future=q["earned"];next_value=q["critic"]
    return items,part


def ppo(actor,critic,opt,examples,rng):
    advantage=np.asarray([e[6] for e in examples],np.float32)
    advantage=(advantage-advantage.mean())/max(1e-5,advantage.std())
    rows=list(range(len(examples)))
    profile=[]
    initial_parity=0.
    for epoch in range(2):
        rng.shuffle(rows)
        for i in range(0,len(rows),MINIBATCH):
            indices=rows[i:i+MINIBATCH]
            ds=[examples[k] for k in indices]
            batch,lens=policy_batch([(a,b) for a,b,*_ in ds],"cuda")
            anchors=[torch.tensor(x[2],device="cuda") for x in ds]
            logits,values=summarize_logits(actor,critic,batch,lens,anchors)
            lps=[line.log_softmax(0) for line in logits]
            lp=torch.stack([z[x[3]] for z,x in zip(lps,ds,strict=True)])
            old=torch.tensor([x[4] for x in ds],device="cuda")
            if not profile:
                initial_parity=float((lp.detach()-old).abs().max())
                assert initial_parity<2e-4
            ratio=(lp-old).exp()
            adv=torch.as_tensor(advantage[indices],device="cuda")
            goal=torch.tensor([x[5] for x in ds],device="cuda")
            policy=-torch.minimum(adv*ratio,adv*ratio.clamp(.8,1.2)).mean()
            regression=F.mse_loss(values,goal)
            entropy=torch.stack([-(z.exp()*z).sum() for z in lps]).mean()
            loss=policy+.5*regression-.005*entropy
            opt.zero_grad(set_to_none=True);loss.backward()
            grad=torch.nn.utils.clip_grad_norm_([*actor.parameters(),*critic.parameters()],1.,error_if_nonfinite=True)
            opt.step()
            profile.append([float(x.detach()) for x in (loss,policy,regression,entropy,grad)])
    result=dict(zip(("loss","policy","critic","entropy","gradient"),np.array(profile).mean(0).tolist(),strict=True))
    return dict(result,batches=len(profile),first_behavior_logp_max_abs=initial_parity,epochs=2,unique=len(examples))


def checkpoint(actor,critic,opt,rng,generation,stats):
    states={n:{k:v.detach().cpu() for k,v in model.state_dict().items()} for n,model in (("actor",actor),("full_critic",critic))}
    identity=dict(contract=sha(DEV/"contract.json"),generation=generation)
    path=DATA/"checkpoints"
    dep=write_tensor(path/f"deploy-{generation:03}.pt",dict(identity=identity,**states))
    recover=write_tensor(path/f"training-{generation:03}.pt",dict(identity=identity,**states,opt=opt.state_dict(),
               sampler=rng.getstate(),cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state()))
    rec=dict(generation=generation,deploy=dep,training=recover,stats=stats)
    save(DEV/"points"/f"{generation:03}.json",rec)
    return rec


def resume(actor,critic,opt,rng):
    known=sorted((DEV/"points").glob("*.json"))
    if not known:
        return checkpoint(actor,critic,opt,rng,0,{})
    row=read(known[-1])
    pin=row["training"]
    path=RAW/pin["path"]
    assert sha(path)==pin["sha256"]
    data=torch.load(path,map_location="cuda",weights_only=False)
    assert data["identity"]==dict(contract=sha(DEV/"contract.json"),generation=row["generation"])
    actor.load_state_dict(data["actor"]);critic.load_state_dict(data["full_critic"])
    opt.load_state_dict(data["opt"]);rng.setstate(data["sampler"])
    torch.set_rng_state(data["cpu"].cpu());torch.cuda.set_rng_state(data["cuda"].cpu())
    return row


def evaluate(label, actor,critic,cp,backend,assets,builds,base,lanes,end):
    jobs=[dict(seed=s,course="A") for s in seeds("N6-dev")]
    folder=DEV/"phases"/(label+".json")
    if folder.exists():
        r=read(folder)
        if r["allocated"]==r["executed"] and not r["status"].get("ReplayFailure"):
            return r
    return run_phase(label,jobs,backend,assets,builds,base,deepcopy(actor).eval().cpu(),deepcopy(critic).eval().cpu(),
                     lanes,end,cp,sample=False)[1]


def outcome_order(r):
    return (r["full_wins"],r["act_seen"][2],r["act_seen"][1],sum(r["boss_pass"]),r["mean_floor"])


def train(backend,n5,lanes,end):
    freeze_worlds()
    pins=build_pins()
    source=source_pins()
    outside=n5["best"]["deployment"]
    path=RAW/outside["path"]
    assert sha(path)==outside["sha256"]
    base=p.native.model_from(path,"cpu")
    assert n5["backend"]==backend["winner"]
    contract=dict(task_contract=sha(CONTRACT),backend=backend["winner"],act1_model=backend["candidate"],
         later_combat="U5313 greedy without O96",others="frozen REP-5",base_outside=outside,
         trained_component="legal projected card rewards only; incumbent anchoring and native observed behavior",
         builds=pins,dev=WORLDS_DEV(), A_fresh_per_round=A_PER_GENERATION,B_max=B_PER_GENERATION,
         B_rule="unused training-world natural prefix, from a previously independently verified A run; favor Act 3 within allocation",
         optimization="Adam .0003, 2 passes, mini 64, PPO clip .2, grad norm 1, GAE(1,.95), entropy .005, Critic coefficient .5",
         reward="legacy native floor advance .02, Boss awards 0.5/0.5/1.5/0, Victory +4, actual settled steps",
         selection="new-start victories, Act III arrivals, Act II arrivals, all bosses passed, mean floor, earlier tie",
         check=MARKS)
    seal(DEV/"contract.json",contract)
    actor,critic,opt,rng=state_at(base)
    point=resume(actor,critic,opt,rng)
    current=point["generation"]
    path=DEV/"learning.json"
    ledger=read(path) if path.exists() else {"best":0,"evaluations":{}}
    prior_eval=ledger["evaluations"].get(str(current))
    if current in MARKS and (prior_eval is None or prior_eval["status"].get("ReplayFailure")):
        meter=evaluate(f"dev-{current:03}",actor,critic,point,backend,source,pins,base,lanes,end)
        ledger["evaluations"][str(current)]=meter
        save(path,ledger)
    for generation in range(current+1,MARKS[-1]+1):
        if time()+300>=end:
            break
        started=perf_counter()
        jobs=seeds_for_generation(generation)
        rows,counts=run_phase(f"train-{generation:03}",jobs,backend,source,pins,base,deepcopy(actor).eval().cpu(),
                            deepcopy(critic).eval().cpu(),lanes,end,point,sample=True)
        donors=admit_donors(rows,generation)
        examples,exposure=transitions(rows)
        if len(examples)<MINIBATCH or time()+50>=end:
            break
        stat=ppo(actor,critic,opt,examples,rng)
        point=checkpoint(actor,critic,opt,rng,generation,dict(update=stat,course=dict(exposure),
                          donors=dict(donors),counts=counts,elapsed=perf_counter()-started))
        if generation in MARKS and time()+150<end:
            meter=evaluate(f"dev-{generation:03}",actor,critic,point,backend,source,pins,base,lanes,end)
            if meter["allocated"]==meter["verified"]:
                ledger["evaluations"][str(generation)]=meter
                ledger["best"]=int(max(ledger["evaluations"],key=lambda k:(outcome_order(ledger["evaluations"][k]),-int(k))))
            save(path,ledger)
    ledger["latest"]=point
    ledger["best_checkpoint"]=read(DEV/"points"/f'{ledger["best"]:03}.json')
    save(path,ledger)
    save(DEV/"end.json",dict(last=point["generation"],best=ledger["best"],checks=sorted(ledger["evaluations"]),
                             fully_native=True,finish=time()))


def WORLDS_DEV():
    from act_native import WORLDS
    return WORLDS["N6-dev"]


def preflight(lanes):
    deadline=min(time()+600,cutoff("value_safe"))
    while not (DEV/"bridge.json").exists() and time()+75<deadline:
        sleep(5)
    assert (DEV/"bridge.json").exists()
    assets=source_pins()
    base=p.native.model_from(historical.pinned(assets["outside_cards"]),"cpu")
    actor,critic,opt,rng=state_at(base)
    initial=dict(role="isolated PPO scratch, never used for formal training")
    jobs=[dict(seed=s,course="A") for s in seeds("run-pilot",offset=56,n=24)]
    played,m=run_phase("pilot",jobs,dict(winner="B",candidate=None),assets,build_pins(),base,
                       deepcopy(actor).eval().cpu(),deepcopy(critic).eval().cpu(),lanes,deadline,initial,sample=True)
    assert m["verified"]==len(jobs)
    items,course=transitions(played)
    assert len(items)>=MINIBATCH and any(k.endswith("/2") for k in course)
    result=ppo(actor,critic,opt,items,rng)
    assert result["unique"]==sum(course.values())
    seal(DEV/"training-preflight.json",dict(checks=result,course=dict(course),native=m,
          temporary_weights_retained=False))
    print("N6 prototype PPO accepted",len(items),"verified online outside decisions",flush=True)


if __name__=="__main__":
    ap=ArgumentParser()
    ap.add_argument("--lanes",type=int,default=12)
    ap.add_argument("--pilot",action="store_true")
    args=ap.parse_args()
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    if args.pilot:
        preflight(args.lanes)
        raise SystemExit(0)
    pending=ACT_DEV/"end.json"
    while time()+600<cutoff("run_safe") and not pending.exists():
        sleep(20)
    if pending.exists() and (DEV/"bridge.json").exists() and (DEV/"training-preflight.json").exists():
        phase=DEV/"clock.json"
        if not phase.exists():
            now=time()
            seal(phase,dict(start=now,end=min(now+9000,cutoff("run_safe"))))
        train(read(ACT_DEV/"backend.json"),read(pending),args.lanes,read(phase)["end"])
