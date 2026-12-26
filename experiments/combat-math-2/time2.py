"""Single-worker alternating timers. The two programs receive one identical public frame."""
from machine2 import *
def order2(plan,reverse):
    indices=list(range(len(plan)))
    if reverse:indices.reverse()
    for j in indices:
        for cell in ([3,2,1,0]if reverse else range(4)):
            yield j,cell,'cw'if (j+cell+int(reverse))%2 else 'wc'
def run(name):
    lock=unlock();cfg=lock['primary']
    reverse=name=='reverse'
    assert name in ('first','reverse')
    plan=read(Z2/'grid.json')
    assert hashfile(Z2/'grid.json')==lock['plan_sha256']
    sched=read(Z2/'order.json')[name]
    assert hashfile(Z2/'order.json')==lock['order_sha256']and sched==list(map(list,order2(plan,reverse)))
    root=Z2/name;size=lock['resources']['batch_limits']['primary'];reps=lock['paired_repeats']
    stamp=hashfile(Z2/'freeze.json')
    save(root/'start.json',dict(lock=stamp,order=name,repeats=reps,roots=len(sched),batch=size))
    started=time.monotonic();lab=Probe('g3');us={'w':Solver('w','wl'),'c':Solver(*lock['winner_from_dev']['tags'])}
    boot=time.monotonic()-started;paths=[]
    try:
        for cell in range(4):
            f,=lab(**req(domain('dev')[603],0,cell))
            for v in us.values():quote(v,f,2,cfg['limit'],cfg['cap'])
        warm=time.monotonic()-started-boot
        for j in range(0,len(sched),size):
            free=safe(5e9);p=root/f'{j:04}.gz';paths.append(p)
            if p.exists():
                prior=read(p);assert prior['lock']==stamp and prior['schedule']==sched[j:j+size]
                continue
            rows=[]
            for idx,cell,arms in sched[j:j+size]:
                c=plan[idx];inp=req(c['master'],c['enc'],cell);f,=lab(**inp)
                assert list(Game(f).hp)==c['hp']
                d=public_digest(f,2,cfg['limit'],cfg['cap'])
                v=dict(index=idx,cell=cell,order=arms,digest=d,runs=[])
                for repeat in range(reps):
                    for key in arms:
                        out=quote(us[key],f,2,cfg['limit'],cfg['cap'])
                        v['runs'].append(dict(arm=key,rep=repeat,**out))
                rows.append(v)
            save(p,dict(lock=stamp,rows=rows,schedule=sched[j:j+size],free=free,at=now()))
            if (j//size+1)%5==0:print(name,j+len(rows),round(time.monotonic()-started,1),flush=True)
    finally:
        lab.close()
        for u in us.values():u.close()
    manifest(name,[root/'start.json',*paths],wall=time.monotonic()-started,boot=boot,warm=warm)
    print('finished',name,time.monotonic()-started,now(),flush=True)
if __name__=='__main__':run(sys.argv[1])
