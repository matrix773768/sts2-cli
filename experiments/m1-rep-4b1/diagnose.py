"""Compare precisely the same state within production, permuted and singleton batches."""
import os
os.environ["CUBLAS_WORKSPACE_CONFIG"]=":4096:8"
from freeze import *
import subprocess
from contextlib import contextmanager
from time import perf_counter
import torch
from capacity import Policy, OrderedLinear, base
from session import configure, network
from rollout import Rollout
from torch.nn import functional as F

def frame(r):
    s,t,k=r.graph
    return dict(ids=r.ids.tolist(),weights=r.weights.tolist(),ends=r.ends.tolist(),groups=r.groups.tolist(),
        static_rows=r.static.tolist(),links=r.links.tolist(),focus=r.focus.tolist(),actions=r.act.tolist(),
        send=s.tolist(),recv=t.tolist(),kinds=k.tolist())

def native(records, weights, label, idx):
    file=OUT/(label+"-frames.jsonl")
    with file.open("w") as f:
        for r in records:
            f.write(json.dumps(frame(r),separators=(",",":"))+"\n")
    pred=OUT/(label+"-pred.jsonl")
    trace=OUT/(label+"-trace.json")
    subprocess.run([OUT/"target/release/probe4b1.exe",weights,file,pred,str(idx),trace],check=True)
    return [json.loads(line) for line in pred.read_bytes().splitlines()],read(trace)

def fixed_sum(x,index,count):
    order=index.argsort(stable=True)
    return torch.segment_reduce(x[order],"sum",lengths=index.bincount(minlength=count))

@contextmanager
def aggregation(fixed):
    original=base.aggregate
    if fixed:base.aggregate=fixed_sum
    try:yield
    finally:base.aggregate=original

@torch.no_grad()
def examine(rows, db, cp):
    configure()
    rs=[r[1] for r in rows]
    at=783
    ref,layers=native(rs,OUT/"reconstruction","latest",at)
    for row,result in zip(rows,ref):
        assert abs(np.log(np.float32(result["prob"][row[4]]))-row[5])<1e-6
        assert np.float32(result["values"][int(row[9]=="C")])==row[6]
    r=rs[at]
    cases={"singleton":[at],"original":list(range(768,1536)),"reversed":list(reversed(range(768,1536)))}
    results={}
    for label,dev,fp64,fixed,det,direct in [
        ("cpu64","cpu",True,False,False,False),("cpu32","cpu",False,False,False,True),
        ("old","cuda",False,False,False,True),("split","cuda",False,False,False,False),
        ("ordered","cuda",False,True,False,True),("ordered_split","cuda",False,True,False,False),
        ("deterministic","cuda",False,False,True,True),
        ("pool_only","cuda",False,False,False,True),("affine_only","cuda",False,False,False,True),
        ("final","cuda",False,False,False,True)]:
        torch.use_deterministic_algorithms(det)
        net=Policy("B2",db["rows"],len(db["kinds"])*2).to(dev) if fp64 else network("B2",db,dev)
        net.load_state_dict(cp["model"])
        if fp64:net.double()
        net.eval()
        corpus=Rollout(rs,"B2",dev,True,False)
        with aggregation(fixed):
            for name,ids in cases.items():
                if dev=="cpu" and name!="singleton":continue
                d=corpus.select(torch.tensor(ids))
                if fp64:d={k:(v.double() if torch.is_tensor(v) and v.is_floating_point() else v) for k,v in d.items()}
                pos=ids.index(at)
                if label=="pool_only":
                    original=base.aggregate
                    base.aggregate=lambda x,ix,n: (fixed_sum if ix is d["groups"] else original)(x,ix,n)
                if label=="affine_only":
                    handle=net.actor_ctx[0].register_forward_hook(
                        lambda layer,args,out: OrderedLinear.apply(args[0],layer.weight,layer.bias))
                entity=d["owner"]==pos
                act=d["action_owner"]==pos
                assert torch.equal(d["src"][act].cpu(),torch.tensor(np.where(r.act[:,0]>=0,r.act[:,0]+int(entity.nonzero()[0]),-1)))
                assert torch.equal(d["tgt"][act].cpu(),torch.tensor(np.where(r.act[:,1]>=0,r.act[:,1]+int(entity.nonzero()[0]),-1)))
                reps=[]
                def capture(fr,event,arg):
                    if event=="return" and fr.f_code is Policy.forward.__code__:
                        v=fr.f_locals
                        for key,value in dict(bags=torch.cat((v["sparse"][:len(entity)][entity],v["sparse"][len(entity):][act])),independent=v["independent"][entity],raw=v["raw"][entity],hidden=v["x"][entity],context=v["context"][pos],value_ctx=v["context_v"][pos],mix=v["mix"][act],actor_ctx=v["context_a"][pos],actor=v["ah"][act],critic_input=torch.cat((v["context_v"],v["menu"],v["public"]),1)[pos]).items():
                            local[key]=value.flatten().cpu().double().numpy()
                        if label=="final":local["actor_first"]=v["z"][pos].cpu().double().numpy()
                def first(layer,args,out):
                    local["actor_first"]=out[pos].cpu().double().numpy()
                first_handle=net.actor_ctx[0].register_forward_hook(first)
                for i in range(5 if dev=="cuda" else 1):
                    local={}
                    sys.setprofile(capture)
                    try:li,lp,val,h=net(d,direct_actor=direct,ordered_pool=label=="final")
                    finally:sys.setprofile(None)
                    menu=lp[act].cpu().double().numpy()
                    reps.append(dict(logits=li[act].tolist(),lp=menu.tolist(),prob=np.exp(menu).tolist(),values=val[pos].tolist(),
                        chosen_error=menu[rows[at][4]]-rows[at][5],layers={k:float(abs(v-layers[k]).max()) for k,v in local.items()}))
                results[label+"/"+name]=reps
                first_handle.remove()
                if label=="pool_only":base.aggregate=original
                if label=="affine_only":handle.remove()
                print(label,name,[round(z["chosen_error"]*1e6,2) for z in reps],flush=True)
    return dict(results=results,native=ref[at],index=at,act=rows[at][4],binding=r.act.tolist(),entities=r.n)

if __name__=="__main__":
    import pickle
    from common import save
    rows=pickle.loads((OUT/"selected.pkl").read_bytes())
    db=read(WORK/"dataset.json")
    db.pop("records")
    save(HERE/"layer-comparison.json",examine(rows,db,load(RUN/"latest.pt")))
