"""Use true raw event fuel, independent of the order in which counters are incremented."""
from n5_stats5 import *
def analyse():
    rows=[];details=[]
    for split in SPLITS:
        sel=get(split+'/selection.gz')
        for i,r in enumerate(sel['normal'][:sel['control']['static']]):
            record=get(f'{split}/static/{i}.gz');v=record['runs']
            assert record['entry']==r['entry']
            universe=max([z['Q']for z in v.values()],key=len)
            assert all(all(a[1:4]==b[1:4]and a[18:]==b[18:]for a,b in zip(universe,z['Q']))for z in v.values())
            y=np.array([u[18:]for u in universe]);assert y.min()>=0 and y.shape[1]==32
            best=y.mean(1).argmin().item()
            for arm,src,first,last in [('G','E',4,4),('D','E',6,6),('E','E',4,5),('X','E',6,7),('M','M',4,5),('B','B',4,5),('L','L',4,5)]:
                q=v[src]['Q'];n=len(q)
                initial=np.array([a[first]for a in q])/1e9
                prices=np.array([a[last]for a in q])/1e9
                order=prices.argsort(kind='stable')
                if arm in 'EMBL':
                    j=v[src]['T'][0][4]
                    assert prices[j]==min(prices)
                    order=np.r_[j,order[order!=j]]
                tag=dict(split=split,world=r['seed'],entry=i,enc=r['enc'],arm=arm,all=len(universe),menu=n,ref=best)
                w=int(order[0])
                result=tworef(y,np.zeros_like(y),order)
                rank=initial.argsort(kind='stable').argsort()
                def mass(k):
                    a=q[k]
                    return dict(rank=int(rank[k])+1,added=int(a[11]>0),extra=a[11],first_fuel=a[10]/1e6 if a[11] else None,
                        opened=a[8],D2=a[12]/1e12,D3=a[13]/1e12,gap=a[14]/1e12,tail=a[15]/1e12,
                        paid=a[16]/1e12,leaf=a[17]/1e12)
                for j,a in enumerate(q):
                    if arm in 'EMBLX':
                        details.append(dict(tag,j=j,path=str(a[1]),length=a[2],c=a[3],first=initial[j],last=prices[j],
                            mean=fmt(y[j].mean()),picked=int(j==w),**mass(j)))
                ref=mass(best)if best<n else {}
                rows.append(dict(tag,**result,generated=int(best<n),best_price=fmt(min(prices)),direct=int(initial.argmin()),
                    switch=int(w!=initial.argmin()),error=fmt(np.abs(prices-y[:n].mean(1)).mean()),ref_allocated=int(best<n and ref['added']),
                    **{'ref_'+k:t for k,t in ref.items()},**{'win_'+k:t for k,t in mass(w).items()}))
    summary=[];pairs=[]
    for split,rs in splitlist(rows):
        data={a:z for (a,),z in groups(rs,'arm').items()}
        for a,z in data.items():
            info=dict(split=split,arm=a,roots=len(z),choices=sum(r['menu']for r in z),generated=sum(r['generated']for r in z))
            vals=stat(z,'regret','delta','hit1','error','switch','severe')
            if a not in 'GD':
                vals.update(stat(z,'ref_rank','ref_added','ref_extra','ref_first_fuel','ref_D2','ref_D3','ref_gap','ref_tail','win_D2','win_D3','win_gap','win_tail'))
            summary.append(dict(info,**vals))
        for a,b in [('G','D'),('E','X'),('X','M'),('E','M'),('E','L'),('B','M')]:
            comp=[]
            for u,v in zip(data[a],data[b],strict=True):
                comp.append(dict(u,gain=u['regret']-v['regret'],change=int(u['pick']!=v['pick']),
                    promoted=int(u['ref_allocated']==0 and v['ref_allocated']>0),lost=int(u['ref_allocated']>0 and v['ref_allocated']==0)))
            pairs.append(dict(split=split,old=a,new=b,**ci(comp),**{k:sum(x[k]for x in comp)for k in ('change','promoted','lost')}))
    for k,z in [('ALLOCATION',summary),('ALLOC-PAIR',pairs),('ROOTS',rows)]:table(k+'.csv',z)
    save('quotes/route.gz',details)
    for row in summary:
        if row['split']=='both':print(row)
if __name__=='__main__':analyse()
