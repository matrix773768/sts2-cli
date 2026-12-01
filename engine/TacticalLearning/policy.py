"""R3 last-query adapter; optimizer state migrates by the existing parameter groups."""
import gzip
import hashlib
import io
import json
import sys
from contract import HERE,REPO,OUT,FIELDS,assets
sys.path.insert(0,str(HERE.parent/"TacticalBattle"))
import base
from base import torch,nn,F
from learning import prior,update
from rollout import Rollout

PARENT=base.read(base.OUT/"archives.json")["arms"]["R3"]["latest"]
KEEP=(1,3,4)
def parent():
    data=(base.OUT/PARENT["file"]).read_bytes()
    assert hashlib.sha256(data).hexdigest()==PARENT["gzip"]
    raw=gzip.decompress(data);assert hashlib.sha256(raw).hexdigest()==PARENT["raw"]
    return torch.load(io.BytesIO(raw),map_location="cpu",weights_only=False)

class Policy(base.Battle):
    def install(self):
        net=self.net
        with torch.random.fork_rng(devices=[torch.cuda.current_device()]):
            torch.manual_seed(7120)
            net.direct_num=nn.Linear(72,64,bias=False).cuda()
            net.tactical=nn.Linear(64,14).cuda()
            net.tactical_read=nn.Linear(14,1,bias=False).cuda()
            nn.init.zeros_(net.direct_num.weight)
            nn.init.zeros_(net.tactical_read.weight)
            with torch.no_grad():
                for new,old in ((0,0),(2,1),(3,2),(5,3)):
                    net.tactical.weight[new].copy_(net.mechanism_aux.weight[old])
                    net.tactical.bias[new].copy_(net.mechanism_aux.bias[old])
        self.legacy_score=False
        self.no_tactical_score=False
        self.indices=[torch.tensor([3*f+j for f in fs for j in range(3)],device="cuda") for fs in FIELDS]
        assert net.direct_num.weight.numel()==4608 and self.rho==0

    def forward(self,d,group,temperature):
        n=len(d["owner"]);k=d["ids"][d["offsets"][:n]]
        player=torch.nonzero(k==7001).flatten()
        if len(player)!=d["size"]:raise ValueError("one public player per combat")
        nodes=(d["src"],d["tgt"],player[d["action_owner"]])
        parts=[]
        for node,kind,index in zip(nodes,(7002,7006,7001),self.indices):
            present=(node>=0)&(k[node.clamp_min(0)]==kind)
            parts.append(d["num"][node.clamp_min(0)[:,None],index]*present[:,None])
        self.numbers=torch.cat(parts,1)
        self.skip=self.net.direct_num(self.numbers)
        return super().forward(d,group,temperature)

    def capture(self,module,args):
        self.query=args[0]+self.skip
        return (self.query,)

    def score(self,module,args,out):
        self.future=self.net.future(args[0])
        self.pred=self.net.tactical(self.query)
        selected=self.future.detach()
        if not self.legacy_score:
            selected=selected*selected.new_tensor([0,1,0,1,1])
        self.contribution=self.net.tactical_read(self.pred.detach())
        return out+self.net.readout(selected)+(0 if self.no_tactical_score else self.contribution)

def setup(cp=None):
    original=parent()
    db,h,opt,ema,sd=base.learner("R3",original,head_type=Policy)
    h.install()
    new=[(k,v) for k,v in h.net.named_parameters() if k.startswith(("direct_num.","tactical.","tactical_read."))]
    opt.add_param_group(dict(params=[v for _,v in new],lr=.0006))
    ema.update({k:v.detach().clone() for k,v in new})
    if cp:
        h.net.load_state_dict(cp["model"]);opt.load_state_dict(cp["optimizer"])
        ema={k:v.cuda() for k,v in cp["ema"].items()};sd=cp["sd"].cuda()
    return db,h,opt,ema,sd,original

def publish(db,h,directory):
    base.publish(db,h,directory)
    path=directory/"capacity.json";meta=base.read(path);meta["rep7b"]=True
    base.save(path,meta)
