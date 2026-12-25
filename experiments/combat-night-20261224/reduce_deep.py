from nengine import *
from concurrent.futures import ProcessPoolExecutor
def worker(job):
    n,by=job;p=deepdonor(n)
    return [[i,poentry.encounter(p,j)]for i,j in by]
def main():
    folder=T/'pool/b2'
    h=fh(folder/'verified.json')
    tasks=defaultdict(list)
    for i,(n,j) in enumerate(deepmap()):tasks[n].append([i,j])
    with ProcessPoolExecutor(4) as procs:
        values=sorted(r for a in procs.map(worker,tasks.items())for r in a)
    assert len(values)==1024 and all(i==k and b['hash']==sig([b['seed'],b['prefix']])for k,(i,b)in enumerate(values))
    dig=put(folder/'reduced-deep.gz',[b for i,b in values])
    put(folder/'reduced.json',dict(digest=dig,full=h,code=fh(Path(__file__))))
    print('cached local replay references',len(values),dig,now())
if __name__=='__main__':main()
