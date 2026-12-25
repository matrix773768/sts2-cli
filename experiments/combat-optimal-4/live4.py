from auditonline4 import *
from paired4 import median,mean,p95
def display(v):return '' if v is None else v
def online():
    detail=[];arms=[];events=[];perf=[];audits=[]
    for s,i,a,l in schedule():
        r=read(name(s,i,a,l));c=r.get('curve',[]);t=c[-1]if c else {}
        u=read(verified(s,i,a))
        parts=r.get('parts',[])
        row=dict(i=i,a=a,master=s,level=l,win=r['win'],loss=r['loss'],met=int(r.get('limit')=='met')if c else '',fallback=int(r.get('fallback',False)),depth=t.get('t',''),epsilon=t.get('epsV',''),action_gap=t.get('epsA',''),first=t.get('action',''),setup_ms=r.get('setup',0)/1e6,decision_ms=t.get('cumulative',0)/1e6,dispatch_ms=sum(q['dispatch']['wall']for q in parts)/1e6,step_ms=sum(q['step']for q in parts)/1e6,fb_ms=r.get('fb_ns',0)/1e6,wall_ms=r['wall']/1e6,cpu_ms=r['cpu']/1e6,nparts=len(parts),peak_MB=max([x['peak']for x in c],default=0)/1e6 if c else '',path=str(name(s,i,a,l).relative_to(K).as_posix()))
        arms.append(row)
        if l!='state':continue
        g,h,b,e,d=r['root']
        base=dict(i=i,a=a,s=s,root=rid(g),hand=hand(h),remaining=hand(b))
        for q in c:
            z=u['stops'].get(str(q['t']))
            if z:
                audits.append(dict(**base,t=q['t'],levels='/'.join(z['levels']),reader_ms=z['verify']['wall']/1e6,reader_cpu_ms=z['verify']['cpu']/1e6,cold_exec_ms=z['cold']['wall']/1e6 if 'cold'in z else '',visits=z['stats'][0],states=z['stats'][-1],peak_MB=z['verify']['peak']/1e6))
            for k,(x,y)in q['moves'].items():
                detail.append(dict(**base,t=q['t'],action=k,lower=x,upper=y,chosen=int(k==q['action']),forced=int(q['forced']),L=q['L'],U=q['U'],epsV=q['epsV'],epsA=q['epsA'],mass=q['mass'],cumulative_ms=q['cumulative']/1e6,cpu_ms=q['cpu_total']/1e6,layer_ms=q['wall']/1e6,peak_MB=q['peak']/1e6,bits=q['bits'],legal=q['exp'][4],evaluated=q['exp'][6],reveals=q['exp'][7],states=q['exp'][9],verify='cold'if z else 'curve'))
        for x in ['V','A']:
            for level,err in eps.items():
                j=next((j for j,z in enumerate(c)if(z['U']!='inf'and(x=='V'or not z['forced'])and F(z['eps'+x])<=err)),None)
                prev=(c[-1]if j is None else c[j-1]if j else None)
                y=c[j]if j is not None else {}
                events.append(dict(**base,metric=x,threshold='EXACT'if level=='state'else level,prev_t=prev['t']if prev else '',prev_ms=prev['cumulative']/1e6 if prev else '',prev_gap=prev['eps'+x]if prev else '',t=y.get('t',''),ms=y['cumulative']/1e6 if y else '',cost_ms=(y or c[-1])['cumulative']/1e6,error=y.get('eps'+x,''),observed=int(bool(y)),verified_stop=int(str(y.get('t'))in u['stops'])))
    for i in ['all']+order:
        for l in ['P','W','B3','B5','E1','E2','E3','E4','action','state']:
            pick=[z for z in arms if z['level']==l and (i=='all'or z['i']==i)]
            if not pick:continue
            def col(k):return [z[k]for z in pick]
            w=col('wall_ms');m=col('decision_ms');cp=col('cpu_ms');n=len(w)
            perf.append(dict(i=i,level=l,count=n,met=sum(col('met'))if l not in ['P','W']else '',fallback=sum(col('fallback')),death=n-sum(col('win')),avg_loss=mean(col('loss')),first_median=median(m)if max(m)else '',first_p95=p95(m)if max(m)else '',total_ms=sum(w),median_ms=median(w),p95_ms=p95(w),cpu_ms=sum(cp),cpu_median=median(cp),cpu_p95=p95(cp)))
    return dict(ACTION=detail,ONLINE=arms,ONLINE_FIRST=events,ONLINE_REVIEW=audits,TIMING=perf)
if __name__=='__main__':
    for k,v in online().items():table(k,v);print(k,len(v))
