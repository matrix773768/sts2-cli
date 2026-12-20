"""Incremental, restartable CPU-only tensor cache. Development and training never share an index."""
from bv import *
from collections import Counter,defaultdict
from itertools import chain
def part(phase,i):return U/'shards'/phase/f'{i:05d}'
def complete(phase):return sorted((U/'complete'/phase).glob('*.json'))
def prepare(phase,ix):
    import corpus
    folder=part(phase,ix)
    if (folder/'cache.json').exists():return
    assert (U/'complete'/phase/f'{ix:05d}.json').exists()
    corpus.extract(phase,[ix],folder,phase!='dev')
def union(phase,offsets,test=False):
    import model8 as m,torch
    import corpus
    m.configure()
    assert offsets==list(range(0,128*len(offsets),128))
    begin=time.time()
    dest=U/('validation/joined' if test else 'cache')/phase
    n=0;entities=0;nq=0
    bins=defaultdict(list)
    info={};lookup=defaultdict(list);index=[]
    for ix in offsets:
        src=part(phase,ix)
        ref=load(src/'cache.json')
        assert digest(src/'meta.gz')==ref['meta'] and digest(src/'cache.pt')==ref['cache']['sha']
        d=torch.load(src/'cache.pt',map_location='cpu',weights_only=True)
        v=load(src/'meta.gz')
        assert ref['phase']==phase and ref['blocks']==[ix] and len(v['index'])==ref['n']
        for k,j in v['support'].items():lookup[k].extend(n+i for i in j)
        index.extend(v['index'])
        n+=ref['n']
        core=d.pop('core')
        # Entity resources inside Batch and build-level resources have different axes.
        d['build_resource']=d.pop('res')
        assert not (d.keys() & set(m.CORES))
        payload=dict(zip(m.CORES,core,strict=True),**d)
        # 0 is the global padding entity. Preserve each block's vocabulary verbatim for nonzero indices.
        payload['ids']=torch.where(payload['ids']==0,0,payload['ids']+entities)
        payload['query']+=nq
        entities+=len(payload['group']);nq+=len(payload['qt'])
        for k,tensor in payload.items():bins[k].append(tensor)
        info[str(ix)]=digest(src/'cache.json')
    merged={}
    for key,vals in bins.items():
        if key in ('ids','et','en'):
            width=max(x.shape[1] for x in vals)
            for j,x in enumerate(vals):
                pad=width-x.shape[1]
                if pad:vals[j]=torch.nn.functional.pad(x,((0,pad) if key=='ids' else (0,0,0,pad)))
        merged[key]=torch.cat(vals,0)
        vals.clear()
    data=dict(core=[merged.pop(k) for k in m.CORES],res=merged.pop('build_resource'),**merged)
    assert data['core'][0].max()<entities and data['query'].max()<nq
    assert n==sum(map(len,lookup.values()))==len(index)==data['labels'].shape[0]
    membership=set(roles()['training'] if phase=='training' else roles()['dev'])
    assert all(item[1] in membership for item in index)
    # Recompute on disjoint input files that merging did not change any token, mask, query or target.
    both=m.Pack(data)
    at=0
    for ix in offsets:
        raw=torch.load(part(phase,ix)/'cache.pt',map_location='cpu',weights_only=True)
        pack=m.Pack(raw);size=len(raw['labels'])
        for j in range(0,size,512):
            r=torch.arange(j,min(j+512,size))
            u,v=pack.get(r),both.get(at+r)
            for xx,yy in zip(u[0],v[0],strict=True):assert torch.equal(xx,yy[:,:xx.shape[1]])
            assert not v[0][-1][:,u[0][-1].shape[1]:].any()
            for xx,yy in zip(u[1:3],v[1:3]):assert torch.equal(xx,yy)
            for a,(xx,yy) in enumerate(zip(u[3],v[3])):
                assert torch.equal(xx,yy[:,:,:xx.shape[2]] if a in [1,2] else yy)
            for k in ['labels','mask']:assert torch.equal(raw[k][r],data[k][at+r])
        at+=size
    ref=m.publish(dest/'cache.pt',data)
    save(dest/'meta.gz',dict(index=index,support=lookup))
    report=dict(cache=ref,meta=digest(dest/'meta.gz'),phase=phase,blocks=offsets,n=n,count={k:len(s) for k,s in lookup.items()},
           parts=info,seconds=time.time()-begin,rows_rechecked=at,created=stamp(),
           mask={k:data['mask'][j].sum(0).tolist() for k,j in lookup.items()})
    put(dest/'cache.json',report)
    print('joined',phase,report['n'],report['count'],report['seconds'],flush=True)
def main(task,phase,*extra):
    assert phase in ('training','dev')
    with mutex(('trial-' if task=='trial' else 'encode-')+phase):
        if task=='prepare':
            for p in complete(phase):
                safe()
                prepare(phase,int(p.stem))
        elif task=='follow':
            limit=int(extra[0])
            while elapsed()<limit:
                safe()
                for p in complete(phase):prepare(phase,int(p.stem))
                if (U/'cache'/f'{phase}.finished').exists():break
                time.sleep(30)
        elif task in ('join','trial'):
            offsets=[int(p.stem) for p in complete(phase)]
            union(phase,offsets[:5] if task=='trial' else offsets,task=='trial')
        else:raise ValueError(task)
if __name__=='__main__':run(main)
