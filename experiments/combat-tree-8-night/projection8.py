"""Plan freeze costs using only DEV timings, worst-case denominators, and the live clock."""
from night8 import *
def costs(name,dev=None):
    path=OUT/'study'/name
    cases=[]
    times=[]
    d=read(path/'study.json');assert d['access']=='DEV'
    for cell,j,i,u in d['targets']:
        file=path/cell/f'{j:04}.gz'
        if not file.exists():continue
        r=read(file)
        assert 'E'in r['arms']and 'D'in r['arms']
        vals={a:(v['whole']+v['proof_time'])/1e9 for a,v in r['arms'].items()}
        cases.append((cell,vals))
        times.append(file.stat().st_mtime)
    cpu=mean(sum(x.values())for _,x in cases)
    interval=(max(times)-min(times))/(len(times)-1)
    # Includes overhead for physical restoration and durable issue records.
    overhead=max(.075,interval-cpu)+.08
    sums=Counter()
    print('projected',len(cases),round(cpu,3),round(interval,3),round(overhead,3))
    for cell in sorted(set(c for c,_ in cases)):
        sample=[d for c,d in cases if c==cell]
        n=384 if cell in ('1Boss','1Elite')else 256
        print(cell,len(sample),[(k,round(mean(r[k]for r in sample),3))for k in ('T','E','R','U','P','D')])
        for k in ('T','E','R','U','P','D'):
            if k=='U'and cell not in ('1Normal','1Weak'):continue
            sums[k]+=mean(r[k]for r in sample)*n
        sums['overhead']+=n*overhead
    print({k:round(v)for k,v in sums.items()})
    print('fixed',round(sum(sums.values())-sums['D']),round(sum(sums.values())))
    if dev:
        base=OUT/'mixedDev'/dev
        runs=[]
        w=read(base/'spec.json')
        for a in 'TK':
            rows=[read(f)for f in (base/a).glob('*.gz')]
            if not rows:continue
            print(a,len(rows),Counter(t['status']for t in rows),round(mean((t['wall']+t['proof_ns'])/1e9 for t in rows),3))
            runs.append(mean((t['wall']+t['proof_ns'])/1e9 for t in rows))
        if len(runs)==2:
            print('T+K',round(sum(runs)*128),'P2 128 one arm projected separately')
    print(now(),remain(),guard())
if __name__=='__main__':costs(*sys.argv[1:])
