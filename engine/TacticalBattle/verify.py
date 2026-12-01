"""Cross-backend checks over legal physical menus and held-fixed strategy perturbations."""
from collections import Counter
import numpy as np
from base import *
from roots import load,development
from learning import prior
from rollout import Rollout
from deploy import run_jobs
from diagnose import manual
import algebra

def transitions(ep,detail,targets):
    count=Counter()
    categories={6880:"Attack",6881:"MultiAttack",6882:"Defend",6885:"Buff",6886:"Debuff"}
    for i in range(len(ep)-1):
        now,nxt=detail[i],detail[i+1]
        b,c=now["board"],nxt["board"]
        rec=ep[i][1];labels=targets[i][now["chosen"]]
        action=now["menu"][now["chosen"]]
        if c["round"]==b["round"]:
            for col,actual,unit in [(1,c["block"]-b["block"],32),(2,c["energy"],5)]:
                if labels[col]!=-999:
                    assert abs(labels[col]*unit-actual)<1e-4,(action,col,actual,labels)
                    count["selected_resource_or_block"]+=1
        if action!="EndTurn" or c["round"]==b["round"]:continue
        before=b["enemies"];after=c["enemies"]
        if [e["kind"] for e in before]!=[e["kind"] for e in after]:continue
        starts=np.r_[0,rec.ends[:-1]]
        enemies=[(u,v) for u,v in zip(starts[:rec.n],rec.ends[:rec.n]) if rec.ids[u]==7006]
        assert len(enemies)==len(before)
        for (u,v),a,z in zip(enemies,before,after):
            if min(a["hp"],z["hp"])<=0:continue
            tokens=rec.ids[u:v].tolist()
            types=[categories[t] for t in tokens if t in categories]
            if not types or 6898 in tokens:continue
            assert types==z["visible_intents"],(a["kind"],a["visible_intents"],types,z["visible_intents"])
            count["observed_next_intent"]+=1
    return count

def cross(arm,step,folder):
    cp=torch.load(folder/"latest.pt",map_location="cpu",weights_only=False)
    db,h,_,_,_=learner(arm,cp)
    h.phase_at(step)
    out=WORK/"cross"/(arm+str(step));publish(db,h,out)
    w=Workers(EXE,EXP.parent,out,3)
    records=[];menus=[];targets=[];errors=Counter();observed=Counter()
    rr=[r for r,t in manual()]+development()[::6]
    mask=np.array([r[1] for r in db["rows"]])
    try:
        w.publish()
        jobs=[dict(r,task="C",sample=True,prune=True,rng=9+i,temperature=1.5,local=True,upgrade=True,labels=True,audit_menu=True,detail=True) for i,r in enumerate(rr)]
        raw,shards=run_jobs(w,jobs)
        for shard in shards:
            stream=prior.Reader(shard/"rollout.bin")
            for r in read(shard/"episodes.json"):
                if not r["valid"]:continue
                ep=[stream.frame(mask) for _ in range(r["steps"])]
                observed.update(transitions(ep,r["detail"],r["labels"]))
                records.extend(ep)
                menus.extend(r["menus"]);targets.extend(r["labels"])
            assert stream.pos==len(stream.data)
        hidden,_=run_jobs(w,[dict(q,hidden_test=True,sample=False) for q in jobs])
        assert all(x["hidden_test"] for x in hidden)
    finally:w.close()
    corpus=Rollout([x[1] for x in records],"B2","cuda",True,False)
    isolation={}
    with torch.no_grad():
        for ids in torch.arange(len(records)).split(64):
            d=corpus.select(ids);g=torch.full((len(ids),),2,device="cuda")
            logits,lp,v,_=h.forward(d,g,1.5)
            off=0
            for j,i in enumerate(ids):
                l,p,val,actions,aux=menus[i]
                assert np.array_equal(actions,records[i][1].act)
                n=len(l)
                af=torch.cat([h.future[off:off+n].flatten(),h.classes[j].flatten(),h.outcome[j],h.pred[off:off+n].flatten()])
                for k,left,right in [("logit",logits[off:off+n],l),("logp",lp[off:off+n],np.log(p)),("value",v[j],val),("aux",af,np.array(aux)[:,0])]:
                    errors[k]=max(errors[k],float(np.max(np.abs(left.cpu().numpy()-right))))
                assert int(logits[off:off+n].argmax())==int(np.argmax(l))
                off+=n
        assert max(errors.values())<4e-5,errors
        if arm!="R0" and step==96:
            orig=[x.clone() for x in (logits,v,h.pred)]
            for name,param in h.net.named_parameters():
                if name.split(".")[0] in ("actor","source","target","action","global_action","actor_ctx"):param.fill_(3.)
            changed,_,v,_=h.forward(d,g,1.5)
            isolation={k:float((x-y).abs().max()) for k,x,y in zip(("logits","critic","mechanism"),orig,[changed,v,h.pred])}
            assert isolation["logits"]<4e-5 and max(isolation.values())<4e-5,isolation
            publish(db,h,out)
            w=Workers(EXE,EXP.parent,out,3)
            try:
                w.publish();again,_=run_jobs(w,jobs)
                assert all(a["menus"]==b["menus"] and a["actions_hash"]==b["actions_hash"] for a,b in zip(raw,again))
                isolation["native_bitwise_all_menus"]=True
            finally:w.close()
    y=np.concatenate([np.asarray(a) for a in targets])
    assert np.all((y==-999)|(y>=0))
    for col in (3,5):assert set(np.unique(y[:,col]))<=set([-999.,0.,1.])
    counts=np.sum([r["forecast"] for r in raw],axis=0)
    assert all(counts>0),counts
    return dict(menus=len(records),actions=len(y),errors=errors,hidden=len(hidden),forecast=counts.tolist(),
                observed=observed,known=(y!=-999).sum(0).tolist(),positives=(y>0).sum(0).tolist(),isolation=isolation)

def main(path):
    out={}
    algebra.OUT=OUT;algebra.check()
    for arm in ARMS:
        for step in ([1] if arm=="R0" else [1,96]):
            out[f"{arm}/{step}"]=cross(arm,step,path/arm)
            save(OUT/"cross.json",out)
if __name__=="__main__":main(Path(sys.argv[1]))
