from ctx3 import *
def selection():
    f=[r for r in csv.DictReader((D2/'FORKS.csv').open())if r['enc']=='7'and r['id'].endswith('-1')and r['scope']=='war'and r['base']=='plus'and r['other']=='g6']
    assert len(f)==120
    pool=sorted([int(v['id'][:-2])for v in f],key=lambda s:sha(f'root3/{s}'.encode()))
    picks=[955071,967891,954421,pool[0]]
    for s in [959483,951744,986921,976563,979904,961954,994961,978036,*pool]:
        if s not in picks:picks.append(s)
        if len(picks)==16:break
    assert len(set(picks))==16 and set(picks)<=set(pool)
    return picks
def opening():
    assert git('rev-parse','HEAD')==BASE3 and git('branch','--show-current')=='research/m1-rep-9d2a'
    lock=unlock()
    deps=read(M/'dependencies.json')
    assert hashfile(J/'build/g3/lab.exe')==deps['native_and_math']['g3']
    assert not (DL/'lock.json').exists()
    assert hashfile(Z2/'battle.json')==lock['battle_plan_sha256']
    paths=[Z2/k for k in ('open.json','freeze.json','spaces.gz','battle.json','war/main/done.json','closed.json')]+[M/'build/q1/roll.exe',J/'build/g3/lab.exe',dp.K/'build/k8/dp.exe',M/'dependencies.json',L/'panel-access-1/holds-v2.txt']
    for k,h in read(Z2/'exclude.json').items():assert hashfile(W/k)==h
    assert hashfile(paths[-3])==read(dp.K/'build/k8/meta.json')['binary']
    z=dict(start='2026-12-26T14:35:17+08:00',at=now(),base=BASE3,status=git('status','-sb'),resource=gate(),
        kit=source(KIT3),history=math3.history(D2),files={str(p.relative_to(W)):hashfile(p)for p in paths},
        sources=src3(),q1=sha(q1().encode()),roots=selection(),development=domain('dev')[:100],
        protocol='4 then 12 more. Loss cases, counterexample, late and root3 SHA order. M2 DEV only native probes. R vs G6,Cplus and RB vs Cplus if passed. New reserved aliases, no panel.')
    print(z['roots'],put3('open.json',z))
if __name__=='__main__':opening()
