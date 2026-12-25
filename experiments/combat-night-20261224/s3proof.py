"""Hash the complete in-use local manifests and material witnesses. No episode generation."""
from s3book import *
import nbase
def inputs():
    for name in ('combat-deep-1','combat-por-3','outer-data-1','combat-por-2','combat-por-1-night'):
        p=log/name/'run01'
        assert sha(p/'closed.json')==sha(REPO/'docs'/name/'closed.json')
        inv=get(p/'closed.json')['inventory']
        f=p/inv['path'];assert sha(f)==inv['hash']
        yield name,p,[(x,n,h) for x,n,h in get(f)]
    for name in ('verify-fast-1','combat-trace-1'):
        p=log/name/'run01'
        assert sha(p/'closed.json')==get(REPO/'docs'/name/'SEAL.json')['closed']
        if name=='verify-fast-1':
            f=p/'fixed-inventory.gz';assert sha(f)==get(p/'closed.json')['inventory']
            yield name,p.parent,[(k,*v)for k,v in get(f).items()]
        else:
            f=p/'archive.json';assert sha(f)==get(p/'closed.json')['archive']
            yield name,p,[(k,v['bytes'],v['sha256']) for k,v in get(f).items()]
    assert sha(G/'MANIFEST.json.gz')==get(G/'SEAL.json')['manifest']
    yield 'grm-1',GP,[(k,*v) for k,v in get(G/'MANIFEST.json.gz')['external'].items()]
    yield 'deployment',root,[(k,None,h)for k,h in get(Z/'queue.json.gz')['active_files'].items()]
def checkchunk(args):
    folder,group=args
    n=total=0;exceptions=[]
    for k,size,h in group:
        p=folder/k
        assert p.relative_to(folder).as_posix()==k and '..' not in p.parts
        try:
            stat=p.lstat()
            if stat.st_file_attributes&1024 or (size is not None and stat.st_size!=size) or sha(p)!=h:
                exceptions.append([relative(p),'identity'])
            else:n+=1;total+=stat.st_size
        except OSError as exc:exceptions.append([relative(p),str(exc)])
    return n,total,exceptions
def audit(phase,workers):
    assert phase in ('pre','post')
    ensure();nbase.checktime(1800)
    path=S/('proof-'+phase);path.mkdir(exist_ok=True)
    removed={} if phase=='pre' else get(S/'paid.gz')
    start=now();samples=[]
    with ProcessPoolExecutor(int(workers)) as pool:
        for name,folder,items in inputs():
            f=path/(name+'.json')
            if f.exists():
                r=get(f);assert r['inventory']==hjson(items) and not r['errors']
                continue
            keep=[row for row in items if relative(folder/row[0]) not in removed]
            n=size=0;err=[];beg=now()
            for j,t in enumerate(as_completed([pool.submit(checkchunk,(folder,keep[i:i+256])) for i in range(0,len(keep),256)])):
                c,b,e=t.result();n+=c;size+=b;err+=e
                if j%15==0:samples.append(nbase.guard())
            print(name,now(),len(items),n,size,len(err),err[:1],flush=True)
            assert n+len(err)==len(keep)
            seal(f,dict(start=beg,stop=now(),path=relative(folder),n=n,size=size,skipped=len(items)-len(keep),
               inventory=hjson(items),retained=hjson(keep),errors=err))
    a={p.name:sha(p)for p in path.glob('*.json')}
    seal(S/('proof-'+phase+'.gz'),dict(at=start,stop=now(),pins=a,samples=samples))
    assert not any(get(path/f)['errors'] for f in a)
if __name__=='__main__':audit(*sys.argv[1:])
