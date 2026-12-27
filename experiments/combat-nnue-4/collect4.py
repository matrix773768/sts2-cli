"""Independent of physical panels and split-2. CPU accounts the whole label service."""
from bank4 import *
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
@lru_cache(1)
def data():return (*bank(),rows())
def records(label):
    for k in range(8):
        with gzip.open(OUT/'labels'/label/f'{k}.gz') as f:
            for q in f:yield json.loads(q)
def costs(label):
    return get('labels/'+label+'/cost.json')
def collect(label,requests,cfg,seed,pair=0,exact=0):
    guard()
    # Requests contain menu id, bit mask (zero means all), and number of outer samples.
    student,n,width,depth=cfg
    ms,vs,_,a=data()
    d=OUT/'labels'/label
    d.mkdir(parents=True)
    setup=dict(cfg=cfg,seed=seed,pair=pair,exact=exact,exe=pin(executable('v1')),g1=verify_weight('G1'),requests=requests)
    save(d/'spec.gz',setup)
    t0=stamp()
    tasks=defaultdict(dict)
    for mid,mask,count in requests:
        m=ms[mid];i,j=m['i'],m['j']
        assert j not in tasks[i] and a[i]['split']==m['split']
        tasks[i][j]=(mid,number(seed,mid),mask or (1<<len(m['f']))-1,count)
    indices=list(tasks)
    def worker(k):
        z=Counter()
        with service('v1') as h,gzip.open(d/f'{k}.gz','xb',compresslevel=2) as out:
            for i in indices[k::8]:
                req=tasks[i]
                ix,salt,choices=vs[i]
                assert i==ix
                depth0=max(req)+1
                args=[v for j,c in enumerate(choices[:depth0]) for v in (c,*req.get(j,(None,0,0,0))[1:])]
                resp=send(h,'upgrade',a[i],salt,depth0,*cfg,pair,exact,*args)
                for j,key,size,*_ in resp['U']:
                    m=ms[req[j][0]]
                    assert key==m['code'] and size==len(m['f'])
                assert len(resp['U'])==len(req)
                assert len(resp['Y'])==sum(v[2].bit_count() for v in req.values())
                for j,idx,word,length,fee,price,num,den,used,*ys in resp['Y']:
                    mid,shift,mask,count=req[j]
                    q,w,l,f=ms[mid]['f'][idx]
                    assert [word,length,fee]==[w,l,f] and mask>>idx&1 and price>=fee*1000
                    assert len(ys)==(0 if q<0 else count*(1+int(pair>0)))
                    z['targets']+=int(q>=0)
                    z['draws']+=len(ys)
                    z['cuts']+=ys.count(-1)
                    z['masked']+=int(-1 in ys)
                    z['exact']+=int(den!=0 and q>=0)
                z.update(dict(zip(['asks','hits','inner','choices'],resp['N'][0][:4])))
                z['calls']+=1;z['ns']+=resp['ns']
                out.write(raw(dict(i=i,ids={j:v[0] for j,v in req.items()},**resp))+b'\n')
        return z
    with ThreadPoolExecutor(8) as pool:
        z=sum(pool.map(worker,range(8)),Counter())
    tm=duration(t0,stamp())
    cost=dict(label=label,menus=len(requests),cfg=cfg,pair=pair,exact_cap=exact,clock=tm,**z)
    cost.update(cpu=tm['cpu']/1e9,wall=tm['wall']/1e9,ms=tm['cpu']/1e6/len(requests))
    save(d/'cost.json',cost)
    print(label,len(requests),'cpu/wall/1000',*(round(cost[x],3) for x in ('cpu','wall','ms')),'totals',*[z[x] for x in ('inner','hits','asks','cuts','exact')],flush=True)
def results(label):
    res={}
    for r in records(label):
        for j,idx,word,length,fee,price,num,den,used,*ys in r['Y']:
            mid=r['ids'][str(j)]
            row=res.setdefault(mid,{})
            assert idx not in row
            row[idx]=(price,num,den,ys)
    return res
trials={'base':(0,0,12,0),'A':(0,8,12,1),'B':(0,24,12,1),'C':(1,8,12,1),
        'D':(0,8,12,2),'E':(0,4,8,1),'F':(0,8,8,1),'J':(0,16,8,1),'K':(0,16,4,1),'L':(0,8,4,1)}
def pilot(ops):
    _,_,(_,dev),_=data()
    for op in ops:
        v=trials[op]
        count=dict(E=16,F=8,J=4,K=8,L=16).get(op,8)
        collect('pilot'+op,[(j,0,count) for j in dev[:144]],v,'scout4',pair=int(op!='base'))
if __name__=='__main__':pilot(sys.argv[1:])
