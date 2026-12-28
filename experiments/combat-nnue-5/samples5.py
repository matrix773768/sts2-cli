"""Flat sparse features from the very same Rust code as live search. Metadata stays outside."""
from make5 import *
import numpy as np
import struct
def mathbatch(tag,shelf,parts,target):
    jobs=[];meta=[];d=Counter()
    for batch0 in parts:
        v=get(f'{shelf}/{batch0}.gz')
        assert v['ids'][0]==batch0
        for i,game in zip(v['ids'],v['records'],strict=True):
            r=data5()[i];s=r['state']
            for b in game['roots']:
                j,m,w,_,_,_=b['h']
                a=b['acts']
                if not a:continue
                if any(-1 in z[12:]for z in a):d['incomplete']+=1;continue
                # True final states stay in the menu for metrics, with forced zero remainder.
                bts=[]
                for z in a:
                    k,path,n,c,old,won,draw,after,turn,intents,inc,key,*y=z
                    assert len(y)==v['count'] and min(y)>=0 and (not won or not any(y))
                    bts.append([k,c,old*0.001,won,0,y,[],1 if k==0 or len(a)==m else (len(a)-1)/(m-1)])
                jobs.append(line(['encode5',*r['code'],*s,*b['s'],len(a),*(x for z in a for x in (z[1],z[2],z[3],z[11]))]))
                meta.append([0,r['seed'],i,j,r['room'],m,bts])
    p=subprocess.run([executable(tag),G1,target],input=b''.join(jobs),stdout=-1,stderr=-1)
    if p.returncode:print(len(jobs),p.stdout.count(b'Z '),p.stderr[-430:]);p.check_returncode()
    assert p.stdout.count(b'Z ')==len(jobs)
    return meta,d
def nativebatch(tag,shelf,ids,target,scan):
    registry=get('native-registry.gz')['rows']
    meta=[];d=Counter();path=OUT/'native'/tag
    assert digest(path/'nnue5.exe')==get(path/'meta.json')['sha']
    p=subprocess.Popen([path/'nnue5.exe',target],stdin=-1,stdout=-1)
    for i in ids:
        f=OUT/shelf/(str(i)+'.gz')
        if not f.exists():d['missing']+=1;continue
        reg=registry[i];v=get(f)
        if 'error'in v['response']:d['fault']+=1;continue
        deny=scan.get(str(i),{})
        for k,(r,b)in enumerate(zip(v['request']['points'],v['response']['rows'],strict=True)):
            if 'all'in deny or str(k)in deny or 'error'in b:d['reject']+=1;continue
            if len(b['rows'])<2:d['one']+=1;continue
            data=[]
            for j,z in enumerate(b['rows']):
                done=int(z['kind']in ('win','dead'));dead=int(z['kind']=='dead');c=z['c']
                paid=[t[0]-c for t in z['y']];lost=[int(t[1]) for t in z['y']]
                assert len(paid)==len(r['tickets']) and min(paid)>=0
                assert not done or not any(paid) and all(v==dead for v in lost)
                data.append([j,c,None,done,dead,paid,lost,z['pi']])
            meta.append([r['act'],reg['seed'],i,k,r['room'],b['count'],data])
            p.stdin.write(raw(b['rows'])+b'\n')
    p.stdin.close();n=int(p.stdout.readline());assert not p.wait() and n==sum(len(r[-1])for r in meta)
    return meta,d
def readbin(file,meta):
    b=file.read_bytes();i=0
    n=sum(len(v[-1])for v in meta)
    sizes=np.zeros(n,dtype=np.int32)
    kind=np.zeros((n,3),dtype=np.uint32);u=0
    for _,_,_,_,_,_,g in meta:
        for row in g:
            k,*z=struct.unpack_from('<IIII',b,i)
            sizes[u]=k;kind[u,:]=z
            assert (k==0)==bool(row[3])
            u+=1;i+=16+k*8
    assert i==len(b)
    off=np.cumsum(np.r_[0,sizes+2])
    keep=np.ones(len(b)//8,dtype=bool);keep[off[:-1]]=False;keep[off[:-1]+1]=False
    v=np.frombuffer(b,dtype=np.uint32).reshape(-1,2)[keep,:]
    return sizes,v[:,0],v[:,1].view(np.float32),kind
def storebatch(tup):
    name,domain,tag,shelf,ids,scan=tup
    guard()
    target=OUT/'data'/name
    if target.with_suffix('.gz').exists():return get(target.with_suffix('.gz'))['stat']
    dest=target.with_suffix('.bin')
    target.parent.mkdir(parents=True,exist_ok=True)
    t=elapsed()
    meta,d=nativebatch(tag,shelf,ids,dest,scan)if domain=='n'else mathbatch(tag,shelf,ids,dest)
    lengths,tokens,values,features=readbin(dest,meta)
    c=dict(ms=int(1000*(elapsed()-t)),n=len(lengths),examples=int((lengths>0).sum()),terms=len(tokens),roots=len(meta),**d)
    save(target.with_suffix('.gz'),dict(stat=c,domain=domain,tag=tag,shelf=shelf,keys=ids,binary=digest(dest),meta=meta))
    return c
def make(domain,tag,name,shelf,start,stop,threads,mask='-'):
    start=int(start);stop=int(stop);threads=int(threads)
    scan={}if mask=='-'else get(f'scan/{mask}.gz')['denied']
    if domain=='m':
        parts=get(shelf+'/plan.gz')['parts']
        ids=[v[0]for v in parts][start:stop]
        group=24
    else:ids=list(range(start,stop));group=12
    runs=[(f'{name}/{k//group:03d}',domain,tag,shelf,ids[k:k+group],scan)for k in range(0,len(ids),group)]
    t=elapsed();c=Counter()
    with ThreadPoolExecutor(max_workers=threads)as ex:
        for r in ex.map(storebatch,runs):c.update(r)
    save(f'data/{name}/parts.json',dict(name=name,total=c,parts=[v[0]for v in runs],mask=mask))
    print(name,c,round(elapsed()-t,2))
def chunk(name):
    t=OUT/'data'/name
    v=get(t.with_suffix('.gz'))
    f=t.with_suffix('.bin');assert digest(f)==v['binary']
    return v['meta'],readbin(f,v['meta'])
if __name__=='__main__':make(*sys.argv[1:])
