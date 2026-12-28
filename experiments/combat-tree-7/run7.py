"""Frozen controllers: new per-game state. Commitment always precedes physical revelation."""
from tools7 import *
def param(pre=0,post=0,depth=2,atoms=760,style=3,share=15,look=0,calls=0,near=65,tries=5,pre_ok=2,post_ok=0,target=0,gate=0):
    return [pre,post,depth,atoms,style,share,look,calls,near,tries,pre_ok,post_ok,target,gate]
def game(p,r,key,u,b=58,m=0,log=1,s=None,turn=2):
    args=[*old.cfg(m,b),*u,key,log,int(s!=None)]
    if s!=None:args.extend([*s,turn])
    v=ask(p,r,'game7',args);check(v,s is None);return v
def take(v):return next((t[0]for t in v['T']if t[4]),None)
def check(v,terms=True):
    if terms:assert old.check(v)
    assert not v.get('F7')
    bills=v.get('M7',[]);receipts=v.get('J7',[]);plan=v.get('K7',[])
    h=take(v)
    assert len(plan)==(len(v['T'])-h if h!=None else 0)
    for j,m in zip(receipts,bills,strict=True):
        assert len(j)==25 and len(m)==21 and j[0:2]==m[:2] and j[15]<=j[16] and j[9]<=j[10]<=j[11]
        assert (not j[2])==bool(j[3])
        if j[2]:
            assert h==j[0] and j[16]<INF and j[17]<j[24] and j[16]<=(j[11]if j[2]in (1,5)else j[15])
            if j[2]==1:assert j[10]>j[16]
            if j[2]==5:assert j[10]<=j[16]<j[11]
            if terms:assert sum(t[3]for t in v['T'][h:])<=j[17]
    turn=1
    for i,t in enumerate(v['T']):
        assert len(t)==18 and t[0]==i and t[11]==sum(m[2]for m in bills if m[0]==i)
        if terms:
            assert t[7]==turn and t[16]==(v['T'][i+1][14]if i+1<len(v['T'])else v['B'][0][2])
        turn+=t[8]
        if h!=None and i>=h:
            k=plan[i-h];assert t[4]==(receipts[-1][2]if h==i else 2)
            assert t[2]==1 and t[1]==k[3]and i==k[0] and t[3]==t[13]and k[4]<=k[5]<INF
            if i>h:
                y=plan[i-h-1];assert k[1]==y[1]-1 and k[2]==y[2]-v['T'][i-1][8]
        else:assert not t[4]
def pair(b,v):
    h=take(v)
    assert old.tape(b)[:h]==old.tape(v)[:h]
    if h==None:assert b['B']==v['B']
    else:
        assert b['T'][h][14]==v['T'][h][14]
        j=v['J7'][-1]
        if j[1]:assert j[6:9]==b['T'][h][1:4]
    return h
def trace(tr,r,key,v):
    x=old.ask(tr,r,'trace',[key,*sum(old.tape(v),[])])
    assert x['C']==[[z[3],z[15]]for z in v['T']]and x['B']==[v['B'][0][1:3]]
    assert all(code(s)==t[14]for s,t in zip(x['S'],v['T'],strict=True))
    return x['S']
def samples():
    return dict(base=param(),basic=param(post=8500,near=97),cut=param(post=8500,style=15,target=1,near=97),
        alt=param(post=19500,style=15,target=3,near=97),fix=param(post=23800,look=3,calls=4,near=97),
        stronger=param(post=64000,depth=3,look=3,calls=8,near=97),early=param(pre=4500,near=55,pre_ok=3),
        joint=param(pre=2200,post=15000,style=15,look=2,calls=2,near=70,pre_ok=2,target=3,gate=4))
def examples(tag):
    pins();out=[];items=samples()
    with serve(tag)as p:
        for lab,r,s,b,(l,h)in diag():
            games={}
            for name,params in items.items():
                v=game(p,r,0,params,b,log=1,s=s)
                games[name]=v
                if name=='base':continue
                u=v['T'][0];z=v.get('J7',[])
                if z:
                    j=z[-1];assert j[16]>=l and j[15]<=h
                out.append(dict(label=lab,kind=name,base=b,source=u[4],first=u[1] if u[4]else '',nodes=u[11],time_ms=v['wall']/1e6,
                       price=ratio(j[16])if z else '',minimum=ratio(j[15])if z else '',incumbent=ratio(j[10])if z else '',
                       policy=ratio(j[11])if z else '',fixed_calls=sum(y[23]for y in z)))
            print(lab,[(name,v['T'][0][4])for name,v in games.items()if v['T'][0][4]])
            save(f'examples/{tag}/{lab}.gz',dict(games=games,inputs=items))
    table('EXAMPLES'+tag+'.csv',out)
if __name__=='__main__':examples(sys.argv[1])
