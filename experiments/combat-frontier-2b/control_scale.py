"""Same candidate, same column, raw score X and zero-centered subtrahend C. Pool after within-candidate centering."""
import witness as w
from variance_read import *
from components import moments
import csv
EXP=W/'paired'
src=(X/'matched.py').read_text('utf8')
exec(src[src.index('def export('):src.index('def corr(')])
def run():
    check();EXP.mkdir(exist_ok=True)
    receipts=[];bins=collections.defaultdict(list);items=[]
    for j,g in enumerate(data('recheck/early.gz')['cases']):
        guard()
        h,x=item(j,g)
        meta,y=w.additional(j,g)
        assert not meta['failed']
        n=len(g['paths'])
        assert np.array_equal(x['raw'][:24],y['raw'])
        core={'direct':x['own'],'first':x['first_own'],'hp_only':x['hp'],'pool':x['pooled'],'flat':x['flat'],'fixed':x['fixed']}
        ext={'step':y['next'],'one_step':y['next_first'],'next_sum':y['pool'],'next_hp':y['hp'],'next_fix':y['fixed'],'terminal':y['full']}
        ledger=[]
        for i,k in enumerate(g['ix']):
            for t in range(96):
                r=dict(j=j,position=i,index=k,column=t,raw=x['raw'][t,i],gap=x['raw'][t,i]-x['raw'][t,0])
                for m,u in {**core,**ext}.items():
                    r[m]=x['raw'][t,i]-u[t,i]if t<len(u)else ''
                ledger.append(r)
        receipts.append(export(f'control-{j:02}',ledger))
        for num,arms in [(96,core),(24,{**core,**ext})]:
            for m,z in arms.items():
                a=x['raw'][:num];b=a-z[:num]
                for level in ('single','pair'):
                    f=lambda u:learn.hp(u)[:,1:]if level=='pair'else u
                    p=moments(f(a),f(b))
                    bins[num,level,m].append((g['r']['i'],p))
                    if level=='pair'and m in ('direct','step','terminal'):
                        for i,(xx,xy,yy)in enumerate(p.T):
                            items.append(dict(j=j,position=i+1,index=g['ix'][i+1],method=m,columns=num,
                                 raw=xx,cov=xy,control=yy,coef=xy/yy if yy>1e-9 else '',
                                 rho=xy/(xx*yy)**.5 if xx*yy>1e-9 else '',adjusted=xx-2*xy+yy))
        if not j%10:print(j,now(),flush=True)
    out=[]
    for (n,level,m),v in bins.items():
        values=np.column_stack([p for t,p in v])
        xx,xy,yy=values.mean(axis=1)
        slope=xy/yy if yy>0 else 0.
        u=xx-2*xy+yy
        opt=xx-xy*slope
        wrong=(1-slope)**2*yy
        held=0.
        for donor in set(t for t,p in v):
            a,b,c=np.column_stack([p for t,p in v if t!=donor]).sum(axis=1)
            beta=b/c if c>1e-9 else 0.
            a,b,c=np.column_stack([p for t,p in v if t==donor]).sum(axis=1)
            held+=a-2*beta*b+beta*beta*c
        held/=values.shape[1]
        assert abs(opt+wrong-u)<1e-8
        if m=='direct':
            ref=next(z for z in rows(DOC/'V-COMPONENTS.csv')if z['m']=='own'and int(z['length'])==n and z['mode']==('paired'if level=='pair'else level))
            assert abs(float(ref['held'])-held/xx)<1e-8
        out.append(dict(level=level,columns=n,mode=m,n=values.shape[1],vx=xx,vc=yy,cov=xy,rho=xy/(xx*yy)**.5,
           slope=slope,raw_subtract=u,irreducible_linear=opt,amplitude_penalty=wrong,ideal_reduction=1-opt/xx,
           ratio=u/xx,held=held,held_ratio=held/xx,negative=int((values[1]<-1e-10).sum()),
           worse=int((values[2]>2*values[1]+1e-10).sum())))
    save(DOC/'AMPLITUDE.csv',out);save(DOC/'AMPLITUDE-PAIRS.csv',items);save(DOC/'AMPLITUDE-MANIFEST.csv',receipts)
    print([(v['columns'],v['mode'],round(v['rho'],4),round(v['slope'],4),round(v['held_ratio'],5))for v in out if v['level']=='pair'])
if __name__=='__main__':run()
