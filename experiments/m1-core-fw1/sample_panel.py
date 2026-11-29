"""Fresh independent sampled runs of one frozen milestone, with deterministic win replay."""
import json
import time
from pathlib import Path
import torch
from train import WORLD,Runner,Policy,job,digest,save_gz,summary

def main():
    build=WORLD/'fw1-build'
    root=build/'sample-panel'
    root.mkdir(exist_ok=True)
    runner=Runner(build/'target/release/fw1.exe',root,2)
    cp=torch.load(build/'trajectory/decisions-300000.pt',weights_only=False)
    model=Policy()
    model.load_state_dict(cp['model'])
    model.export(runner.weights)
    start=time.monotonic()
    for b in range(192):
        first=65_000_000+64*b
        path=root/f'block-{b:03}.gz'
        if path.exists():
            import gzip
            with gzip.open(path) as f:rows=json.load(f)
        else:
            rows,_=runner.collect([job(first+i,first+i+120_000_000,mode='stochastic') for i in range(64)])
            save_gz(path,rows)
        for row in rows:
            if row['status']!='Victory':continue
            r,_=runner.collect([dict(row['job'],mode='trace-sample')])
            assert all(r[0][k]==row[k] for k in ('actions','seed','end','status','roots'))
            save_gz(root/'first-sampled.gz',dict(replay=r[0],weights=digest(runner.weights)))
            fresh,_=runner.collect([job(66_000_000+i,i,mode='stochastic') for i in range(512)])
            save_gz(root/'confirmation.gz',fresh)
            (root/'confirmation.json').write_text(json.dumps(dict(seed=row['seed'],model=digest(runner.weights),elapsed_s=time.monotonic()-start,worker_s=runner.worker_s,**summary(fresh))))
            return

if __name__=='__main__':main()
