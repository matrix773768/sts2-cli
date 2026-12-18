from observe import *
def chunk(task):
    i,ref=task;dest=Z/'historical'/f'{i:03}.json.gz'
    if dest.exists():return pin(dest)
    if now()>=STOP-timedelta(seconds=260):return None
    safe()
    q=obj(open_pin(ref));out={}
    for s,f in q['families'].items():
        tape=f['tape'];rows=project(int(s),tape[:max(b['end'] for b in f['battles'])+1])
        for b in f['battles']:
            history=[rows[k] for k in range(b['start'],b['end']+1)]
            assert [u[:2] for u in history[0]['hand']]==b['hand'] and history[0]['power']==b['initial']
            for r in history:validate(r,tape)
            out[b['j']]=history
    return put(dest,dict(raw=ref,rows=out))
if __name__=='__main__':
    files=read(Z/'inventory-train.json')['shards']
    t=time.perf_counter();refs=[]
    with ProcessPoolExecutor(4,initializer=init,initargs=(False,)) as pool:
        for i,r in enumerate(pool.map(chunk,enumerate(files)),1):
            if r:refs.append(r)
            if i in (1,4,len(files)) or i%10==0:print(i,len(refs),round(time.perf_counter()-t,1),free(),flush=True)
    print(put(Z/'historical.json',dict(refs=refs,total=len(files),wall=time.perf_counter()-t)),flush=True)
