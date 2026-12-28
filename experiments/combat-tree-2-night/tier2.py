"""Fixed-menu, fixed-leaf D2. Streaming reference stores only the D1 frontier."""
from target2 import *
TOTAL='depth index price elapsed fuel stop menus raw refresh reuse parents skipped commits gen law prep net calls hits'.split()
def folded(h,r,cfg,flags=0):
    v=send(h,'level',r,*cfg.vec(flags))
    b=v['B'][0];t=dict(zip(TOTAL,b,strict=True))
    d=decode(v);assert d['sampled']==0
    if t['depth']==2:
        assert len(v['Y'])==d['m'] and min(q[1]for q in v['Y'])==b[2]
        assert all(0<=z[2]<=10**12 and 0<=z[3]<=10**12 and z[4]<=z[1]+1 for z in v['Y'])
        assert d['finished']==1
    else:
        assert not v.get('Y',[])and (b[1],b[2])==(d['j'],d['quote'])
    v['census']=t
    return v
def check(f,t):
    assert [q[:9]for q in f['F']]==[q[:9]for q in t['F']]
    d=f['census'];h=decode(t)
    assert d['depth']==h['finished']==2 and d['price']==h['quote']and d['index']==h['j']
    assert [q[1]for q in f['Y']]==[q[-1]for q in t['F']]
    for j,_,mass,done,fee in f['Y']:
        u=dist2(t,j)
        assert abs(mass/1e12-u['reach2'])<3e-10
        assert abs(done/1e12-sum(u['term'+str(i)]for i in range(9)))<3e-10
        assert abs(fee/1e9-u['paid'])<4e-8
def test():
    with service('v16')as h:
        for r in rootset(['30210','4658','5777','32122','14761','226','10097']):
            for a in ['D2','P32']:
                c=handle(a)
                v=folded(h,r,c,1)
                # Partial protected stage(s) roll back to the last complete layer.
                for budget in (1,decode(v)['extra_fuel']//1000+2):
                    f=folded(h,r,replace(c,fuel=budget))
                    assert f['census']['depth']<=v['census']['depth']
                if v['census']['depth']==2:
                    u=quote2(h,r,c)
                    if decode(u)['finished']==2:check(v,u)
                    if r['rank']in ('30210','4658') and a=='D2':
                        old=get('base/'+r['rank']+'-D2.gz')['run']
                        assert old['F']==u['F']
            print(r['rank'],'checked')
def runs(tag='v16'):
    arms={k:Setup(0,w,2,0,6000000,0,400000) for k,w in [('A',0),('P',3)]}
    rows=rootset();src='terrace'
    keep(src+'/plan.json',dict(keys=[r['rank']for r in rows],tag=tag,exe=pin(executable(tag)),arms={k:asdict(c)for k,c in arms.items()}))
    def work(i,j,r):
        x=r['rank']
        with service(tag)as h:
            for a,c in arms.items():
                f=f'{src}/{x}-{a}.gz'
                if (OUT/f).exists():continue
                y=folded(h,r,c,1)
                if a=='P':
                    s=get(f'matrix/v3/{x}-D2p.gz')
                    if decode(s)['finished']==2:check(y,s)
                save(f,y);q=y['census']
                print(x,a,q['depth'],q['stop'],q['menus'],q['elapsed']//10**6,flush=True)
    parallel(enumerate(rows),4,work)
def report(src='terrace'):
    out=[];report=[]
    for x in get(src+'/plan.json')['keys']:
        for arm in ['A','P']:
            v=get(src+'/'+x+'-'+arm+'.gz');d=decode(v);k=v['census'];y=assess(x,v)
            m=get(f'matrix/v3/{x}-D2p.gz')if arm=='P'else None
            z=dict(rank=x,arm=arm,room=oldrows()[x]['room'],D1=d['j'],g1=y[d['j']],charge=d['fee'],value=d['quote']/1e9,base_sample=d['total']/1e6,**k)
            if m:z['former']=decode(m)['finished']
            if k['depth']==2:
                j=k['index'];b=v['Y'][j]
                z.update(real=y[j],shift=y[d['j']]-y[j],flip=int(j!=d['j']),reach=b[2]/1e12,done=b[3]/1e12)
            out.append(z)
    for a in ('A','P'):
        for group in ['Normal','Weak']:
            r=[v for v in out if v['room']==group and v['arm']==a]
            s=[v for v in r if v['depth']==2];n=len(s)
            stats=dict(arm=a,room=group,inputs=len(r),D1=sum(t['depth']>=1 for t in r),D2=n,
                prev=sum(t['former']==2 for t in r)if a=='P'else '',flips=sum(t['flip']for t in s),
                cls_move=fmean(t['shift']for t in s),mean_ms=fmean(t['elapsed']for t in s)/1e6,
                max_ms=max(t['elapsed']for t in r)/1e6,hits=sum(t['reuse']for t in s),total=sum(t['parents']for t in s))
            report.append(stats);print(stats)
    table('TERRACE.csv',report);table('TERRACE-DETAIL.csv',out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
