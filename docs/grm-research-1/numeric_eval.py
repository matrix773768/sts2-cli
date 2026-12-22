"""Controlled exploratory transfer probes for learning from numeric examples."""
from guide_fit import *
from numeric_search import *
from collections import Counter
def sample_data(name):
    preset={
      'quick':(83425,4,10,(4,8,16,32),(1,4,16)),
      'screen':(816424,10,20,(1,4,8,16,32,64),(1,4,16)),
      'depth':(816425,12,32,(4,8,16,32),(4,)),
      'transfer':(816426,8,20,(4,8,16,32),(4,)),
      'match':(816427,10,18,(4,16),(1,4,16,64))}
    seed,per,families,ns,widths=preset[name]
    return evaluation(seed,per,families,wide=name=='transfer'),ns,widths
def get(kind,seed,step,dev):
    if kind in ('random','match','correlation'):
        return Guide(kind).eval().to(dev)
    return restore(kind,seed,step,dev)
def run(kind,seed,step,dev,name):
    seed_all(seed+1717)
    model=get(kind,seed,step,dev)
    if dev=='cuda':torch.cuda.reset_peak_memory_stats()
    data,ns,widths=sample_data(name)
    c,pos,x,y=data
    tag=f'{name}-{kind}-{seed}-{step}'
    root=D/'numeric'/tag
    put(root/'info.json',dict(kind=kind,seed=seed,step=step,name=name,n=len(c),device=dev,code=fh('numeric_eval.py'),cases=c,indices=pos,x=sha(x.tobytes()),y=sha(y.tobytes())))
    since=time.perf_counter();items=[]
    for width in widths:
        for n in ns:
            torch.manual_seed(seed+1717+n*100+width)
            t=time.perf_counter();dest=root/f'{width}-{n}.npz'
            if dest.exists() and dest.with_suffix('.json').exists():
                saved=js(dest.with_suffix('.json'))
                assert fh(dest)==saved['sha']
                items.extend(saved['rows'])
                continue
            predicted,hit,q=score_batch(model,x[:,:,:n],y[:,:n],width,5,dev)
            ok,count,mae=stats(data,predicted,hit,n,64)
            if not dest.exists():
                save_np(dest,action=predicted,support_depth=hit,match=q,query_ok=ok,num=count,mae=mae)
            else:assert np.array_equal(get_np(dest)['action'],predicted)
            reports=[]
            for k,domain in sorted(set(a[:2]for a in c)):
                ids=np.array([j for j,v in enumerate(c) if v[:2]==(k,domain)])
                obs_empty=(y[ids,:n]==0).all(1);unique=np.ptp(y[ids,64:],axis=-1)>0
                reports.append(dict(tag=tag,kind=kind,seed=seed,step=step,width=width,n=n,level=k,split=domain,total=len(ids),fit=int((hit[ids]>0).sum()),exact=int(ok[ids].sum()),values=int(count[ids].sum()),mae=float(mae[ids].mean()),nonconstant=int(unique.sum()),correct_vary=int(ok[ids][unique].sum()),zero_support=int(obs_empty.sum()),empty_correct=int(ok[ids][obs_empty].sum())))
            time0=time.perf_counter()-t
            put(dest.with_suffix('.json'),dict(sha=fh(dest),rows=reports,seconds=time0,health=safety(),peak=torch.cuda.max_memory_allocated()if dev=='cuda'else 0))
            items.extend(reports)
            if n==16:print(tag,width,n,[round(v['exact']/v['total'],3)for v in reports],round(time0,2),flush=True)
    put(root/'result.json',items)
    print('seconds',tag,round(time.perf_counter()-since,1),flush=True)
if __name__=='__main__':
    target=sys.argv[1]
    for command in sys.argv[2:]:
        kind,seed,step,dev=command.split(',')
        with job('-'.join(['eval',target,kind,seed,step])):run(kind,int(seed),int(step),dev,target)
