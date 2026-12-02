"""Restore the deployed Latest network. Import the CUDA stack independently of witness SQL modules."""
from settings import *
sys.path.insert(0,str(REPO/"engine/TacticalLearning"))
from policy import torch,base,setup,publish,Rollout,prior
import numpy as np

def initial():
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    cp=torch.load(assets.verify(PIN["source"]),map_location="cpu",weights_only=False)
    db,h,*_=setup(cp)
    h.phase_at(cp["state"]["step"])
    assert h.rho==0
    return db,h

def export(db,h,name,epoch,*,directory=MODELS):
    path=directory/name;path.mkdir(exist_ok=True)
    publish(db,h,path)
    model={k:v.detach().cpu() for k,v in h.net.state_dict().items()}
    torch.save(dict(model=model,epoch=epoch,initial=PIN["source"]["sha256"],architecture="R3/REP7B",
                    ppo_updates=0),path/"model.pt")
    return {k:assets.entry(path/f) for k,f in (("model","model.pt"),("weights","capacity.bin"),("meta","capacity.json"))}

if __name__=="__main__":
    db,h=initial()
    pin=export(db,h,"epoch-000",0)
    assert pin["weights"]["sha256"]==PIN["weights"]["sha256"]
    print([(k,tuple(v.shape)) for k,v in h.net.named_parameters()],flush=True)
