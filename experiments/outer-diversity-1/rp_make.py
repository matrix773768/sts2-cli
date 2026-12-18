"""Resume at atomic 512-group receipts. No adaptive changes after locking."""
from sampler import *
from concurrent.futures import ProcessPoolExecutor
import gc
CHUNK=512
def setup():
    global bank
    gc.disable()
    bank=Bank()
def part(arg):
    stage,j,assign,lock=arg;safe()
    path=Z/stage/f'{j:04}.json.gz'
    if path.exists():
        x=obj(path);assert x['lock']==lock and [r['main'] for r in x['rows']]==assign
        assert [r['group'] for r in x['rows']]==list(range(j*CHUNK,j*CHUNK+len(assign)))
        return pin(path)
    rec=[];start=time.perf_counter()
    for i,m in enumerate(assign,j*CHUNK):
        if i%64==0:safe()
        rec.append(draw(bank,i,m))
    return put(path,dict(lock=lock,rows=rec,elapsed=time.perf_counter()-start))
def smoke():
    setup()
    r=draw(bank,0,'iid')
    assert len(r['events'])>12
    for i in range(16):
        seq=bank.schedule(i)
        for k in (2,len(seq)//2,len(seq)-2):
            altered=seq[:k]+bank.schedule(i+5000)[-2:]
            for a in ARMS:
                assert bank.replay(i,a,seq)['ops'][:k]==bank.replay(i,a,altered)['ops'][:k]
    print('prefix invariance 192 comparisons',flush=True)
def main(stage):
    safe();assert stage in ('pilot','main')
    if stage=='pilot':
        smoke();n=1024
    else:
        pilot=read(Z/'pilot.json');n=65536
        assert read(Z/'pilot-test.json')['ok']
        assert free()>105000000000+pilot['bytes']*(n//1024)*5+2000000000
    rules=dict(seed=SEED,bank=pin(Z/'bank.json'),producing=sha(D/'sampler.py'),writer=sha(D/'rp_make.py'),n=n,
               batch=CHUNK,stage=stage,assignment=sig(assignment(n)),workers=6)
    lock=dump(Z/(stage+'-lock.json'),rules);a=assignment(n)
    start=time.perf_counter();refs=[]
    with ProcessPoolExecutor(min(n//CHUNK,6),initializer=setup) as pool:
        for j,r in enumerate(pool.map(part,[(stage,j,a[j*CHUNK:j*CHUNK+CHUNK],lock) for j in range(n//CHUNK)]),1):
            refs.append(r)
            if j==1 or j%16==0:print(j,round(time.perf_counter()-start,2),free(),flush=True)
    p=Z/(stage+'.json')
    if p.exists():assert read(p)['parts']==refs;return
    seconds=time.perf_counter()-start
    print(seconds,n*4/seconds,put(p,dict(parts=refs,lock=lock,seconds=seconds,bytes=sum(r['bytes'] for r in refs))))
if __name__=='__main__':main(sys.argv[1])
