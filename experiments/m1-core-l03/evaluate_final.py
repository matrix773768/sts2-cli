"""Evaluate the corrected deployment with the frozen runners and disjoint seeds."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
import campaign
sys.path.insert(0,str(Path(__file__).resolve().parent))
from deployment import Deployment
from campaign import run, E
from natural_panel import battle
from actors import sha
import panel

out=E/"final"
out.mkdir(exist_ok=True)
def write_run(exe,actor,arm,stage,seeds):
    with gzip.open(out/f"{stage}-{arm}.jsonl.gz","xt") as f:
        for seed in seeds:
            row=run(exe,actor,arm,seed)
            f.write(json.dumps(row,separators=(",",":"),allow_nan=False)+"\n");f.flush()
            print(stage,arm,seed,row["status"],round(row["wall"],2),flush=True)
def main():
    exe=Path(sys.argv[1]).resolve();stage=sys.argv[2]
    receipt=out/"freeze.json"
    if stage=="freeze":
        with receipt.open("x") as f:
            json.dump(dict(policy="v2-rust-l03.3",parent=json.loads((E/"freeze.json").read_bytes()),
                           sources={p.name:sha(p) for p in (E.parent/"deployment.py",Path(__file__),E.parent/"natural_panel.py",E/"cards-rust.json")},
                           engine=sha(exe),panels={n:sha(exe.with_name(n+".exe")) for n in ("panel03","roots03")},
                           confirm=list(range(952000,952064)),k=8),f,indent=1)
        return
    import actors
    actors.W=actors.CORE/"logs/core-l03"/stage
    actor=Deployment(json.loads(campaign.subprocess.check_output([exe,"ids"])),8)
    if stage=="dev":
        write_run(exe,actor,"v2",stage,range(941000,941032))
    elif stage=="confirm":
        f=json.loads(receipt.read_bytes())
        assert sha(exe)==f["engine"]
        assert all(sha(E.parent/k)==v for k,v in f["parent"]["sources"].items())
        assert all(sha((E if k=="cards-rust.json" else E.parent)/k)==v for k,v in f["sources"].items())
        for arm in ("g2","v2"):write_run(exe,actor,arm,stage,f["confirm"])
    elif stage=="natural":
        donors={r["seed"]:r for r in map(json.loads,gzip.open(E/"dev-g2.jsonl.gz"))}
        roots=list(map(json.loads,gzip.open(E/"natural-g2.gz")))
        for k in (8,32):
            actor.k=k
            with gzip.open(out/f"natural-k{k}.gz","xt") as f:
                for g in (roots if k==8 else roots[:16]):
                    r=battle(exe.with_name("roots03.exe"),actor,"v2",donors[g["seed"]],g["root"])
                    f.write(json.dumps(r,separators=(",",":"))+"\n")
    elif stage=="synthetic":
        panel.E=out;panel.Planner=Deployment
        sys.argv=[sys.argv[0],str(exe.with_name("panel03.exe")),"v2"]
        panel.main()
if __name__=="__main__":main()

