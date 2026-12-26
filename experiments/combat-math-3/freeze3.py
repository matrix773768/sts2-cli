from pilot3 import *
def ids(s):
    keys=[s]+[2048*s+i for i in ORDER]+[2048*s+128+i for i in ORDER]
    return [j for k in keys for j in init2.alias(k)]
def reserve3():
    avoid=init2.reserve();n=len(avoid)
    prior=read(Z2/'spaces.gz')
    assert hashfile(Z2/'spaces.gz')==opening2()['domains_and_exclusions']['lists']
    for values in prior.values():
        for s in values:avoid.update(ids(s))
    extras=len(avoid)-n
    assert extras==27*sum(map(len,prior.values()))
    seeds=[];reject=[]
    for s in sorted(range(950000,1000000),key=lambda k:sha(f'cm3/fresh/{k}'.encode())):
        v=ids(s)
        if len(set(v))!=27 or not avoid.isdisjoint(v):reject.append(s);continue
        avoid.update(v);seeds.append([s,v])
        if len(seeds)==16:break
    assert len(seeds)==16
    return dict(rule='cm3/fresh/decimal SHA ascending. M2 reserve + every M2 alias, all four encodings x explicit & R plus master, native normalized and low32.',old=n,extra=extras,seeds=seeds,reject=reject)
def plan3(seeds):
    rows=[]
    for j,((s,_),i)in enumerate(zip(seeds,[7,0,7,4,7,19,7,0,7,4,7,19,7,0,7,4],strict=True)):
        for k,arms in [('R',['G6','Cplus','X']),('RB',['Cplus','X'])]:
            a=j%len(arms)
            for arm in arms[a:]+arms[:a]:
                rows.append(dict(master=str(s),enc=str(i),deck=k,arm=arm))
    return rows
def preflight():
    assert git('rev-parse','HEAD')==BASE3
    for k,h in read(Z3/'open.json')['files'].items():assert hashfile(W/k)==h,k
    assert not (DL/'lock.json').exists()
    return unlock()
def freeze():
    lk=preflight()
    assert not (Z3/'freeze.json').exists()
    candidates=reserve3();rows=plan3(candidates['seeds'])
    data=table('plan.csv',rows);assert table(D3/'PLAN.csv',rows)==data
    refs=[p for d in ('qa','bench','proof','effects','pilot','main','secondary')for p in (Z3/d).glob('*.gz')]
    assert len(list((Z3/'qa').glob('*.gz')))==11 and len(list((Z3/'pilot').glob('*.gz')))==6
    refs.extend([Z3/'budget.gz',Z3/'open.json',*(Z3/'build/x2').glob('*')])
    z=dict(at=now(),base=BASE3,exclusions=put3('reserve.gz',candidates),plan=data,X=CFG,
        aliases=candidates,source=src3(),inputs={p.relative_to(Z3).as_posix():hashfile(p)for p in refs},
        G6={str(i):battles.recipe('G6',i,4)for i in ORDER},Cplus=lk['cpu_calibration_and_depth_schedule'],
        tags=lk['winner_from_dev']['tags'],evidence='native g3 full + cold reader, hp delta before heal. Process CPU with adapter and W projection. No replacement. No extension.',
        budget='16 masters x 5. Single worker rotating by master. Cap visits per layer. Abort batch if cumulative matched CPU >=10x after four pairs. No time-based truncation of support.',
        telemetry=gate())
    print(n:=put3('freeze.json',z),len(rows),candidates['old'],candidates['extra'],now())
    assert put3(D3/'LOCK.json',z)==n
def unlock3():
    preflight()
    assert hashfile(D3/'LOCK.json')==hashfile(Z3/'freeze.json')
    z=read(Z3/'freeze.json')
    for k,h in z['source'].items():assert hashfile(H3/k)==h,k
    for k,h in z['inputs'].items():assert hashfile(Z3/k)==h,k
    assert hashfile(Z3/'reserve.gz')==z['exclusions']and hashfile(Z3/'plan.csv')==z['plan']==hashfile(D3/'PLAN.csv')
    return z
if __name__=='__main__':freeze()
