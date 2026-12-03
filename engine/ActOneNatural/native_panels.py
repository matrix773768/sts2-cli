"""Seal development choices, run native common-world panels, enforce a wall-clock gate."""
import concurrent.futures as ft
import subprocess
from settings import *
from train import model_from,path_for,torch,learning,np

def milestones():
    result={"B-long@8192":assets.entry(baseline())}
    for arm in ["B-long","B-XL"]:
        for step in [8192,16384,32768]:
            path=path_for(arm,step)
            if path.exists():result[f"{arm}@{step}"]=assets.entry(path)
        curve=read(OUT/(arm+"-curve.json"));last=curve[-1]["step"]
        if last not in (8192,16384,32768):
            result[f"{arm}@{last}"]=assets.entry(path_for(arm,"latest"))
    return result
def seal():
    entries={"B-large":assets.entry(baseline())}
    for arm in ["B-long","B-XL"]:
        curve=read(OUT/(arm+"-curve.json"))
        s=min(curve,key=lambda r:r["score"])["step"]
        p=path_for(arm,"best")
        state=torch.load(p,map_location="cpu",weights_only=False)
        assert state["step"]==s and state["initial"]==read(OLD/"model-index.json")["checkpoints"]["B-large/8192"]["common_initial"]
        entries[arm]=dict(assets.entry(p),step=s)
    record=dict(frozen_epoch=time.time(),confirm=entries,milestone=milestones())
    path=OUT/"sealed.json"
    if path.exists():
        prev=read(path)
        assert entries==prev["confirm"] and record["milestone"]==prev["milestone"]
    else:save(path,record)
def deployed(entries):
    model_set={"A":None}
    for name,entry in entries.items():
        model=model_from(assets.verify(entry),"cpu")
        def score(req,model=model):
            family=learning.Family(req["cards"],req["maps"]);states=[family.state(s) for s in req["states"]]
            family.finish()
            return int(np.argmax(learning.probability(model,[(family,s) for s in states],"cpu")))
        model_set[name]=score
    return model_set
def worker(kind,first,n):
    bind()
    if kind=="milestone":native.split=lambda w:"milestone-development"
    models=deployed(read(OUT/"sealed.json")[kind])
    with ft.ThreadPoolExecutor(3) as pool:
        def generate(w):
            if time.time()>=END-185:return
            native.produce(kind,w,8,models,0)
        for _ in pool.map(generate,range(first,first+n,8)):pass
def run(kind,first,n):
    jobs=[];begin=time.time()
    for i in range(4):
        start=first+i*n//4
        with (LOG/f"{kind}-{start}.log").open("ab") as log:
            jobs.append(subprocess.Popen([sys.executable,__file__,"worker",kind,str(start),str(n//4)],stdout=log,stderr=subprocess.STDOUT))
    if any([p.wait() for p in jobs]):raise RuntimeError(f"native {kind} failed")
    return time.time()-begin
def main():
    # A trainer already running at authorization retains the original wall-clock gate in memory.
    before=read(OUT/"B-XL-curve.json")[-1]["step"]
    began=time.time()
    if before<32768 and began<END-1080 and not (OUT/"sealed.json").exists():
        with (LOG/"train-B-XL-continuation.log").open("ab") as log:
            subprocess.run([sys.executable,HERE/"train.py","B-XL"],cwd=REPO,stdout=log,stderr=subprocess.STDOUT,check=True)
    after=read(OUT/"B-XL-curve.json")[-1]["step"]
    receipt=OUT/"training-completion.json"
    if not receipt.exists():
        save(receipt,dict(step_before_gate=before,final_step=after,continuation=after>before,
            gate_epoch=began,training_finished_epoch=time.time(),reserved_seconds=1080))
    else:assert read(receipt)["final_step"]==after
    if after<32768 and time.time()<END-1080:
        raise RuntimeError("Expanded training stopped before the reserved window without reaching the update target")
    seal()
    times={}
    # All fixed checkpoints and choices are sealed. The milestone panel is never used to select a weight.
    times["confirm_first"]=run("confirm",CONF,8192)
    times["milestone"]=run("milestone",MILE,1024)
    remaining=END-time.time()
    extend=remaining>1.10*times["confirm_first"]+205
    save(OUT/"panel-clock.json",dict(seconds=times,remaining_at_gate=remaining,extend=extend))
    if extend:times["confirm_second"]=run("confirm",CONF+8192,8192)
    save(OUT/"panel-clock.json",dict(seconds=times,remaining_at_gate=remaining,extend=extend))
if __name__=="__main__":
    if len(sys.argv)>1:worker(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
    else:main()
