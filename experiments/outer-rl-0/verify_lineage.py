"""Verify policy ancestry, experience fingerprints and seed isolation from actual receipts."""
from hashlib import sha256
import torch
from rl_backend import HERE, JOB, open_pin, pin, read, save


def main():
    freeze=read(JOB/"production-freeze.json")
    choice=read(JOB/"selected.json")
    gen=choice["generation"]
    history=set()
    links={}
    for generation in range(1,gen+1):
        domain=set(range(freeze["rounds"][generation-1],freeze["rounds"][generation-1]+1024))
        assert len(history&domain)==0
        history|=domain
        updates=[]
        for a in ("P","G"):
            name=f"{a}{generation}"
            check=read(JOB/"checkpoints"/(name+".json"))
            expected=pin(JOB/"init.pt") if generation==1 else links[f"{a}{generation-1}"]["checkpoint"]
            assert check["parent"]==expected and check["generation"]==generation and check["arm"]==a
            folder=JOB/"panels"/check["block"]
            plan=read(folder/"plan.json")
            assert plan["spec"]["checkpoint"]==expected and plan["spec"]["mode"]=="sample"
            assert len(plan["seeds"])==1024 and set(plan["seeds"])==domain
            digest=sha256()
            for seed in plan["seeds"]:
                receipt=read(folder/f"{seed}.receipt.json")
                assert receipt["seed"]==seed and receipt["spec"]==plan["spec"] and receipt["full"]
                digest.update(bytes.fromhex(receipt["file"]["sha256"]))
            assert digest.hexdigest()==check["experience"]
            saved=torch.load(open_pin(check["checkpoint"]),weights_only=False,map_location="cpu")
            assert saved["parent"]==expected and saved["experience"]==digest.hexdigest() and saved["generation"]==generation
            assert saved["arm"]==a and saved["rng"].numel()>0
            steps={int(v["step"]) for v in saved["optimizer"]["state"].values()}
            assert len(saved["optimizer"]["state"])==len(saved["model"]) and steps=={generation*check["updates"]}
            links[name]=dict(checkpoint=check["checkpoint"],parent=expected,experience=check["experience"],
                             seeds=[min(domain),max(domain)],updates=check["updates"],optimizer_step=steps.pop(),
                             decisions=check["decisions"])
            updates.append(check["updates"])
        assert updates==[freeze["updates_per_generation"]]*2
    assert links["P1"]["experience"]==links["G1"]["experience"]
    for i in range(2,gen+1):
        assert links[f"P{i}"]["experience"]!=links[f"G{i}"]["experience"]
    seen=set(history)
    initial=pin(JOB/"init.pt")
    partitions={"train":len(history)}
    for prefix,first,count in (("dev",freeze["dev_seed"],freeze["dev"]),("confirm",freeze["confirm_seed"],freeze["confirmation"]),
            ("sample",freeze["sampled_seed"],freeze["sampled_confirmation"]),("extra",4196060000,256)):
        plans=list((JOB/"panels").glob(prefix+"-*/plan.json"))
        if not plans:
            assert prefix=="extra"
            continue
        domain=set(range(first,first+count))
        assert not seen&domain
        seen|=domain
        for path in plans:
            p=read(path)
            assert len(p["seeds"])==count and set(p["seeds"])==domain
            arm=path.parent.name.split("-")[1]
            if prefix=="dev" and arm!="legacy":
                assert p["spec"]["checkpoint"]==links[arm]["checkpoint"] and p["spec"]["mode"]=="greedy"
            elif prefix in ("confirm","sample") and arm in ("P","G"):
                assert p["spec"]["checkpoint"]==links[f"{arm}{gen}"]["checkpoint"]==choice["checkpoints"][arm]
                assert p["spec"]["mode"]==("sample" if prefix=="sample" else "greedy")
            elif arm=="legacy":
                assert p["spec"]["mode"]=="legacy" and p["spec"]["checkpoint"]==initial
            elif prefix=="sample" and arm=="init":
                assert p["spec"]["mode"]=="sample" and p["spec"]["checkpoint"]==initial
            elif prefix=="extra" and arm=="route":
                assert p["spec"]["mode"]=="route-residual" and p["spec"]["checkpoint"]==choice["checkpoints"]["P"]
            else:
                raise ValueError(f"Unexpected panel {path.parent.name}")
        partitions[prefix]=count
    eng=set()
    for name in ("pilot","engineering-sample","parity-legacy","parity-off","updated-live","changed-pilot"):
        eng.update(read(JOB/"panels"/name/"plan.json")["seeds"])
    assert not seen&eng
    save(HERE/"lineage.json",dict(unique_seed_counts=partitions|{"engineering":len(eng)},links=links,
        selection=choice,disjoint_train_dev_confirmation=True,shared_first_generation=True))


if __name__=="__main__":
    main()
