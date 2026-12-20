"""Fixed block dispatch. Independent native reader in a separate pool. No outcome-based expansion."""
from bv import *
from concurrent.futures import ProcessPoolExecutor,as_completed
import world,read_world
def roots(phase,i,n,model=None):
    d=roles()
    if phase=='probe':seeds=d['engineering'][8+i:8+i+n]
    elif phase=='takeover':seeds=d['engineering'][72+i:72+i+n]
    elif phase in ('confirm','reverse'):
        lock=load(OUT/'confirmation-lock.json')
        assert lock['seeds']==d['confirm'][:lock['count']] and model==lock['model']
        if phase=='confirm':seeds=lock['seeds'][i:i+n]
        else:seeds=lock['reverse'][i:i+n]
    else:
        assert phase in ('training','dev','diagnostic','panel','regret')
        seeds=d[phase][i:i+n]
    assert len(seeds)==n
    return [(phase,s,k,None) for s in seeds for k in (ARMS[::-1] if phase=='reverse' else (ARMS if phase in ('takeover','confirm') else 'L'))]

def process(gen,reader,phase,index,items):
    safe()
    block=U/'blocks'/phase/f'{index:05d}.gz'
    start=time.time()
    if block.exists():
        z=load(block)
        assert z['identity']==sig(items)
        return z
    todo={gen.submit(world.one,j):ix for ix,j in enumerate(items)}
    read={};refs=[None]*len(items)
    for done in as_completed(todo):
        j=todo[done];r=refs[j]=done.result()
        read[reader.submit(read_world.read_one,r)]=j
    played=time.time()
    checks=[None]*len(items)
    for done in as_completed(read):checks[read[done]]=done.result()
    for r,j,rec in zip(refs,items,checks):
        assert j[1:3]==(rec['seed'],rec['arm']) and r[3]==rec['hash']
        if phase=='reverse':
            src=U/'confirm'/Path(rec['path']).name
            a,b=load(src),load(U/rec['path'])
            assert all(a[k]==b[k] for k in ('signature','world','model_requests','model','query','status'))
    stamp=time.time()
    record=dict(phase=phase,index=index,identity=sig(items),refs=refs,receipts=checks,
               count=len(items),start=start,gen_s=played-start,wall=stamp-start,finish=stamp,
               cpu=(sum(r[6] for r in refs)+sum(q['reader_cpu'] for q in checks))/1e9,
               size=sum(r[4] for r in refs),free=shutil.disk_usage(U).free)
    save(block,record)
    print(phase,index,len(items),round(record['wall'],2),round(record['cpu'],1),int(elapsed()),flush=True)
    return record
def batch(phase,sets,workers,model=None,readers=2,until=None):
    t=time.time()
    total=0
    with ProcessPoolExecutor(workers,initializer=world.start,initargs=(model,)) as gen,ProcessPoolExecutor(readers,initializer=read_world.start) as reader:
        for ix,items in sets:
            if until and time.time()>until:break
            total+=process(gen,reader,phase,ix,items)['count']
    print('done',phase,total,'in',round(time.time()-t,2),'s',flush=True)
def main(phase):
    with mutex('world'):
        if phase=='probe':
            assert len(load(OUT/'parity.json'))==3
            batch(phase,[(i,roots(phase,i,32)) for i in (0,32)],8)
        elif phase=='takeover':
            batch(phase,[(i,roots(phase,i,8)) for i in (0,8,16)],8,'pilot')
        else:raise ValueError(phase)
if __name__=='__main__':run(main)
