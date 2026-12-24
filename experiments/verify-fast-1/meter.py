"""Replay captured old requests outside throughput timing. No tapes from production are trusted."""
from common import *
import host
def measure(folder):
    root=folder/'b0/FROZEN'
    host.exe=base.resolve(read(T/'build'/host.VERSION/'meta.json')['binary'],A)
    host.pipes={}
    rows=[];n=0
    for task in read(root.parent/'issued.json')['all']:
        for j in range(task.get('battles',1)):
            p=root/'main'/str(task['seed'])/f'{j}-wire.gz'
            wires=read(p)
            n+=1
            for role,jobs,old in wires:
                host.tick()
                if role=='paired':
                    stream='quotes' if jobs[0].get('chance_first_c') else 'settle'
                    assert all(bool(z.get('chance_first_c'))==(stream=='quotes') for z in jobs)
                    result=host.proof('meter',jobs)
                    assert result==old,(p,role,'frozen twin')
                    fast=host.proof('paired',jobs)
                    assert fast==old,(p,role,'new cache')
                else:
                    stream=role
                    result=host.proof(role,jobs)
                    assert result==old,(p,role)
                rows.append(dict(seed=task['seed'],j=j,stream=stream,requests=len(jobs),hash=sig(result),cost=host.cost))
    total=defaultdict(Counter)
    for row in rows:total[row['stream']].update(row['cost'])
    info=dict(at=now(),name=folder.name,binary=fh(host.exe),rows=rows,n=n,matched=True,totals=dict(total))
    put(folder/'meter.gz',info)
    print(n,[(k,round(c['meter.prefix']),c['meter.create'],c['paired.prefix'],c['paired.create']) for k,c in total.items()])
if __name__=='__main__':
    for a in sys.argv[1:]:measure(T/a)
