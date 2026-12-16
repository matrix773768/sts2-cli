"""Read-only expansion of one storage catalog ID. Does not execute, restore or modify the paths."""
import argparse,hashlib,json,gzip,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ASSET=HERE.parents[2]/"sts2-assets"
R=ASSET/"experiment-logs/outer-replay-5/night/storage"


def lookup(code,limit):
    if sys.stdout.encoding:
        sys.stdout.reconfigure(encoding="utf-8")
    index=json.loads((HERE/"results/storage/review.json").read_bytes())
    with gzip.open(R/"catalog.json.gz","rb") as f:
        m=json.load(f)
    assert m["detail"]==index["detail"] and Path(m["root"])==ASSET.parent
    p=R/"final.jsonl.gz"
    assert ASSET/m["detail"]["path"]==p
    h=hashlib.sha256()
    with p.open("rb") as f:
        while b:=f.read(1024**2):
            h.update(b)
    assert h.hexdigest()==m["detail"]["sha256"]
    n=size=0
    with gzip.open(p,"rb") as f:
        for line in f:
            obj=json.loads(line)
            if obj[0]!=code:
                continue
            item=dict(zip(m["fields"],obj,strict=True))
            n+=1
            size+=item["allocated"]
            if not limit or n<=limit:
                item["path"]=str(ASSET.parent/item["path"])
                if item["copy"]:
                    item["copy"][1]=str(ASSET.parent/item["copy"][1])
                print(json.dumps(item,ensure_ascii=False))
    if n==0:
        raise SystemExit("No such group")
    print(json.dumps(dict(id=code,files=n,physical=size,shown=min(limit or n,n))),file=sys.stderr)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("code")
    parser.add_argument("--limit",type=int,default=5,help="0 prints the full group")
    x=parser.parse_args()
    if x.limit<0:
        parser.error("negative limit")
    lookup(x.code,x.limit)
