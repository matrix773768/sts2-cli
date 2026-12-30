"""New 96-way reference and matched real decisions. Keep each rotation within its donor."""
from tablecx import *
def menu():
    t=result('locked')
    base={v['key']:v for v in rows('h','rows')}
    sparse=groupby(t['sparse'],lambda q:q[0])
    summary=[];detail=[];ci=[];effects=[]
    for f in sorted((OUT/'grid/ref').glob('*.gz')):
        v=read(f);k=f.stem;q=base[k];arms=v['s']['arms']
        assert len(arms)==2
        exact=all(a['full']for a in arms)
        vals=[sum(w*(u['via']+u['deep'])for l,h,w,y,u in a['rows'])for a in arms]
        goal=vals[0]-vals[1]
        by=groupby(sparse[k],lambda z:(z[2],z[3],z[4]))
        for (n,m,dest),r in by.items():
            assert len(r)==4
            if m not in ['V0','V1','V2','fit','mean','V3','V4','V4D','oracle','shuffleV4','rot3']:continue
            if n!=3 and (m not in ('V0','fit','V4','oracle') or dest!='p'):continue
            if dest!='p'and m not in ('fit','V4','oracle'):continue
            def regret(pred):
                if abs(goal)<1e-8:return 0.
                return max(0.,-goal if pred>1.e-8 else goal)
            sub=[]
            for z in r:
                row=dict(zip(t['fields'],z))
                x=row['est'];err=regret(x)
                sub.append(dict(regret=err,miss=int(err>1.e-8),abs=abs(x-goal),changed=row['changed'],actual=row['actual'],
                     reached=int(row['small']==n),p=row['p'],proxy=row['g'],shallow_ms=row['shallow'],probe_ms=row['deep']))
            detail.append(dict(key=k,donor=q['donor'],cell=q['cell'],closed=int(exact),k=n,m=m,dest=dest,goal=goal,ref_ms=v['wall']/1e6,
               **stats(sub,'regret miss abs changed actual reached p proxy shallow_ms probe_ms')))
    assert len({q['key']for q in detail})==sum(base[k]['pair']for r in get('sample.json')['check']for k in r['keys'])
    for (n,m,dest),r in sorted(groupby(detail,lambda v:(v['k'],v['m'],v['dest'])).items()):
        for scope,part in [('all',r),('closed',[a for a in r if a['closed']]),('strata',[a for a in r if not a['closed']])]:
            if not part:continue
            summary.append(dict(k=n,m=m,dest=dest,scope=scope,**paired(part,'regret'),
               **stats(part,'abs miss changed actual reached p proxy shallow_ms probe_ms ref_ms')))
    for m,n,ref,k in [('V4',3,'fit',3),('V4',3,'V0',3),('V4',3,'shuffleV4',3),('oracle',3,'V0',3),('V4',2,'fit',4)]:
        aa={r['key']:r for r in detail if r['m']==m and r['k']==n and r['dest']=='p'}
        bb={r['key']:r for r in detail if r['m']==ref and r['k']==k and r['dest']=='p'}
        assert aa.keys()==bb.keys()
        for f in ('regret','abs','miss'):
            vals=[dict(donor=a['donor'],diff=a[f]-bb[id][f])for id,a in aa.items()]
            ci.append(dict(m=m,k=n,ref=ref,other=k,field=f,**paired(vals,'diff')))
    report('GRID',summary);report('GRID_DIFF',ci)
    report('GRID_CASES',[q for q in detail if q['k']==3 and q['dest']=='p'])
    for x in ci:
        if x['field']=='regret':info(x)
def live():
    rows=[];changed=[];l=get('freeze.json')['methods']
    for label in ['trial','inverse']:
        for e in get('sample.json')['check']:
            for k in e['keys']:
                item=get(f'live/{label}/{k}.gz')
                base=item['runs']['same']['s']
                orig=[x[2]/1000. for x in base['menu']]
                pre=base['risk'][0][0]if base['risk']else base['j']
                for m in l:
                    rec=item['runs'][m];s=rec['s']
                    x=s.get('ss')or {}
                    idx=s['risk'][0][0]if s['risk']else s['j']
                    costs=[b[2]/1000. for b in s['menu']]
                    moved=[a-b for a,b in zip(costs,orig)]
                    g=x.get('log',[])
                    alt=sorted(costs)
                    rows.append(dict(label=label,key=k,donor=e['donor'],cell=e['cell'],m=m,ms=rec['wall']/1e6,
                       engine=rec['ns']/1e6,network=x.get('elapsed',0)/1e6,menu=len(costs),pre=idx,post=s['j'],
                       rankgap=alt[1]-alt[0]if len(alt)>1 else 0.,shift=max(moved)-min(moved),
                       diff=int(pre!=idx),final=int(s['j']!=base['j']),erased=int(pre!=idx and s['j']==base['j']),
                       created=int(pre==idx and s['j']!=base['j']),legs=len(g),sources=sum(z[2]for z in g),targets=sum(z[3]for z in g),
                       physical=sum(z[4]for z in g),unlocated=sum(z[5]for z in g),massmax=max([0.]+[z[4]for z in g]),
                       columns=len(s['columns']),fuel=s['fuel'],nodes=s['nodes'],commits=s['commits']))
                    if label=='trial'and m in ('V4','fit'):
                        for j,u in enumerate(s['menu']):
                            q=next((v for v in g if v[0]==j),[0]*7)
                            changed.append(dict(key=k,m=m,j=j,s=q[2],targets=q[3],p=q[4],proxy=q[5],
                              before=orig[j],after=costs[j],basegap=orig[j]-min(orig),fix=moved[j],
                              chosen=int(j==s['j']),old=int(j==base['j'])))
    speed=[]
    for (m,t),rr in sorted(groupby(rows,lambda q:(q['m'],q['label'])).items()):
        top=max(rr,key=lambda r:r['ms'])
        speed.append(dict(label=t,m=m,n=len(rr),**stats(rr,'ms engine network columns fuel nodes commits'),
                       first=rr[0]['ms'],p95=float(np.quantile([v['ms']for v in rr],.95)),worst=top['ms'],slow=top['key'],
                       affected=sum(r['targets']>0 for r in rr),
                       **{k:sum(r[k]for r in rr)for k in 'diff final erased created menu legs sources targets physical unlocated'.split()}))
    report('DECISIONS',rows);report('COST',speed);report('PRICES',changed)
    for r in speed:info(r['label'],r['m'],round(r['ms'],3),r['diff'],r['final'])
if __name__=='__main__':
    if sys.argv[1]=='live':live()
    else:menu()
