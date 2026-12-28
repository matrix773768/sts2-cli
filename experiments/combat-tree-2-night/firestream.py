"""Exact streamed quotes on fixed pre-reveal proposals. Prices are nonnegative integer milli-HP."""
from recast import *
from concurrent.futures import ThreadPoolExecutor
import time
from statistics import mean
import gzip
def read_start(k,t):
    v=get(f'stove4/{k}-Tree.gz');c=v['calls'][t]
    return v['initial'],v['steps'][c['index']]['s'],c
def identify(k,t,j,n):
    init,s,c=read_start(k,t)
    b=c['offers'][j];path=list(b[2].to_bytes(b[3],'little'))
    assert path[-1]==1+4*init['code'][3::6].index(249)
    return dict(k=k,t=t,j=j,n=n,path=path,s=s,init=init,fee=b[4])
def ask(h,r,a,b):
    v=r['init'];path=r['path']
    cf=land(3,0,1)
    payload=[*v['code'],*v['state'],*cf.vec(1024),0,0,*r['s'],len(path),*path,a,b]
    h.stdin.write('vine '+' '.join(map(str,payload))+'\n');h.stdin.flush()
    tag,n,d,fee,edges,values,p=h.stdout.readline().split()
    end,ns=h.stdout.readline().split()
    assert tag=='XS'and end=='Z'and int(n)==r['n'] and int(d)==78**int(n)
    assert r['fee']==int(fee) and len(p)==(b-a)*8
    cost=dict(start=a,end=b,n=b-a,fee=int(fee),edges=int(edges),values=int(values),ns=int(ns))
    return bytes.fromhex(p),cost
C1=[('2393',0,1,1),('2385',0,1,2),('2385',0,4,2),('2385',0,0,3),('2385',0,5,3),('2385',0,3,4)]
C2=[('7625',1,i,n) for i,n in [(0,3),(1,3),(4,2),(5,2),(6,3),(3,4)]]
def pilot(tag='v61',dst='cook0'):
    with service(tag)as h:
        for i,r in enumerate(C1):
            row=identify(*r);b=min(78**row['n'],32000)
            out,info=ask(h,row,0,b)
            print(r,b,info['ns']/b,int.from_bytes(out[:4],'big'))
            save(f'{dst}/{i}.gz',dict(info=info,sha=sha(out),case=row))
def freeze(dst='cook',tag='v61',mode='1'):
    rows=[identify(*r)for r in (C1 if mode=='1'else C2)]
    keep(dst+'/spec.json',dict(tag=tag,exe=pin(executable(tag)),steps=rows,block=100000,source=pin(HOME/'firestream.py'),unit='milliHP after command, uniform ordered ticket, big-endian unsigned 32'))
def pieces(spec):
    for i,r in enumerate(spec['steps']):
        d=78**r['n'];block=spec['block']
        for a in range(0,d,block):yield i,a,min(a+block,d)
def run(dst='cook',threads='6'):
    spec=get(dst+'/spec.json');tag=spec['tag'];assert pin(executable(tag))==spec['exe']
    slices=list(pieces(spec))
    def part(j):
        n=0
        with service(tag)as h:
            for serial in range(j,len(slices),int(threads)):
                guard()
                i,a,b=slices[serial];r=spec['steps'][i]
                f=OUT/dst/f'q{i}/{a}'
                if f.with_suffix('.json').exists():continue
                start=time.perf_counter_ns()
                data,cost=ask(h,r,a,b)
                check=save(f.with_suffix('.gz'),data)
                save(f.with_suffix('.json'),dict(cost,sha=check,wall=time.perf_counter_ns()-start))
                n+=b-a
                if not serial%40:print(serial,len(slices),i,a,cost['ns']/cost['n'],flush=True)
        return n
    at=time.perf_counter()
    with ThreadPoolExecutor(int(threads))as pool:
        count=sum(pool.map(part,range(int(threads))))
    print(count,time.perf_counter()-at)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
