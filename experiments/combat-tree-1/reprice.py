"""Reprice the locked choice, holding it fixed across fresh outer shifts."""
from main_tree import *
from fractions import Fraction
def derive(h,u,v,r,a,n=64):
    salt=number('complete-verify',r['key'])
    if a in ['G1','E2']:
        z=root(v,r,a,n,shift=salt)
    elif a in SAMPLED:z=root(v,r,a,n,shift=salt)
    elif a[0] in 'WB':z=partial(u,r,a,salt,n)
    else:z=branch(h,r,a,salt,n)
    d=z['D'][0]
    if not d[8]:
        assert d[1]==1 or d[2]==0
    return z
def job(panel):
    cfg=checkplan()
    inp=roster() if panel=='eval' else pilot()
    def work(k):
        with service('massF') as h,service('massW') as u,service('massS') as v,service(Z3/'v1') as cold:
            for i,r in list(enumerate(inp))[k::6]:
                first=group(r,0) if panel=='eval' else {}
                for a in PANEL+(['D2','X2'] if panel=='legacy' else []):
                    name=f"{panel}/{r['rank']}-{a}.gz"
                    if (OUT/name).exists():continue
                    z=derive(h,u,v,r,a)
                    d=z['D'][0]
                    if first:
                        history=first[a]['steps'][0]
                        assert d[:8]==history[:8],(a,r['rank'])
                        if a not in ('G1','E2'):assert d[:10]==history[:10]
                    if a not in SAMPLED+['G1','E2']:
                        assert not d[22] and all(f[9]!=2 for f in z['F'])
                        if d[8]:assert abs(z['L'][0][-1]-d[9])<100
                    if 'Y' in z:
                        check=send(cold,'value',r,*r['state'],'price',1,64,number('complete-verify',r['key']),1<<d[2])
                        assert check['Q'][0][5:]==[x[1] for x in z['Y']]
                        if a not in SAMPLED+['E2']:assert not sum(y[-1] for y in z['Y'])
                    else:assert d[28]
                    save(name,z)
                print(panel,i,r['rank'])
    with ThreadPoolExecutor(6) as run:list(run.map(work,range(6)))
def reports():
    reports=[];actions=[];effects=[];levels=[]
    for panel,inp in [('legacy',pilot()),('eval',roster())]:
        for r in inp:
            key=dict(panel=panel,rank=r['rank'],room=r['room'],enemy=r['enemy'])
            entry={}
            for a in PANEL+(['D2','X2'] if panel=='legacy' else []):
                z=get(f"{panel}/{r['rank']}-{a}.gz")
                d=z['D'][0];y=z.get('Y',[])
                meta=dict(**key,a=a)
                rec=dict(**meta,ix=d[2],size=d[1],path=pathof(d),auto=d[8],quote=d[9]/1e9 if d[8] else None,
                         invalid=d[28],miss=sum(q[4] for q in y),hit=sum(q[3] for q in y),tickets=len(y),cost=sum(min(q[1:3])<0 for q in y))
                if y and not rec['cost']:
                    rec.update(first=mean(q[1] for q in y),frozen=mean(q[2] for q in y))
                    if d[8]:rec['optimism']=rec['frozen']-rec['quote']
                if 'L' in z:
                    ll=z['L'][0]
                    levels.append(dict(**meta,**{k+str(i):ll[j*5+i]/1e6 for j,k in enumerate(['reach','win','leaf','more']) for i in range(4)},
                                       turns=ll[20]/1e6,events=ll[21]/1e6,forced=ll[23]/1e6,singleton=ll[22]/1e6))
                for f in z['F']:
                    actions.append(dict(**meta,j=f[1],path=' '.join(map(str,f[2].to_bytes(f[3],'little'))),spent=f[4],draw=f[5],turn=f[6],
                         won=f[7],direct=f[8]/1e9,source=f[9],quote=f[10]/1e9))
                reports.append(rec);entry[a]=z
            for x,w,b,d in zip(*(entry[k]['F'] for k in ['G1','W0','W15','D1']),strict=True):
                assert x[:9]==w[:9]==b[:9]==d[:9]
                if not any(entry[k]['D'][0][28] for k in ['W0','W15','D1']):
                    assert d[-1]<=b[-1]+1<=w[-1]+2
                effects.append(dict(**key,j=x[1],direct=x[-1]/1e9,mu=w[-1]/1e9,partial=b[-1]/1e9,all=d[-1]/1e9,
                      drift=(w[-1]-x[-1])/1e9,upgrade=(w[-1]-b[-1])/1e9,ceiling=(w[-1]-d[-1])/1e9))
    table('REPRICE.csv',reports);table('ACTIONS.csv',actions);table('CONSISTENCY.csv',effects);table('MASS.csv',levels)
if __name__=='__main__':
    for a in sys.argv[1:]:reports() if a=='tables' else job(a)
