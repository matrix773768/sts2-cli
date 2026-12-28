from build5 import *
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
def line(parts):return (' '.join(map(str,parts))+'\n').encode()
@lru_cache(None)
def data5():
    assert get('origin.json')['data']==digest(PREV/'real/source.gz')
    return get(PREV/'real/source.gz')['rows']
def candidates5(split):
    assert split in ('fit','tune')
    return sorted([k for k,r in enumerate(data5())if r['split']==('fit','tune').index(split)],
            key=lambda i:number('order-5',data5()[i]['entry']))
def request(r,kind,count,cap=10,phases=8,fuel=0,fixed=None):
    return line(['teach5',*r['code'],*r['state'],number('travel',r['entry']),number('visit',r['entry']),
        number('label',kind,r['entry']),count,cap,phases,fuel,int(fixed!=None),*(fixed or [])])
def decode5(out):
    rows=[];reject=[]
    for l in out.splitlines():
        a=l.split();cmd=a[0]
        q=list(map(int,a[1:]))
        if cmd==b'H':
            assert len(q)==393
            rows.append(dict(h=q[:6],s=q[6:],acts=[]))
        elif cmd==b'A':rows[-1]['acts'].append(q)
        elif cmd==b'X':reject.append(q)
        elif cmd==b'F':stat=q
        elif cmd==b'Z':return dict(roots=rows,reject=reject,stats=stat,ns=q[0])
        else:raise ValueError(l[:145])
    raise ValueError('short')
def batch(ids,tag,shelf,kind,count,cap,phases,fuel):
    path=executable(tag)
    work=[(i,request(data5()[i],kind,count,cap,phases,fuel))for i in ids]
    name=f'{shelf}/{ids[0]}.gz'
    if (OUT/name).exists():
        v=get(name)
        assert v['ids']==ids
        return v['c']
    guard()
    b=elapsed()
    process=subprocess.run([path,G1],input=b''.join(x for _,x in work),stdout=-1,stderr=-1)
    packs=process.stdout.split(b'\nZ ')
    records=[];c=Counter()
    for k,((i,_),body,trail)in enumerate(zip(work,packs,packs[1:])):
        v=decode5((body if not k else body.split(b'\n',1)[1])+b'\nZ '+trail.split(b'\n',1)[0])
        records.append(v)
        c['steps']+=len(v['roots']);c['errors']+=len(v['reject'])
        c['cpp_ns']+=v['ns'];c['switch']+=v['stats'][0]
        for r in v['roots']:
            if not r['acts']:continue
            c['roots']+=1;a=r['acts']
            assert all(len(z)==12+count for z in a)
            c['labels']+=len(a);c['open']+=sum(1-z[5]for z in a)
            c['incomplete']+=sum(-1 in z[12:]for z in a)
    if process.returncode or len(records)!=len(ids):
        print('problem',ids[len(records):][:2],process.stderr[-490:])
        raise ValueError(len(records))
    save(name,dict(ids=ids,source=digest(path),kind=kind,records=records,c=c,count=count,cap=cap,phases=phases,fuel=fuel,seconds=elapsed()-b))
    return c
def collect(tag,shelf,split,kind,n,threads,count,cap,phases,fuel):
    begin=elapsed();ids=candidates5(split)[:n];group=24 if fuel==0 else 3
    parts=[ids[i:i+group]for i in range(0,len(ids),group)]
    save(shelf+'/plan.gz',dict(tag=tag,split=split,kind=kind,parts=parts,count=count,cap=cap,phases=phases,fuel=fuel))
    stats=Counter()
    with ThreadPoolExecutor(max_workers=threads)as ex:
        for k,v in enumerate(ex.map(lambda rows:batch(rows,tag,shelf,kind,count,cap,phases,fuel),parts)):
            stats.update(v)
            if k%40==0:print(k,len(parts),stats['labels'],round(elapsed()-begin,2))
    print(shelf,len(ids),stats,'wall',round(elapsed()-begin,2))
if __name__=='__main__':collect(*sys.argv[1:5],*map(int,sys.argv[5:]))
