"""Bounded resident lanes, separate cold FULL workers, one atomic writer. Hold one batch in flight."""
from contract2 import *
from sources2 import Inputs
import policy2,verify2,library2,check2
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from contextlib import ExitStack
import subprocess,statistics,traceback
def hello(a):
    time.sleep(.08)
    return os.getpid()
def pipeline(db,tasks,online,offline,n,m,contract,smoke=False):
    items=iter(tasks);jobs={};done={};failed=[];cal={};attempts=0;maxpending=0
    stagecount=Counter()
    while True:
        while stagecount[0]<2*n and stagecount[1]<max(4*m,2*n):
            try:pos,tries=next(items)
            except StopIteration:break
            t=db[pos]
            jobs[online.submit(policy2.online,t,bool(tries))]=(0,pos,t,tries)
            attempts+=1;stagecount[0]+=1
        if not jobs:break
        maxpending=max(maxpending,len(jobs))
        completed,_=wait(jobs,timeout=2,return_when=FIRST_COMPLETED)
        if left()<90 or (W/'pause').exists():raise RuntimeError('paused')
        for f in completed:
            stage,pos,t,tries=jobs.pop(f);stagecount[stage]-=1
            b,y,u,v=f.result()
            if b is None:
                row=dict(pos=pos,id=t['id'],stage=stage,try_no=tries,error=y)
                failed.append(row)
                publish(W/'incidents'/f'{time.time_ns()}_{pos}.json',row)
                print('failure',pos,stage,y[-550:],flush=True)
                if smoke or len(failed)>max(2,len(tasks)//20):raise ValueError(y)
                continue
            if not stage:
                if tries:
                    assert (W/'binary64.json').exists()
                    publish(W/'transport'/f'{t["id"]}-{time.time_ns()}.gz',dict(z=orjson.loads(b),menu=y))
                cal[pos]=[v,u,len(b)]
                jobs[offline.submit(verify2.offline,t,b,contract['plan'],contract['contract']['cfg'],y)]=(1,pos,t,tries)
                stagecount[1]+=1
            else:
                assert pos not in done
                rec=orjson.loads(b)
                assert rec['parent']['id']==t['id'] and rec['ancestor']==t['donor']and rec['entry']==t['occurrence']
                if smoke and t['src']=='fresh' and pos<8:
                    assert y==read(W/'reference/normal.gz')['items'][str(t['id'])]['base']
                cal[pos].extend([u,v])
                done[pos]=rec
    return done,failed,dict(attempts=attempts,pending_peak=maxpending,workers=cal)
def rawfile(folder,records,plan):
    target(folder/'data.bin');ix=[]
    with (folder/'data.bin').open('xb')as out:
        for r in records:
            library2.check(r,plan)
            packet=zlib.compress(raw(r),4)
            assert len(packet)<2_000_000
            ix.append([library2.summary(r),out.tell(),len(packet),sha(packet)])
            out.write(packet)
        out.flush();os.fsync(out.fileno())
    publish(folder/'index.gz',ix)
    publish(folder/'closed.json',dict(plan=plan,count=len(ix),cuts=sum(r[0][5]for r in ix),
        index=digest(folder/'index.gz'),file=digest(folder/'data.bin')))
    return ix
def independently(folder):
    out=subprocess.check_output([sys.executable,'-B',str(E/'check2.py'),'cold',str(folder)],cwd=E)
    return orjson.loads(out)
def published():
    seen=set();anc=set();keys=set();parts=[]
    if (W/'shards').exists():
        for folder in sorted((W/'shards').glob('s*')):
            ix=library2.index(folder,read(W/'plan.json')['plan'],False)
            parts.append(folder.name)
            for (k,u,d,cell,source,q,h),*rest in ix:
                assert u not in seen and k not in keys
                seen.add(u);keys.add(k)
                if q:anc.add(d)
    return seen,anc,keys,parts
def write_batch(tag,num,records,plan,cal,task,failed,prod=True):
    folder=W/'stage'/f'{tag}_{num}_{time.time_ns()}'
    folder.mkdir(parents=True,exist_ok=False)
    ix=rawfile(folder,records,plan)
    audit=independently(folder)
    assert audit['links']==sig([[v['parent']['id'],v['battle'],v['proof']]for v in records])
    assert audit['counts']['C']==sum(len(v['cuts'])for v in records)
    publish(folder/'receipt.gz',dict(results=audit,cost=cal,assigned=task,failed=failed,time=stamp()))
    publish(folder/'seal.json',dict(closed=digest(folder/'closed.json'),receipt=digest(folder/'receipt.gz')))
    guard(32*10**6,180)
    dest=target(W/('shards' if prod else 'validation')/('s'+tag+'_'+str(num).zfill(5)))
    folder.rename(dest)
    return audit,dest
def pending(db,idx,block,seen,prod=True):
    jobs=[]
    while len(jobs)<block and idx<db.n:
        t=db[idx]
        if t['occurrence']not in seen or not prod:jobs.append((idx,0))
        idx+=1
    return jobs,idx
def settings(tag,start,n,m,block,repeat,source,prod):
    return dict(tag=tag,start=start,n=n,m=m,block=block,repeat=repeat,source=source,publish=prod)
def run(tag,start='0',n='1',m='1',block='8',repeat='1',source='ready',prod='0',limit='1800'):
    start,n,m,block,repeat,prod,limit=map(int,[start,n,m,block,repeat,prod,limit])
    assert tag.isidentifier()and n in range(1,21) and 1<=m<=10 and 1<=block<=512 and repeat>0 and source.isidentifier()
    wall=elapsed();pre=guard(150*10**6+block*2_100_000,limit);basecpu=cpu()
    assert pre['ram']>6*GB+290_000_000*(n+m)
    if not (W/'plan.json').exists():policy2.lock()
    plan=read(W/'plan.json');assert plan['plan']==sig(plan['contract'])
    db=Inputs(source+'.json')
    seen,anc,keys,parts=published()
    if prod:
        assert read(W/'permit.json')['plan']==plan['plan']
        if source!='ready':assert read(W/(source+'-permit.json'))['source']==digest(W/(source+'.json'))
    spec=settings(tag,start,n,m,block,repeat,source,prod)
    att=W/'runs'/tag
    publish(att/'open.json',dict(wall=wall,spec=spec,stats=pre,plan=plan['plan'],base=parts,
        files={p.name:digest(p)for p in sorted(E.glob('*.py'))}))
    idx=start
    with ExitStack()as stack:
        on=stack.enter_context(ProcessPoolExecutor(n,initializer=policy2.setup))
        off=stack.enter_context(ProcessPoolExecutor(m,initializer=verify2.setup))
        launch=[on.submit(hello,i)for i in range(n)]+[off.submit(hello,i)for i in range(m)]
        ready=[a.result(timeout=280) for a in launch]
        print('boot',tag,n,m,round(elapsed()-wall,2),round(cpu()-basecpu,2),stamp(),flush=True)
        history=[]
        for num in range(repeat):
            if idx>=db.n or left()<limit+max([60]+history[-4:]) or (W/'pause').exists():break
            before=guard(240_000_000+block*2_100_000,limit)
            if num and (before['ram']<8_600_000_000 or before['commit']>.75):break
            tic=elapsed();cp=cpu()
            jobs,idx=pending(db,idx,block,seen,prod)
            if tag.startswith('reattest'):jobs=[(i,1)for i,j in jobs]
            if not jobs:break
            publish(att/(f'assign-{num:05}.gz'),dict(from_s=tic,indices=jobs,source=source))
            missing=[];out={};metrics=[]
            for trial in range(2):
                task=jobs if not trial else [(z['pos'],trial)for z in bad]
                if not task:break
                success,bad,cal=pipeline(db,task,on,off,n,m,plan,not prod)
                metrics.append(cal);missing+=bad
                assert not out.keys()&success.keys()
                out.update(success)
            assert len(out)+len(bad)==len(jobs) and out
            records=[out[i]for i in sorted(out)]
            new=0
            for r in records:
                assert r['entry']not in seen and r['battle']not in keys
                seen.add(r['entry']);keys.add(r['battle'])
                if r['cuts'] and r['ancestor']not in anc:new+=1;anc.add(r['ancestor'])
            audit,folder=write_batch(tag,num,records,plan['plan'],metrics,jobs,missing,prod)
            amount=physical(folder)['allocated']
            count=audit['counts'];preend=elapsed()
            cost=[z for a in metrics for z in a['workers'].values()if len(z)==5]
            trace=dict(config=f'{source}-{n}-{m}-{block}',attempts=sum(a['attempts']for a in metrics),verified=len(records),
                with_c=len(records)-count['zero'],new_ancestors=new,train_c=count['C'],persistent_B=amount,
                start_s=tic,end_s=preend,idx=idx,seconds=preend-tic,remaining=left(),cpu=cpu()-cp,
                active=sum(z[1]for z in cost),proof=sum(z[4]for z in cost),plan=sum(z[3]for z in cost),
                p95=sorted(z[3]for z in cost)[int(.95*len(cost))],failed=len(bad),cells=Counter(r['cell']for r in records),
                before=before,after=stamp(),published=folder.name)
            publish(att/f'{num:05}.json',trace)
            history.append(trace['seconds'])
            print(tag,num,idx,len(records),count['C'],round(preend-tic,2),round(count['C']/(preend-tic),2),
                  round(amount/1e6,2),len(bad),round(trace['after']['free']/1e9,3),flush=True)
            if bad:
                # Strict public-equivalence failures in a hypothetical world are
                # quarantined, never supplied with a replacement move or label.
                def known(z):
                    return (z['stage']==0 and 'frontier6.rs:361' in z['error'] and
                            'f.view().combat' in z['error'] and 'exited Plan host' in z['error'])
                if not all(known(z)for z in missing):break
    end=dict(wall=elapsed()-wall,idx=idx,cpu=cpu()-basecpu,end=stamp())
    publish(att/'final.json',end)
    return end
