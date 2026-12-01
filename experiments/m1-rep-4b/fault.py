"""Probe the held fault rollout repeatedly in a new process, using only frozen forwards."""
import reconstruct as replay
from reconstruct import *
from time import perf_counter

@torch.no_grad()
def repeated(cp, db, selected):
    configure()
    net=network("B2",db,"cuda")
    net.load_state_dict(cp["model"]); net.eval()
    corpus=Rollout([r[1] for r in selected],"B2","cuda",True,False)
    act, old, value = [torch.tensor([d[k] for d in selected],device="cuda") for k in (4,5,6)]
    head=torch.tensor([int(d[9]=="C") for d in selected],device="cuda")
    records=[]
    for _ in range(16):
        chunks=[]
        for ids in torch.arange(len(selected)).split(768):
            data=corpus.select(ids);sub=ids.cuda()
            menu=data["menu_norm"].flatten().long()
            chosen=act[sub]+menu.cumsum(0)-menu
            _,lp,v,_=net(data,direct_actor=True)
            chunks.append(torch.stack(((lp[chosen]-old[sub]).abs(),
                          (v.gather(1,head[sub,None]).flatten()-value[sub]).abs())))
        errs=torch.cat(chunks,dim=1).cpu()
        worst=int(errs.amax(0).argmax())
        records.append(dict(logp=float(errs[0].max()),value=float(errs[1].max()),
            crossing=int((errs.amax(0)>=4e-5).sum()),worst_index=worst,task=selected[worst][9],act=selected[worst][10]))
    return records

def main():
    tick=perf_counter()
    folder=SCRATCH/"fault-repeats";folder.mkdir(exist_ok=True)
    cp=load(paths()["latest"])
    db=read(WORK/"dataset.json");db.pop("records")
    net=model("B2",db);net.load_state_dict(cp["model"]);net.export(folder,db)
    assert sha(folder/"capacity.bin")==cp["weights"]
    fixed=eligible(json.loads(gzip.decompress((REPO/"experiments/m1-rep-4a1/fixed.json.gz").read_bytes()))["roots"])
    workers=Workers(EXE,EXP.parent,folder,4)
    try:
        workers.publish()
        replay.fault_probe=repeated
        row=sample(cp,db,np.array([r[1] for r in db["rows"]]),workers,fixed)
    finally:workers.close()
    save(HERE/"fault-forwards.json",dict(weight=cp["weights"],update=row["update"],selected=row["selected_before_guard"],
         production=read(RUN/"fault.json"),repetitions=row["fault"],wall_s=perf_counter()-tick))
if __name__=="__main__":main()
