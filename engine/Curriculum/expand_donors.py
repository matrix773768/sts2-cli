"""Produce additional full FW5-A runs in a dedicated, bounded training partition."""
import argparse
import gzip
import json
from donors import generate, SOURCE, ENGINE, digest, REPO

FIRST = 94100000
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--worlds",type=int,default=8192)
    args=parser.parse_args()
    if not 1<=args.worlds<=8192:
        parser.error("world count outside 1..8192")
    work=REPO.parent/"rep4a1-build"
    work.mkdir(exist_ok=True)
    roots=generate(FIRST,args.worlds,work/"donors",8,64)
    payload=dict(first=FIRST,worlds=args.worlds,donor=digest(SOURCE),engine=digest(ENGINE),roots=roots)
    (work/"candidates.gz").write_bytes(gzip.compress(json.dumps(payload,separators=(",",":")).encode(),mtime=0))
    print(args.worlds,len(roots),flush=True)
