"""Development comparison on common numeric supports; no held exam imports."""
from inverse_fit import *
from numeric_eval import sample_data
def dev_data(panel):
    if panel=='lite':
        c,_,_=sample_data('screen')
        return c,(8,16,32,64),(4,)
    return sample_data(panel)
def evaluate(kind,seed,stage,panel,device):
    d=D/'inverse-eval'/f'{panel}-{kind}-{seed}-{stage}'
    seed_all(seed+1717)
    if kind in ('fixed','cohere','random'):model=Peel(kind).to(device).eval()
    else:model=load(kind,seed,stage,device)
    data,ns,ws=dev_data(panel)
    c,p,x,y=data
    put(d/'info.json',dict(name=panel,method=kind,seed=seed,step=stage,device=device,code=fh('inverse_eval.py'),x=sha(x.tobytes()),y=sha(y.tobytes()),indices=p,cases=c))
    results=[];s=time.perf_counter()
    for width in ws:
        for n in ns:
            t=time.perf_counter()
            torch.manual_seed(seed+1717+n*100+width)
            file=d/f'{width}-{n}.npz'
            if file.with_suffix('.json').exists():
                note=js(file.with_suffix('.json'))
                assert fh(file)==note['sha']
                results.extend(note['rows']);continue
            if device=='cuda':torch.cuda.reset_peak_memory_stats()
            decision=peel_batch(model,x[:,:,:n],y[:,:n],width,device)
            z=peel_score(data,decision,n)
            rows=[]
            for k,domain in sorted(set(a[:2]for a in c)):
                idx=np.array([j for j,v in enumerate(c) if v[:2]==(k,domain)])
                miss=np.array([not traces(dataforms(forms(k)[c[j][2]]))for j in idx])
                if kind=='extend' and k==5:
                    learned={int(t) for t in spec(5,'extend')[5][:,0]}
                    exposed=np.array([c[j][2] in learned for j in idx])
                else:exposed=np.zeros(len(idx),bool)
                rows.append(dict(panel=panel,tag=kind,seed=seed,step=stage,width=width,n=n,level=k,split=domain,total=len(idx),fit=int(z['support'][idx].sum()),exact=int(z['query_ok'][idx].sum()),values=int(z['num'][idx].sum()),mae=float(z['mae'][idx].mean()),uncovered=int(miss.sum()),right_uncovered=int(z['query_ok'][idx[miss]].sum()),trained_extra=int(exposed.sum()),right_extra=int(z['query_ok'][idx[exposed]].sum()),valid=int(z['choices'][idx].sum()),candidates=int(z['hits'][idx].sum())))
            if not file.exists():save_np(file,**z)
            else:assert np.array_equal(z['actions'],get_np(file)['actions'])
            elapsed=time.perf_counter()-t
            note=dict(sha=fh(file),seconds=elapsed,rows=rows,health=safety(),peak=torch.cuda.max_memory_allocated()if device=='cuda'else 0)
            put(file.with_suffix('.json'),note)
            results.extend(rows)
            if n==16:print(now(),d.name,width,n,[round(a['exact']/a['total'],3)for a in rows],round(elapsed,2),flush=True)
    put(d/'result.json',results);print(now(),d.name,round(time.perf_counter()-s,2),flush=True)
def sequence(cmds):
    for p in cmds:
        if left()<8200 or (X/'PAUSE').exists():break
        panel,kind,seed,stage,device=p.split(',')
        if panel=='fit':
            with job('inverse-fit-'+kind+'-'+seed):fit(kind,int(seed),int(stage))
        else:
            with job(f'peel-{panel}-{kind}-{seed}-{stage}'):evaluate(kind,int(seed),int(stage),panel,device)
if __name__=='__main__':sequence(sys.argv[1:])
