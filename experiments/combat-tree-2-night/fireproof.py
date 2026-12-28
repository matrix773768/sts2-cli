"""Enumerated product-law witness and independent weight reconstruction."""
from firestream import *
import struct,itertools,math
def cell(vec,b):
    target=tuple(x%b for x in vec)
    mult=math.prod(sum(z%b==j for z in range(78))for j in target)
    code=sum(x*b**j for j,x in enumerate(target));c=code
    for j,x in enumerate(vec):
        bucket=list(range(x%b,78,b))
        c//=b
        assert x==bucket[(31*code+11*c+37*j+13*(code//(j+2)))%len(bucket)]
    return target,mult
def pickroot(h,k,t,arm):
    init,s,q=read_start(k,t)
    cf=replace(engines()[arm],depth=1,fuel=0)
    v=quote2(h,init,cf,2|8|32,s)
    return v
def direct(h,row):
    n=row['n'];t=row['t'];k=row['k'];j=row['j']
    out=[]
    for arm in ['Tree','Dense']:
        v=pickroot(h,k,t,arm)
        b=(78 if n==1 else ([0,0,8,6,5]if arm=='Tree'else[0,0,12,8,6])[n])
        f=v['F'][j]
        assert list(f[2].to_bytes(f[3],'little'))==row['path'] and f[-2]==1 and f[4]==row['fee']
        w={q[0]:q[5:]for q in v['K']}
        groups={};by={}
        for q in v['O']:
            if q[0]!=0 or q[1]!=j:continue
            s=w[q[11]]
            assert s[380]==195 and q[5]==0 and q[13]==q[14]
            rank=tuple(a-1 for a in s[381:381+n])
            ticket=sum(x*78**(n-1-i)for i,x in enumerate(rank))
            num=struct.unpack('<d',struct.pack('<Q',q[-1]))[0]*78**n
            assert abs(num-round(num))<1e-7 and num>0
            if ticket not in by:
                assert q[2]>=0 and abs(num-1)<1e-8 and q[11]==q[12]
                key,size=cell(rank,b)
                assert key not in groups;groups[key]=ticket
                assert q[13]%1000000==0
                by[ticket]=[size,q[13]//1000000,1]
            else:
                assert q[2]==-2 and q[12]>1_000_000_000 and by[ticket][1]*1000000==q[13]
                by[ticket][2]+=round(num)
        assert len(groups)==b**n==len(by)
        assert sum(t[0]for t in by.values())==78**n and all(t[0]==t[2]for t in by.values())
        quote=sum(z*p for z,p,_ in by.values())/(1000*78**n)+row['fee']
        assert abs(f[-1]/1e9-quote)<1e-8
        out.append((arm,quote,by))
    return out
def digest_chunks(dst,spec,i,subsets):
    import numpy as np
    n=spec['steps'][i]['n'];den=78**n
    stats=Counter();vmin=float('inf');vmax=0
    tickets=set().union(*(set(v)for _,_,v in subsets))
    checked=set()
    for j,a,b in pieces(spec):
        if j!=i:continue
        path=OUT/dst/f'q{j}/{a}'
        m=get(path.with_suffix('.json'))
        f=path.with_suffix('.gz')
        assert pin(f)==m['sha'] and stats['n']==a and (m['start'],m['end'])==(a,b)
        x=np.frombuffer(gzip.decompress(f.read_bytes()),dtype='>u4')
        assert len(x)==b-a
        stats.update({k:m[k]for k in ('n','edges','values','ns','wall')})
        stats['price']+=int(x.sum(dtype=np.uint64))
        vmin=min(vmin,int(x.min()));vmax=max(vmax,int(x.max()))
        for t in tickets:
            if a<=t<b:
                for _,_,by in subsets:
                    if t in by:assert by[t][1]==x[t-a],(t,by[t],x[t-a])
                checked.add(t)
    assert stats['n']==den and checked==tickets
    return stats|dict(max=vmax,min=vmin,checked=len(checked))
def summary(dst='cook,cook2',label='STOKE-SCAN'):
    rows=[]
    with service('v60')as h:
        for d in dst.split(','):
            spec=get(d+'/spec.json')
            for i,r in enumerate(spec['steps']):
                guard();n=r['n']
                arms=direct(h,r)
                stats=digest_chunks(d,spec,i,arms)
                v=stats['price']/1000/stats['n']+r['fee']
                for arm,y,src in arms:
                    rows.append(dict(rank=r['k'],turn_index=r['t'],candidate=r['j'],word=' '.join(map(str,r['path'])),draws=n,arm=arm,
                        atoms=stats['n'],quotes=stats['values'],trials=stats['edges'],reps=len(src),proxy=1-len(src)/stats['n'],
                        estimate=y,full=v,error=y-v,minimum=stats['min']/1000,maximum=stats['max']/1000,
                        sum_worker_s=stats['ns']/1e9,checked=stats['checked']))
                print(d,i,n,round(v,4),[round(y-v,3)for a,y,_ in arms],flush=True)
    table(label+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
