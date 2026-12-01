"""Preregistered smoke-only qualification. No production training entry is launched."""
import shutil
import subprocess
import sys
from deploy import *
from accept import verify
from algebra import check
def gate():
    check()
    base=WORK/"rep5-reference"
    setup("Latest",base)
    w=Workers(ROOT/"rep5-work/target/release/rep4a1.exe",EXP.parent,base,4)
    try:
        w.publish();old=evaluate(w,DEV,False,True,1.5)
    finally:w.close()
    save(OUT/"reference-96.json",old)
    evidence={}
    for arm in ("R0","R3","R1","R2"):
        dest=ENGINEERING/arm
        if dest.exists():raise FileExistsError(dest)
        def launch(n,seconds,expected,*extra):
            args=[sys.executable,"-B",HERE/"train.py",arm,"--out",dest,"--updates",str(n),"--wall-seconds",str(seconds),*extra]
            result=subprocess.run(args)
            if result.returncode!=expected:raise RuntimeError((args,result.returncode))
        launch(1,240,75,"--interrupt-after","1")
        shutil.copyfile(dest/"latest.pt",dest/"interrupt.pt")
        sha=file_hash(dest/"interrupt.pt")
        launch(2,3,0)
        assert file_hash(dest/"latest.pt")==sha
        launch(2,180,0)
        assert read(dest/"update-000002.json")["step"]==2
        for which in ("start","latest"):verify(arm,which)
        panel=read(dest/"dev-000000.json")
        keys=("seed","status","floor","act","boss","pass","steps","actions_hash","reward")
        assert all(all(a[k]==b[k] for k in keys) for a,b in zip(old,panel)) and len(panel)==96
        evidence[arm]=dict(paired_dev=96,interrupt_sha256=sha,commands=[read(p) for p in sorted(dest.glob("invocation*.json"))])
        save(OUT/"gate-progress.json",evidence)
    ref=read(OUT/"accept-R0-start.json")
    for arm in ("R1","R2","R3"):
        actual=read(OUT/f"accept-{arm}-start.json")
        assert ref["trajectories"]==actual["trajectories"]
    r2,r3=[torch.load(ENGINEERING/a/"start.pt",weights_only=False,map_location="cpu")["model"] for a in ("R2","R3")]
    assert all(torch.equal(v,r3[k]) for k,v in r2.items())
    save(OUT/"gate.json",dict(common_sha=SHA,arm=evidence,matched_R2_R3=True,formal_updates=0))
if __name__=="__main__":gate()
