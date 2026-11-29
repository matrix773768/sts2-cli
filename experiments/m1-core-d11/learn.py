"""Matched D-entry models. Shape and optimizer budgets are shared across ablations."""
import time
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from common import *
from memory import peak_mib
import fit as d1
sys.path.insert(0,str(MECH))
from encoder import encode as enemy_encode

torch.set_num_threads(1)
ALL=A+B+C
KEYS=["hp","max_hp","hp_fraction","deck_size","act","elite","boss"]
CACHE=BUILD/"d11-tensors"
def enemies():
    cat=read(E/"catalog.gz")["entries"]
    mech=np.stack([enemy_encode(cat[e]) for e in ALL])
    train=mech[:len(A)];mech=np.clip((mech-train.mean(0))/train.std(0).clip(.1),-6,6)
    types=sorted({v["species"] for e in A for w in cat[e]["worlds"] for v in w})
    ids=np.zeros((len(ALL),len(A)+len(types)+1),np.float32)
    for i,k in enumerate(ALL):
        if k in A:ids[i,A.index(k)]=1
        for w in cat[k]["worlds"]:
            for s in w:
                key=s["species"]
                j=len(A)+types.index(key) if key in types else -1
                ids[i,j]+=1/len(cat[k]["worlds"])
    return torch.tensor(mech),torch.tensor(ids)
class Model(nn.Module):
    def __init__(self,width,mode,mech,ids):
        super().__init__()
        # Suppress the unused public input before any learned operation.
        self.register_buffer("enemy",torch.cat([mech if mode!="id" else torch.zeros_like(mech),
                                              ids if mode!="mechanism" else torch.zeros_like(ids)],1))
        # A coordinate that is identically zero on training encounters has
        # no fitted coefficient. Neutralize it on previously unseen rosters.
        self.register_buffer("observed",self.enemy[:len(A)].ne(0).any(0),persistent=False)
        self.register_buffer("cards",d1.FEATURES)
        self.register_buffer("support",torch.arange(-96,96))
        self.card=nn.Sequential(nn.Linear(self.cards.shape[1],64),nn.SiLU(),nn.Linear(64,64))
        self.rules=nn.Sequential(nn.Linear(self.enemy.shape[1],64),nn.SiLU(),nn.Linear(64,64))
        self.body=nn.Sequential(nn.Linear(135,width),nn.SiLU(),nn.Linear(width,width),nn.SiLU(),
                                nn.Linear(width,width),nn.SiLU(),nn.Linear(width,193))
    def forward(self,deck,x,enc):
        norm=deck.float()/deck.sum(1,keepdim=True).clamp_min(1)
        v=norm@self.card(self.cards);u=self.rules(self.enemy*self.observed)[enc]
        z=self.body(torch.cat([v,u,x],1))
        surv=z[:,1:].masked_fill(self.support>=torch.round(x[:,:1]*80),-1e5)
        return torch.cat([F.logsigmoid(z[:,:1]),F.logsigmoid(-z[:,:1])+F.log_softmax(surv,1)],1)

def features(rs):
    deck=np.zeros((len(rs),len(d1.TOKENS)),np.uint8);ctx=[];enc=[]
    for i,r in enumerate(rs):
        s=r["spec"];e=s["encounter"];cards=s["deck"]
        for c in cards:deck[i,d1.TOKEN_INDEX[c["id"],c["upgrade"]]]+=1
        ctx.append([s["hp"]/80,s["max_hp"]/80,s["hp"]/s["max_hp"],len(cards)/20,s["act"]/3,e.endswith("ELITE"),e.endswith("BOSS")])
        enc.append(ALL.index(e))
    return deck,np.array(ctx,np.float32),np.array(enc,np.int64)
def load_shard(path):
    cache=CACHE/(path.stem+"-"+digest(path)[:16]+".npz")
    if cache.exists():
        with np.load(cache) as f:return tuple(f[k] for k in ("deck","ctx","enc","y"))
    r=read(path);chosen=set(r["chosen"]);rs=r["broad"]+[s for s in r["candidates"] if s["id"] in chosen]
    lookup={v["id"]:i for i,v in enumerate(rs)}
    d,x,e=features(rs);y=[];ix=[]
    for z in r["labels"]:
        if z["status"] not in ("Victory","Defeat"):continue
        i=lookup[z["root"]];loss=rs[i]["spec"]["hp"]-z["end"]
        if z["status"]=="Victory" and not -96<=loss<=95:raise ValueError("outside registered support")
        y.append(0 if z["status"]=="Defeat" else loss+97);ix.append(i)
    data=d[ix],x[ix],e[ix],np.array(y,np.int64)
    CACHE.mkdir(exist_ok=True)
    np.savez(cache,**dict(zip(("deck","ctx","enc","y"),data)))
    return data
def dataset(paths):
    chunks=[load_shard(p) for p in paths]
    return tuple(torch.from_numpy(np.concatenate(parts)) for parts in zip(*chunks))
def run(mode,width,n,seed,epochs,data,valid,tables,pilot=False):
    key=f"{mode}-{width}-{n}-{seed}-{epochs}"
    if (E/(key+".json")).exists():return
    torch.manual_seed(seed);net=Model(width,mode,*tables);opt=torch.optim.AdamW(net.parameters(),lr=.001)
    data=tuple(t[:n] for t in data)
    y=data[-1];curves=[];steps=0;start=time.perf_counter()
    for ep in range(epochs):
        order=torch.randperm(len(y));total=0.
        for ix in order.split(512):
            z=net(*(v[ix] for v in data[:3]));loss=F.nll_loss(z,y[ix])
            opt.zero_grad();loss.backward();opt.step();total+=float(loss.detach())*len(ix);steps+=1
        with torch.inference_mode():
            val=torch.cat([net(*(v[ix] for v in valid[:3])) for ix in torch.arange(len(valid[-1])).split(512)])
            curves.append([total/len(y),float(F.nll_loss(val,valid[-1]))])
    elapsed=time.perf_counter()-start
    with torch.inference_mode():
        x=tuple(v[:128] for v in valid[:3]);t=time.perf_counter()
        for _ in range(30):net(*x)
        us=(time.perf_counter()-t)*1e6/(30*len(x[0]))
    torch.save(dict(model=net.state_dict(),optimizer=opt.state_dict(),rng=torch.get_rng_state(),epoch=epochs,
                    width=width,mode=mode,seed=seed,samples=n),E/(key+".pt"))
    save(E/(key+".json"),dict(key=key,mode=mode,width=width,n=n,seed=seed,epochs=epochs,curves=curves,seconds=elapsed,
          parameters=sum(v.numel() for v in net.parameters()),presentations=len(y)*epochs,steps=steps,
          inference_us=us,peak_mib=peak_mib(),pilot=pilot))
def main(stage):
    if stage=="pilot":
        data=dataset([E/"pilot-000.gz"]);tables=enemies()
        for w in (128,384,800):run("both",w,1000,19,2,data,data,tables,True)
        return
    assert read(E/"mechanism-coverage.json")["encoder_hash"]==digest(MECH/"encoder.py")
    if stage in ("extension","large"):
        # Materialize each immutable tensor shard once before the two readers.
        for i in range(300 if stage=="extension" else 100):load_shard(E/f"train-{i:03}.gz")
        from concurrent.futures import ThreadPoolExecutor
        import subprocess
        with ThreadPoolExecutor(2) as workers:
            list(workers.map(lambda s:subprocess.run([sys.executable,"-B",__file__,f"{stage}-{s}"],check=True),[19,43]))
        return
    n=300000 if stage.startswith("extension-") else 100000
    data=dataset([E/f"train-{i:03}.gz" for i in range(n//1000)])
    valid=dataset([E/f"dev-{k}.gz" for k in A]);tables=enemies()
    for s in ([int(stage.split("-")[1])] if "-" in stage else [19,43]):
        if stage=="first":
            for mode in ("id","mechanism","both"):run(mode,128,n,s,8,data,valid,tables)
            for w in (128,384,800):run("both",w,25000,s,8,data,valid,tables)
            run("both",128,25000,s,32,data,valid,tables)
            run("both",384,n,s,8,data,valid,tables)
        elif stage.startswith("large-"):
            run("both",800,n,s,8,data,valid,tables)
        else:
            for w in (128,384):run("both",w,n,s,8,data,valid,tables)
if __name__=="__main__":main(sys.argv[1])
