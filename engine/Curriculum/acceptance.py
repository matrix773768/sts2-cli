"""Targeted acceptance using training-only roots and independent FW1/FW2 computations."""
import argparse
import importlib.util
from pathlib import Path
import shutil
import tempfile
import random
import subprocess
from session import (BANK, EXP, HERE, NATIVE, REPO, RESULT, Workers, admitted, bank, boot,
                     develop, export, np, prior, read, run_jobs, save, torch)
from paths import batch, FORMS, model
from credit import atomic as fw1
from curriculum_ppo import update as gpu_update

spec=importlib.util.spec_from_file_location("rep4a_entry",HERE/"train.py")
entry=importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)

def protection():
    def state():
        return dict(bad=0,stop=None,best=None,update=0,window={"executed":100,"selected":25})
    def point(st,dead,valid):
        st["window"]={"executed":100,"selected":valid}
        entry.assess(st,dict(n=96,status={"Death":dead,"Truncated":96-dead},wins=0,reach=[96,0,0],mean_floor=1.))
    for dead,valid in ((72,25),(96,24)):
        st=state()
        point(st,dead,valid)
        assert st["bad"]==1 and st["stop"] is None
        point(st,73,25)
        assert st["bad"]==0
        point(st,dead,valid)
        point(st,dead,valid)
        assert st["stop"] and st["bad"]==2
    return True

def check_returns(shards, mask):
    errors=[]
    for path in shards:
        grouped=admitted([path],mask)
        offset=dict.fromkeys("ABC",0)
        for row in read(path/"episodes.json"):
            if not row["valid"]:
                continue
            t=row["task"]
            ep=grouped[t][offset[t]:offset[t]+row["steps"]]
            offset[t]+=len(ep)
            reward=np.array([d[7] for d in ep])
            value=np.array([d[6] for d in ep])
            adv=np.array([d[8] for d in ep])
            def explicit(indices):
                if not len(indices): return
                stops=[*indices[1:],len(ep)]
                delta=np.array([reward[i:j].sum()+(value[j] if j<len(ep) else 0)-value[i]
                                for i,j in zip(indices,stops)])
                for k,i in enumerate(indices):
                    errors.append(abs(adv[i]-sum(delta[k:]*.97**np.arange(len(delta)-k))))
            if t=="C":
                assert row["status"] in ("Death","BattleVictory")
                assert not reward[:-1].any()
                assert (1<=reward[-1]<=1.5) if row["status"]=="BattleVictory" else reward[-1]==0
                explicit(list(range(len(ep))))
            else:
                # Atomic credit on combat steps still has the immediately next state's value.
                deltas=reward+np.append(value[1:],0.)-value
                for k,d in enumerate(ep):
                    if d[0][0]==prior.COMBAT:
                        errors.append(abs(d[8]-sum(deltas[k:]*.97**np.arange(len(ep)-k))))
                explicit([i for i,d in enumerate(ep) if d[0][0]!=prior.COMBAT])
    assert max(errors)<1e-8
    return max(errors)

class FW1Adapter(torch.nn.Module):
    def __init__(self, net):
        super().__init__()
        self.net=net
    def forward(self, rows):
        records=[r[1] for r in rows]
        logits,_,values,_=self.net(batch(records,self.net.mode,FORMS))
        menu=logits.split([r.m for r in records])
        padded=torch.nn.utils.rnn.pad_sequence(menu,batch_first=True,padding_value=-1e9)
        return padded,values[torch.arange(len(rows)),[r[3] for r in rows]]

def run():
    out=REPO.parent/"rep4a-build/acceptance"
    out.mkdir(parents=True,exist_ok=True)
    db,net,shadow,opt=boot("B2")
    mask=np.array([r[1] for r in db["rows"]])
    export(net,shadow,out,db)
    roots=bank()
    gen=random.Random(148811)
    jobs=[dict(seed=96000000+i,task="A",rng=i,sample=True,reward=entry.REWARD) for i in range(3)]
    for t,n in (("B",6),("C",40)):
        for i,r in enumerate(gen.sample([r for r in roots if t=="C" or r["act"]>=2],n)):
            jobs.append(dict(**r,task=t,rng=len(jobs)+111,sample=True,reward=entry.REWARD))
    workers=Workers(NATIVE,EXP.parent,out,4)
    try:
        workers.publish()
        rows,shards=run_jobs(workers,jobs)
        errors=check_returns(shards,mask)
        data=admitted(shards,mask)
    finally:
        workers.close()
    assert any(r["task"]=="C" and r["status"]=="BattleVictory" for r in rows)
    trace=[r for t,n in zip("ABC",(48,29,19)) for r in gen.sample(data[t],n)]
    for r in trace:
        r[3]=int(r[9]=="C")
    cpu=FW1Adapter(model("B2",db))
    cpu_opt=torch.optim.Adam(cpu.parameters(),lr=.002)
    torch.manual_seed(4074)
    rng=torch.get_rng_state()
    cpu_result=fw1.update(cpu,cpu_opt,trace)
    torch.set_rng_state(rng)
    gpu=gpu_update(net,opt,trace,len(trace),len(trace))
    deltas=[float((a.detach()-b.detach().cpu()).abs().max()) for a,b in zip(cpu.net.parameters(),net.parameters())]
    differences={k:abs(cpu_result[c]-gpu[k]) for k,c in (("entropy","entropy"),("kl","approx_kl"),("mse","value_mse"))}
    distance=dict(zip((k for k,_ in cpu.net.named_parameters()),deltas))
    # A scalar shared by every menu logit cancels in log-softmax. Adam can amplify
    # FP32 roundoff in its analytically zero gradient. Check its observable effect.
    other_params=max(v for k,v in distance.items() if k!="logit.bias")
    deployed=model("B2",db)
    deployed.load_state_dict(net.state_dict())
    with torch.no_grad():
        records=[d[1] for d in trace]
        inputs=batch(records,"B2",FORMS)
        a,lp_a,v_a,_=cpu.net(inputs)
        b,lp_b,v_b,_=deployed(inputs)
        menus=[r.m for r in records]
        delta=(a-b).split(menus)
        centered=max((x-x.mean()).abs().max().item() for x in delta)
        greedy=sum(x.argmax()!=y.argmax() for x,y in zip(a.split(menus),b.split(menus))).item()
        probability=(lp_a.exp()-lp_b.exp()).abs().max().item()
        values=(v_a-v_b).abs().max().item()
    assert max(other_params,centered,probability,values)<1e-4 and max(differences.values())<1e-4
    assert greedy==0,greedy
    # Inject a nonfinite gradient before the first optimizer step of an isolated check.
    net.load_state_dict(shadow.state_dict())
    bad_opt=torch.optim.Adam(net.parameters(),lr=.002)
    hook=net.value.weight.register_hook(lambda g: torch.full_like(g,float("nan")))
    try:
        gpu_update(net,bad_opt,trace,len(trace),len(trace))
    except RuntimeError as e:
        assert "non-finite" in str(e) and not bad_opt.state
    else:
        raise AssertionError("nonfinite gradient was accepted")
    finally:
        hook.remove()
    # A run without curriculum fields must reproduce the frozen REP-3D protocol exactly.
    save(out/"jobs.json",[dict(seed=96001001,rng=34,sample=True),dict(seed=96001002,rng=35,sample=False)])
    hashes=[]
    for exe in (NATIVE.with_name("rep3d.exe"),NATIVE):
        subprocess.run([exe,"collect",EXP.parent,out],check=True)
        hashes.append([prior.digest(out/file) for file in ("episodes.json","rollout.bin")])
    assert hashes[0]==hashes[1]
    bad=dict(jobs[-1],prefix=[999999])
    save(out/"jobs.json",[bad])
    fault=subprocess.run([NATIVE,"collect",EXP.parent,out],capture_output=True)
    assert fault.returncode!=0 and b"prefix binding" in fault.stderr
    save(RESULT/"contract-tests.json",dict(guard_thresholds_and_reset=protection(),nonfinite_gradient_stopped_before_adam=True,invalid_binding_exit=fault.returncode,
        canonical_gae_max_abs=errors,legacy_protocol_hashes=hashes[0],cpu_fw1=cpu_result,gpu=gpu,
        parameter_max_abs=max(deltas),shared_logit_bias_abs=distance["logit.bias"],
        other_parameter_max_abs=other_params,post_adam_centered_logits=centered,post_adam_probability=probability,
        post_adam_values=values,greedy_differences=greedy,metric_abs=differences,frames=len(trace),
        validation_episodes={k:sum(r["status"]==k for r in rows) for k in sorted({r["status"] for r in rows})}))
def deployments():
    report={}
    for label in "ABC":
        dest=REPO.parent/"rep4a-build"/("deploy-"+label)
        dest.mkdir(exist_ok=True)
        archive=RESULT/label
        evaluations=read(archive/"development.json")
        for name in ("latest","best"):
            cp=torch.load(archive/(name+".pt"),weights_only=False,map_location="cpu")
            db,net,shadow,_=boot(cp["seal"]["mode"])
            net.load_state_dict(cp["model"])
            export(net,shadow,dest,db)
            assert prior.digest(dest/"capacity.bin")==cp["weights"]
            matches=[d for d in evaluations if d["weights"]==cp["weights"]]
            assert len(matches)==1
            workers=Workers(NATIVE,EXP.parent,dest,4)
            try:
                workers.publish()
                actual=develop(workers)
            finally:
                workers.close()
            assert actual["episodes"]==matches[0]["episodes"]
            report[label+"/"+name]=dict(decisions=matches[0]["effective"],worlds=actual["n"],
                weights=cp["weights"],all_terminal_and_action_hashes_identical=True)
    save(RESULT/"deployment.json",report)

def replay_win(proof):
    evidence=read(proof/"trajectory.json")
    candidates=(NATIVE,NATIVE.with_name("rep4a1.exe"))
    exe=next((f for f in candidates if f.is_file() and evidence["native"]==prior.digest(f)),None)
    if exe is None:
        raise ValueError("collecting executable does not match first-win evidence")
    assert evidence["weights"]==prior.digest(proof/"capacity.bin")
    assert evidence["rollout_sha256"]==prior.digest(proof/"rollout.bin")
    with tempfile.TemporaryDirectory(dir=REPO.parent/"rep4a-build") as temp:
        work=Path(temp)
        for name in ("capacity.bin","capacity.json"):
            shutil.copyfile(proof/name,work/name)
        save(work/"jobs.json",[evidence["job"]])
        subprocess.run([exe,"collect",EXP.parent,work],check=True)
        assert read(work/"episodes.json")==[evidence["episode"]]
        assert prior.digest(work/"rollout.bin")==evidence["rollout_sha256"]
        print("Verified natural A victory",evidence["job"]["seed"])

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-win",type=Path,help="verify a first-natural-A directory")
    args=parser.parse_args()
    if args.replay_win:
        replay_win(args.replay_win)
    else:
        run()
        deployments()
