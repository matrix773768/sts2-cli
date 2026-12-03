"""One generation uses the unmodified REP-7B.1 collector, GAE, PPO and auxiliary objective."""
import random
from collections import Counter,defaultdict
from unittest.mock import patch
from night_inputs import *
sys.path.insert(0,str(HERE.parent/"TacticalLearning"))
from policy import base,torch,setup,publish,update,KEEP,prior
sys.path.insert(0,str(HERE.parent/"TacticalLearning"))
from supervision import Bank,JoinedLoss
from evaluate import parity
import production
import numpy as np

def restore(path):
    return torch.load(path,map_location="cpu",weights_only=False)

def rewards(r,enc,boss):
    """Independent terminal arithmetic using only the observed final form and entry/settled HP."""
    won=r["status"]=="BattleVictory"; res=r["resources"]; final=r["settled"][0]["hp"] if won else 0
    amount=(1 if won else -1)+(final-r["entry_hp"])/res["max"]
    if not boss:return amount
    if won:return amount+.5
    rem,total,_=r["mapped"];p=1-rem/total if total else 0
    en=r["trace"][-1][1]
    if enc=="TEST_SUBJECT_BOSS":
        first=next(m for k,_,m in r["trace"][0][1] if k=="TestSubject")
        h,m=next((h,m) for k,h,m in en if k=="TestSubject")
        p=({first:0,212:first,313:first+212}[m]+m-min(m,max(h,0)))/(first+212+313)
    if enc=="WATERFALL_GIANT_BOSS" and any(k=="WaterfallGiant" and m==999999999 for k,h,m in en):p=1
    return amount+.5*min(1,max(0,p))

class Learner:
    def __init__(self,resume=False):
        MODEL.mkdir(parents=True,exist_ok=True)
        torch.set_num_threads(1); torch.backends.cuda.matmul.allow_tf32=False
        baseline=restore(assets.verify(INDEX["initial"]["source"]))
        self.db,self.h,proto,_,sd,_=setup(baseline)
        self.h.phase_at(baseline["state"]["step"])
        assert self.h.rho==0
        self.mask=np.array([r[1] for r in self.db["rows"]])
        self.groups=[g["lr"] for g in proto.param_groups]
        self.opt=torch.optim.Adam([{k:v for k,v in g.items() if k!="initial_lr"} for g in proto.param_groups],lr=proto.defaults["lr"])
        assert not self.opt.state
        self.sd=sd.clone()
        self.rng=random.Random(100101);self.aux=random.Random(100102)
        self.u=0;self.bests={};self.streak=0;self.lengths={};self.initial_rank=None
        self.lock=stable(CFG,assets.sha(EXE),assets.sha(OUTSIDE/"capacity.bin"),INDEX["best"]["files"])
        if resume:
            cp=restore(MODEL/"latest.pt");assert cp["lock"]==self.lock
            self.h.net.load_state_dict(cp["model"]);self.opt.load_state_dict(cp["optimizer"]);self.sd=cp["sd"].cuda()
            for key in ("u","bests","streak","lengths","initial_rank"):setattr(self,key,cp[key])
            self.rng.setstate(cp["rng"]);self.aux.setstate(cp["aux"])
            torch.set_rng_state(cp["cpu"]);torch.cuda.set_rng_state(cp["cuda"])
            expected=cp["weights"]
        else:
            if (MODEL/"latest.pt").exists():raise FileExistsError("resume the existing experiment")
            cp=restore(assets.verify(INDEX["best"]["files"]["model"]));assert cp["epoch"]==10
            self.h.net.load_state_dict(cp["model"]);expected=INDEX["best"]["files"]["weights"]["sha256"]
            torch.manual_seed(100103);torch.cuda.manual_seed(100103)
        self.export()
        assert self.weight==expected
        self.bank=Bank("train","search",self.mask)

    def export(self):
        publish(self.db,self.h,MODEL)
        self.weight=assets.sha(MODEL/"capacity.bin")

    def save(self,aliases=()):
        temp=MODEL/"next.writing"
        cp=dict(lock=self.lock,model=self.h.net.state_dict(),optimizer=self.opt.state_dict(),sd=self.sd,
                weights=self.weight,rng=self.rng.getstate(),aux=self.aux.getstate(),cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state())
        cp.update({k:getattr(self,k) for k in ("u","bests","streak","lengths","initial_rank")})
        torch.save(cp,temp);os.replace(temp,MODEL/"latest.pt")
        for name in aliases:
            folder=MODEL/name;folder.mkdir(exist_ok=True)
            for n in ("capacity.bin","capacity.json","latest.pt"):
                dest=folder/n;tmp=dest.with_suffix(".copying");copyfile(MODEL/n,tmp);os.replace(tmp,dest)
            save(folder/"index.json",dict(update=self.u,weights=self.weight,files={n:assets.entry(folder/n) for n in ("capacity.bin","capacity.json","latest.pt")}))

    def generation(self,w,stock):
        tick=time.perf_counter();u=self.u+1;stock.begin(u,self.rng,self.lengths)
        identity={};metadata={};records=[];native=production.run_jobs; credit=production.credit
        by_stage=defaultdict(list)
        def call(w,jobs):
            stock.reserve()
            result,shards=native(w,jobs)
            for j,r in zip(jobs,result,strict=True):
                root=stock.byid[j["id"]];res=r["resources"];h=j["pct"]
                assert j["reward_version"]==r["reward_version"]==CFG["reward"] and j["sample"] and not j.get("eval") and j["observed"]
                assert res["build"]==root["build"] and root["history"]==r["interventions"]
                assert res["run_hp"]==max(root["h0"],(root["max_hp"]*h+99)//100)
                s=stage(root)
                item=dict(root=j["id"],world=j["seed"],build=root["build"],family=root["ancestor"],rng=j["rng"],stage=s,hp=h,
                          h0=root["h0"],entry=res["run_hp"],origin=root["origin"],status=r["status"],executed=r["steps"],
                          reward=r["reward"],actions=r["actions_hash"],selected=0)
                records.append(item);metadata[j["rng"]]=(item,rewards(r,j["enc"],j["boss"]) if r["valid"] else None)
                if r["valid"]:by_stage[s].append(r["steps"])
            return result,shards
        def consume(ep,r):
            item,expected=metadata[r["rng"]]
            assert all(d[7]==0 for d in ep[:-1]) and abs(ep[-1][7]-expected)<3e-6
            assert abs(ep[-1][7]-r["reward"])<3e-6
            credit(ep,r);item["terminal_reward"]=ep[-1][7]
            for row in ep:identity[id(row)]=item
        with patch.object(production,"run_jobs",call),patch.object(production,"credit",consume):
            batch,corpus,rec=production.collect(w,{},dict(success={}),self.rng,self.mask,observed=True,draw_factory=lambda *_:stock)
        assert len(batch)==4096 and all(r[9]=="C" for r in batch)
        for row in batch:identity[id(row)]["selected"]+=1
        frames=Counter()
        for r in records:frames[r["stage"]]+=r["selected"]
        previous=self.weight; ts=time.perf_counter()
        for group,rate in zip(self.opt.param_groups,self.groups):group["lr"]=rate*(.25 if u<=8 else .5 if u<=16 else 1)
        obj=JoinedLoss(batch,self.bank,self.aux,u==1)
        ppo=update(self.h,self.opt,batch,self.sd,1.5,corpus=corpus,candidate_loss=obj,future_slots=KEEP)
        assert all(np.isfinite(x) for x in ppo["metrics"].values())
        torch.cuda.synchronize()
        for s,ns in by_stage.items():self.lengths[s]=.75*self.lengths.get(s,np.mean(ns))+.25*np.mean(ns)
        self.u=u;self.export();w.publish()
        stat=dict(u=u,generation=previous,weights=self.weight,ppo=ppo,gradient=obj.grads,frames=frames,executed=rec["executed"],
                  episodes=len(records),collection=rec["collect_s"],learn=time.perf_counter()-ts,wall=time.perf_counter()-tick,
                  gae_range=[min(r[8] for r in batch),max(r[8] for r in batch)],lrs=[g["lr"] for g in self.opt.param_groups])
        save(LOG/"updates"/f"{u:06}.json.gz",dict(stat=stat,draws=records))
        return stat
