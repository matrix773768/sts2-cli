"""Portable BV64 train/dev dataset. No native runtime, no labels from probes or test roles."""
from inference7 import ROOT,inputs,assemble,load_table,predict,Batch7,from_archive,torch,np,ARMS
from collections import defaultdict
from hashlib import sha256
import orjson

def observations(split,root=ROOT):
    if split not in ('train','dev'):raise ValueError(split)
    settings=load_table(root/'training.json.gz')['meta']
    names=settings['names'] if split=='train' else ['dev']
    problems=load_table(root/'problems.json.gz')
    phases=load_table(root/'observations.json.gz')
    allowed=set(settings['sources' if split=='train' else 'dev_sources'])
    for name in names:
        for b in phases[name]:
            t=b['t']
            u=problems[t['id']]
            assert t['role']==u['role']==split and t['seed'] in allowed
            for j,moves in enumerate(t['moves']):
                s=inputs(assemble(u,moves),t['hp'])
                for k in range(t['n']):
                    r=b['rows'][j*t['n']+k]
                    assert (r['a'],r['k'],r['start'])==(j,k,s['hp'])
                    yield t['seed'],(s,t['enemy']),[1-r['won'],r['start'],r['end'],r['z'] or 0.,int(r['z'] is not None)]

def dataset(split='train',device='cpu',root=ROOT):
    """Return unique queries, per-observation query index, masked labels and source sampling groups."""
    items=[]
    ix=[]
    labels=[]
    groups=defaultdict(list)
    keys={}
    for seed,(s,e),truth in observations(split,root):
        k=(sha256(orjson.dumps(s,option=orjson.OPT_SORT_KEYS)).digest(),e)
        if k not in keys:
            keys[k]=len(items)
            items.append((s,e))
        groups[seed].append(len(ix))
        ix.append(keys[k])
        labels.append(truth)
    meta=load_table(root/'training.json.gz')['meta']
    assert len(labels)==meta[split] and len(keys)==meta['unique' if split=='train' else 'unique_dev']
    return Batch7(items,meta['atlas'],device),torch.tensor(ix,device=device),torch.tensor(labels,dtype=torch.float32,device=device),dict(groups)

def batches(groups,root=ROOT):
    p=load_table(root/'frozen.json.gz')['train']
    rng=np.random.default_rng(p['draw'])
    loc=rng.integers(0,len(groups),(p['steps'],p['batch']))
    ids=np.empty_like(loc)
    for j,s in enumerate(sorted(groups)):
        select=loc==j
        ids[select]=rng.choice(groups[s],select.sum())
    expected=load_table(root/'training.json.gz')['meta']['stream']
    assert sha256(ids.tobytes()).hexdigest()==expected
    return ids

def check():
    torch.set_num_threads(1)
    models=load_table(ROOT/'training.json.gz')
    a,i,y,g=dataset()
    plan=batches(g)
    assert a.encoded==models['meta']['builds']
    print('fit labels',len(y),'inputs',a.encoded,'stream',plan.shape,flush=True)
    b,ix,t,w=dataset('dev')
    assert not set(w)&set(g)
    d,h,end,z,mask=t.numpy().T
    for arm in ARMS:
        v=predict(from_archive(arm),b)[ix.numpy()]
        p=np.clip(v[:,0],1e-6,1-1e-6)
        score=-np.mean(np.log(p)*d+np.log1p(-p)*(1-d))
        score+=((((v[:,4]-h+end)/20)**2)*(1-d)).sum()/max(1.,(1-d).sum())
        score+=np.mean(((v[:,1]-h+end)/20)**2)
        ref=models['best'][arm]['dev']['joint']
        np.testing.assert_allclose(score,ref,rtol=2e-5,atol=1e-5)
        print(arm,round(float(score),6),'vs',round(ref,6),flush=True)
if __name__=='__main__':check()
