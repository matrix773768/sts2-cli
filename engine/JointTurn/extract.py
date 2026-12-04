"""Reconstruct actual decisions from verified historical physical tapes. Split assignment is inherited."""
from common import *
from joint_features import encode,pack
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict,Counter
import numpy as np
def target_labels(observations):
    groups=defaultdict(list)
    for row in observations:groups[(row[1],row[2])].append(row)
    out=[]
    for turn in groups.values():
        future=[]
        for step,floor,round_,action,b in reversed(turn):
            slot,target=next((s,t) for a,s,t in b["legal"] if a==action)
            num_hands=len(b["board"]["hand"])
            assert num_hands<=len(b["uids"])
            ids=b.pop("uids")[:num_hands];foes=b.pop("enemy_ids")
            assert len(set(ids))==len(ids) and len(foes)==len(b["board"]["enemies"])
            if slot>=0:future.insert(0,(ids[slot],foes[target] if target>=0 else None))
            first={}
            for i,(card,enemy) in enumerate(future):first.setdefault(card,(i,enemy))
            order=[];targets=[]
            for uid in ids:
                i,e=first.get(uid,(-1,None));order.append(i);targets.append(foes.index(e) if e in foes else -1)
            legal=[a for a,s,t in b["legal"] if s>=0]
            out.append((step,b,order,targets,bool(legal)))
    return sorted(out,key=lambda x:x[0])
def extract(count,dev):
    p,_,_=attach_runtime()
    exe=BUILD/"teacher-full.exe"
    assert exe.is_file()
    pool=[]
    sources=[("u5313",ASSET/"trajectories/rep12a-v1"),("search",ASSET/"trajectories/rep12b-night-v1/g1")]
    for tag,root in sources:
        for split,n in (("train",count),("dev",dev)):
            files=sorted((root/split).glob("*.gz"))[:n]
            pool.extend((tag,split,x) for x in files)
    def one(job):
        tag,split,source=job
        dest=RAW/"actor-data-full"/split/tag/source.with_suffix("").with_suffix(".npz").name
        if dest.is_file():return
        raw=p.load(source);jobs=[];wanted=[]
        for w in raw:
            fs=w["settled"];end=fs[-1]["actions"][-1][0]+1 if fs else 0
            jobs.append(dict(seed=w["world"],native_tape=w["tape"][:end]));wanted.append(fs)
        traces=p.wire.simulate(jobs,exe)
        obs=[];orders=[];targets=[];worlds=[];records=[];coverage=Counter()
        for w,fs in zip(traces,wanted):
            assert w["settlements"]==[[f["actions"][-1][0],f["hp"]] for f in fs],(source,w["world"])
            assert [(r[0],r[3]) for r in w["obs"]]==[(a[0],a[1]) for f in fs for a in f["actions"]]
            rows=target_labels(w["obs"]);records.append([w["world"],len(fs),len(rows)])
            for step,b,o,t,_ in rows:
                if not o:continue
                assert "forecast" in b
                coverage.update(enemy_rows=len(b["forecast"]),forecast_rows=sum(x is not None for x in b["forecast"]))
                obs.append(encode(b));orders.append(o);targets.append(t);worlds.append(w["world"])
        if not obs:return
        xr,owner,hand,en=pack(obs);order=np.full(hand.shape,-1,np.int16);target=order.copy()
        for i,(o,t) in enumerate(zip(orders,targets)):order[i,:len(o)]=o;target[i,:len(t)]=t
        dest.parent.mkdir(parents=True,exist_ok=True)
        tmp=dest.with_suffix(".part.npz");np.savez_compressed(tmp,r=xr,g=owner,h=hand,e=en,order=order,target=target,world=np.asarray(worlds),records=np.asarray(records));os.replace(tmp,dest)
        write(dest.with_suffix(".json"),dict(source=bindings(source),continuation=tag,worlds=records,active=len(obs),instances=sum(map(len,orders)),positives=sum(sum(i>=0 for i in o) for o in orders),targets=sum(sum(i>=0 for i in t) for t in targets),coverage=dict(coverage)))
    with ThreadPoolExecutor(8) as threads:
        for i,_ in enumerate(threads.map(one,pool),1):
            if i%24==0:print("label_shards",i,"/",len(pool),flush=True)
if __name__=="__main__":extract(int(sys.argv[1]),int(sys.argv[2]))
