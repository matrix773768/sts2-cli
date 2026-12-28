"""Read-only post-hoc accounting of challenge failures and the FIRST departure of zero-line variants."""
from score7 import *
def width(n):
    return 'uncounted' if n==0 else 'one' if n==1 else '2-12' if n<=12 else '13-100' if n<=100 else '101+'
def pre(v,h):
    return [(r[1],r[2],r[3],r[14])for r in v['T'][:h]]
def zero(u,b):
    h=take(u)
    if h is None:return 'no takeover'
    assert u['T'][h][4]==3
    if len(b['T'])<=h or pre(u,h)!=pre(b,h):return 'earlier departure'
    assert u['T'][h][14]==b['T'][h][14]
    assert u['J7'][-1][16:19]==[0,0,0] and sum(x[3]for x in u['T'][h:])==0
    assert u['B'][0][0]<=b['B'][0][0] and u['B'][0][3]<=b['B'][0][3]
    return 'common prefix'
def diagnose():
    lock();n=completed();assert n==4096
    ch=defaultdict(Counter);ab=defaultdict(Counter);hp=[];drops=[];back=[]
    targets=['E-D','E-Q','J51-D','J173-D','E-W']
    branches=['E-H','E-Z','L-H','L-Z','E-F','L-F']
    for i in range(n):
        x=get(f'transfer/{i}.gz')['games']
        for label in targets:
            if label not in x:continue
            v=x[label]
            for j,m in zip(v.get('J7',[]),v.get('M7',[]),strict=True):
                assert m[:2]==j[:2]and j[1]==1 and j[2]in (0,1,5)
                key=label,'paid' if j[8]else 'free',width(j[14])
                assert (j[13]==0)==(j[14]==0)
                if not j[13]and j[8]==0:assert not j[2] and not j[11]
                assert j[11]>=j[10]>=j[9]>=j[8]*Q
                c=ch[key]
                c.update(calls=1,budget_ns=m[-1],nodes=m[2],rows=m[4],no_upper=int(j[16]==INF),
                      lower0=int(j[11]==0),finite=int(j[16]<INF),closed=int(j[16]==j[15]),
                      shadow=j[23],shadow_raise=int(j[11]>j[10]),direct=int(j[2]==1),fixed=int(j[2]==5),
                      passed_ns=m[-1]if j[2] else 0)
        for label in branches:
            if label not in x:continue
            u=x[label];b=x[label[0]+'-B'];stage=zero(u,b)
            a0,u0=flat(b),flat(u);gain=b['B'][0][0]-u['B'][0][0]
            c=ab[label,stage]
            c.update(games=1,changed=int(a0!=u0),plus=int(gain>0),minus=int(gain<0),paid=gain,
                drinks=u['B'][0][3]-b['B'][0][3],discard=sum(a in DROP for a in u0)-sum(a in DROP for a in a0),
                zero_visits=sum(y[5]for y in u.get('C7',[])),zero_proofs=sum(y[7]for y in u.get('C7',[])))
        hp.append(x['E-C']['B'][0][0]-x['E-H']['B'][0][0])
        drops.append(x['E-H']['B'][0][3]-x['E-C']['B'][0][3])
        back.append(x['E-H']['wall']-x['E-C']['wall'])
    work={v['name']:v for v in tab('WORK.csv')}
    pairs={v['name']:v for v in tab('PAIR.csv')if v['group']=='all'}
    for label in targets:
        a=Counter()
        for key,q in ch.items():
            if key[0]!=label:continue
            a.update(q)
        for key,col in [('calls','requests'),('rows','rows'),('direct','direct'),('fixed','frozen'),('closed','closed'),('finite','finite')]:
            assert a[key]==int(work[label][col])
        assert abs(a['budget_ns']/1e6-float(work[label]['new_ms']))<1e-5
    for label in branches:
        a=Counter()
        for key,q in ab.items():
            if key[0]==label:a.update(q)
        for key,col in [('games','pairs'),('drinks','dose_delta'),('changed','changed'),('plus','gain'),('minus','harm')]:
            assert a[key]==int(pairs[label][col])
        assert a['paid']==float(pairs[label]['mean'])*a['games']
    table('GATE.csv',[dict(arm=a,fee=f,width=w,**q)for (a,f,w),q in sorted(ch.items())])
    table('ZERO.csv',[dict(arm=a,prefix=f,**q)for (a,f),q in sorted(ab.items())])
    out=dict(arm='E-H',base='E-C',n=len(hp),paid=sum(hp),dose=sum(drops),ms=sum(back)/n/1e6,
        **interval([sum(hp[i::128])/32 for i in range(128)]))
    print(out)
    save('check/post.json',dict(gates=len(ch),origins=len(ab),descriptive=out))
if __name__=='__main__':diagnose()
