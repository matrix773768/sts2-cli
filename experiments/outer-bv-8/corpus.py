"""Read only completed blocks. One physical label per row. Retain grouped positions and actor identities separately."""
from bv import *
from collections import Counter,defaultdict
import labels8 as labels,draw,public8 as pub
def plan_inputs(phase,offset):
    design=load(draw.path_of(phase,offset));items=design['tasks']
    seen=0
    for p in sorted((U/'single-blocks'/phase).glob(f'{offset:05d}-*.gz')):
        import rescue8
        z=rescue8.evidence(p);n=len(z['refs'])
        assert z['tasks']==sig(items[seen:seen+n])
        for ref,h,t in zip(z['refs'],z['receipts'],items[seen:seen+n],strict=True):
            f=U/ref[0]
            assert t['group']==h['task'] and h['digest']==ref[1]==digest(f)
            data=load(f)
            assert data['task']==t and h['passed']==(not (data['failure'] or h.get('blocked')))
            if t['protocol']=='N' and h['passed']:assert not any(z['spent'] for row in data['rows'] for z in row)
            yield t,data,h
        seen+=n
    assert seen==len(items)
def examples(phase,offset,include_branches=True):
    plan=load(draw.path_of(phase,offset))
    parents={};supp=[]
    for i in plan['blocks']:
        for a in draw.raw(phase,i):
            s=a['seed']
            assert s not in parents
            parents[s]=a
            now,after=labels.natural(a)
            for z in now:yield 'world',z
            for z in after:yield 'future',z
    if include_branches:
        for root in load(U/'branch-verified'/phase/f'{offset:05d}.gz'):
            v=root['root']
            for i,rec in enumerate(root['ends']):
                if i==v['action']:continue
                a=load(U/rec['file'])
                assert a['signature']==rec['signature']
                now,after=labels.natural(a,v['step'])
                for z in now:yield 'world',z
                for z in after:yield 'future',z
    for t,rec,h in plan_inputs(phase,offset):
        if not h['passed']:continue
        assert t['rep']==1
        for z in labels.assays(t,rec,parents[t['seed']]):yield t['protocol']+t['kind'],z

KEYS=['NA','NB','NC','RA','RB','RC','world','future']
def extract(phase,indices,out,include_branches=True):
    # Precompute only the public tensors. No data-dependent normalization or selection.
    import model8 as m
    import torch
    assert phase in ('training','dev','probe')
    m.configure()
    builder=m.Builder()
    target=[];support=defaultdict(list);flags=[];ids=[];lengths=Counter();stat=defaultdict(Counter)
    records=Counter();wkeys=defaultdict(set);bkeys=defaultdict(set)
    t=time.time()
    for offset in indices:
        safe()
        for key,v in examples(phase,offset,include_branches):
            x=v['x'];s=x['state']
            i=len(target);f=key=='future'
            assert key in KEYS
            step=v['step'];seed=v['seed'];tag=v['source']
            support[key].append(i)
            builder.add(x,not key.startswith('N'),[v['enemy']])
            values=[0.]*len(labels.YF);masks=[False]*len(labels.YF)
            if f:
                for j,(w,scale) in enumerate(zip(v['y'],labels.SCALE,strict=True)):
                    if w!=None:values[j]=w/scale;masks[j]=True
            else:
                a,d,spent=v['y']
                values[:4]=[a/20,d,a/20,spent]
                masks[:4]=[True,True,not d,not key.startswith('N')]
            target.append(values);flags.append(masks)
            ids.append([key,seed,step,tag,v.get('group'),v.get('ix',v.get('action')),v['enemy']])
            records[key]+=1
            wkeys[key].add(seed)
            bkeys[key].add(pub.fingerprint(s))
            stat[key][f"{s['act']}/{v['enemy']}"]+=1
            lengths[key]=max(len(s['deck']),lengths[key])
        print('encoded',phase,offset,len(target),round(time.time()-t,1),flush=True)
    assert set(support)==set(KEYS)
    for k in ['NA','NC','RA','RC']:
        ix=support[k]
        for j in range(0,len(ix),4):
            group=[ids[q] for q in ix[j:j+4]]
            assert len({q[4] for q in group})==1 and [q[5] for q in group]==list(range(4))
    data=builder.arrays()
    data.update(labels=torch.tensor(target,dtype=torch.float32),mask=torch.tensor(flags,dtype=torch.bool))
    ref=m.publish(out/'cache.pt',data)
    meta=dict(index=ids,support=support)
    save(out/'meta.gz',meta)
    report=dict(cache=ref,meta=digest(out/'meta.gz'),phase=phase,blocks=indices,n=len(ids),count=records,
        unique={k:[len(wkeys[k]),len(bkeys[k])] for k in KEYS},worlds=len(set().union(*wkeys.values())),
        builds=len(set().union(*bkeys.values())),coverage=stat,deck_max=lengths,wall=time.time()-t,
        mask={k:data['mask'][j].sum(0).tolist() for k,j in support.items()},t=stamp())
    put(out/'cache.json',report)
    return report
def main(phase):
    assert phase=='probe'
    v=extract(phase,[0],U/'cache'/phase)
    print(v['count'],v['worlds'],v['builds'])
if __name__=='__main__':run(main)
