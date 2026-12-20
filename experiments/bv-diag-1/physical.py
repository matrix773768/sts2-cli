"""Single encounter FULL and an isolated second reader. Immutable per-key evidence."""
from prepare import *
import active,single,traceback,gc
from concurrent.futures import ProcessPoolExecutor,as_completed
def producer():
    single.U=W
    single.binaries=binaries
    single.start()
def verifier():
    single.binaries=binaries
    active.U=W
    active.start_reader()
def units(plan):
    r=plan['r']
    if 'tasks' in plan:
        for k,key in enumerate(r['keys']):
            yield [r['id'],0,k],key,plan['tasks']
    else:
        for m,pair in enumerate(plan['pairs']):
            for k,key in enumerate(r['keys'][m]):
                yield [r['id'],m,k],key,{tag:pair[tag] for tag in 'AB'}
def jobs(plan,rev):
    out=[]
    for idx,key,tasks in units(plan):
        for tag,t in tasks.items():out.append((idx+[tag],condition(t['q'],key),t))
    return out[::-1] if rev else out
def play(params):
    idx,q,t=params
    a=single.meter();start=time.perf_counter()
    assert not (W/'stop').exists()
    z=dict(id=idx,request=sig(q),attempted=False)
    try:
        entry=single.enter(q)
        validate(t,q,entry)
        b=single.meter()
        z.update(attempted=True,initial=entry['entry'],board=sig(entry['opening']),prep_ns=b-a)
        z.update(single.fight(q,entry))
        z['combat_ns']=single.meter()-b
        if q['hp']=='full' and z['spent']:z['blocked']='generated_active'
    except Exception:
        z['failure']=traceback.format_exc()[-1800:]
    z.update(cpu=single.meter()-a,seconds=time.perf_counter()-start)
    gc.collect(0)
    return z
def read_again(item):
    path,h,params=item
    idx,q,t=params
    assert digest(path)==h
    z=load(path)
    assert z['request']==sig(q) and idx==z['id']
    if 'failure' in z:return dict(ok=False,failure=z['failure'])
    assert z['attempted'] and z['proof']=='FULL' and z['end']==z['hp']-z['net']
    for k in 'bc':assert z['counts'].get(k+'_submitted',0)==z['counts'].get(k+'_passed',0)
    active.slot.write_bytes(orjson.dumps(q))
    active.tr.stdin.write(orjson.dumps(dict(seed=q['seed'],tape=z['tape']))+b'\n')
    active.tr.stdin.flush()
    x=orjson.loads(active.tr.stdout.readline())
    assert sig(x)==z['boundary'] and not x['open'] and x['count']==1
    b,=x['fights']
    assert b['permanent']==z['initial'] and sig(b['opening'])==z['board']
    assert b['entry']==z['opening'] and b['hp']==z['end'] and b['win']==z['win']
    assert b['potions']==z['spent'] and b['enc']==q['enc']==t['boss']
    assert [y[1] for y in b['actions']]==z['tape']
    assert bool(z['end']>0)==bool(z['win'])
    return dict(ok=True,retrace=sig(x),actions=sig(z['tape']),fingerprint=sig([z[k] for k in
            ('request','initial','board','entry','boundary','actual','proofs','hash','counts','tape','hp','net','spent','win')]))
def part(gen,rev,name,batch,reverse=False):
    safe()
    start=time.perf_counter()
    path=W/'work'/name
    path.mkdir(parents=True)
    refs=[];tasks=[]
    for p in batch:
        z=load(p)
        refs.append([p.relative_to(W).as_posix(),digest(p)])
        tasks+=jobs(z,reverse)
    assert len({tuple(x[0]) for x in tasks})==len(tasks)
    save(path/'lock.gz',dict(refs=refs,ids=[[idx,sig(q)] for idx,q,_ in tasks],reverse=reverse,start=stamp()))
    log=[];counter=Counter()
    for j in range(0,len(tasks),224):
        safe()
        chunk=tasks[j:j+224]
        waits={};rows=[None]*len(chunk)
        sends={gen.submit(play,v):i for i,v in enumerate(chunk)}
        for f in as_completed(sends):
            i=sends[f]
            z=f.result()
            assert z['id']==chunk[i][0]
            p=path/f'{j+i:04d}.gz'
            save(p,z)
            h=digest(p)
            rows[i]=dict(id=z['id'],hash=h,attempted=z['attempted'],blocked=z.get('blocked'))
            waits[rev.submit(read_again,(p,h,chunk[i]))]=i
            counter.update(cpu=z['cpu'],prep=z.get('prep_ns',0),combat=z.get('combat_ns',0))
        for f in as_completed(waits):
            try:note=f.result()
            except Exception:note=dict(ok=False,failure=traceback.format_exc()[-1000:])
            rows[waits[f]].update(note)
            counter.update(full=int(note['ok']))
        log.extend(rows)
        missed=[v for v in rows if not v['ok']]
        if missed:
            print('failure',missed[0],flush=True)
            if len(missed)>max(2,len(chunk)*.05):break
    wall=time.perf_counter()-start
    record=dict(name=name,assigned=len(tasks),dispatched=len(log),lock=digest(path/'lock.gz'),wall=wall,
                at=stamp(),elapsed=elapsed(),cost=counter,rows=log)
    save(path/'verified.gz',record)
    print('accepted',name,len(tasks),counter['full'],round(wall,2),round(counter['cpu']/1e9,1),int(elapsed()),flush=True)
    assert len(tasks)==len(log)
    return record
def pools(workers=9,readers=2):
    return ProcessPoolExecutor(workers,initializer=producer),ProcessPoolExecutor(readers,initializer=verifier)
