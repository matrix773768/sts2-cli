"""Natural extensions of complete P0 physical starts. Never infer eligibility from Act III."""
from rp_thirdprobe import *
from concurrent.futures import FIRST_COMPLETED,wait
import rp_thirdprobe as native
import traceback,gc
def schedule(source):
    target=X/'design'/f'extend-{source}.json.gz'
    if target.exists():return obj(target)
    tasks=[]
    if source=='legacy':
        for f in sorted((X/'shards/legacy').glob('*/ready.json')):
            r=read(f)
            parent=obj(open_pin(r['index']))['parents']
            for s,name,rhash,phash,status,tsig in parent:
                if status!='Boss2Clear':continue
                dest=OS1/'panels'/name/f'{s}.json.gz'
                assert name.endswith('-raw') and sha(dest)==phash
                tasks.append([s,pin(f),pin(dest),None,tsig])
    elif source.startswith('fresh'):
        segment=list(map(int,source[5:].split('-')))
        lo,limit=(0,segment[0]) if len(segment)==1 else segment
        assert lo%16==limit%16==0 and 0<=lo<limit<=64000
        for i in range(lo//16,limit//16):
            f=X/'shards/fresh'/f'{i:05}/ready.json'
            r=read(f)
            bundle=r['extra']['bundle']
            for j,w in enumerate(obj(open_pin(bundle))):
                if w['status']=='Boss2Clear':tasks.append([w['seed'],pin(f),bundle,j,digest(w['tape'])])
    else:raise ValueError(source)
    assert len({s for s,*_ in tasks})==len(tasks)
    order=sorted(tasks,key=lambda t:digest(['data1/act3',t[0]]))
    v=dict(order=order,pilot=pin(X/'engineering/third/1934400100.json.gz'),policy=sha(POLICY),
           engine=pin(R),environment=ENV,suffix='O96 STOCK, no guard. forced FULL parent until Boss2Clear inclusive, then free natural decisions.',
           at=now().isoformat(),partition=pin(X/'design/partition.json.gz'))
    put(target,v)
    return v
def run(items):
    source,i,tasks=items
    dest=X/'shards'/('third-'+source)/f'{i:04}'
    gate(2400000000)
    if (dest/'ready.json').exists():return pin(dest/'ready.json')
    wr=Writer();at=time.perf_counter();bad=[];cpu=0.
    for task in tasks:
        s,ref,path,j,h=task
        packet=obj(open_pin(path));r=read(open_pin(ref))
        if j is None:
            p,=packet['worlds']
            assert p['full'] and p['resolved'] and p['seed']==s
        else:
            p=packet[j]
            assert p['verification']=='FULL' and r['extra']['bundle']==path
        assert p['status']=='Boss2Clear' and digest(p['tape'])==h
        gate(2300000000)
        try:
            d,x=play(s,p['tape'])
        except Exception:
            issue=put(dest/f'{s}.{time.time_ns()}.err.gz',dict(input=task,error=traceback.format_exc()))
            bad.append([s,'technical',issue])
            br=native.LAB.bridge.proc
            if br and br.poll() is not None:native.LAB.replace_collector()
            continue
        cpu+=d['cpu_run']+d['cpu_proof']
        raw=put(dest/f'{s}.{time.time_ns()}.proof.gz',d)
        if x is None:
            bad.append([s,d['status'],raw]);continue
        assert obj(open_pin(raw))['world']['tape']==d['world']['tape']
        sid=len(wr.parent);wr.parent.append([task,raw])
        for f in x['fights']:
            if f['permanent']['act']==3:
                assert f['entry_step']>=len(p['tape'])
                wr.add(s,'Legacy-A3',split(s),f,sid)
        del p,d,x
    gc.collect()
    if sum(e[1]=='technical' for e in bad)>=max(5,len(tasks)*.6):raise RuntimeError(bad[:3])
    return wr.save(dest,'third-'+source,dict(time=time.perf_counter()-at,cpu=cpu,assigned=len(tasks),issues=bad,
                                  plan=pin(X/'design'/f'extend-{source}.json.gz')))
def main(source,n,workers):
    register()
    tasks=schedule(source)['order']
    print('parents',len(tasks),flush=True)
    take=min(len(tasks),n)
    assert take==len(tasks) or take%8==0
    batches=iter([(source,i//8,tasks[i:i+8]) for i in range(0,take,8)])
    stats=Counter();t=time.perf_counter();refs={};bad=0
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        pending={}
        while True:
            while len(pending)<workers and elapsed()<32000 and free()>107000000000:
                item=next(batches,None)
                if item is None:break
                pending[pool.submit(run,item)]=item[1]
            if not pending:break
            for f in wait(pending,return_when=FIRST_COMPLETED).done:
                k=pending.pop(f);refs[k]=f.result()
                v=read(open_pin(refs[k]));stats.update(v['counts']);bad+=len(v['extra']['issues'])
                if len(refs)%10==0 or len(refs)==1:print(len(refs),bad,stats,round(time.perf_counter()-t,1),free(),flush=True)
    print(put(X/'ledger'/f'third-{source}-{take}.json',dict(parts=[refs[k] for k in sorted(refs)],bad=bad,stats=stats)),flush=True)
if __name__=='__main__':main(sys.argv[1],*map(int,sys.argv[2:]))
