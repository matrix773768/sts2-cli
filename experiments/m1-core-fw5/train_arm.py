"""Wall-clock arms, resumable at complete PPO update boundaries."""
from pilot import *
from credit import update

def train_arm(arm,seconds=1800):
    import msvcrt
    assert arm in ('A','B')
    out=HERE/arm
    out.mkdir(exist_ok=True)
    with (WORK/f'{arm}.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        run_locked(arm,out,seconds)
def run_locked(arm,out,seconds):
    local=out/'latest.pt'
    model,opt,cp=init(local if local.exists() else SOURCE)
    runner=Runner(ENGINE,WORK/arm,3)
    model.export(runner.weights)
    rng=random.Random()
    rng.setstate(cp['random'])
    torch.set_rng_state(cp['torch'])
    exe=digest(ENGINE)
    if local.exists():
        assert cp['exe']==exe
        st=cp['state']
    else:
        st=dict(update=0,total=0,elapsed=0.,attempts=0,avg=180.,best_rank=None,bad_evals=0,
                window={'valid':0,'actions':0},stop=None,parent=digest(SOURCE),arm=arm)
    def checkpoint():
        atomic_save(dict(model=model.state_dict(),optimizer=opt.state_dict(),state=st,
            random=rng.getstate(),torch=torch.get_rng_state(),exe=exe,contract='fw5-a10-v1'),local)
    def develop():
        rows,_=runner.collect(runjobs(84700000,96,'greedy'))
        met=summarize(rows)
        assess(st,rows,dict(status=met['status'],reach=[96,*met['reaches']],mean_floor=met['mean_floor']))
        return met
    if st['stop']:raise RuntimeError(st['stop'])
    base=st['elapsed'];start=time.monotonic()
    if not local.exists():
        met=develop()
        st['elapsed']=time.monotonic()-start
        write(out/'dev-initial.json',met)
        checkpoint()
        shutil.copyfile(local,out/'best.pt')
    while not st['stop'] and base+time.monotonic()-start<seconds and not (out/'STOP_AFTER_UPDATE').exists():
        count=10*max(1,min(8,round(4096/(10*st['avg']))))
        jobs=[]
        for i in range(count):
            n=st['attempts']+i
            task='A' if arm=='A' or n%10==0 else 'C'
            jobs.append(dict(job(86000000+n,rng.getrandbits(63),task),contract='repair'))
        rows,data=runner.collect(jobs,True)
        if not data or any(r['status'] in ('EnginePanic','Illegal','EmptyMenu') for r in rows):
            save_gz(out/'fault.gz',rows)
            (out/'STOP_AFTER_UPDATE').touch()
            raise RuntimeError('collector fault')
        metrics=update(model,opt,data,2.5) # legacy practice weight .4 * 2.5 = 1
        assert all(math.isfinite(x) for x in metrics.values())
        model.export(runner.weights)
        st['avg']=.7*st['avg']+.3*len(data)/count
        old=st['total']
        st['total']+=len(data)
        st['update']+=1
        st['attempts']+=count
        st['window']['actions']+=sum(len(r['actions']) for r in rows)
        st['window']['valid']+=len(data)
        met={t:summarize(part) for t in ('A','C') if (part:=[r for r in rows if r['task']==t])}
        milestone=old//700000!=st['total']//700000
        dev=develop() if st['update']%40==0 or milestone else None
        st['elapsed']=base+time.monotonic()-start
        record=dict(update=st['update'],total=st['total'],elapsed=st['elapsed'],tasks=met,ppo=metrics,dev=dev)
        save_gz(out/f"u{st['update']:05d}.gz",record)
        checkpoint()
        if milestone:shutil.copyfile(local,out/f"decisions-{st['total']}.pt")
        if st.get('best_update')==st['update']:shutil.copyfile(local,out/'best.pt')
        if st['update']%40==0:print(arm,st['update'],st['elapsed'],st['total'],st['stop'],flush=True)
    write(out/'endpoint.json',dict(**st,actual_wall=base+time.monotonic()-start))
    if st['stop']:raise RuntimeError(st['stop'])
if __name__=='__main__':train_arm(sys.argv[1])
