"""Full P0 roster or a separately allocated three-version NoSL transfer check."""
from service1 import *
def trip(task):
    import paired,arena,rp_collect,rp_eligibility
    phase,mode,s,names=task;dest=Z/phase/mode/f'{s}.json.gz'
    if dest.exists():
        old=obj(dest);assert old['task']==list(task);return pin(dest),old['status'],old.get('elig')
    safe();start=arena.cpu();dat=dict(task=task,seed=s,arms={},status='ok')
    try:
        for n in names:
            paired.select(n)
            if n=='P0':
                rec=arena.nv.acquisition(s,'source-natural')
                a=rec['data'];dat.update(record=rec)
            else:
                a=arena.nv.LAB.evaluation_world(s,'Adapt')
                dat['arms'][n]=a
            a.update(lanes=dict(arena.nv.LAB.calls),network=arena.nv.LAB.ids[n])
            valid(a,n);w=a['world']
            if a['status'] in ('Death','Boss2Clear'):rp_collect.same(w,paired.TRACE.run(s,w['tape']))
            if n=='P0':
                elig,ok=rp_collect.prove(rec)
                dat.update(ok=ok)
                if not ok:elig,dat['truncated']=rp_eligibility.recover(dat,paired.TRACE)
                dat['elig']=elig
        if mode=='natural':
            dat['stop']=[pair_check(dat['arms'][W],a) for a in dat['arms'].values()]
    except Exception:
        dat.update(status='error',failure=traceback.format_exc()[-2200:])
        print(s,dat['failure'][-450:],flush=True)
    dat['cpu_ns']=arena.cpu()-start
    return put(dest,dat),dat['status'],dat.get('elig')
def main(phase,mode):
    safe();pilot=phase=='pilot';p=Z/phase
    if mode=='donor':
        role='pilot' if pilot else 'confirm'
        refs={};names=['P0'];n=48 if pilot else locked()['supply']
    else:
        role='demo' if pilot else 'natural';n=12 if pilot else locked()['runs']
        refs={k:v for k,v in models(phase).items() if k==W or k in ('G26121881','E26121881')}
        names=list(refs);assert len(names)==3
        if not pilot:assert read(p/'test.json')['frozen']==pin(p/'frozen.json')
    ids=registry()['roles'][role][:n];assert len(ids)==len(set(ids))==n
    seq=[(phase,mode,s,sorted(names,key=lambda x:key('trip',s,x))) for s in ids]
    prior=stable(p/(mode+'-order.json.gz'),seq)
    out,times=runpool(seq,trip,setup,(refs,),batch=32)
    counts=Counter();parents=[]
    for s,(ref,status,z) in zip(ids,out,strict=True):
        counts[status]+=1
        if z!=None:counts.update(set(row[1] for row in z))
        parents.append([s,ref,z or [],status=='ok'])
    print(counts,times['wall'],flush=True)
    assert counts['error']<=n//50
    print(put(p/(mode+'.json.gz'),dict(parents=parents,order=prior,n=n,counts=counts,size=sum(r[1]['bytes'] for r in parents),**times)))
if __name__=='__main__':main(*sys.argv[1:])
