"""Same public hand-instance targets for K1 and the complete-observation Actor."""
from rollouts import *
from actor import Actor,objective
import numpy as np
import torch
from torch.nn import functional as F

def compare(calibrate=False):
    conf=read(OUT/"protocol.json")["policy"]
    model=Actor().eval();model.load_state_dict(torch.load(ASSET/conf["checkpoint"]["path"],map_location="cpu",weights_only=False)["model"])
    old=study.Policy("K1").actor.scorer.net
    totals={a:Counter() for a in ("K1","new")}
    calibrated={a:Counter() for a in ("K1","new")}
    def count(key,u,t,pred,o,target,hand,alive):
        used=(o>=0)&hand
        has=used&(target>=0)&alive.gather(1,target.clamp_min(0))
        earlier=used[:,:,None]&used[:,None,:]&(o[:,:,None]<o[:,None,:])
        bce=F.binary_cross_entropy_with_logits(u,used.float(),reduction="none")
        tgt=-t.log_softmax(-1).gather(-1,target.clamp_min(0).unsqueeze(-1)).squeeze(-1)
        totals[key].update(hand=int(hand.sum()),positives=int(used.sum()),target=int(has.sum()),pairs=int(earlier.sum()),
          decisions=len(o),bce=float((bce*hand).sum()),target_ce=float((tgt*has).sum()),
          order_bce=float((F.softplus(-pred)*earlier).sum()),hand_correct=int((((u>=0)==used)&hand).sum()),
          hand_all=int((((u>=0)==used)|~hand).all(1).sum()),target_correct=int(((t.argmax(-1)==target)&has).sum()),
          order_correct=int(((pred>0)&earlier).sum()))
        if calibrate:
            b=calibrated[key]
            for offset,mask in enumerate([u< -1.1,(u>=-1.1)&(u<0),(u>=0)&(u<1.1),u>=1.1]):
                chosen=mask&hand
                b[f"bin{offset}_count"]+=int(chosen.sum())
                b[f"bin{offset}_used"]+=int((chosen&used).sum())
                b[f"bin{offset}_first_card"]+=int((chosen&(o==0)).sum())
            multi=has&(alive.sum(1)[:,None]>=2)
            b["multi_target_instances"]+=int(multi.sum())
            b["multi_target_correct"]+=int(((t.argmax(-1)==target)&multi).sum())
            for label,length in [("short",hand.sum(1)<=3),("long",hand.sum(1)>=6)]:
                b["hand_"+label]+=int(length.sum())
                b["exact_"+label]+=int(((((u>=0)==used)|~hand).all(1)&length).sum())
    used_worlds=set();rec=[]
    with torch.inference_mode():
        for folder in ("u5313","search"):
            pref=ASSET/"trajectories/rep12b-night-v1"/("teacher" if folder=="u5313" else "g1-actor")/"dev"
            for path in sorted((RAW/"actor-data-full/dev"/folder).glob("*.npz")):
                old_path=pref/path.with_suffix(".json.gz").name
                if not old_path.exists():continue
                old_data=p.load(old_path);old_rows=[]
                for w in old_data["worlds"]:
                    used_worlds.add(w["world"])
                    for r in w["rows"]:
                        hand=sum(old_data["cards"][c][3]==0 for c in r[5])
                        if hand:old_rows.append((r,hand,w["world"]))
                with np.load(path) as f:
                    arrays=[torch.from_numpy(f[k]) for k in ("r","g","h","e","order","target")]
                    assert len(old_rows)==len(arrays[0]),path
                    assert [w for r,i,w in old_rows]==f["world"].tolist()
                for i in range(0,len(old_rows),128):
                    subset=old_rows[i:i+128]
                    width=max(len(r[5]) for r,h,w in subset);ne=max(1,max(len(r[6]) for r,h,w in subset))
                    c=torch.zeros((len(subset),width,12));e=torch.zeros((len(subset),ne,8));g=[];o=torch.full((len(subset),width),-1);t=o.clone();mask=torch.zeros_like(o,dtype=torch.bool)
                    for k,(r,h,w) in enumerate(subset):
                        for j,ref in enumerate(r[5]):c[k,j]=torch.tensor(old_data["cards"][ref])
                        for j,ref in enumerate(r[6]):e[k,j]=torch.tensor(old_data["enemies"][ref])
                        g.append(r[4]);o[k,:len(r[9])]=torch.tensor(r[9]);t[k,:len(r[10])]=torch.tensor(r[10]);mask[k,:h]=True
                    inp=[v[i:i+len(subset)] for v in arrays];inp=[inp[0],*(x.long() for x in inp[1:])]
                    assert o[mask].tolist()==inp[4][inp[2]>=0].tolist()
                    assert t[mask].tolist()==inp[5][inp[2]>=0].tolist()
                    u,target,order=old(c,e,torch.tensor(g).float())
                    count("K1",u,target,order,o,t,mask,(e[:,:,0]!=0)&(e[:,:,2]>0))
                    out=model(*inp[:4]);_,_,alive,u,_,_,order=out
                    previous=inp[4]>=0
                    decisions=[]
                    for h in range(inp[4].shape[1]):
                        earlier=previous&(inp[4]<inp[4][:,h:h+1])
                        decisions.append(model.condition(out,previous.float(),inp[5].masked_fill(~earlier,-1))[:,h])
                    count("new",u,torch.stack(decisions,1),order,inp[4],inp[5],inp[2]>=0,alive)
                rec.append([bindings(old_path),bindings(path)])
    assert len(rec)>20
    tables={}
    for k,v in totals.items():
        tables[k]=dict(counts=dict(v),hand_bce=v["bce"]/v["hand"],hand_acc=v["hand_correct"]/v["hand"],hand_set_exact=v["hand_all"]/v["decisions"],
          target_conditional_accuracy=v["target_correct"]/v["target"],order_accuracy=v["order_correct"]/v["pairs"],target_ce=v["target_ce"]/v["target"],order_bce=v["order_bce"]/v["pairs"])
    result=dict(worlds=len(used_worlds),pairs=tables,source=rec,
      note="Target conditioning uses realized earlier target labels for dev teacher forcing. Order comparison limited to jointly used currently visible hand cards.")
    if calibrate:
        result["calibration"]={k:dict(v) for k,v in calibrated.items()}
        result["bins"]=["below -1.1","[-1.1,0)","[0,1.1)","at least 1.1"]
        result["timing_note"]="First future played card may be preceded by native auxiliary actions. Offline known-hand analysis includes both currently legal and not-yet-legal cards."
    name="diagnostic-actor-calibration.json" if calibrate else "actor-head-comparison.json"
    write(OUT/name,result)
if __name__=="__main__":compare("--calibrate" in sys.argv)
