"""Paired whole combat metrics and binding-level divergence, including identical fights."""
from tablecx import *
def play():
    rows=[];pairs=[];first=[]
    for r in get('sample.json')['check']:
        key=r['id']
        a=get(f'native/main/{key}.gz')
        b=get(f'native/reverse/{key}.gz')
        cold=get(f'native/cold/{key}.gz')
        assert a['order']==b['order'][::-1]
        assert a['entry']==b['entry']==cold['entry']
        t={}
        for m,v in a['runs'].items():
            z=v['result'];t[m]=z
            assert v['status']=='complete' and cold['runs'][m]['hp']==z['settled']
            logs=[q['s']for q in z.get('rows',[])if q['s']]
            leg=[x for q in logs for x in (q['ss']or {}).get('log',[])]
            rows.append(dict(id=key,donor=r['donor'],cell=r['cell'],m=m,win=int(z['won']),hp=z['settled'],paid=z['paid'],pot=z['drink'],
                decisions=len(logs),actions=len(z['tape']),targets=sum(q[3]for q in leg),p=sum(q[4]for q in leg),
                moved=sum(q['ss']['pre']!=q['ss']['before']for q in logs if q['ss']and 'log'in q['ss']),
                ms=v['ns']/1e6,ratio=v['ns']/a['runs']['P']['ns'],repeat=b['runs'][m]/1e6,repeat_ratio=b['runs'][m]/b['runs']['P']))
        for m,ref in [(m,'same')for m in t if m!='same']+[('V4',k)for k in t if k not in ('same','V4')]:
            u=t[m];v=t[ref];co=u['won']and v['won']
            pre=0
            while pre<min(len(u['tape']),len(v['tape']))and u['tape'][pre]==v['tape'][pre]:pre+=1
            new=u['tape']!=v['tape']
            pairs.append(dict(id=key,donor=r['donor'],cell=r['cell'],m=m,ref=ref,change=int(new),
                      step=pre if new else '',dhp=u['settled']-v['settled'],win=int(u['won'])-int(v['won']),
                      dp=u['drink']-v['drink'],co=int(co),paid=u['paid']-v['paid']if co else ''))
            if not new:continue
            def pick(z):
                if pre>=len(z['tape']):return ['end','','']
                if not z.get('rows'):return [z['tape'][pre],'','']
                q=z['rows'][pre]
                d=max(i for i in range(pre+1)if z['rows'][i]['s'])
                st=z['rows'][d]['s']
                return [z['tape'][pre],q['t'],'.'.join(map(str,st['menu'][st['j']][0]))]
            l=pick(u);h=pick(v)
            first.append(dict(id=key,m=m,ref=ref,step=pre,turn=l[1],alt_turn=h[1],binding=l[0],other=h[0],fragment=l[2],alt=h[2],hp=u['settled'],opp=v['settled']))
    totals=[];cost=[]
    for (m,ref),t in groupby(pairs,lambda r:(r['m'],r['ref'])).items():
        co=[v for v in t if v['co']]
        totals.append(dict(m=m,ref=ref,**paired(t,'dhp'),changed=sum(q['change']for q in t),rescued=sum(q['win']>0 for q in t),
                     lost=sum(q['win']<0 for q in t),win=avg(t,'win'),co=len(co),paid=avg(co,'paid')if co else '',pot=avg(t,'dp')))
    for m,t in groupby(rows,lambda a:a['m']).items():
        for label,b in [('ms','ratio'),('repeat','repeat_ratio')]:
            x=max(t,key=lambda q:q[label])
            cost.append(dict(m=m,pass_id=label,n=len(t),win=sum(q['win']for q in t),**stats(t,'hp paid pot'),
               **{k:sum(q[k]for q in t)for k in ['decisions','actions','targets','p','moved']},
               ms=avg(t,label),p95=float(np.quantile([q[label]for q in t],.95)),maximum=x[label],slow=x['id'],maxP=max(q[b]for q in t),
               slowP=max(t,key=lambda r:r[b])['id'],exceed=sum(q[b]>20 for q in t)))
    for k,u in [('FIGHTS',rows),('CONTRAST',pairs),('DIV',first),('ONLINE',totals),('TIME',cost)]:report(k,u)
    for v in cost:info(v['m'],v['pass_id'],v['win'],v['hp'],round(v['ms'],2),round(v['maxP'],2),v['exceed'])
if __name__=='__main__':play()
