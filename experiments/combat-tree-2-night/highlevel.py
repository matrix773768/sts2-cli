"""Research only. Complete the remaining D2 references where possible.
One compact cache arena is reset across batches; budget counters persist."""
from tier2 import *
def run(tag='v16',dst='summit'):
    plan=get('terrace/plan.json')
    tasks=[]
    for r in rootset():
        for a in ['A','P']:
            f=OUT/f"inland/{r['rank']}-{a}.gz"
            if f.exists()and get(f)['census']['depth']<2:tasks.append((r,a))
    c={a:replace(Setup(**v),fuel=530000000,safety=42000000)for a,v in plan['arms'].items()}
    keep(dst+'/spec.json',dict(exe=pin(executable(tag)),arms={k:asdict(v)for k,v in c.items()},
                jobs=[[r['rank'],a]for r,a in tasks],stage=pin(OUT/'inland/spec.json')))
    def work(i,j,item):
        r,a=item;x=r['rank'];name=f'{dst}/{x}-{a}.gz'
        if not (OUT/name).exists():
            with service(tag)as h:
                v=folded(h,r,c[a],1)
                old=get('inland/'+x+'-'+a+'.gz')
                assert v['F']==old['F']
                save(name,v)
                q=v['census']
                print(x,a,q['depth'],q['stop'],q['menus'],q['elapsed']//10**6,flush=True)
    parallel(enumerate(tasks),4,work)
def final(tag='v16',dst='apex'):
    plan=get('summit/spec.json')
    r,=[r for r in rootset() if r['rank']=='163']
    c=replace(Setup(**plan['arms']['A']),fuel=1800000000)
    keep(dst+'/spec.json',dict(exe=pin(executable(tag)),cfg=asdict(c),stage=pin(OUT/'summit/spec.json')))
    with service(tag)as h:
        v=folded(h,r,c,1)
        o=get('summit/163-A.gz')
        assert o['R']==v['R'][:len(o['R'])] and v['F']==o['F']
        save(dst+'/163-A.gz',v)
        print(v['census'])
def merged(x,a):
    for folder in ('apex','summit','inland','terrace'):
        f=OUT/f'{folder}/{x}-{a}.gz'
        if f.exists():return get(f),folder
    raise ValueError(x)
def report(name='SUMMIT'):
    rows=[];out=[]
    for r in rootset():
        x=r['rank']
        for a in ('A','P'):
            v,where=merged(x,a);q=v['census'];d=decode(v)
            y=assess(x,v)
            i=d['j'];j=q['index']
            b=dict(rank=x,room=r['room'],arm=a,source=where,first=i,depth=q['depth'],selected=j,first_ns=d['total'],
              wall_ns=q['elapsed'],menus=q['menus'],raw=d['raw']+q['raw'],reuse=q['reuse'],epochs=q['refresh'],fuel=q['fuel'],fail=q['stop'])
            if q['depth']==2:
                b.update(change=int(i!=j),gap1=y[i]-min(y),gap2=y[j]-min(y),value1=d['quote']/1e9,
                    value2=q['price']/1e9,gain=y[i]-y[j],mae1=abs(d['quote']/1e9-y[i]),mae2=abs(q['price']/1e9-y[j]),
                    reach2=v['Y'][j][2]/1e12,term=v['Y'][j][3]/1e12,paid=v['Y'][j][4]/1e9)
            rows.append(b)
    for arm in ('A','P'):
        for room in ('Normal','Weak'):
            a=[t for t in rows if t['arm']==arm and t['room']==room]
            b=[t for t in a if t['depth']==2]
            v=dict(arm=arm,room=room,n=len(a),valid=len(b),flip=sum(t['change']for t in b),
                **{k:fmean(t[k]for t in b)for k in ('gap1','gap2','gain','mae1','mae2','reach2','term','paid','wall_ns')},
                longest=max(t['wall_ns']for t in a))
            out.append(v)
            print(arm,room,len(b),v['flip'],round(v['gain'],3),round(v['wall_ns']/1e9,2))
    table(name+'.csv',out);table(name+'-ROOTS.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
