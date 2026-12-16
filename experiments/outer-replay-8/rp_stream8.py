"""Bounded producer/consumer for a second read of every accepted FULL payload.
Workers check immutable receipts as they become visible, then compare to the signed-off phase."""
from rp_audit8 import *
import gc

def init8():
    # JSON trees have no cycles, repeated tracing of large short-lived battle trees is unnecessary.
    gc.disable()

def follow(g,workers,pool,until):
    path=AUDIT/(g+'.json.gz')
    if path.exists():return True
    jobs=gettasks(g)
    left={sig(t):t for t in jobs}
    refs={}
    seen={}
    pending={}
    start=time.time()
    cnt=Counter()
    order=list(left)
    print('following',g,len(left),flush=True)
    while left or pending:
        gate(200000000,False)
        if time.time()>=until:
            print('paused',g,len(left),flush=True)
            return False
        if left and donefile(g).exists() and len(jobs)!=len(fast(donefile(g))['refs']):
            jobs=gettasks(g)
            order=list(map(sig,jobs))
            left={k:t for k,t in left.items() if k in set(order)}
        if len(pending)<workers*3:
            for k,t in list(left.items())[:workers*3+36]:
                _,rec,miss=paths(t)
                if rec.exists() or miss.exists():
                    ref=pin(rec if rec.exists() else miss)
                    refs[k]=ref
                    pending[pool.submit(verify_one,ref)]=k
                    del left[k]
                if len(pending)>=workers*3:
                    break
        if not pending:
            time.sleep(6.)
            continue
        done,_=concurrent.futures.wait(pending,timeout=12,return_when=concurrent.futures.FIRST_COMPLETED)
        for future in done:
            k=pending.pop(future)
            d=future.result()
            assert d['task']==k
            seen[k]=d
            cnt.update(d.get('counts',{}))
            if len(seen)%160==0:
                print(g,len(seen),len(jobs),cnt['battles'],round(time.time()-start,2),flush=True)
    f=donefile(g)
    while not f.exists() and time.time()<until:
        time.sleep(2)
    if not f.exists():
        return False
    c=fast(f)
    assert c['complete'] and c['refs']==refs and sig(jobs)==c['plan']
    print(g,len(seen),cnt['battles'],round(time.time()-start,2),flush=True)
    put5(path,dict(lock=pin(f),rows=[seen[k] for k in order],total=dict(cnt)))
    return True
if __name__=='__main__':
    n=int(sys.argv[1])
    with ProcessPoolExecutor(n,initializer=init8) as pool:
        for g in sys.argv[3:]:
            if not follow(g,n,pool,min(DRAIN.timestamp()-60,START.timestamp()+60*int(sys.argv[2]))):
                break
