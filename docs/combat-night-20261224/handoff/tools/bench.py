"""Summarize queue-drained BLOCKS.csv. One input per configuration, no file writes."""
import argparse, csv, json, math
from pathlib import Path

def read_blocks(path, mode, panel):
    rows={}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for r in csv.DictReader(stream):
            if r["mode"]!=mode or r["panel"]!=panel:
                continue
            key=(r["block"],r["reverse"])
            if key in rows: raise ValueError(f"Repeated block {key}")
            n=int(r["units"])
            wall,cpu=float(r["wall_s"]),float(r["cpu_s"])
            if n<=0 or not all(math.isfinite(v) and v>0 for v in (wall,cpu)):
                raise ValueError(f"Invalid measurement {key}")
            rows[key]=(n,wall,cpu,tuple(r[k] for k in ("counts","quotes","audit_units","audit_quotes")))
    if not rows: raise ValueError("No matching measurements")
    return rows

def summary(rows):
    n,w,c=(sum(r[k] for r in rows.values()) for k in range(3))
    return dict(units=n,wall_s=w,rate=n/w,cpu_ms=1000*c/n,cpu_per_wall=c/w,
                slowest_block=min(r[0]/r[1] for r in rows.values()))

def compare(a,b):
    if a.keys()!=b.keys() or any((a[k][0],a[k][3])!=(b[k][0],b[k][3]) for k in a):
        raise ValueError("Block identities, counts or audit load differ. Inspect before comparing.")
    return dict(speed=summary(b)["rate"]/summary(a)["rate"],
                block_speeds={f"{k[0]}/{k[1]}":a[k][1]/b[k][1] for k in a})

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("other",type=Path,nargs="?")
    p.add_argument("--mode",default="TRAIN")
    p.add_argument("--panel",default="checkF")
    args=p.parse_args()
    a=read_blocks(args.base,args.mode,args.panel)
    result={"base":summary(a)}
    if args.other:
        b=read_blocks(args.other,args.mode,args.panel)
        result.update(other=summary(b),comparison=compare(a,b))
    print(json.dumps(result,indent=2,allow_nan=False))
