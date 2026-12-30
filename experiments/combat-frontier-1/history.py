"""Historical P-state revaluation. Gaps are averaged over fights including zeroes."""
from matrix import *
def word(ls):
    l=0
    for x in ls:l=l*16+{'S0':1,'D':5,'B0':3,'H0':7,'E':6}[x]
    return l
def encode(start,w):
    g,h,b,e,d=start
    return tuple([g[z]for z in (1,5,6,7,8,3,10)]+h+[0]*(10-len(h))+b+[0]*(10-len(b))+[e,d,w])
def encode_all(states):return ''.join(' '.join(map(str,s))+'\n'for s in states)
def historical():
    totals=[];cases=[];checks=[];byturn=[];full=[]
    for c in range(1,16):
        i,a,_=config(c)
        n={0:'D0',28:'DEL_B',7:'07'}[a]
        k=3 if a==7 else 2
        path=R.parent/'sts2-assets/experiment-logs'/f'combat-optimal-{k}/run01/results/gap/{i}-{n}.gz'
        data=[x for x in json.load(gzip.open(path)) if x['arm']=='P']
        # Only public observations enter the actor, never a stored seed or a label.
        inputs={};log=[]
        for idx,x in enumerate(data):
            assert x['win']
            for t,y in enumerate(x['log'],1):
                z=encode(y['start'],word(y['act']))
                j=inputs.setdefault(z,len(inputs))
                log.append((j,t,idx,y))
        r=call(c,'query',12,6,0,hist,encode_all(inputs))
        q={};orig={}
        for row in csv.reader(r.splitlines()):
            j=int(row[1])
            if row[0]=='H':orig[j]=row[2:]
            elif row[0]=='Q':q[j,row[2]]=row[3:]
        maxerr=0.;n=len(data)
        for j,t,idx,y in log:
            act,opt,pay,x,p,v=orig[j];p=float(p);v=float(v);gap=p-v
            maxerr=max(maxerr,abs(float(F(y['value']))-v),abs(float(F(y['lo']))-gap))
            assert y['paid']==int(pay)
            assert y['pool']in ('opt','none')
            row=dict(cell=c,j=j,cluster=idx,turn=t,hand=y['start'][1],hp=y['start'][0][1],actual=act,optimal=opt,pool=y['pool'],g=gap)
            for mode in hist.split(','):
                choice,src,forced,u,fl,pred,cost,dmg=q[j,mode]
                assert abs(float(u)-v)<1e-8
                row[mode]=float(forced)-v;row[mode+'_act']=choice;row[mode+'_floor']=float(fl)-v
            full.append(row)
        assert maxerr<1e-7,maxerr
        checks.append(dict(cell=c,source=path.name,sha256=sha(path),n=n,segments=len(log),distinct=len(inputs),maxerr=maxerr,menu_unknown=sum(y['pool']=='none'for j,t,idx,y in log)))
        subset=full[-len(log):]
        for t in [0]+sorted({y['turn']for y in subset}):
            group=[x for x in subset if not t or x['turn']==t]
            for m in hist.split(','):
                avg=lambda f:round(sum(f(x)for x in group)/n,10)
                dest=byturn if t else totals
                dest.append(dict(cell=c,t=t,m=m,n=n,visits=len(group),p=avg(lambda x:x['g']),residual=avg(lambda x:x[m]),floor=avg(lambda x:x[m+'_floor']),net=avg(lambda x:x['g']-x[m]),save=avg(lambda x:max(0,x['g']-x[m])),hurt=avg(lambda x:max(0,x[m]-x['g'])),new=avg(lambda x:x[m] if x['g']<1e-8 else 0),correct=sum(x['g']>1e-8 and x[m]<1e-8 for x in group),broken=sum(x['g']<1e-8 and x[m]>1e-8 for x in group)))
        print('historical',c,len(log),maxerr,flush=True)
    save(D/'HISTORY.csv',totals);save(D/'HISTORY-CHECK.csv',checks);save(W/'historical_detail.csv',full)
    save(D/'TURNS.csv',[z for z in byturn if z['m']in ['A1','time','A2','plan','plan0'] and z['cell']<4])
    save(W/'turns.csv',byturn)
if __name__=='__main__':historical()
