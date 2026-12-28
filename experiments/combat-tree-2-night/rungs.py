"""Reconstruct budget checkpoints and root switches without planner access."""
from diagrind import *
def measures(v,j):
    m=dist2(v,j);row={}
    for x in 'turns attack heavy shuffle phase forced events policy paid future'.split():row[x]=m[x]
    for t in ['term','pending','group','fixed']:
        row[t]=sum(m[t+str(k)]for k in range(9))
    for i in range(1,9):
        p=m['reach'+str(i)]
        live=1-sum(m['term'+str(k)]for k in range(i))
        row[f'D{i}']=p;row[f'alt{i}']=m['alt'+str(i)]
        row[f'survive{i}']=live
        row[f'conditional{i}']=p/live if live>1e-8 else ''
    return row
def spread(vs):
    r={}
    for i in range(1,9):
        m=[z[f'D{i}']for z in vs]
        t=[z[f'conditional{i}']for z in vs if z[f'conditional{i}']!='']
        r.update({f'D{i}':fmean(m),f'median{i}':median(m),f'positive{i}':sum(w>0 for w in m),
                  f'live_n{i}':len(t),f'conditional{i}':fmean(t)if t else '',
                  f'alternatives{i}':fmean(z[f'alt{i}']for z in vs)})
    for x in 'term pending fixed group turns attack heavy shuffle phase forced events policy paid future'.split():
        r[x]=fmean(z[x]for z in vs)
    return r
def one(x,folder='ladder'):
    data=get(folder+'/'+x+'.gz')
    main=data['series'];hist=data['events'];log=data['source'];y=data['values'];orig=hist[0][6]
    n=main[0]['V'][0][-1];prior=hist[0];target=main[-1];moves=target['F']
    switches=[]
    for t,(q,a)in enumerate(zip(hist,log,strict=True)):
        assert q[0]==a[0]
        assert q[8]==q[10+q[6]]and q[8]<=min(q[10:])+1
        assert abs((q[10+q[7]]-q[8])-q[9])<=1
        assert q[4]>=prior[4]
        if q[6]!=prior[6]:
            assert a[0]>0 and a[0]!=3
            old,new=prior[6],q[6]
            switches.append(dict(rank=x,txn=t,work=q[4]/1e6,cause=classify(q,a,n,prior),
               layer=a[3],owner=a[1],slot=a[2],root=a[4],child_before=a[5],child_after=a[6],child_changes=a[7],
               limited_action=a[8],limited_node=a[9],old=old,new=new,old_gap=prior[9]/1e9,gap=q[9]/1e9,
               previous=prior[8]/1e9,price=q[8]/1e9,prior_now=q[10+old]/1e9,asym=int((prior[10+old]!=moves[old][8])!=
                   (new+10<len(prior)and prior[10+new]!=moves[new][8])),G1_delta=y[old]-y[new]))
        prior=q
    return main,hist,log,y,switches,orig
def report(folder='ladder',label='LADDER'):
    switches=[];rows=[];stats=[];mass=[];live=[];labels=[]
    for r in rootset(get(folder+'/spec.json')['role']):
        x=r['rank'];main,hist,log,y,flips,orig=one(x,folder)
        switches.extend(flips)
        for v,b in zip(main,BUDGETS,strict=True):
            t=v['count']
            assert v['signature']==sha(raw([hist[:t],log[:t]]))
            assert v['last']==hist[t-1]and b==v['budget']
            prev=[q for q in flips if q['txn']<t]
            q=gap(y,v)
            h=dict(rank=x,room=r['room'],budget=b)
            report=h|q|dict(better=y[orig]-q['real'],abs_price=abs(q['real']-q['price']),events=len(prev),
                            last_switch=(prev[-1]['cause']if prev else 'none'),last_deep=sum(x['child_changes']for x in prev))
            rows.append(report)
            for owner,j in [('selected',q['root']),('rival',q['second'])]:
                if owner=='rival' and q['root']==j:continue
                z=measures(v,j)
                assert abs(z['paid']+z['future']-v['F'][j][-1]/1e9)<1e-6
                mass.append(h|dict(side=owner,j=j)|z)
    for room in ('Normal','Weak'):
        for b in BUDGETS:
            rr=[z for z in rows if z['budget']==b and z['room']==room]
            for owner in ('selected','rival'):
                vs=[z for z in mass if z['budget']==b and z['room']==room and z['side']==owner]
                if vs:stats.append(dict(room=room,budget=b,side=owner,n=len(vs))|spread(vs))
            names='m first update added gap abs_price real regret better events open rollbacks work root_gen refine deeper broaden raw dfs por calls widen generation labour'.split()
            k=dict(room=room,budget=b,n=len(rr))
            labels.append(k|{n:fmean(z[n]for z in rr)for n in names})
            if room=='Normal':
                p=next(z for z in stats if z['room']==room and z['side']=='selected'and z['budget']==b)
                print(b,*[round(labels[-1][a],3)for a in ['m','real','better','events','abs_price','labour']],
                    *[round(p[x],3)for x in ['D2','D3','D4','group','term']])
    for suffix,items in [('',labels),('-ROOT',rows),('-FLIPS',switches),('-REACH',stats),('-MASS',mass)]:table(label+suffix+'.csv',items)
if __name__=='__main__':report(*sys.argv[1:])
