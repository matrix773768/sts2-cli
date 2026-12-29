"""Public mechanism pilots. Never load old or new evaluation results."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tree11 import *
from multiprocessing import get_context
from concurrent.futures import ProcessPoolExecutor
def part(label,tasks):
    stats=Counter()
    with closing(Tree())as lab:
        for cell,j,pair in tasks:
            path=f'dev/{label}/{cell}-{j}.gz'
            if (OUT/path).exists():continue
            guard()
            req,_=oldmath.sample('dev',*pair)
            result=lab.play(req)
            save(path,orjson.dumps(result))
            if result['bars']:stats['blocked']+=1
            elif result.get('failed'):
                info('gap',cell,j,result['foe'],result['failed'],len(result['math']['tape']))
                stats['gap']+=1
            else:stats['complete']+=1
    return stats
def study(label,n,workers):
    verify()
    dev=api.cohort('dev',192)
    assert label.isidentifier()
    if n==-1:
        cases=[(cell,j)for cell in CELLS[:4]for j in range(len(dev[cell]))if
               get(f'dev/base/{cell}-{j}.gz').get('failed')]
    elif n==0:
        cases=[('1Elite',j) for j in (39,44,109)]+[('1Weak',0),('1Normal',0),('2Boss',0)]
        cases.extend(('1Boss',j)for j in range(12))
    else:
        cases=[(cell,j) for j in range(n)for cell in CELLS[:4]if j<len(dev[cell])]
    tasks=[(cell,j,dev[cell][j])for cell,j in cases]
    with ProcessPoolExecutor(max_workers=workers,mp_context=get_context('spawn'))as pool:
        records=[pool.submit(part,label,tasks[j::workers]) for j in range(workers)]
        info(label,len(tasks),sum((v.result() for v in records),Counter()))
if __name__=='__main__':study(sys.argv[1],*map(int,sys.argv[2:]))
