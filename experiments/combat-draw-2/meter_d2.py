"""One host per setting, AB/BA within the identical point. No external logger."""
from points_d2 import *
def clocks(group,tag,variants,n,reps,name):
    verify_sources()
    rows=[]
    with ExitStack()as ctx:
        hosts={c:ctx.enter_context(closing(Client(tag)))for c in variants}
        jobs=list(roots(group));count=Counter()
        for r,q,s in jobs:
            x=r['arm']
            if count[x]>=n.get(x,0):continue
            i=count[x];count[x]+=1
            arms=[c for c in hosts if x in variants[c][2]]
            for rep in range(-int(i==0),reps):
                for order,c in enumerate(arms if (i+rep)%2==0 else arms[::-1]):
                    flags,cost,_=variants[c]
                    with setting(D2=flags,D2_K=4,D2_FUEL=100,D2_PRICE=0,D2_TRACE=0,D2_OUT=''):
                        st=time.perf_counter_ns()
                        a=once_at(hosts[c],r,q,s,fuel=580*cost)
                        elapsed=time.perf_counter_ns()-st
                    if flags in (0,256)and cost==100:compare(r,a)
                    ix=a['j']if x=='M'else a['s']['j']
                    if group=='confirm'and rep>=0:
                        z=record(r,c)['trace']
                        assert ix==z['post']
                    if rep<0:continue
                    rows.append(dict(key=r['key'],arm=x,rep=rep,order=order,var=c,flags=flags,cost=cost,ns=a['ns'],whole=elapsed,post=ix))
            if i%4==3:info(x,i+1,name)
    export(name+'.csv',rows)
    for c in variants:
        z=[r for r in rows if r['var']==c]
        info(c,len(z),sum(r['ns']for r in z)/1e6/len(z))
if __name__=='__main__':
    if sys.argv[1]=='pilot':
        clocks('pilot','e2',{'b':(0,100,'H'),'share':(256,100,'H'),'cap':(2309,100,'H'),'local':(6415,100,'H')},{'H':12},1,'PILOT_CLOCK')
    elif sys.argv[1]=='match':
        clocks('pilot','e2',{'b':(0,100,'H'),'equal':(6415,140,'H')},{'H':12},1,'PILOT_MATCH')
    else:
        from freeze_d2 import lock,ARM,TAG,COST
        lock()
        clocks('confirm',TAG,{'b':(0,100,'MH'),'share':(256,100,'H'),'test':(ARM,COST,'MH')},{'H':24,'M':12},2,'CONFIRM_CLOCK')
