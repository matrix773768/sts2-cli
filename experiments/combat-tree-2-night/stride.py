"""Ablations on fixed public roots. Keep base and incremental proposals separable."""
from outdev import *
def nominees():
    data={}
    for name,w,g,m in [('orig',10,4,10),('single',3,4,10),('sweep',13,4,10),('rich',14,4,10),('mid',15,4,10),
                       ('zero',10,0,10),('six',10,6,10),('hand',10,8,10),('mini',10,9,10),('high',10,10,10),
                       ('step',10,4,19),('next',10,4,23),('cycle',10,4,16),('aim',10,4,11)]:
        data[name]=search(w=w,d=7,cost=100000,group=g,mode=m)
    return data
def run():shoot(nominees(),'v11','stride','tune',6)
def test():
    with service('v11')as h,service('v10')as ref:
        for r in rootset(['17986','30210','27010','5777','21450']):
            for a in ['orig','step','rich','sweep','mini','single']:
                c=nominees()[a];v=quote2(h,r,c,flags=37 if r['rank']=='5777' else 33)
                if a=='orig':
                    w=quote2(ref,r,c)
                    assert [f for f in v['F']if f[0]==0]==w['F']and v['M']==w['M']
                for i in range(len(v['M'])):dist2(v,i)
                t=v['U'][-1]
                assert t[6]==decode(v)['j'] and t[8]==decode(v)['quote']
            print(r['rank'],'ok')
def brief(src='stride',role='tune',name='STRIDE',room='Normal'):
    rows=[];out=[]
    for a in get(src+'/spec.json')['grid']:
        for r in rootset(role):
            k=r['rank']
            v=get(f'{src}/{k}-{a}.gz');d=decode(v);j=d['j'];reach=dist2(v)
            m=v['V'][0][-1]
            y=[fmean(q)for q in ys(v)]if 'Y'in v else assess(k,v)
            q=[f[-1]/1e9 for f in v['F']]
            assert len(y)==len(q)
            b=min([i for i in range(len(q))if i!=j],key=q.__getitem__,default=j)
            rows.append(dict(rank=k,room=r['room'],arm=a,win=j,runner=b,m=m,n=len(q),loss=y[j],regret=y[j]-min(y),basis=min(y[:m]),mae=abs(q[j]-y[j]),gap=q[b]-q[j],real_gap=y[b]-y[j],extra=j>=m,
                wall=d['total']/1e6,first=d['extra_first']/1e6,D1=d['finished'],stop=d['issue'],**{x:reach[x] for x in 'reach1 reach2 reach3 reach4 reach5 reach6 alt2 alt3 attack heavy shuffle phase'.split()},
                terminal=sum(reach['term'+str(i)]for i in range(9)),group=sum(reach['group'+str(i)]for i in range(9)),other=dist2(v,b)['reach2'],raw=d['raw'],menus=d['work'],edges=d['edges'],calls=d['calls'],used=d['extra_fuel']/1e6))
        sub=[r for r in rows if r['arm']==a and r['room']==room]
        keys='loss regret mae real_gap D1 reach2 reach3 reach4 terminal group other wall used'.split()
        print(a,' '.join(f'{fmean(r[k]for r in sub):.3f}' for k in keys))
        for roomtype in sorted(set(r['room']for r in rows)):
            z=[r for r in rows if r['arm']==a and r['room']==roomtype]
            out.append(dict(room=roomtype,arm=a,count=len(z),**{k:fmean(r[k]for r in z)for k in tuple(z[0])[5:]}))
    if name!='no':
        table(name+'.csv',out);table(name+'-ROOTS.csv',rows)
    return rows
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
