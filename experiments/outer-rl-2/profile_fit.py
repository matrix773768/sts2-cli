"""BV/RANK instance encoder with enemy-conditional reads, matched optimization."""
import os
os.environ.update(CUBLAS_WORKSPACE_CONFIG=":4096:8",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
from pathlib import Path
import sys
from datetime import datetime
from hashlib import sha256
from time import perf_counter
import gzip
import json
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("m1-rep-23-rank-1")))
from r1_model import previous,Panel,ROOT,open_pin,read,save,pin

JOB=ROOT.parent/"outer-rl-2/20261213-0001"
DEST=JOB/"profile"
CONFIG=dict(init=134923,order=7628,steps=1536,batch=48,lr=.0005,clip=2.,weight_decay=.01,
            arms=["ABS","DIFF","RANK","ADD"],hp_scale=20,rank_scale=10,aux=.25,
            probes=[0,64,256,512,1024,1536],selection="final",primary_profile="ABS",
            target="equal observed enemies; top 3 skip risks from ABS; cross-fold realized HP",
            long="ABS fixed before confirm; five folds by ancestor")
TIERS=["N","E","Boss"]


class Profile(previous.Scalar):
    def __init__(self,n,additive=False):
        super().__init__()
        self.enemy=nn.Embedding(n,previous.D)
        self.offset=nn.Embedding(n,1)
        self.additive=additive

    def forward(self,build,public,enemy,tier):
        flags=self.conditions[tier]
        if self.additive:
            flags=flags*0
        state=public[:,None].expand(-1,enemy.shape[1],-1)
        q=self.context(torch.cat((state,flags),-1))
        if not self.additive:
            q=q+self.enemy(enemy)
        h=self.read_build(self.encode_build(build),self.encode_resources(build),q)
        score=self.score(h).squeeze(-1)
        if self.additive:
            return 20*(score+self.offset(enemy).squeeze(-1))
        return score.sigmoid()*(100*public[:,1,None])


class Data:
    def __init__(self,role,roster,vocab,device):
        path=ROOT/f"{role}-packed-v1/result.json"
        report=read(path)
        self.panel=Panel(open_pin(report["panel"]),device)
        assert len(self.panel)==len(roster)
        self.width=max(len(r["cells"]) for r in roster)
        M=len(roster)
        e=np.zeros((M,self.width),np.int64)
        t=np.zeros_like(e)
        y=np.zeros((M,4,self.width),np.float32)
        mask=np.zeros_like(e,dtype=bool)
        for i,r in enumerate(roster):
            for j,(k,v) in enumerate(r["cells"].items()):
                e[i,j]=vocab.index(k)
                t[i,j]=TIERS.index(v["tier"])
                y[i,:,j]=np.mean(v["loss"],axis=0)
                mask[i,j]=True
        self.e,self.t,self.y,self.mask=[torch.tensor(x,device=device) for x in (e,t,y,mask)]
        self.indices=torch.arange(M,device=device)
        self.pairs=torch.triu_indices(self.width,self.width,offset=1,device=device)

    def predict(self,m,i):
        b=self.panel.numbers[i].flatten()
        e,t=[a[i].repeat_interleave(4,dim=0) for a in (self.e,self.t)]
        p=m(self.panel.build.builds(b),self.panel.public[b],e,t)
        return p.reshape(-1,4,self.width)

    def loss(self,arm,m,i):
        p=self.predict(m,i)
        y,mask=self.y[i],self.mask[i,None]
        absolute=(((p-y)/20).square()*mask).sum()/(4*mask.sum())
        if arm in ("ABS","ADD"):
            return absolute
        a,b=self.pairs
        dp=p[:,:,a]-p[:,:,b]
        dy=y[:,:,a]-y[:,:,b]
        pair=mask[:,:,a]&mask[:,:,b]
        if arm=="DIFF":
            errors=((dp-dy)/20).square()
        else:
            errors=F.binary_cross_entropy_with_logits(dp/10,.5+.5*dy.sign(),reduction="none")
        return .25*absolute+(errors*pair).sum()/(4*pair.sum())

    @torch.no_grad()
    def evaluate(self,m):
        p=torch.cat([self.predict(m,i) for i in self.indices.split(32)])
        y=self.y
        a,b=self.pairs
        dy=y[:,:,a]-y[:,:,b]
        dp=p[:,:,a]-p[:,:,b]
        use=self.mask[:,None,a]&self.mask[:,None,b]&(dy!=0)
        return p.cpu().numpy(),dict(mae=float(((p-y).abs()*self.mask[:,None]).sum()/(4*self.mask.sum())),
            accuracy=float(((dp.sign()*dy.sign()+1)*.5)[use].mean()))


def train():
    start=perf_counter()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    device=torch.device("cuda")
    assert torch.cuda.is_available()
    cells=json.loads(gzip.decompress(open_pin(read(DEST/"coverage.json")["cells"]).read_bytes()))
    vocab=sorted({e for r in cells["train"] for e in r["cells"]})
    data={role:Data(role,cells[role],vocab,device) for role in ("train","dev")}
    deadline=datetime.fromisoformat(read(JOB/"start.json")["deadline"])
    freeze=DEST/"design.json"
    design=dict(config=CONFIG,vocab=vocab,source=pin(DEST/"coverage.json"))
    if not freeze.exists():
        save(freeze,design)
    assert read(freeze)==design
    receipt={}
    for arm in CONFIG["arms"]:
        torch.manual_seed(CONFIG["init"])
        model=Profile(len(vocab),arm=="ADD").to(device)
        optimizer=torch.optim.AdamW(model.parameters(),lr=CONFIG["lr"],weight_decay=.01)
        rng=np.random.default_rng(CONFIG["order"])
        train=data["train"]
        curves=[]
        for step in range(CONFIG["steps"]+1):
            if step in CONFIG["probes"]:
                assert datetime.now(deadline.tzinfo)<deadline and not (JOB/"halt.json").exists()
                metrics={role:panel.evaluate(model)[1] for role,panel in data.items()}
                curves.append(dict(step=step,**metrics))
                print(arm,step,metrics,round(perf_counter()-start),flush=True)
            if step==CONFIG["steps"]:
                break
            indices=torch.as_tensor(rng.choice(len(train.indices),CONFIG["batch"],replace=False),device=device)
            loss=train.loss(arm,model,indices)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),CONFIG["clip"],error_if_nonfinite=True)
            optimizer.step()
        target=DEST/f"{arm}.pt"
        temp=target.with_suffix(".tmp")
        torch.save(dict(weights=model.state_dict(),vocab=vocab,config=CONFIG,arm=arm),temp)
        temp.replace(target)
        receipt[arm]=dict(model=pin(target),curves=curves,parameters=sum(p.numel() for p in model.parameters()))
    save(DEST/"fit.json",dict(arms=receipt,design=pin(freeze),gpu=torch.cuda.get_device_name(0),
                            peak=torch.cuda.max_memory_allocated(),seconds=perf_counter()-start))
    data["confirm"]=Data("confirm",cells["confirm"],vocab,device)
    pred={}
    for arm,rec in receipt.items():
        model=Profile(len(vocab),arm=="ADD").to(device)
        model.load_state_dict(torch.load(open_pin(rec["model"]),weights_only=True,map_location=device)["weights"])
        for name,d in data.items():
            pred[arm+"_"+name]=d.evaluate(model)[0]
    np.savez_compressed(DEST/"scores.npz",**pred)
    save(DEST/"inference.json",dict(fit=pin(DEST/"fit.json"),scores=pin(DEST/"scores.npz"),seconds=perf_counter()-start))


if __name__=="__main__":
    train()
