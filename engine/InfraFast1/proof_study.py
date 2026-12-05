"""Isolate audit startup, then verify sustained whole-machine throughput at 16 lanes."""
import argparse
import gzip
import json
import os
import time
from datetime import datetime

from fast1_paths import ARMS, OUT, PANEL, RAW, save
from guard import cpu


def micro():
    from pipeline import p
    from proof_worker import ProofWorker
    roots = [json.loads(gzip.decompress((RAW/'experience'/'formal-A32-1-original-0-32'/'pass-1'/
             f'{s}.json.gz').read_bytes())) for s in PANEL[:12]]
    warm = ProofWorker(p)
    result = []
    try:
        for rep in range(2):
            for i,item in enumerate(roots):
                for mode in (['warm','fresh'] if (rep+i)%2 else ['fresh','warm']):
                    start=time.perf_counter()
                    c=cpu()
                    proof, = p.tape_audit.verify([item['world']],p.AUDIT,
                                simulator=warm.simulate if mode=='warm' else None)
                    result.append(dict(rep=rep,mode=mode,seed=item['job']['seed'],wall=time.perf_counter()-start,cpu=cpu()-c))
                    assert proof==item['proof']
    finally:
        warm.close()
    save(OUT/'proof-micro.json',result)


def sustained(arms,warm_passes):
    from measure import config
    end=datetime.fromisoformat(os.environ['FAST1_DEADLINE']).timestamp()
    for arm in arms:
        modes=['optimized','warm-proof','compact']
        if arm=='A32':
            modes.insert(0,'original')
        group=[(arm,m) for m in modes]
        for rep,(arm,mode) in [(r,item) for r in (0,1) for item in (group[::-1] if r else group)]:
            name=f'sustained-{arm}-{mode}-{rep}'
            dest=OUT/(name+'.json')
            if dest.exists():
                assert len(json.loads(dest.read_bytes())['batches'])==warm_passes+1
                continue
            if end-time.time()<330:
                print('Closeout reserve; remaining optional continuous configurations skipped',flush=True)
                return
            result=config(arm,mode,16,PANEL,warm_passes+1,experience=name)
            expected=json.loads((OUT/f'accept-{arm}-8-original-0-32.json').read_bytes())['batches'][0]['rows']
            compared=0
            for ix,batch in enumerate(result['batches']):
                for actual,ref in zip(batch['rows'],expected,strict=True):
                    assert actual['identity']=={k:v for k,v in ref['identity'].items() if k!='witness'}
                    file=f"{actual['seed']}.json.gz"
                    packet=RAW/'experience'/name/f'pass-{ix}'/file
                    original=RAW/'experience'/f'formal-{arm}-1-original-0-32'/'pass-1'/file
                    a,b=packet.read_bytes(),original.read_bytes()
                    if a!=b:
                        assert json.loads(gzip.decompress(a))==json.loads(gzip.decompress(b))
                    compared+=1
            result['compared_experiences']=compared
            save(dest,result)
            print(name,[round(len(PANEL)/b['wall'],2) for b in result['batches'][1:]],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('phase',choices=('micro','sustained'))
    parser.add_argument('--arms',nargs='+',choices=ARMS,default=['O96','O64','A32'])
    parser.add_argument('--warm-passes',type=int,choices=(1,2,3,4),default=4)
    args=parser.parse_args()
    if args.phase=='micro':
        micro()
    else:
        sustained(args.arms,args.warm_passes)
