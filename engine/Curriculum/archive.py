"""Verify completed arm records, then publish full recoverable checkpoints and both curve axes."""
from collections import Counter
import gzip
import json
from pathlib import Path
import shutil
import statistics
from session import BANK, RESULT, REPO, prior, read, save, torch, np, DEV

def frozen_copy(src, dst):
    if dst.exists():
        if prior.digest(src)!=prior.digest(dst):
            raise FileExistsError(f"different frozen artifact {dst}")
    else:
        shutil.copyfile(src,dst)

def checkpoint(path):
    return torch.load(path,map_location="cpu",weights_only=False)

def arm(label, source):
    dest=RESULT/label
    dest.mkdir(exist_ok=True)
    end=read(source/"endpoint.json")
    cp=checkpoint(source/"latest.pt")
    st=cp["state"]
    assert st["update"]==end["last_commit"]["update"]
    assert cp["bank"]==BANK.read_bytes() and cp["weights"]==prior.digest(source/"capacity.bin")
    count=cp["seal"]["rollout"]
    records=[read(source/f"update-{i:06d}.json") for i in range(1,st["update"]+1)]
    for i,r in enumerate(records,1):
        assert r["total"]==i*count and sum(r["goal"].values())==r["effective"]==count
        assert sum(r["admitted"].values())<=r["executed"]
        assert sum(sum(act.values()) for act in r["acts"].values())==count
    n=sum(r["effective"] for r in records)
    assert n==st["total"]
    dev=st["evals"]
    for d in dev:
        assert [ep[0] for ep in d["episodes"]]==list(DEV) and d["n"]==96
        assert d["wins"]==d["status"].get("Victory",0)
        assert sum(d["status"].values())==96
        assert d["weights"]==checkpoint(source/f"decisions-{d['effective']}.pt")["weights"]
    steps=sum(len(r["ppo"]["gradient_norms"]) for r in records)
    assert all(int(buf["step"])==steps for buf in cp["optimizer"]["state"].values())
    name_hash={}
    for f in sorted(source.glob("*.pt")):
        frozen_copy(f,dest/f.name)
        name_hash[f.name]=prior.digest(f)
    assert name_hash["best.pt"]==name_hash[f"decisions-{st['best_update']*count}.pt"]
    assert name_hash["latest.pt"]==name_hash[f"decisions-{n}.pt"]
    win_dir=source/"first-natural-A"
    if st["first_win"]:
        assert read(win_dir/"trajectory.json")["verified_replay"]
        (dest/win_dir.name).mkdir(exist_ok=True)
        for f in win_dir.iterdir():
            frozen_copy(f,dest/win_dir.name/f.name)
    for f in source.glob("restore-*.json"):
        frozen_copy(f,dest/f.name)
    save(dest/"development.json",dev)
    blob=b"\n".join(json.dumps(r,separators=(",",":"),allow_nan=False).encode() for r in records)+b"\n"
    (dest/"updates.jsonl.gz").write_bytes(gzip.compress(blob,mtime=0))
    (dest/"checkpoints.json").write_text(json.dumps(name_hash,indent=1),encoding="utf8")
    selected={t:sum(r["goal"][t] for r in records) for t in "ABC"}
    executed=sum(r["executed"] for r in records)
    eligible=sum(sum(r["admitted"].values()) for r in records)
    statuses={t:dict(sum((Counter(r["statuses"][t]) for r in records),Counter())) for t in "ABC"}
    acts={t:dict(sum((Counter(r["acts"][t]) for r in records),Counter())) for t in "ABC"}
    stats={}
    for field in ("kl","clip_fraction","entropy","mse","parity"):
        vals=[r["ppo"][field] for r in records]
        stats[field]=dict(min=min(vals),median=statistics.median(vals),max=max(vals),last=vals[-1])
    norms=[x for r in records for x in r["ppo"]["gradient_norms"]]
    stats["preclip_gradient_norm"]=dict(min=min(norms),median=statistics.median(norms),max=max(norms),last=norms[-1])
    wall=end["wall_s"]
    return dict(mode=cp["seal"]["mode"],selected=selected,total=n,updates=st["update"],adam_steps=steps,
        initial_weights=dev[0]["weights"],final_weights=cp["weights"],best_decisions=st["best_update"]*count,
        elapsed=wall,effective_per_s=n/wall,executed=executed,eligible=eligible,selected_rate=n/executed,
        terminal_rate=eligible/executed,prefix_replay_steps=sum(r["prefix_steps"] for r in records),
        status=statuses,acts=acts,first_win=st["first_win"],stop=end["reason"],ppo=stats,
        collect_s=sum(r["collect_s"] for r in records),training_checkpoint_s=sum(r["checkpoint_s"] for r in records),
        dev_s=sum(d["eval_s"] for d in dev),last_diagnostics=records[-1]["diagnostics"],
        curves=[dict(effective=d["effective"],wall_s=d["wall_s"],wins=d["wins"],reach=d["reach"],mean_floor=d["mean_floor"],
                     seen=d["boss_seen"],passed=d["boss_pass"],nonreal=d["nonreal"]) for d in dev])

def main():
    base=REPO.parent/"rep4a-build/arms"
    arms={k:arm(k,base/k) for k in "ABC"}
    a,b=[checkpoint(base/k/"decisions-0.pt") for k in "AB"]
    assert a["optimizer"]==b["optimizer"] and a["weights"]==b["weights"]
    assert all(torch.equal(v,b["model"][k]) for k,v in a["model"].items())
    assert all(a[k]==b[k] for k in ("choose","rng","bank"))
    assert all(torch.equal(a[k],b[k]) for k in ("cpu_rng","cuda_rng"))
    assert arms["A"]["curves"][0]["mean_floor"]==arms["B"]["curves"][0]["mean_floor"]
    assert read(RESULT/"A/development.json")[0]["episodes"]==read(RESULT/"B/development.json")[0]["episodes"]
    save(RESULT/"ledger.json",dict(arms=arms,b2_initial_model_adam_rng_and_panel_identical=True))
if __name__=="__main__":
    main()
