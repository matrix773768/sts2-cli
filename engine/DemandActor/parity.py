"""Cross-runtime scores on identical physical menus. Separate processes isolate legacy imports."""
import shutil,sys
from demand_config import *
def collect():
    from native_jobs import Dataset,workers,run,fight,script
    from native_build import EXE
    ds=Dataset();groups=gz(OUT/"train.json.gz");tests=[]
    for g in groups[::max(1,len(groups)//40)]:
        r=g["routes"][0];item=ds.source("learning",r["ep"]);j=item["job"]
        for goal in ([0,-3],[24,5]):
            i=r["i"];job=dict(fight(item["root"],j["pct"],j["rng"],witness=True,effect_events=True),
                             script=script(item["episode"],i),goal=goal,use_head=True)
            tests.append((r,i,job))
    ds.close();rows=[]
    for tag in "BC":
        with workers(exe=EXE,scratch=OUT) as w:
            for d in w.dirs:shutil.copyfile(OUT/(tag+".json"),d/"demand.json")
            for off in range(0,len(tests),16):
                chunk=tests[off:off+16]
                for (r,i,j),row in zip(chunk,run(w,[dict(j,neutral=tag=="B") for _,_,j in chunk]),strict=True):
                    s=row["detail"][i];assert row["script_hits"]==i and s["key"]==r["keys"][0]
                    assert [p[2] for p in s["physical"]]==r["physical"][0]
                    rows.append(dict(ep=r["ep"],i=i,tag=tag,goal=j["goal"],logits=s["logits"]))
    zipout(OUT/"parity-rows.json.gz",rows)
def check():
    sys.path.insert(0,str(HERE))
    from fit import initial,torch,np,Adapter,tensor,prior,Rollout
    db,h=initial();mask=np.array([r[1] for r in db["rows"]]);store=Frames(js(OUT/"input-index.json"))
    reader=prior.Reader.__new__(prior.Reader)
    rows=gz(OUT/"parity-rows.json.gz");stats={}
    for tag in "BC":
        model=Adapter().cuda()
        model.load_state_dict(torch.load(OUT/(tag+".pt"),weights_only=False)["adapter"])
        errors=[];ties=0
        with torch.no_grad():
            for r in (r for r in rows if r["tag"]==tag):
                reader.data=store.read(r["ep"],r["i"]);reader.pos=0;rec=reader.frame(mask)[1]
                data=Rollout([rec],"B2","cuda",True,False).select(torch.arange(1))
                z=h.forward(data,tensor([2]),1.5)[0].reshape(1,-1)
                d=tensor([[0,0] if tag=="B" else r["goal"]],torch.float32)
                pred=model(z,h.query[None],d)[0].cpu().numpy()
                errors.extend(abs(pred-np.array(r["logits"])).tolist())
                ties+=int(pred.argmax()!=np.argmax(r["logits"]))
        stats[tag]=dict(candidates=len(errors),max_abs=max(errors),argmax_disagreements=ties)
        assert max(errors)<1e-4,stats
    store.close();save(OUT/"parity.json",stats)
if __name__=="__main__":(collect if sys.argv[1]=="collect" else check)()
