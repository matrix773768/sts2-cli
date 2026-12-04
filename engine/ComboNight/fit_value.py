"""MC value fitting. Auxiliary U5313 examples use a separate continuation head."""
from identity import *
from collections import Counter
from functools import lru_cache
import copy
sys.path.insert(0,str(HERE.parent/"CombatValue"))
import train as base,encode
from train import torch,np,Inventory,dataset,tensor,errors,metrics,nn
torch.set_num_threads(1)

class ReusableInventory(Inventory):
    """Repeated physical copies call the same frozen feature transform with the same arguments."""
    def __init__(self):
        super().__init__()
        self.from_tuple=lru_cache(maxsize=32768)(super().entity)

    def entity(self,group,zone,kind,details,values):
        return self.from_tuple(group,zone,kind,details,tuple(values))
def save_pt(p,x):
    tmp=p.with_suffix(".tmp");torch.save(x,tmp);sharing_retry(os.replace,tmp,p)
def get(inv,path,split,n):
    encode.DATA=path;decoder=encode.loads;count=0;start=time.time()
    def progress(data):
        nonlocal count
        count+=1
        if count==1 or count%64==0:print("encoding",path.name,split,count,round(time.time()-start),flush=True)
        return decoder(data)
    encode.loads=progress
    try:return dataset(encode.load(split,inv,n))
    finally:encode.loads=decoder

def new_and_dev(inv,tag,gen,limit):
    frozen=read(OUT/(tag+"-inputs.json.gz"))
    inputs=[r["trajectory"]["sha256"] for r in frozen["shards"]]
    devfiles=[read(p)["files"][0]["sha256"] for p in sorted((DATA/(gen+"-index")/"dev").glob("*.json"))]
    signature=hashlib.sha256(json.dumps([gen,limit,inputs,devfiles,sha(Path(encode.__file__)),sha(Path(base.__file__))]).encode()).hexdigest()
    directory=DATA/"value-arrays";directory.mkdir(exist_ok=True)
    path=directory/(signature+".pt")
    if path.exists():
        start=time.time();saved=torch.load(path,map_location="cpu",weights_only=False)
        assert saved["signature"]==signature
        inv.table=saved["table"];inv.lookup={row:i for i,row in enumerate(inv.table)}
        restore=lambda d:(d[0].to(base.DEVICE),d[1].to(base.DEVICE),d[2],d[3])
        print("reused encoded natural and development arrays",signature,round(time.time()-start),flush=True)
        return restore(saved["train"]),restore(saved["dev"])
    train=get(inv,DATA/gen,"train",limit);dev=get(inv,DATA/gen,"dev",10**7)
    cpu=lambda d:(d[0].cpu(),d[1].cpu(),d[2],d[3])
    save_pt(path,dict(signature=signature,table=inv.table,train=cpu(train),dev=cpu(dev)))
    return train,dev
def main(tag,gen,limit,steps,aux=False,parent=None):
    from quiet_training import gpu_turn,plan
    gpu_turn(tag);steps,parent=plan(tag,steps,parent)
    begin=time.time();torch.manual_seed(12121);rng=np.random.default_rng(12121)
    proof=OUT/"value-training-rows-parity.json"
    reuse=proof.exists() and read(proof)["enabled"]
    inv=ReusableInventory() if reuse else Inventory()
    new,dev=new_and_dev(inv,tag,gen,limit)
    assert len(new[3])==limit and not set(f[0] for f in new[3]).intersection(f[0] for f in dev[3])
    old=get(inv,ASSET/"trajectories/rep12a-v1","train",limit) if aux else None
    tab=tensor(np.asarray(inv.table,np.float32));groups=int(tab[:,0].max())+1
    net=base.Value().to(base.DEVICE)
    if parent:net.load_state_dict(torch.load(MODEL/(parent+".pt"),map_location=base.DEVICE,weights_only=False)["model"])
    nets=nn.ModuleDict({"main":net})
    if aux:
        other=copy.copy(net);other._modules=net._modules.copy();other.head=copy.deepcopy(net.head);nets["old"]=other
        assert other.head is not net.head and other.encode is net.encode
        if parent:
            prior=torch.load(MODEL/(parent+".pt"),map_location=base.DEVICE,weights_only=False)
            if "all" in prior and any(k.startswith("old.") for k in prior["all"]):nets.load_state_dict(prior["all"])
    opt=torch.optim.AdamW(nets.parameters(),lr=.0006 if parent else .001);last=MODEL/(tag+"-last.pt");best=1e9;hist=[];first=0
    if last.exists():
        s=torch.load(last,map_location=base.DEVICE,weights_only=False);nets.load_state_dict(s["all"]);opt.load_state_dict(s["optimizer"]);rng.bit_generator.state=s["sampler"];first=s["step"];best=s["best"];hist=s["history"]
    prior_seconds=hist[-1]["seconds"] if hist else 0
    stamp=time.time();losses=[];exposure=Counter()
    if first:exposure.update(s["exposures"])
    from quiet_mode import pace
    paced=time.perf_counter()
    for step in range(first+1,steps+1):
        paced=pace(paced)
        oldstep=aux and step%4==0;ds=old if oldstep else new;head="old" if oldstep else "main";exposure[head]+=128
        ix=rng.integers(len(ds[1]),size=128);loss=(nets[head](tab,ds[0][ix],groups)-ds[1][ix]).square().mean()
        opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(nets.parameters(),10);opt.step();losses.append(loss.detach())
        if step%256 and step!=steps:continue
        ma=metrics(errors(net,tab,groups,dev));better=ma["rmse"]<best;best=min(best,ma["rmse"])
        hist.append(dict(step=step,dev=ma,train_rmse=float(torch.stack(losses).mean().sqrt()),seconds=prior_seconds+time.time()-stamp));losses=[]
        state=dict(model=net.state_dict(),all=nets.state_dict(),optimizer=opt.state_dict(),sampler=rng.bit_generator.state,step=step,history=hist,best=best,exposures=dict(exposure),continuation=gen,parent=parent)
        if better:save_pt(MODEL/(tag+"-best.pt"),state)
        if step in (2048,4096,8192,12288,16384,steps):save_pt(MODEL/f"{tag}-{step}.pt",state)
        write(OUT/(tag+"-curve.json"),dict(rows=hist,train_worlds=len(set(x[0] for x in new[3])),fights=len(new[3]),C=len(new[1]),development_fights=len(dev[3]),
            dev_C=len(dev[1]),main_exposures=exposure["main"],old_exposures=exposure["old"],auxiliary_head=aux,load_seconds=stamp-begin,train_seconds=prior_seconds+time.time()-stamp))
        save_pt(last,state)
        print(tag,step,ma["rmse"],flush=True)
if __name__=="__main__":main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]=="aux",sys.argv[6] if len(sys.argv)>6 else None)
