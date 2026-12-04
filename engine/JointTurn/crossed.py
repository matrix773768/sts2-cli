"""Project either trained Actor into the other scheduler without altering frozen weights."""
from rollouts import *
from build_cross import CROSS_EXE
from organizer import Organizer as OldOrganizer
from statistics import mean
import numpy as np
from measure import run_panel
from host import job_cpu
from concurrent.futures import ThreadPoolExecutor

class K1WithNewPrediction:
    def __init__(self,older,new):
        self.old=older
        self.new=new
        self.old.scorer=self
        self.current=threading.local()
    def predict(self,obs):
        context=self.current.value
        cards=len(obs["c"]);enemies=len(obs["e"]);hand=context["board"]["hand"]
        u,_,t,o,*_=self.new.signals(context);n=len(hand)
        whole_use=np.zeros(cards,np.float32);whole_use[:n]=u[:n]
        whole_target=np.zeros((cards,enemies),np.float32);whole_target[:n,:]=t[:n,:enemies]
        whole_order=np.zeros((cards,cards),np.float32);whole_order[:n,:n]=o[:n,:n]
        return whole_use,whole_target,whole_order
    def __call__(self,obs,request):
        self.current.value=request["full_organization"]
        return self.old(obs,request)

class OldWithJointOrganizer(Organizer):
    def __init__(self,model,conf):
        self.old=model
        self.reveal_margin=conf["reveal_margin"];self.order_margin=conf["order_margin"]
        self.local=threading.local()
    def signals(self,obs):
        start=time.perf_counter_ns()
        u,t,o=self.old.predict(obs["legacy"])
        h=max(1,len(obs["board"]["hand"]));e=max(1,len(obs["board"]["enemies"]))
        self.local.encode_ns=0;self.local.forward_ns=time.perf_counter_ns()-start
        u=u[:h] if len(u) else np.zeros(h,np.float32)
        if t.shape[1]==0:t=np.zeros((h,e),np.float32)
        return u,np.zeros((h,h),np.float32),t[:h],o[:h,:h],np.zeros((h,24),np.float32),np.zeros((e,24),np.float32),np.zeros((h,12),np.float32),np.zeros((h,12),np.float32),np.zeros((e,12),np.float32)

class Cross(Scorer):
    def __init__(self,cfg):
        super().__init__(ASSET/cfg["checkpoint"]["path"],cfg["reveal_margin"],cfg["order_margin"])
        k=study.Policy("K1");runtime_gate.apply(k,read(study.OUT/"final-seal.json"));self.k=k
        self.adapter_x=K1WithNewPrediction(OldOrganizer(ASSET/k.conf["actor"]["path"],"medium"),self.organizer)
        self.adapter_y=OldWithJointOrganizer(k.actor.scorer,cfg)
        self.local=threading.local()
    def policy(self,arm):
        x=getattr(self.local,"arm",None)
        if x=="X":return CROSS_EXE,self.outer,self.k.value,self.adapter_x
        if x in ("Y","Z"):return CROSS_EXE,self.outer,self.value,self.adapter_y
        return super().policy(arm)
    def run_alt(self,arm,jobs,detail=False):
        if arm in ("X","Y","Z"):
            self.local.arm=arm
            try:return self.run({"X":"K","Y":"C","Z":"D"}[arm],[dict(j,cross_actor=arm=="X") for j in jobs],40,detail)
            finally:self.local.arm=None
        return self.run(arm,jobs,40 if arm in ("C","S","D") else 32,detail)

def battle_panel(config):
    from gate import source
    from statistics_value import clustered
    cases=source("dev",40);assert cases
    w=[q["seed"] for q,_ in cases];n=len(cases)
    sc=Cross(config);by={};protos={}
    for k in ("A","B","K","X","Y","C","S","D","Z"):
        start=time.perf_counter();cpu=job_cpu()
        rows=[]
        def run(block):
            jobs=[q for q,_ in block];answers,clocks,_=sc.run_alt(k,jobs)
            trials=[];out=[]
            for q,f in zip(jobs,answers):
                s,=f["settled"];actions=[x[1] for x in s["actions"]]
                out.append(dict(world=q["seed"],entry_step=len(q["prefix"]),room=s["room"],hp=s["hp"],win=s["win"],potions=s["potions"],cost=dict(menu_data(f,True)[0]),actions=actions))
                trials.append(dict(q,force=actions,open=True,search=False))
            proof=p.sim(trials,p.wire.TEACH)
            for r,z in zip(out,proof):
                b,=z["settled"];assert (b["hp"],b["win"],b["potions"],[i[1] for i in b["actions"]])==(r["hp"],r["win"],r["potions"],r["actions"])
            return out
        with ThreadPoolExecutor(10) as pool:
            for result in pool.map(run,[cases[i:i+8] for i in range(0,n,8)]):rows.extend(result)
        assert len(rows)==n
        by[k]=rows
        protos[k]=dict(hp=mean(r["hp"] for r in rows),deaths=sum(not r["win"] for r in rows),cpu=job_cpu()-cpu,wall=time.perf_counter()-start,cost=dict(sum((Counter(r["cost"]) for r in rows),Counter())))
        print("cross",k,protos[k]["hp"],flush=True)
    pairs={}
    for a,b in [("K","X"),("Y","C"),("K","Y"),("X","C"),("Z","D"),("Y","Z"),("A","C"),("A","B"),("C","D"),("C","S")]:
        left,right=by[a],by[b]
        pairs[b+"-"+a]=dict(hp=clustered(w,[r["hp"]-l["hp"] for l,r in zip(left,right)]),
          flips=[sum(r["win"] and not l["win"] for l,r in zip(left,right)),sum(l["win"] and not r["win"] for l,r in zip(left,right))])
    path=RAW/"diagnosis-cross-tapes.json.gz";write(path,by)
    write(OUT/"diagnostic-cross.json",dict(worlds=len(set(w)),fights=n,arms=protos,pairs=pairs,artifact=bindings(path),cross_exe=bindings(CROSS_EXE),
      method="X=new marginal heads on the K1 organizer/executor. Y/Z=K1 heads projected onto new C/D; new learned joint terms have no K1 weight analogue and are neutral."))
if __name__=="__main__":battle_panel(read(OUT/"protocol.json")["policy"])
