"""Two independent blocks of actual E58 suffixes. No branch ticket used for fitting."""
from data4 import *
from collect4 import stamp,duration
def record(j):
    batch=get(f'fit01/{j//16*16}.gz')
    return batch['data'][j%16]
def positions(n):
    data=group('fit');plan=get('fit01/plan.gz')['assigned']
    out=[];used=set()
    for k in range(768):
        idx,key=plan[k];r=data[idx]
        if r['master']in used:continue
        v=record(k)
        if 'error'in v:continue
        opts=[u for u in ledger(v)if comparable(u)]
        if not opts:continue
        u=min(opts,key=lambda u:number('fork',r['entry'],u['id']))
        ordinary,big=pairs(u,r['entry'])
        low=max(comparable(u),key=lambda t:t[8])
        near=min(comparable(u),key=lambda t:abs(t[9]-u['z'][9]))
        chosen=dict(take=u['idx'],ordinary=ordinary[0],large=big[0],low=low[0],near=near[0])
        used.add(r['master'])
        out.append(dict(row=idx,serial=k,root=u['id'],arms=chosen))
        if len(out)==n:break
    assert len(out)==n
    return out
def evaluate(label,data,plan,tag,threads,reps):
    save(label+'/plan.json',dict(plan=plan,tag=tag,blocks=2,reps=reps,role='independent price check only'))
    begin=stamp()
    def probe(pair):
        j,z=pair
        r=data[z['row']]
        if 'serial'in z:u=ledger(record(z['serial']))[z['root']]
        else:u=z['source']
        items=sorted(set(z['arms'].values()))
        runs=[]
        with serve(tag)as p:
            for k in range(2*reps):
                key=number('T4-check',label,j,k)
                block={}
                for idx in items:
                    a=u['a'][idx]
                    v=play(p,r,key,state=u['s'],force=a[19:21])
                    assert check(v)
                    if a[19:21]==a[1:3]:assert v['X'][0][2:4]==a[3:5]
                    block[str(idx)]=v
                runs.append([key,block])
        save(f'{label}/{j}.gz',dict(index=j,entry=r['entry'],s=u['s'],items=items,arms=z['arms'],a=u['a'],runs=runs))
        return len(items)*len(runs)
    with ThreadPoolExecutor(max_workers=threads)as ex:counts=list(ex.map(probe,enumerate(plan)))
    v=dict(clock=duration(begin,stamp()),executions=sum(counts),candidates=sum(counts)//(2*reps))
    print(v)
    save(f'{label}/cost.json',v)
def fit(label,n):
    evaluate(label,group('fit'),positions(int(n)),'v1',3,4)
if __name__=='__main__':fit(*sys.argv[1:])
