"""Independent frozen greedy runs. Prespecified discovery blocks and disjoint confirmations."""
import argparse
import gzip
import json
import sys
import time
from pathlib import Path
import torch
from train import Runner,Policy,job,digest,save_gz,summary

def main():
    p=argparse.ArgumentParser()
    p.add_argument('build',type=Path)
    p.add_argument('trajectory',type=Path)
    args=p.parse_args()
    out=args.build/'discovery'
    out.mkdir(exist_ok=True)
    runner=Runner(args.build/'target/release/fw1.exe',out,2)
    start=time.monotonic()
    for ordinal,mark in enumerate([100000,300000,1000000,3000000]):
        checkpoint=args.trajectory/f'decisions-{mark}.pt'
        while not checkpoint.exists():
            if time.monotonic()-start>7200:return
            time.sleep(10)
        c=torch.load(checkpoint,weights_only=False)
        net=Policy()
        net.load_state_dict(c['model'])
        net.export(runner.weights)
        for b in range(32):
            path=out/f'block-{mark}-{b}.gz'
            first=60_000_000+ordinal*10000+b*64
            if path.exists():
                with gzip.open(path) as f:rows=json.load(f)
            else:
                rows,_=runner.collect([job(first+i,i,mode='greedy') for i in range(64)])
                save_gz(path,rows)
            for r in rows:
                if r['status']!='Victory':continue
                replay,_=runner.collect([dict(r['job'],mode='trace')])
                assert all(r[k]==replay[0][k] for k in ('status','actions','roots','end','seed'))
                save_gz(out/'first-greedy.gz',dict(weights=digest(runner.weights),mark=mark,replay=replay[0]))
                fresh,_=runner.collect([job(64_000_000+i,i,mode='greedy') for i in range(512)])
                save_gz(out/'confirmation.gz',fresh)
                (out/'confirmation.json').write_text(json.dumps(dict(mark=mark,hash=digest(runner.weights),seed=r['seed'],worker_s=runner.worker_s,elapsed=time.monotonic()-start,**summary(fresh))))
                print('Verified Rust greedy victory',mark,r['seed'],flush=True)
                return

if __name__=='__main__':main()
