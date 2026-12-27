"""Paired trajectories, with no future-dependent ordering or replacement."""
from bridge2 import *
from contextlib import ExitStack
from statistics import mean
MODES={'mu':'mu','once':'once','G':'G','old':'G','T':'T','Th':'T','E2':'E2','T4':'T4','G4':'G4','wide':'wide','T1':'T1','small':'G','raw':'G','simple':'G'}
MODES['other']='G'
def benchmark(name,lock):
    d=OUT/name
    guard()
    d.mkdir(exist_ok=True)
    save(d/'lock.json',lock)
    panel=get('dev.gz')['groups'][lock['stage']]
    by={r['rank']:r for r in panel}
    arms=lock['arms']
    assert all(pin(model(a))==h for a,h in lock['models'].items())
    w=lock['width']
    stats=defaultdict(list)
    with ExitStack() as stack:
        hosts={a:stack.enter_context(service(lock['build'],a)) for a in lock['models']}
        for h in hosts.values():
            send(h,'act',get('dev.gz')['groups']['S'][0],'G',w,24)
        for j,rank in enumerate(lock['ranks']):
            r=by[rank]
            if (d/f'{rank}.gz').exists():continue
            guard()
            data=[]
            save(d/f'{rank}.start',b'started\n')
            for i in range(lock['tails']):
                salt=number('trajectory',lock['stage'],r['key'],i)
                ix=(j+i)%len(arms)
                values={}
                for a in arms[ix:]+arms[:ix]:
                    p=hosts[lock['weights'][a]]
                    b=battle(p,r,MODES[a],w,lock['tickets'].get(a,24),salt,lock.get('check',False))
                    stats[a].append(b)
                    values[a]=b
                data.append(values)
            save(d/f'{rank}.gz',dict(rank=rank,key=r['key'],rolls=data))
            if j%8==0:print(name,j,rank,[(a,round(mean(v[a]['paid'] for v in data),1)) for a in arms],flush=True)
    for a,v in stats.items():
        print(a,len(v),sum(1-z['won'] for z in v),*[round(mean(z[k] for z in v)/d,3) for k,d in [('paid',1),('wall',1e6),('cpu',1e6)]])
def lock(stage,build,tag,arms,tails,ranks=None,**kw):
    rows=get('dev.gz')['groups'][stage]
    weights={a:a if a in ('old','small','raw','simple') else tag for a in arms}
    return dict(stage=stage,build=build,exe=pin(executable(build)),width=12,tails=tails,
        tickets=dict(Th=96),arms=arms,weights=weights,models={v:pin(model(v)) for v in sorted(set(weights.values()))},
        ranks=ranks or [r['rank'] for r in rows],**kw)
def pilot(name,build):
    spec=lock('S',build,'S','mu once G T Th old E2 T4 G4 T1'.split(),3,check=True)
    benchmark(name,spec)
    with service(build,'S') as p:
        for r in get('dev.gz')['groups']['S']:
            rank=r['rank']
            b=get(f'{name}/{rank}.gz')['rolls'][0]['G']
            states=trace(p,r,b)
            k=next((i for i,d in enumerate(b['steps']) if d[2]),0)
            obj=send(p,'price',r,*states[k],12,72,number('pilot',rank),999)
            save(f'{name}/{rank}-check.json',obj)
            print(rank,k,len(obj['Q']),b['steps'][k][2],[(a[0],round(mean(a[5:]),2)) for a in obj['Q'] if a[0] in (0,b['steps'][k][2])])
if __name__=='__main__':
    if sys.argv[1]=='pilot':pilot(*sys.argv[2:])
    else:
        plan=get('plan.json')
        for name in sys.argv[1:]:
            assert pin(executable(plan[name]['build']))==plan[name]['exe']
            benchmark(name,plan[name])
