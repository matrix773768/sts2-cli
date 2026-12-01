"""Check both production forks and account for all learner, replay and development work."""
from freeze import *
from common import save
from online_pool import fingerprint
import torch

def summarize():
    lock=read(HERE.with_name("m1-rep-4b")/"selection-lock.json")
    report={}
    for label,folder,ids in (("latest","latest-fork",[2440,2441,2442]),("best","best-fork",[1945])):
        base=OUT/folder
        start=RUN/(label+".pt")
        assert sha(start)==lock["models"][label]["sha256"]
        cp=load(start)
        end=load(base/"latest.pt")
        parent=read(base/"parent.json")
        assert parent["sha256"]==sha(start) and parent["scale"]==cp["seal"]
        assert end["seal"]!=cp["seal"]
        changed=[k for k in cp["seal"] if cp["seal"][k]!=end["seal"][k]]
        assert changed==["source"]
        source_changes=[k for k in cp["seal"]["source"] if cp["seal"]["source"][k]!=end["seal"]["source"][k]]
        assert set(source_changes)=={"capacity.py","curriculum_ppo.py"}
        assert cp["state"]["evals"]==end["state"]["evals"][:len(cp["state"]["evals"])]
        assert cp["bank"]==end["bank"]
        updates=[read(base/f"update-{i:06d}.json") for i in ids]
        assert end["state"]["update"]==ids[-1]
        steps=lambda c:sorted({int(v["step"]) for v in c["optimizer"]["state"].values()})
        assert steps(end)==[steps(cp)[0]+12*len(ids)]
        assert len(end["optimizer"]["state"])==len(cp["optimizer"]["state"])
        assert end["weights"]==sha(base/"capacity.bin")!=cp["weights"]
        report[label]=dict(start_checkpoint=sha(start),end_checkpoint=sha(base/"latest.pt"),
            seal=end["seal"],source_changes=source_changes,old_adam_steps=steps(cp),new_adam_steps=steps(end),
            old_weights=cp["weights"],new_weights=end["weights"],
            retained_evaluations=len(cp["state"]["evals"]),adam_tensors=len(cp["optimizer"]["state"]),
            endpoint=read(base/"endpoint.json"),parent=parent,
            identities={p.name:read(p) for p in base.glob("identity-*.json")},
            restores={p.name:read(p) for p in base.glob("restore-*.json")},
            updates=[{k:r[k] for k in ("update","effective","total","executed","admitted","prefix_steps","collect_s","update_s","ppo","goal","statuses")} for r in updates],
            evaluation_steps=sum(sum(e[6] for e in d["episodes"]) for d in end["state"]["evals"][len(cp["state"]["evals"]):]))
    ready=OUT/"ready-best"
    cp=load(ready/"latest.pt")
    old=load(RUN/"best.pt")
    assert not list(ready.glob("update-*.json"))
    for k in ("model","optimizer","cpu_rng","cuda_rng","bank","choose","rng","pool_rng"):
        assert fingerprint(cp[k])==fingerprint(old[k])
    assert {k:v for k,v in cp["state"].items() if k not in ("parent","elapsed")}=={k:v for k,v in old["state"].items() if k not in ("parent","elapsed")}
    assert cp["weights"]==sha(ready/"capacity.bin")==old["weights"]
    report["ready"]=dict(path="rep4b1-work/ready-best",checkpoint=sha(ready/"latest.pt"),weights=cp["weights"],
        identity=read(ready/"identity-1944.json"),updates=0)
    assert "checkpoint contract or root bank mismatch" in (OUT/"unmarked.log").read_text(encoding="utf-8-sig")
    assert not (OUT/"unmarked/latest.pt").exists()
    all_updates=report["latest"]["updates"]+report["best"]["updates"]
    report["engineering"]=dict(effective=sum(r["effective"] for r in all_updates),formal_effective=0,
        executed_training=sum(r["executed"] for r in all_updates),prefix_replays=sum(r["prefix_steps"] for r in all_updates),
        repeated_fault_collection=read(HERE/"selection.json")["executed"],
        endpoint_dev_steps=report["latest"]["evaluation_steps"]+report["best"]["evaluation_steps"],
        deployment_dev_steps=sum(e[6] for e in old["state"]["evals"][-1]["episodes"]))
    report["original_batch"]=read(OUT/"first-batch.json")
    assert report["original_batch"]["all_fields_equal"]
    save(HERE/"recovery.json",report)
if __name__=="__main__":summarize()
