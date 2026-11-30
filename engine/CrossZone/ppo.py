"""Fresh on-policy standard A10 runs. One optimizer step per 384 shuffled rows."""
import argparse
import ctypes
import hashlib
import json
import os
import random
import struct
import subprocess
import sys
import time
from pathlib import Path
import numpy as np
import torch
from verify import WORK,EXP,HERE,REPO,model,export,save,batchmode,record
from cross import collate
sys.path.insert(0,str(REPO/"experiments/m1-core-fw2"))
from credit import COMBAT,outside_gae

EXE=WORK.parent/"rep0-probe-build/target/release/rep3b.exe"
COUNT=768
EVAL_SEEDS=list(range(91300000,91300032))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(work,mode,jobs):
    save(work/"jobs.json",jobs)
    subprocess.run([EXE,"collect",EXP.parent,work,mode],check=True)
    return json.loads((work/"episodes.json").read_bytes())
def summarize(rows):
    return dict(n=len(rows),floor=float(np.mean([x["floor"] for x in rows])),wins=sum(x["status"]=="Victory" for x in rows),
                act2=sum(x["act"]>=2 for x in rows),boss1=sum(1 in x["pass"] for x in rows),
                valid=sum(x["valid"] for x in rows),steps=sum(x["steps"] for x in rows),return_mean=float(np.mean([x["reward"] for x in rows])))
def evaluate(work,mode):
    rows=call(work,mode,[dict(seed=s,rng=s,sample=False) for s in EVAL_SEEDS])
    return dict(summary=summarize(rows),episodes=[[r[k] for k in ("seed","floor","act","status","reward","pass","actions_hash")] for r in rows])

class Reader:
    columns=(("ids","<u2",1),("weights","<f4",1),("ends","<u4",1),("groups","u1",1),("static_rows","<u2",1),("links","<u4",2),("focus","<u4",1),("actions","<i4",3),("kinds","<u2",1),("send","<u4",3),("recv","<u4",2))
    def __init__(self,path):
        self.data=path.read_bytes()
        self.pos=0
    def frame(self,static):
        idx,lp,val,reward,combat=struct.unpack_from("<IfffB",self.data,self.pos);self.pos+=17
        p={}
        for key,dt,width in self.columns:
            n,=struct.unpack_from("<I",self.data,self.pos);self.pos+=4
            ar=np.frombuffer(self.data,dtype=dt,count=n*width,offset=self.pos)
            self.pos+=ar.nbytes
            p[key]=ar if width==1 else ar.reshape(n,width)
        r=record(dict(name="",group="rollout",eval=False,entities=[],labels=[],p=p,
                      graph=dict(send=p["send"],recv=p["recv"],kinds=p["kinds"])),static)
        assert 0<=idx<r.m and np.isfinite(lp) and lp<=1e-5
        return [(COMBAT if combat else -1,),r,None,0,idx,lp,val,reward,0.]
def episodes(work,rows,static):
    reader=Reader(work/"rollout.bin");data=[]
    for row in rows:
        if not row["valid"]:continue
        ep=[reader.frame(static) for _ in range(row["steps"])]
        tail=nxt=0.
        for d in reversed(ep):
            tail=d[7]+nxt-d[6]+.97*tail;d[8]=tail;nxt=d[6]
        outside_gae(ep)
        assert abs(sum(x[7] for x in ep)-row["reward"])<1e-4
        data.extend(ep)
    assert reader.pos==len(reader.data)
    return data
def update(net,opt,data,mode):
    ix=torch.tensor([d[4] for d in data])
    old=torch.tensor([d[5] for d in data])
    val=torch.tensor([d[6] for d in data])
    adv=torch.tensor([d[8] for d in data])
    target=val+adv;adv=(adv-adv.mean())/adv.std().clamp_min(1e-6)
    def forward(ids):
        rs=[data[j][1] for j in ids];d=collate(rs,batchmode(mode))
        _,lp,v,_=net(d)
        indices=ix[ids]+torch.tensor(np.cumsum([0]+[r.m for r in rs[:-1]]))
        entropy=torch.zeros(len(rs)).index_add(0,d["action_owner"],-lp.exp()*lp)
        return lp[indices],v[:,0],entropy
    parity=0.
    net.eval()
    with torch.no_grad():
        for ids in torch.arange(len(data)).split(32):
            lp,v,_=forward(ids)
            parity=max(parity,(lp-old[ids]).abs().max().item(),(v-val[ids]).abs().max().item())
    assert parity<4e-5,parity
    net.train();stats=[]
    for epoch in range(2):
        for batch in torch.randperm(len(data)).split(384):
            opt.zero_grad(set_to_none=True)
            for ids in batch.split(32):
                lp,v,en=forward(ids);lr=lp-old[ids];ratio=lr.exp()
                pg=-torch.minimum(ratio*adv[ids],ratio.clamp(.8,1.2)*adv[ids])
                mse=(v-target[ids]).square()
                loss=(pg+.5*mse-.006*en).sum()/len(batch)
                loss.backward()
                stats.append([float(x.detach()) for x in (pg.mean(),mse.mean(),en.mean(),(ratio-1-lr).mean())])
            torch.nn.utils.clip_grad_norm_(net.parameters(),.7,error_if_nonfinite=True);opt.step()
    return dict(zip(("policy","value_mse","entropy","kl"),np.mean(stats,axis=0).tolist()),parity=parity)
def atomic(path,obj):
    tmp=path.with_suffix(".tmp");torch.save(obj,tmp);os.replace(tmp,path)
def pin(mask):
    if mask:
        k=ctypes.windll.kernel32
        assert k.SetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.c_size_t(mask))
def cores():
    # SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX, RelationProcessorCore, Windows x64.
    k=ctypes.windll.kernel32;n=ctypes.c_uint32()
    k.GetLogicalProcessorInformationEx(0,None,ctypes.byref(n))
    buf=ctypes.create_string_buffer(n.value);assert k.GetLogicalProcessorInformationEx(0,buf,ctypes.byref(n))
    available=ctypes.c_size_t();system=ctypes.c_size_t()
    assert k.GetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.byref(available),ctypes.byref(system))
    rows=[];pos=0
    while pos<n.value:
        _,size=struct.unpack_from("<II",buf,pos)
        eff=buf[pos+9][0]
        mask,=struct.unpack_from("<Q",buf,pos+32);mask &= available.value
        if mask:rows.append((eff,mask&-mask))
        pos+=size
    best=max(i for i,_ in rows)
    return [m for i,m in rows if i==best]
def arm(mode,seconds,mask,stop_after=0):
    pin(mask);torch.set_num_threads(1);torch.set_num_interop_threads(1)
    work=WORK/("ppo-"+mode);work.mkdir(exist_ok=True)
    db=json.loads((WORK/"static.json").read_bytes());static=np.array([r[1] for r in db["rows"]])
    net=model(mode,db);opt=torch.optim.Adam(net.parameters(),lr=.002)
    rng=random.Random(301051);chooser=random.Random(99317)
    boundary=work/"latest.pt"
    seal=[digest(EXE),db["key"],db["graph_key"],mode,COUNT,digest(HERE/"ppo.py")]
    st=dict(elapsed=0.,update=0,total=0,attempts=0,valid_collected=0,curve=[],mask=mask)
    if boundary.exists():
        cp=torch.load(boundary,weights_only=False,map_location="cpu");assert cp["seal"]==seal
        net.load_state_dict(cp["model"]);opt.load_state_dict(cp["optimizer"]);st=cp["state"]
        rng.setstate(cp["rng"]);chooser.setstate(cp["chooser"]);torch.set_rng_state(cp["torch"])
    def checkpoint():
        atomic(boundary,dict(seal=seal,state=st,model=net.state_dict(),optimizer=opt.state_dict(),
                             rng=rng.getstate(),chooser=chooser.getstate(),torch=torch.get_rng_state()))
    elapsed=st["elapsed"];start=time.perf_counter()
    def wall():return elapsed+time.perf_counter()-start
    export(net,work,db)
    if boundary.exists() and (work/"restart-check.json").exists():
        expected=json.loads((work/"restart-check.json").read_bytes())
        if st["update"]==expected["update"]:
            assert digest(work/"weights.bin")==expected["weights"]
            if mode=="P2":assert digest(work/"extra.bin")==expected["extra"]
            assert evaluate(work,mode)==expected["dev"]
            st["recovery_verified_at"]=st["update"]
    if not st["curve"]:
        st["curve"].append(dict(total=0,update=0,elapsed=wall(),dev=evaluate(work,mode)))
        st["elapsed"]=wall();checkpoint()
    while wall()<seconds:
        t=time.perf_counter();pool=[];runs=[]
        while len(pool)<COUNT:
            n=max(2,min(12,(COUNT-len(pool)+99)//100))
            jobs=[dict(seed=90100000+st["attempts"]+i,rng=rng.getrandbits(63),sample=True) for i in range(n)]
            rows=call(work,mode,jobs);st["attempts"]+=n
            pool.extend(episodes(work,rows,static));runs.extend(rows)
        t1=time.perf_counter();train=[pool[j] for j in chooser.sample(range(len(pool)),COUNT)]
        metrics=update(net,opt,train,mode);export(net,work,db)
        t2=time.perf_counter()
        # Only complete updates crossing no budget boundary enter the endpoint.
        if wall()>seconds:break
        st["total"]+=COUNT;st["valid_collected"]+=len(pool);st["update"]+=1
        entry=dict(update=st["update"],total=st["total"],elapsed=wall(),valid_collected=st["valid_collected"],
                   collection_s=t1-t,learning_export_s=t2-t1,train=summarize(runs),ppo=metrics)
        if st["update"]%8==0:entry["dev"]=evaluate(work,mode)
        st["curve"].append(entry);st["elapsed"]=wall();checkpoint()
        if stop_after and st["update"]>=stop_after:
            save(work/"restart-check.json",dict(update=st["update"],weights=digest(work/"weights.bin"),
                 extra=digest(work/"extra.bin") if mode=="P2" else None,dev=evaluate(work,mode)))
            return
    # A partially budgeted next update may have changed the in-memory model.
    cp=torch.load(boundary,weights_only=False,map_location="cpu")
    st=cp["state"];net.load_state_dict(cp["model"]);export(net,work,db)
    endpoint=evaluate(work,mode)
    save(EXP/(mode+"-curve.json"),dict(state=st,final=endpoint,budget_s=seconds,mask=mask,seal=seal))
    print(mode,st["update"],st["total"],endpoint["summary"],flush=True)
def launch(seconds):
    verify=json.loads((EXP/"validation.json").read_bytes());native=json.loads((EXP/"native.json").read_bytes())
    db=json.loads((WORK/"dataset.json").read_bytes())
    assert verify["graph_key"]==db["graph_key"] and all(max(native[m]["parity"])<4e-5 for m in ("A","B","C","P1","P2"))
    db.pop("records");save(WORK/"static.json",db)
    masks=cores()
    if len(masks)<3:raise RuntimeError("three matched physical cores required for concurrent timing")
    for preflight in (True,False):
        jobs=[]
        for mode,mask in zip(("A","B","P2"),masks):
            if preflight and (WORK/("ppo-"+mode)/"latest.pt").exists():continue
            log=(WORK/(mode+".log")).open("a",encoding="utf8")
            cmd=[sys.executable,"-B",__file__,"--mode",mode,"--mask",str(mask),"--seconds",str(seconds)]
            if preflight:cmd.extend(["--stop-after","1"])
            jobs.append(subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT))
            log.close()
        codes=[p.wait() for p in jobs];assert not any(codes),codes
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--mode");ap.add_argument("--seconds",type=int,default=900);ap.add_argument("--mask",type=int,default=0);ap.add_argument("--stop-after",type=int,default=0)
    args=ap.parse_args()
    if args.mode:arm(args.mode,args.seconds,args.mask,args.stop_after)
    else:launch(args.seconds)
