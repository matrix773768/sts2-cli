"""Run the predeclared paired-seed exploratory replication in resumable blocks."""
from number_cohort import *
import guide_fit as fw
import inverse_fit as bw
import torch
from flat import seed_all
def train(arm,seed):
    if arm in BASIC:return True
    backward=arm in BACK
    root=bw.where(arm,seed)if backward else fw.path(arm,seed)
    stage=conditions(arm)[0][0]
    if not (root/f'{stage}.json').exists():
        with job('cohort-fit-%s-%d'%(arm,seed)):
            if backward:bw.fit(arm,seed,reserve=8550)
            else:fw.fit(arm,seed,reserve=8550)
    return (root/f'{stage}.json').exists()
def tester(arm,seed,step):
    if arm in BASIC:
        return (bw.Peel(arm)if arm in BACK else fw.Guide(arm)).cuda().eval()
    if arm in BACK:return bw.load(arm,seed,step)
    return fw.restore(arm,seed,step)
def test(data,arm,seed):
    seed_all(770158+seed)
    output=OUT/f'{arm}-{seed}'
    start=time.perf_counter()
    cases,p,x,y=data
    report=[];last=-1
    for step,width,n in conditions(arm):
        file=output/f'{step}-{width}-{n}.npz'
        note=file.with_suffix('.json')
        if note.exists():
            z=js(note);assert fh(file)==z['sha']
            report.append(z)
            continue
        if last!=step:
            model=tester(arm,seed,step)
            last=step
        torch.cuda.reset_peak_memory_stats();torch.cuda.synchronize()
        start_at=time.perf_counter()
        # Only support arrays passed, all outcomes are scored after final action commitment.
        obs=np.ascontiguousarray(x[:,:,:n]);labels=np.ascontiguousarray(y[:,:n])
        if arm in BACK:
            path,hits,valid,score=bw.peel_batch(model,obs,labels,width)
            active=valid.sum(1);fitted=hits.sum(1)>0
            slots=600+1920*width
        else:
            path,fit_at,score=fw.score_batch(model,obs,labels,width)
            active=np.full(len(x),112+208*width)
            fitted=fit_at>0
            slots=112*(1+4*width)
        elapsed=time.perf_counter()-start_at
        z=assess(data,arm,path,fitted,n)
        if file.exists():
            v=get_np(file)
            assert all(np.array_equal(u,v[k])for k,u in z.items())
        else:save_np(file,**z,eligible=active)
        v=dict(arm=arm,seed=seed,step=step,width=width,n=n,sha=fh(file),rows=len(x),slots=slots,eligible=int(active.sum()),inference=elapsed,safety=safety(),gpu=torch.cuda.max_memory_allocated())
        put(note,v)
        report.append(v)
        if (X/'PAUSE').exists()or left()<8250:return
    put(output/'done.json',report)
    print(now(),'replicated',arm,seed,len(report),round(time.perf_counter()-start,2),flush=True)
def run(argv):
    assert not Path('freeze.json').exists()
    arms=argv[0].split(',')
    assert all(s in ARMS for s in arms)
    seeds=[int(v)for v in argv[1:]]
    assert all(s in IDS for s in seeds)
    data=check_lock()
    trials=[(a,0) for a in arms if a in BASIC]+[(a,s)for s in seeds for a in arms if a not in BASIC]
    for arm,s in trials:
        if (X/'PAUSE').exists()or left()<9200 or Path('freeze.json').exists():break
        if (OUT/f'{arm}-{s}/done.json').exists():continue
        if not train(arm,s):return
        with job(f'cohort-eval-{arm}-{s}'):test(data,arm,s)
if __name__=='__main__':run(sys.argv[1:])
