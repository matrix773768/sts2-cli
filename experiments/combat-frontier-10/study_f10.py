"""Root-equal development measurements. No use for training or seed selection."""
from net_f10 import *
from vectors10 import load,vec,read
def avg(x):return round(st.fmean(x),6)
def measurements(stage,items=None):
    results={}
    for a in (items if items!=None else get(W/'jobs'/(stage+'.gz'))):
        k=a['root'];d=get(W/'labels'/stage/(k+'.gz'));assert d['request']==sig(a)
        cols={(v['a'],v['u']):v['hp']for v in d['records']}
        results[k]={i:np.array([cols[i,j]for j in range(a['columns'])])for i in a['indices']}
    return results
def gap(y,i,j):return float(np.mean(y[i]-y[j]))
def groups(r):
    return ['all',r['cell'],r['support'],'turn1'if r['turn']==1 else 'turn2-4'if r['turn']<=4 else 'turn5+']+[k for k in ('multiple','reveal','growth','potion')if r[k]]
def metrics(r,v,y):
    order=sorted(y,key=lambda k:(-round(float(v[k]),5),r['words'][k]))
    a,b=order[:2];ij=list(itertools.combinations(order,2));actual=[gap(y,i,j)for i,j in ij]
    pred=[float(v[i]-v[j])for i,j in ij]
    bad=gap(y,a,b);p=r['methods']['Plan'];diff=gap(y,a,p)
    return dict(mae=avg(abs(t-d)for t,d in zip(pred,actual)),
         near=avg(abs(d)<=.5 for d in actual),direction=avg(int(d>.5)for d in actual),
         severe=avg(d<=-5 for d in actual),severePick=int(diff<=-5),
         change=int(a!=p),vsPlan=diff,top=gap(y,a,b),estimate=pred[0],
         highWrong=int(pred[0]>=5 and bad<=-5),extrapolate=int(choose(r['words'],v) not in y),
         picked=a,runner=b,se=round(float(np.std(y[a]-y[b],ddof=1)/2),4))
def mean(s):
    z={k:avg(t[k]for t in s)for k in s[0]if k not in ('picked','runner')}
    z['direction']=round(z['direction']/(1-z['near']),6) if z['near']<1 else ''
    return z
def noise(y,meta):
    data=measurements('noise');res=[]
    for k,y2 in data.items():
        ds=[(gap(y[k],i,j),gap(y2,i,j))for i,j in itertools.combinations(y2,2)]
        res.append(dict(root=k,n=len(ds),near=avg(abs(a)<=.5 for a,b in ds),sign=avg(np.sign(a)==np.sign(b)for a,b in ds),
            strictOpp=avg(a*b<0 for a,b in ds),ambig=avg(abs(a)<=.5 or abs(b)<=.5 for a,b in ds),
            directOpp=avg(a*b<0 and min(abs(a),abs(b))>.5 for a,b in ds),mae=avg(abs(a-b)for a,b in ds)))
    table('REPEAT',res)
    return {r['root']:('unstable' if x['strictOpp']else 'other-repeat') for r in meta for x in res if r['root']==x['root']}
def learning():
    verify('FIT')
    meta,mat=load('dev');Y=measurements('dev')
    noisy=noise(Y,meta)
    allrows=[];parts=defaultdict(list);ablate=defaultdict(list);tops=[]
    details={};heads=[]
    for n in (128,256,512,1024):
        tr=get(W/'train.gz')[:n];tick_count=sum(len(x['measured'])*4 for x in tr)
        template=dict(n=n,donors=len({x['donor']for x in tr}),columns=4*n,tickets=tick_count)
        ts=sum(get(W/'labels/train'/(x['root']+'.gz'))['times']for x in tr)
        for rec in get(H/f'models{n}.json'):
            m=Model(rec['key'],rec);group=[];arm=rec['arm'];seed=rec['seed']
            one=defaultdict(list)
            for r,x in zip(meta,mat):
                k=r['root'];v=m(x);e=metrics(r,v,Y[k]);group.append(e)
                if n!=1024:continue
                if seed==0:tops.append(dict(root=k,arm=arm,**e))
                for s in groups(r)+([noisy[k]]if k in noisy else []):parts[arm,s].append(e)
                if arm=='N2':
                    for mode in ('base','clear','mask','reverse','target','supply','demand','swap'):
                        ve=m(perturb(x,mode));b=metrics(r,ve,Y[k])
                        change=int(choose(r['words'],ve)!=choose(r['words'],v))
                        ablate[mode,r['support']].append(dict(b,flip=change))
            measures=mean(group)
            assert abs(measures['mae']-rec['dev'])<.0001,(measures,rec)
            allrows.append(dict(**template,arm=arm,seed=seed,labelsWorkerSec=round(ts,3),epoch=rec['epoch'],
                fitSec=round(rec['time'],5),**measures))
    table('LEARNING',allrows);table('DEV-TOP',tops)
    table('DEV-BY', [dict(arm=a,part=s,roots=len(g)//3,**mean(g))for (a,s),g in parts.items()])
    table('PERTURB',[dict(erase=a,support=s,roots=len(g)//3,**mean(g))for (a,s),g in ablate.items()])
    print([(k,mean(g)['mae'])for k,g in parts.items() if k[1]=='all'])
def past():
    data=get(W/'alldev.gz');rows9=[]
    pool=[(r,Model(r['key'],r)) for r in get(H/'models1024.json')]
    for index in (21,22,38,64,73,92):
        d=get(W9/f'paired/{index}.gz');p=d['plan'];o=p['o']
        r,=[x for x in data if x['case']==o['id']and x['step']==o['step']]
        assert all(r[u]==o[u]for u in ['words','prefix','turn','donor'])
        x=vec(r)[0];i,j=[p['best'][s]for s in ('D1E1','D0E0')]
        y={a:[t['hp']for t in sorted(d['trials'],key=lambda t:t['u'])if t['a']==a]for a in (i,j)}
        assert all(len(t)==16 for t in y.values())
        for rec,m in pool:
            z=m(x);v=choose([r['words'][a]for a in (i,j)],z[[i,j]])
            rows9.append(dict(F9=index,root=r['root'],support=r['support'],arm=rec['arm'],seed=rec['seed'],
                old=j,new=i,oldHP=avg(y[j]),newHP=avg(y[i]),oldWins=sum(t>0 for t in y[j]),newWins=sum(t>0 for t in y[i]),
                saves=sum(a and not b for a,b in zip(y[i],y[j])),drops=sum(b and not a for a,b in zip(y[i],y[j])),
                pred=round(float(z[i]-z[j]),4),prefersNew=int(not v),full=choose(r['words'],z)))
    table('HISTORICAL',rows9)
if __name__=='__main__':learning();past()
