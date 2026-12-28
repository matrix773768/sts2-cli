"""Supplemental sensitivity. Published point estimates use the full locked cohort."""
from aggregate import *
def windows():
    pts=get('readout/points.gz')
    by=defaultdict(list)
    for x in pts:by[x['ix']].append(x)
    answer=[]
    for turn in range(1,6):
        a=[];c=Counter()
        for ix in range(512):
            seq=[x for x in by[ix] if x['turn']>=turn]
            if not seq:a.append((0.,0.));continue
            head=seq[0];c['n']+=1
            c.update(open=sum(x['cap']==INF for x in seq),remaining=len(seq),proved=sum(x['reg']>0 for x in seq),
                     closed_entry=head['L']==head['U'])
            a.append((sum(x['reg']for x in seq)/Q,head['left']-head['L']/Q))
        for j,name in enumerate(['lower','upper']):
            m=[mean(x[j]for x in a[i::128])for i in range(128)]
            answer.append(dict(turn=turn,endpoint=name,**c,**interval(m)))
    table('TAILS.csv',answer)
def menu():
    z=lock();records=panel_data(True)
    by=defaultdict(list);debt=Counter()
    for hd,q,r in records:
        a=point(q,r);m=r['RC'][-q['n']:]
        idx=a['static'];d=m[idx]
        # Lost value relative to best candidate in the final E58 menu, with
        # optimal continuations after the committed segment in either case.
        low=max(0,diff(max(a['L'],d[5]),a['MH']))
        high=diff(d[6],a['ML'])
        if (q['a'][idx][19:21]==q['a'][q['idx']][19:21]):
            old,new=a['sl'],a['su'];left=right=0
        else:
            old,new=low,high
            # signed = loss(static) - loss(E58)
            left=max(d[5],a['L'])-a['H'] if a['H']!=INF else -INF
            right=d[6]-a['B']if d[6]!=INF else INF
            if d[7]:right=min(right,-d[7])
            left=max(left,-d[8])
            if a['su']!=INF:left=max(left,old-a['su'])
            if new!=INF:right=min(right,new-a['sl'])
        assert left<=right
        changed=q['a'][idx][19:21]!=q['a'][q['idx']][19:21]
        case=(old,new,a['sl'],a['su'],left,right)
        for label in ['all','switch' if changed else 'retain','more_than_one' if q['n']>1 else 'one',
                      'both_exact'if old==new and a['sl']==a['su'] else 'unresolved_loss',
                      'signed_exact'if left==right else 'uncertain_sign_or_size','turn'+str(min(4,hd['turn']))]:
            by[label].append(case)
        if a['reg']>0:debt['error_switch' if changed else 'error_retain']+=1
    totals=[]
    for label,v in by.items():
        d=dict(subset=label,n=len(v))
        for k,title in [(0,'static'),(2,'E58')]:
            d[title+'_optimal']=sum(x[k+1]==0 for x in v)
            d[title+'_wrong']=sum(x[k]>0 for x in v)
            d[title+'_loss_lo']=sum(x[k]for x in v)/Q
            d[title+'_loss_hi']=sum(x[k+1]for x in v)/Q if max(x[k+1]for x in v)<INF else ''
        d.update(favored=sum(x[4]>0 for x in v),hurt=sum(x[5]<0 for x in v),ties=sum(x[4]==x[5]==0 for x in v),
            saved_floor=sum(max(x[4],0)for x in v)/Q,hurt_floor=sum(max(-x[5],0)for x in v)/Q,
            delta_lo=sum(x[4]for x in v)/Q if min(x[4]for x in v)>-INF else '',
            delta_hi=sum(x[5]for x in v)/Q if max(x[5]for x in v)<INF else '')
        totals.append(d)
    print(debt);table('RANK.csv',totals)
if __name__=='__main__':windows();menu()
