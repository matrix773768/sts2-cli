"""Validate all checkpoint files and dev panels against the complete update boundary."""
from common import *
from metrics import measures,dev_rows
from online_pool import fingerprint

def main():
    lock=read(HERE/"selection-lock.json")
    source=load(paths()["start"])
    end=load(RUN/"latest.pt")["state"]
    dev=sorted([read(p) for p in RUN.glob("dev-*.json")],key=lambda d:d["effective"])
    totals=[d["effective"] for d in dev]
    assert totals==list(range(source["state"]["total"],end["total"]+1,49152))
    curve=[];rank=None
    checks={}
    for d in dev:
        rs=dev_rows(d);m=measures(rs)
        assert [r["seed"] for r in rs]==list(DEV)
        assert (m["reach"],m["seen"],m["passed"],m["mean_floor"],m["wins"],m["status"])==(d["reach"],d["boss_seen"],d["boss_pass"],d["mean_floor"],d["wins"],d["status"])
        new_rank=(m["wins"],*reversed(m["reach"][1:]),m["mean_floor"])
        if rank is None or rank<new_rank: rank,best=new_rank,d["update"]
        curve.append(dict(total=d["effective"],update=d["update"],wall_s=d["wall_s"],eval_s=d["eval_s"],**m))
        checks[d["effective"]]=d
    assert best==end["best_update"]==lock["models"]["best"]["update"]
    assert end["evals"]==dev
    gz(HERE/"dev-episodes.json.gz",dev)
    save(HERE/"dev-curve.json",curve)
    index={};checked={};db=read(WORK/"dataset.json");db.pop("records")
    net=model("B2",db);tmp=SCRATCH/"checkpoint-verify";tmp.mkdir(exist_ok=True)
    for path in sorted(RUN.glob("*.pt")):
        h=sha(path)
        if h not in checked:
            cp=load(path);s=cp["state"];u=s["update"];total=s["total"]
            assert s["stop"] is None and cp["seal"]==source["seal"] and cp["bank"]==source["bank"]
            assert all(torch.isfinite(v).all() for v in cp["model"].values())
            opt=cp["optimizer"]
            assert len(opt["state"])==len(source["optimizer"]["state"])
            steps={int(v["step"]) for v in opt["state"].values()}
            assert steps=={12*u} and all(torch.isfinite(t).all() for v in opt["state"].values() for t in v.values())
            for key in ("rng","choose","pool_rng","cpu_rng","cuda_rng"):assert key in cp
            assert total==4096*u and len({r["id"] for r in s["online_roots"]})==len(s["online_roots"])
            net.load_state_dict(cp["model"]);net.export(tmp,db)
            assert sha(tmp/"capacity.bin")==cp["weights"]
            if total in checks:assert checks[total]["weights"]==cp["weights"]
            if u<end["update"]:
                assert read(RUN/f"update-{u+1:06d}.json")["curriculum"]["behavior"]==cp["weights"]
            ids=[r["id"] for r in s["online_roots"]]
            checked[h]=dict(bytes=path.stat().st_size,update=u,total=total,adam=steps.pop(),weights=cp["weights"],
                pool_count=len(ids),pool_order_sha256=hashlib.sha256(json.dumps(ids).encode()).hexdigest(),next_seed=s["seed"])
        v=checked[h]
        if path.name.startswith("decisions-"):assert v["total"]==int(path.stem.split("-")[1])
        index[path.name]=dict(sha256=h,**v)
    for d in dev:assert f"decisions-{d['effective']}.pt" in index
    assert index["final.pt"]==index["latest.pt"]
    assert index["best.pt"]==index[f"decisions-{best*4096}.pt"]
    assert index["first-update.pt"]["sha256"]==read(RUN/"startup-verified.json")["first_update_checkpoint_sha256"]
    assert index["latest.pt"]["sha256"]==read(RUN/"run-ended.json")["final_sha256"]
    save(HERE/"checkpoints.json",index)
    print(len(index),len(checked),best,end["total"],flush=True)
if __name__=="__main__":main()
