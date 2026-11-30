"""Pre-training gates; reference predictions use interleaved ragged batches."""
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import torch
from cross import Network, base, collate

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
WORK=REPO.parent/"rep3b-build"
EXP=REPO/"experiments/m1-rep-3b"
MODES=("A","B","C","P1","P2")
def save(path,obj):path.write_text(json.dumps(obj,indent=1,allow_nan=False),encoding="utf8")
def record(raw,mask):
    r=base.Record(raw,mask)
    g=raw["graph"]
    r.graph=(np.asarray(g["send"],dtype="int64").reshape(-1,3),np.asarray(g["recv"],dtype="int64").reshape(-1,2),np.asarray(g["kinds"],dtype="int64"))
    r.entities=raw["entities"]
    return r
def model(mode,db):
    torch.manual_seed(3137)
    if mode.startswith("P"):return Network(db["rows"],2*len(db["kinds"]),int(mode[-1]))
    return base.Network(mode,db["rows"])
def export(net,path,db):
    path.mkdir(parents=True,exist_ok=True)
    (path/"weights.bin").write_bytes(net.export(db["key"]))
    if isinstance(net,Network):(path/"extra.bin").write_bytes(net.export_extra(db["graph_key"]))
def percent(times):
    return [round(float(v),2) for v in np.percentile(times,[50,95])]
def batchmode(m):return "plus" if m.startswith("P") else m
def pathways(db,cases):
    schema=json.loads((HERE.parent/"EntityInput/schema.json").read_bytes())
    zones=schema["zones"]
    names=db["kinds"]
    lut={r.name:r for r in cases}
    def ids(r,name,z):
        return [i for i,(a,b,_) in enumerate(r.entities) if a==zones.index(z) and b==name]
    def edges(r,key):
        s,d,k=r.graph
        hubs=set(np.where(k==names.index(key)*2)[0])
        return {(a,b) for a,i,_ in s if i in hubs for b,j in d if j==i}
    def has(r,src,z1,dst,z2,key):
        return any((i,j) in edges(r,key) for i in ids(r,src,z1) for j in ids(r,dst,z2))
    five=lut["five"]
    assert has(five,"BodySlam","Discard","Headbutt","Hand","access/discard")
    assert has(five,"Headbutt","Hand","ShrugItOff","Hand","arrival/top")
    assert has(five,"Impervious","Hand","BodySlam","Discard","resource/block")
    assert has(five,"Bloodletting","Hand","Impervious","Hand","resource/energy")
    for name in ("body_hand","body_exhaust","no_head"):
        assert not has(lut[name],"BodySlam","Discard","Headbutt","Hand","access/discard")
    for name,zone in [("top","Top"),("bag","Bag"),("bottom","Bottom")]:
        assert has(lut[name],"BodySlam",zone,"ShrugItOff","Hand","access/"+name)
    syn=lut["synergy"]
    for power in ("FeelNoPain","DarkEmbrace"):
        assert has(syn,"BurningPact","Hand",power,"PlayerPower","event/after_exhaust")
        assert has(lut["deck_synergy"],"BurningPact","CardReward",power+"Card","Deck","potential/event/after_exhaust")
    assert not has(lut["deck_plain"],"BurningPact","CardReward","DarkEmbraceCard","Deck","potential/event/after_exhaust")
    class Probe(Network):
        def interact(self,x,d):
            self.before=x
            return super().interact(x,d)
    torch.manual_seed(3137)
    net=Probe(db["rows"],2*len(names));net.eval()
    # Block the global and target shortcuts. Isolate just the two directed ports
    # while leaving the real shared actor and legal source binding in place.
    with torch.no_grad():net.ctx.zero_();net.tgt.zero_()
    src=ids(five,"BodySlam","Discard")[0]
    def gradient(dst,rounds,keys):
        d=collate([five],"plus")
        allow=torch.tensor([names.index(k)*2 for k in keys])
        mask=torch.isin(d["gk"],allow)
        d["gr"]=d["gr"][mask[d["gr"][:,1]]]
        d["receiver_norm"]=torch.bincount(d["gr"][:,0],minlength=five.n).clamp_min(1).float().sqrt()[:,None]
        net.rounds=rounds
        logits=net(d)[0]
        idx=int(np.flatnonzero(five.act[:,0]==ids(five,dst,"Hand")[0])[0])
        grad=torch.autograd.grad(logits[idx],(net.before,net.gain),allow_unused=True)
        return [float(grad[0][src].norm()),float(grad[1].norm())]
    keys=["access/discard","arrival/top"]
    grad={}
    for dst in ["Headbutt","ShrugItOff"]:
        for rounds in [1,2]:grad[f"{dst}/{rounds}"]=gradient(dst,rounds,keys)
    for key in keys:grad["without/"+key]=gradient("ShrugItOff",2,[k for k in keys if k!=key])
    assert grad["Headbutt/1"][0]>1e-9 and grad["ShrugItOff/2"][0]>1e-9
    assert grad["ShrugItOff/1"][0]==0 and all(grad["without/"+k][0]==0 for k in keys)
    assert grad["ShrugItOff/2"][1]>0
    return grad
def main():
    torch.set_num_threads(1)
    db=json.loads((WORK/"dataset.json").read_bytes())
    mask=np.array([r[1] for r in db["rows"]])
    rec=[record(r,mask) for r in db["records"]]
    report={"cases":len(rec),"path_gradients":pathways(db,rec),"graph_key":db["graph_key"]}
    refs={}
    for m in MODES:
        net=model(m,db);net.eval();export(net,WORK/m,db)
        refs[m]=[]
        with torch.no_grad():
            for i in range(0,len(rec),13):
                rs=rec[i:i+13];d=collate(rs,batchmode(m))
                lo,lp,v,_=net(d);offset=0
                for j,r in enumerate(rs):
                    sl=slice(offset,offset+r.m);offset+=r.m
                    refs[m].append([lo[sl].tolist(),lp[sl].exp().tolist(),v[j].tolist()])
                    if r.m:assert abs(lp[sl].exp().sum().item()-1)<1e-5
        lut={r.name:y for r,y in zip(rec,refs[m])}
        for k in (0,1,2):
            np.testing.assert_allclose(lut["visible"][k],lut["future_rng"][k],atol=3e-6)
            np.testing.assert_allclose(lut["visible"][k],lut["hidden_draw"][k],atol=3e-6)
            np.testing.assert_allclose(lut["base"][k][::-1] if k<2 else lut["base"][k],lut["menu_reversed"][k],atol=3e-6)
        diff=lambda tag:max(abs(np.array(lut["five"][2])-lut[tag][2]))
        changes={t:diff(t) for t in ("body_hand","body_exhaust","no_head","no_shrug","no_block","no_blood","energy","upgrade","block","top","bottom","bag","listener")}
        assert all(x>1e-7 for x in changes.values())
        net.train();opt=torch.optim.Adam(net.parameters(),lr=.002);times=[]
        for epoch in range(3):
            for i in range(0,128,16):
                t=time.perf_counter_ns();d=collate(rec[i:i+16],batchmode(m));t1=time.perf_counter_ns()
                lo,_,v,_=net(d);loss=lo.square().mean()+v.square().mean();t2=time.perf_counter_ns()
                opt.zero_grad();loss.backward();opt.step();t3=time.perf_counter_ns()
                if epoch:times.append([(t1-t)/1e6,(t2-t1)/1e6,(t3-t2)/1e6])
        report[m]={"batch16_ms":[percent(v) for v in zip(*times)],"value_contrasts":changes,"parameters":sum(p.numel() for p in net.parameters())}
    save(WORK/"reference.json",refs);save(EXP/"validation.json",report)
if __name__=="__main__":main()
