"""Consistent per-trajectory accounting and paired donor resampling."""
from lab11 import *
import numpy as np
def sample(r,g='hard'):
    return read(H/f'panel-{g}.gz')[r][0]
def getfight(i,k,m,paired=False):
    if k=='cross':return read(W/k/m/(i+'.gz'))
    return read(W/(k+str(paired))/m/(i+'.gz'))
def balanced(rows,cells,rep=10000):
    # matrix rows = independent donors. Missing donor x cell contributes no denominator.
    d=sorted({t[0]for t in rows});n=len(d);p=len(rows[0][2])
    a=np.zeros((n,len(cells),p));q=np.zeros((n,len(cells)))
    for key,c,y in rows:
        i,j=d.index(key),cells.index(c)
        a[i,j]+=y;q[i,j]+=1
    a/=np.maximum(q,1)[:,:,None];q=q>0
    assert q.any(axis=0).all()
    per=a.sum(0)/q.sum(0)[:,None]
    b=np.random.default_rng(11021).multinomial(n,np.full(n,1/n),size=rep)
    num=(b@a.reshape(n,-1)).reshape(rep,len(cells),p);den=b@q
    ok=(den>0).all(1)
    boots=(num[ok]/den[ok,:,None]).mean(1)
    low,high=np.quantile(boots,[.025,.975],axis=0)
    return per.mean(0),low,high,per,len(d),int(rep-ok.sum())
def fields(arms,hard=True):
    return [(m,'Plan') for m in arms if m not in ('Plan','NB','BN')]+[('KB',m)for m in ['P','T','Extra2','KA','K0'] if m in arms]+[('PNew','Compat'),('PlanE','KB'),('All','KB')]
def compare(x,arms,cells=CELLS):
    v={(r['id'],r['method']):r for r in x}
    ids=list(dict.fromkeys(r['id']for r in x));out=[]
    for m,b in fields(arms):
        pairs=[(v[k,m],v[k,b]) for k in ids]
        rows=[(a['donor'],a['cell'],[a['hp']-z['hp'],100*(a['win']-z['win'])])for a,z in pairs]
        mu,lo,hi,g,don,miss=balanced(rows,cells)
        d=np.array([a['hp']-z['hp']for a,z in pairs])
        living=[a['hp']-z['hp']for a,z in pairs if a['win']and z['win']]
        out.append(dict(a=m,b=b,n=len(pairs),donors=don,empty=miss,hp=mu[0],lo=lo[0],hi=hi[0],pp=mu[1],pplo=lo[1],pphi=hi[1],
          saved=sum(a['win']>z['win']for a,z in pairs),lost=sum(a['win']<z['win']for a,z in pairs),living=len(living),survivor=np.mean(living)if living else '',
          better=sum(d>0),worse=sum(d<0),same=sum(d==0),worst=int(d.min()),best=int(d.max()),
          ratio=sum(a['seconds']for a,z in pairs)/sum(z['seconds']for a,z in pairs),**{c:g[k,0]for k,c in enumerate(cells)}))
    return out
def stats(x,arms,cells=CELLS):
    y=[];v={r['id']:r for r in x if r['method']=='P'}
    for m in arms:
        a=[r for r in x if r['method']==m];b=[v[z['id']]for z in a]
        seconds=np.array([z['seconds']for z in a])
        ratios=seconds/np.array([r['seconds'] for r in b])
        total,_,_,g,n,_=balanced([(r['donor'],r['cell'],[r['hp'],100*r['win'],r['drinks'],r['paid']])for r in a],cells,200)
        y.append(dict(method=m,N=len(a),donors=n,hp=total[0],pct=total[1],wins=sum(r['win']for r in a),drinks=total[2],paid=total[3],
            seconds=seconds.sum(),mean=seconds.mean(),p50=np.median(seconds),p95=np.quantile(seconds,.95),worst=seconds.max(),
            avgP=ratios.mean(),peakP=ratios.max(),above20=sum(ratios>20),slowest=a[int(seconds.argmax())]['id'],
            **{c:g[k,0]for k,c in enumerate(cells)},**{c+'win':g[k,1]for k,c in enumerate(cells)}))
    return y
def first(z):
    for l in z['result']['world']['search_log']:
        f=l['f6']
        if 'base'in f.get('result7',{}):return l['step'],f['offer']['words'],f['pick']
def diff(z,v):
    a,b=[w['result']['world']['tape']for w in [z,v]]
    return next((i for i,(p,q)in enumerate(itertools.zip_longest(a,b))if p!=q),-1)
def active(z):
    return z['control']['whole']*1.e-9 if 'control'in z else z['result']['wall']
def tall(z):
    t=Counter()
    if 'control'in z:return t
    x=z['result'];w=x['world'];s=x['result'];r=x['f11']
    t['roots']=len(w['search_log']);t['prior']=r.get('prior_rows',0);t['tie_trunk']=r.get('tie_trunk',0)
    t['outsideFallback']=s['outside_fallbacks'];t['actorFallback']=s['actor_fallback']
    for k,v in s['native_profile'].items():
        if k.endswith('_ns'):t['raw_'+k]+=v
    for v in s['host']['C_score'].values():t.update(v)
    for row in x['models11'].values():t.update({('evidence_used' if k=='used'else k):v for k,v in row.items()})
    for l in w['search_log']:
        t['generation_ns']+=l['generation_ns']
        f=l.get('f6',{});a=f.get('result7',{});steps=a.get('steps',[])
        t['menu_ns']+=f.get('menu_ns',0);t['options']+=l['count']
        t['offers']+=f.get('offers',0);t['multi']+=int(f.get('offers',0)>1)
        t['early']+=int(len(steps)==1);t['eligible']+=int('base'in a)
        t['confirm']+=int(len(steps)>2);t['activePick']+=int(f.get('pick',0)>0)
        paid=False;decision=False
        for k,(step,trial)in enumerate(zip(steps,f.get('network7',[]),strict=True)):
            dep=step['job']['depth'];net=trial[0]
            t['stage'+str(k)+'_ns']+=sum(net[2:])+trial[1]
            t['post_ns']+=trial[1]
            t['c'+str(dep)]+=step['cCount']
            t['trials']+=net[1];t['steps']+=step['n']
            t['reuse'+str(dep)]+=sum(link[0]=='C' for link in step.get('source',[]))
            for j,row in enumerate(step['evidence']):
                t['terminal']+=sum(r.get('hp')is not None for r in row)
                t['unsupported']+=sum('error'in r for r in row)
                if dep and step['values'][j]is not None and any(r.get('hp')is None for r in row):
                    paid=True;h=step['job']['indices'][j]
                    decision|='base'in a and a['values'][h]is not None and (dep==1 or a['reason']=='contest')
        t['priced']+=paid;t['used']+=decision
        if f.get('offer'):assert f['commit']==f['offer']['words'][f['pick']]
    return t
def account(g,front,back,cold,tag):
    arms=verify('CONFIRM')[g];panel=read(H/f'panel-{g}.gz')
    x=[];clocks=[];counts={m:Counter()for m in arms};cells=CELLS if g=='hard'else ('1Weak','1Normal','2Weak','2Normal')
    for z in range(2):
        d,e=[read(H/f'matches/{k}{z}/order.json')for k in (front,back)]
        assert d['arms']==e['arms']==arms and d['reverse']!=e['reverse']
        assert [r[1:3]for r in d['order']]==[r[1:3]for r in reversed(e['order'])]
        for i in [d,e]:
            for m in arms:
                vals=[l[-1][2]for l in i['order']if l[2]==m]
                clocks.append(dict(part=z,reverse=i['reverse'],method=m,warm=next(p[0][2]for p in i['warm']if p[0][1]==m),
                   first=vals[0],n=len(vals),active=sum(vals),prepare=i['ready']/1e9,online=i['online']/1e9,total=i['total']/1e9))
    for i,(r,b)in enumerate(panel):
        key=r['id'];z=i%2
        proof=read(W/(cold+str(z))/(key+'.gz'))
        for m,row in zip(arms,proof['rows'],strict=True):
            assert row['id']==key and row['mode']==m
            w,v=[getfight(key,k,m,z)for k in (front,back)]
            f=active(w);btime=active(v);counts[m].update(tall(w))
            x.append(dict(id=key,donor=r['donor'],cell=r['cell'],method=m,hp=row['hp'],win=int(row['hp']>0),
                         paid=row['paid'],drinks=row['drinks'],discard=row['discard'],seconds=(f+btime)/2,
                         forward=f,backward=btime,proof=row['shared'],sha=row['receipt']))
    c=compare(x,arms,cells);y=stats(x,arms,cells)
    for k,t in [('FIGHTS',x),('PAIRS',c),('SCORES',y),('CLOCK',clocks)]:table(tag+k,t)
    names=sorted(set().union(*(set(a)for a in counts.values())))
    table(tag+'COST',[dict(method=m,**{k:q[k]for k in names})for m,q in counts.items()])
    print(tag,[(q['method'],round(q['hp'],3),q['wins'],round(q['seconds'],1))for q in y])
def cross():
    panel=read(H/'panel-hard.gz');x=[]
    for i,(r,b)in enumerate(panel):
        k=r['id'];z=i%2
        a,v=[getfight(k,'forward',m,z)for m in ['Plan','KB']]
        nb,bn=[getfight(k,'cross',m)for m in ['NB','BN']]
        pr=read(W/'recheck'/(k+'.gz'))
        assert [row['hp']for row in pr['rows']]==[w['result']['world']['settled'][0]['hp']for w in [nb,bn]]
        j,l=first(a),first(v);assert (not j and not l)or j[:2]==l[:2]
        assert j==first(bn)and l==first(nb)
        if j==l:assert diff(a,nb)==diff(v,bn)==-1
        b,n,u,t=[w['result']['world']['settled'][0]['hp']for w in (a,v,nb,bn)]
        x.append(dict(id=k,cell=r['cell'],donor=r['donor'],step=-1 if not j else j[0],firstDiff=diff(a,v),changed=int(j!=l),
                    BB=b,NN=n,NB=u,BN=t,net=n-b,first=(u-b+n-t)/2,later=(t-b+n-u)/2,interaction=n-u-t+b))
    table('CROSS',x)
    names=['net','first','later','interaction']
    a,b,c,_,n,d=balanced([(r['donor'],r['cell'],[r[k]for k in names])for r in x],CELLS)
    assert abs(a[0]-a[1]-a[2])<1.e-9
    table('ALLOCATION',[dict(scope=k,n=n,mean=u,lo=v,hi=w,empty=d)for k,u,v,w in zip(names,a,b,c)])
    print(a,b,c)
if __name__=='__main__':
    if sys.argv[1]=='hard':account('hard','forward','backward','cold','')
    elif sys.argv[1]=='short':account('short','brief','check','light','SHORT_')
    else:cross()
