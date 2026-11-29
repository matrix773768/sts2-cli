import time
from common import *

def receipts():
    return [read(p) for p in E.glob("*-*-*-*-*.json") if p.name.startswith(("id-","both-","mechanism-"))]
def cost():
    stage={p.stem:read(p) for p in E.glob("*-time.json")}
    stages=sum(v["workers"]*v["wall"] for v in stage.values())
    fits=receipts()
    # Time spent preparing caches, calibration, postprocessing, serializing
    # checkpoints, engineering verification and I/O outside the timed solver.
    base=2*296+read(E/"rule-audit.json")["seconds"]+600
    extras=sum(read(E/key)["seconds"] for key in ("confirmation.gz","data-audit.json","spawn-check.json") if (E/key).exists())
    return (base+stages+sum(r["seconds"] for r in fits)+extras)/60,stage,fits
def gate():
    used,stages,fits=cost()
    def get(n,w):
        return [r for r in fits if (r["mode"],r["n"],r["width"],r["epochs"])==("both",n,w,8)]
    # First registered initialization decides whether to produce the extension.
    # The other initialization remains an independent optimization replication.
    d=next(v for v in get(25000,128) if v["seed"]==19)["curves"][-1][1]-next(v for v in get(100000,128) if v["seed"]==19)["curves"][-1][1]
    assert "confirm-time" in stages
    per_example={v["width"]:v["seconds"]/v["presentations"] for v in fits if v["pilot"]}
    extra=2*stages["first-time"]["workers"]*stages["first-time"]["wall"]
    # Charge unfinished main fits as well, using pilot presentation cost.
    planned=[(128,100000,8)]*6+[(w,25000,8) for w in [128,384,800] for _ in range(2)]+[(128,25000,32)]*2+[(384,100000,8)]*2
    for r in fits:
        if not r["pilot"]:planned.remove((r["width"],r["n"],r["epochs"]))
    planned.extend((w,300000,8) for w in [128,384] for _ in range(2))
    extra+=sum(wrlds*ep*per_example[w] for w,wrlds,ep in planned)
    projected=used+extra*1.40/60
    save(E/"extension-decision.json",dict(dev_gain=d,used_upper_min=used,projected_upper_min=projected,approved=d>=.01 and projected<180))
def ledger():
    used,stages,fits=cost()
    assert used<180
    start=(BUILD/"Cargo.toml").stat().st_ctime
    save(E/"ledger.json",dict(charged_worker_min=used,stage_wall_and_slots=stages,cold_build_wall_s=296,cold_build_slots=2,
        catalog_s=read(E/"rule-audit.json")["seconds"],fit_s=sum(r["seconds"] for r in fits),allowance_s=600,
        evaluation_s=read(E/"confirmation.gz")["seconds"],data_verification_s=read(E/"data-audit.json")["seconds"],
        spawn_verification_s=read(E/"spawn-check.json")["seconds"],wall_from_build_creation_s=time.time()-start,
        fit_threads=1,device="Intel Core i5-13500H CPU",gpu=False,torch_version=__import__("torch").__version__,
        cap_worker_min=180))
if __name__=="__main__":(gate if sys.argv[1]=="gate" else ledger)()
