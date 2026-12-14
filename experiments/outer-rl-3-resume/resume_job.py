"""Second window. Install the new writable root before loading any workers."""
from pathlib import Path
import sys,os,shutil
HERE=Path(__file__).resolve().parent
FIRST=HERE.with_name("outer-rl-3")
sys.path.insert(0,str(FIRST))
import night
from night import ASSET,ONE,TWO,OLD,HISTORY,infra,base,verify_backend,exclusive,read,save,open_pin,pin,sha256,datetime,POLICY,BACKEND
EARLY=night.JOB
JOB=night.JOB=base.JOB=infra.JOB=ASSET/"experiment-logs/outer-rl-3/20261214-1657"
START=night.START=base.START=infra.START=datetime.fromisoformat("2026-12-14T16:57:18+08:00")
END=night.END=base.END=infra.END=datetime.fromisoformat("2026-12-15T00:57:00+08:00")
infra.HERE=HERE
BASE="5e4e85341438b0a4a7427e7fe2268c94e037813a"
from night import active,now,left
import cohort as stock
assert Path(stock.__file__).parent==ONE

def fixed(path,data):
    if not path.exists():
        save(path,data)
    assert read(path)==data

def import_valid():
    from concurrent.futures import ThreadPoolExecutor
    old=EARLY/"panels/check-legacy"
    dst=JOB/"panels/check-legacy"
    plan=read(old/"plan.json")
    resume=read(FIRST/"recovery.json")
    part=resume["partial"]
    assert len(plan["seeds"])==1024 and plan["seeds"]==list(range(3170100000,3170101024))
    retained=sorted(set(plan["seeds"])-set(part["missing"]))
    assert len(retained)==529 and len(part["missing"])==495
    assert (set(retained)|set(part["missing"]))==set(plan["seeds"])
    def transfer(seed):
        receipt=f"{seed}.receipt.json"
        r=read(old/receipt)
        assert r["seed"]==seed and r["spec"]==plan["spec"] and r["full"]==r["effective"]==1
        src=open_pin(r["file"])
        assert src==old/f"{seed}.json.gz"
        target=dst/src.name
        if not target.exists():
            shutil.copyfile(src,target)
        ref=pin(target)
        assert ref["sha256"]==r["file"]["sha256"]
        fixed(dst/receipt,dict(r,file=ref))
        return ref["sha256"]
    import orjson
    dst.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(4) as pool:
        hashes=list(pool.map(transfer,retained))
    assert sha256(orjson.dumps(hashes)).hexdigest()==part["sha256"]
    fixed(JOB/"restore.json",dict(retained=retained,rerun=part["missing"],sha256=part["sha256"]))
    for label in ["M3","B3","raw"]:
        model=read(EARLY/f"models/{label}.json")
        if label!="B3":
            assert model["checkpoint"]==resume["checkpoints"]["M3"]["checkpoint"]
        open_pin(model["checkpoint"])
        fixed(JOB/f"models/{label}.json",model)
    for label,alpha in [("a01",.01),("a03",.03),("a10",.10)]:
        fixed(JOB/f"models/{label}.json",dict(read(JOB/"models/M3.json"),alpha=alpha))
    print("verified",len(retained),"rerun",len(part["missing"]),flush=True)

def launch():
    active()
    verify_backend()
    from monitoring import SystemMonitor
    m=SystemMonitor()
    try:
        sample=m.sample()
        assert sample["power"]["ac"]==1
    finally:
        m.close()
    if not (JOB/"start.json").exists():
        JOB.mkdir(exist_ok=True,parents=True)
        save(JOB/"start.json",dict(base=BASE,begin=START.isoformat(),end=END.isoformat(),
            when=now().isoformat(),official=sha256(POLICY.read_bytes()).hexdigest(),
            backend=BACKEND,power=sample["power"],free=sample["free_bytes"]))
    assert read(JOB/"start.json")["base"]==BASE
    print(sample["power"],sample["free_bytes"],left(),flush=True)
    import_valid()

CHECKS=[("legacy","legacy",None),("bare","greedy","raw"),("masked","greedy","M3"),
    ("control","sample","B3"),("sample","sample","M3"),
    ("a03","greedy","a03"),("a10","greedy","a10"),("a01","greedy","a01")]

def run():
    active()
    JOB.mkdir(parents=True,exist_ok=True)
    with exclusive("sequence"):
        launch()
        for name,mode,model in CHECKS:
            active()
            if left()<13000:
                break
            stock.supervise("check-"+name,3170100000,1024,mode,model)

if __name__=="__main__":
    if "watch" in sys.argv:
        from telemetry import main
        with exclusive("telemetry"):
            main()
    elif "init" in sys.argv:
        launch()
    else:
        run()
