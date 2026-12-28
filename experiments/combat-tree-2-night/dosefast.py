"""Factorized weights vs complete enumeration of those very same groups."""
from dosetest import *
def comp(arm,cfg):
    opt=dict(Class=16384,Dose=65536,Slow=65536,Pack=65536,Camp=16384)[arm]
    return replace(cfg,por=opt*1000+cfg.por)
def bench(dst='dose2',ref='dose1',tag='v58'):
    w=setup56();xs=panel()
    d=get(ref+'/plan.json');cs={a:comp(a,land(3,0,1)) for a in ('Class','Dose')}
    keep(dst+'/plan.json',dict(tag=tag,keys=KEYS,grid={k:asdict(v)for k,v in cs.items()},ref=ref))
    with service(tag)as h:
        for i,k in enumerate(KEYS.split(',')):
            g=admit(xs[k]['frame']);r=dict(code=g.code,state=g.init)
            for a in list(cs)[::1-2*(i%2)]:
                cfg=cs[a]
                name=f'{dst}/{k}-{a}.gz'
                if (OUT/name).exists():continue
                def req(flags=0):return send(h,'vine',r,*cfg.vec(512+flags),0,0,*g.init)
                scans=[req()['XA'][0]for _ in range(4)];v=req(2);scans.append(v['XA'][0])
                assert len(set((l[1],l[2],l[3])for l in scans))==1
                save(name,dict(data=v,scans=scans))
                print(k,a,round(v['XA'][0][1]/1e9,5),round(statistics.median(q[0]for q in scans)/1e6,2),flush=True)
def compare(dst='dose2',label='DOSE-FAST'):
    ref=get(dst+'/plan.json')['ref']
    result=[]
    for k in KEYS.split(','):
        x=get(f'{ref}/{k}-Class.gz')['data']
        y,z=[get(f'{dst}/{k}-{a}.gz')for a in ('Class','Dose')]
        assert x['XB']==y['data']['XB']
        votes=Counter(v[1]for v in x['XB'])
        lookup={v[0]:v[2]for v in x['XB']}
        mass=0;v=0
        for j,n,p in z['data']['XC']:
            assert votes.pop(j)==n and p==lookup[j]
            mass+=n;v+=n*p
        assert mass==16038 and not votes
        q=x['XA'][0][1]
        assert abs(q-v/mass)<1 and q==z['data']['XA'][0][1]
        a,b=(statistics.median(r[0]for r in w['scans'])/1e6 for w in (y,z))
        result.append(dict(rank=k,atoms=mass,reps=297,allWeight=1,proxy=1-297/mass,v=q/1e9,enumerate_ms=a,packed_ms=b,speed=a/b))
    print(len(result),statistics.median(q['speed']for q in result))
    table(label+'.csv',result)
def roster():
    return dict(Leaf=land(3,0,0),Tree=land(3,36000),Class=comp('Class',land(3,36000)),Dose=comp('Dose',land(3,36000)),
        Pack=comp('Pack',land(3,100000)),Camp=comp('Camp',land(3,100000)))
def play(dst='dose3',tag='v58',keys=KEYS):
    w=setup56();xs=panel();cfg=roster()
    keep(dst+'/plan.json',dict(tag=tag,keys=keys,arms={k:asdict(v)for k,v in cfg.items()},src=pin(HOME/'dosefast.py')))
    for j,k in enumerate(keys.split(',')):
        arms=list(cfg);at=j%len(arms)
        for a in arms[at:]+arms[:at]:
            name=f'{dst}/{k}-{a}.gz'
            if (OUT/name).exists():continue
            guard()
            with service(tag)as h,observe(tag)as u,closing(Life())as pr:
                v=live(h,pr,u,tag,xs[k],a,cfg[a],entry=admit)
                save(name,v)
                print(k,a,v.get('paid'),v.get('won'),round(v['whole']/1e6),len(v.get('calls',[])),[i for i,q in enumerate(v.get('steps',[]))if q['a']==82],flush=True)
                if not v['ok']:print(v.get('trace','?')[-600:],flush=True)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
