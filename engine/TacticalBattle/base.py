"""Sealed REP-6A migrations and tactical policy projections."""
from pathlib import Path
import gzip
import hashlib
import io
import json
import os
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"ActionMemory"))
import deploy
from deploy import torch,boot,Workers,EXP,save,read,file_hash
from model import TacticalHeads,Heads,F,nn
import online_pool

ROOT=HERE.parents[2]
WORK=ROOT/"rep6b-work"
OUT=HERE.parents[1]/"experiments/m1-rep-6b"
OUT.mkdir(exist_ok=True)
EXE=WORK/"target/release/rep4a1.exe"
OUTSIDE=ROOT/"rep5-work/confirm/latest"
os.environ["REP6B_OUTSIDE"]=str(OUTSIDE)
ARMS=("R0","R1","R2","R3")

def start(arm):
    meta=read(deploy.OUT/"checkpoints.json")["arm"][arm]["start"]
    path=deploy.OUT/arm/"start.pt.gz"
    assert file_hash(path)==meta["archive"]
    raw=gzip.decompress(path.read_bytes())
    assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
    cp=torch.load(io.BytesIO(raw),map_location="cpu",weights_only=False)
    assert cp["state"]["step"]==0 and cp["rep6"]["arm"]==arm
    return cp

def rho(arm,step):
    return 1. if arm=="R0" else max(0.,min(1.,(96-step)/84))

class Battle(TacticalHeads):
    def __init__(self,net,arm):
        super().__init__(net,arm)
        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(611203)
            net.mechanism_aux=nn.Linear(64,6).cuda()
        if arm!="R0":
            net.memory.output.register_forward_pre_hook(self.capture)
        self.rho=1.

    def capture(self,module,args):
        self.query=args[0]

    def actor(self,module,args,out):
        if self.arm=="R0":return out
        return self.residual if self.rho==0 else out*self.rho+self.residual

    def score(self,module,args,out):
        self.future=self.net.future(args[0])
        self.pred=self.net.mechanism_aux(args[0] if self.arm=="R0" else self.query)
        return out+self.net.readout(self.future.detach())

    def critic(self,module,args,out):return out

    def value(self,module,args,out):
        self.classes=self.net.classes(args[0]).reshape(-1,3,128)
        self.outcome=self.net.outcome(args[0])
        return out

    def forward(self,d,group,temperature):
        if self.arm!="R0":
            n=len(d["owner"])
            sparse=F.embedding_bag(d["ids"],self.net.emb.weight,d["offsets"],mode="sum",
                    per_sample_weights=d["weights"],include_last_offset=True)
            ident,mech=self.net.static(d["identity"],d["static"])
            entity=(ident+self.net.cat(sparse[:n])+self.net.numerical(d["num"])+self.net.mechanism(mech)).tanh()
            self.residual=self.net.memory(entity,sparse[n:],d["owner"],d["action_owner"],d["src"],d["tgt"],
                                         torch.ones_like(d["owner"],dtype=torch.bool),d["size"])
        return Heads.forward(self,d,group,temperature)

    def phase_at(self,step):
        self.rho=rho(self.arm,step)
        for name,p in self.net.named_parameters():
            train=not name.startswith("outside_")
            if self.arm!="R0":
                if name.split(".")[0] in {"actor","source","target","action","global_action","actor_ctx"}:train=False
                elif self.rho>0 and not name.startswith(("memory.","mechanism_aux.","value","critic","classes.","outcome.")):train=False
            p.requires_grad_(train)

def learner(arm,parent,head_type=Battle):
    db,net,_,_=boot("B2")
    heads=head_type(net,arm)
    missing,unexpected=net.load_state_dict(parent["model"],strict=False)
    assert not unexpected and set(missing)==(set() if "rep6b" in parent else {"mechanism_aux.weight","mechanism_aux.bias"})
    groups=[{"params":[p for k,p in net.named_parameters() if not k.startswith(("future.","readout.","memory.","mechanism_aux."))]},
            {"params":[*net.future.parameters(),*net.readout.parameters()],"lr":1e-4}]
    if arm!="R0":groups.append({"params":list(net.memory.parameters())})
    if "rep6b" in parent:groups.append({"params":list(net.mechanism_aux.parameters())})
    opt=torch.optim.Adam(groups,lr=.0003)
    opt.load_state_dict(parent["optimizer"])
    if "rep6b" not in parent:opt.add_param_group({"params":list(net.mechanism_aux.parameters())})
    ema={k:parent["ema"][k].cuda() if k in parent["ema"] else p.detach().clone() for k,p in net.named_parameters()}
    heads.phase_at(parent["state"]["step"])
    return db,heads,opt,ema,parent["sd"].cuda()

def publish(db,heads,path):
    deploy.export(heads.net,db,path,heads.arm)
    meta=read(path/"capacity.json")
    meta.update(battle=True,rho=heads.rho)
    save(path/"capacity.json",meta)
