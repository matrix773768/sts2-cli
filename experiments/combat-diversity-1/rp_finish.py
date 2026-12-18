"""Continue the locked dispatch after triage. Never resubmit an issued unit."""
import rp_fight as worker
from cd import *

def main():
    safe()
    lock=read(Z/'lock.json')
    for k,h in lock['programs'].items():assert sha(D1/k)==h
    for ref in lock['binaries'].values():open_pin(ref)
    tasks=load(lock['dispatch'])
    p=Z/'main/worlds.json';first=read(p)
    out=first['refs'].copy();lo0=len(out)
    assert lo0==8832 and len(tasks)==12531
    assert all(Path(r['path']).name==t['unit']+'.json.gz' for r,t in zip(out,tasks))
    assert len(list((Z/'main/issued').glob('*.json')))==lo0//96
    cnt=Counter(first['counts']);start=time.perf_counter()
    with worker.ProcessPoolExecutor(read(Z/'design.json')['workers'],initializer=worker.setup) as pool:
        for lo in range(lo0,len(tasks),96):
            safe()
            if now()>STOP-timedelta(seconds=75) or free()<106500000000:break
            batch=tasks[lo:lo+96];stable(Z/'main/issued'/f'{lo:05}.json',batch)
            for ref,status in pool.map(worker.run,batch):
                out.append(ref);cnt[status]+=1
            print(len(out),round(time.perf_counter()-start,2),dict(cnt),round(free()/1e9,2),flush=True)
    print(put(Z/'dispatch.json',dict(refs=out,counts=cnt,parent=pin(p),size=sum(v['bytes'] for v in out),
        wall=first['wall']+time.perf_counter()-start,planned=len(tasks))))
if __name__=='__main__':main()
