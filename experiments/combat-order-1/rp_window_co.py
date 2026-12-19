"""Stream blind batches between two independent native pools, bounding unfinished work."""
from rp_cold_co import *
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from collections import deque
def verify(task):
    t,ref,arms,role=task
    path=Z/role/'verified-arena'/(arena.unique(t)+'.gz')
    if path.exists():
        r=obj(path);assert r['ref']==ref and t['seed']==r['seed'] and t['room']==r['room']
        return r
    result=cold((t,ref,arms))
    put(path,result)
    return result
def run(role):
    safe();start=time.perf_counter()
    seq,roster,refs,arms=panel(role);p=Z/role
    done={};raw={};active={};k=0;times=[];stopped=False
    # Independent reverse replay processes. No shared models or live state.
    x,y=(2,2) if role=='dev' else (4,5)
    with ProcessPoolExecutor(x,initializer=natural,initargs=(refs,)) as producers, ProcessPoolExecutor(y,initializer=init,initargs=(refs,)) as auditors:
        while True:
            safe()
            if k<len(seq) and not stopped and k-len(done)<10:
                left=(STOP-now()).total_seconds()
                slope=12.
                if len(times)>=2:
                    a,b=times[-1];c,d=times[max(0,len(times)-5)];slope=max(1.,(b-d)/max(1,a-c))
                if left<max(70.,1.4*slope*(k-len(done)+8)+25):
                    stopped=True
                    print('blind time stop',k,left,slope,flush=True)
                else:
                    end=min(len(seq),k+8)
                    for i in range(k,end):
                        active[producers.submit(battle,(role,seq[i],arms))]=i,False
                    k=end
            if not active:break
            batch,_=wait(active,timeout=5,return_when=FIRST_COMPLETED)
            for f in batch:
                i,cold_pass=active.pop(f)
                if cold_pass:
                    done[i]=f.result()
                    if len(done)==1 or len(done)%8==0 or len(done)==len(seq):
                        times.append([len(done),time.perf_counter()-start])
                        print(role,times[-1],k,len(seq),round(free()/1e9,3),flush=True)
                else:
                    raw[i]=f.result()
                    active[auditors.submit(verify,(seq[i],raw[i],arms,role))]=i,True
    assert done.keys()==raw.keys()==set(range(k)) and k>0
    perf=dict(times=times,workers=[x,y],wall=time.perf_counter()-start,concurrent=True,planned=len(seq),cut=stopped)
    files=[raw[i] for i in range(k)];rows=[done[i] for i in range(k)]
    a=put(p/'arena.json',dict(panel=roster,raw=files,n=k*len(arms),size=sum(z['bytes'] for z in files),**perf))
    print(put(p/'audit.json.gz',dict(source=a,rows=rows,n=sum(len(r['answers']) for r in rows),**perf)))
if __name__=='__main__':run(sys.argv[1])
