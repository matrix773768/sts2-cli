from cohort4 import *
import numpy as np
def compare(data,pairs,metrics,seed=975311,n=19999):
    donors=sorted({x['donor']for x in data})
    present=np.zeros((len(donors),len(cells)))
    outcomes=np.zeros((*present.shape,len(metrics)))
    for r,z in zip(data,pairs,strict=True):
        if r['cell']not in cells:continue
        ix=donors.index(r['donor']),cells.index(r['cell'])
        present[ix]+=1;outcomes[ix]+=z
    x=outcomes/np.maximum(1,present)[:,:,None]
    occ=(present>0).astype(float)
    assert (occ.sum(0)>1).all()
    def calc(weights):
        w=weights@occ
        return ((weights@x.reshape(len(donors),-1)).reshape(len(w),len(cells),-1)/w[:,:,None]).mean(1)
    point=calc(np.ones((1,len(donors))))[0]
    omit=calc(1-np.eye(len(donors)));drop=int(np.argmin(omit[:,0]))
    rng=np.random.default_rng(seed);dist=[];left=n
    while left:
        z=rng.multinomial(len(donors),np.full(len(donors),1/len(donors)),size=left)
        z=z[(z@occ>0).all(1)]
        if len(z):dist.extend(calc(z));left-=len(z)
    lo,hi=np.percentile(np.array(dist),[2.5,97.5],axis=0)
    return dict(clusters=len(donors),remove=donors[drop],after=omit[drop,0],**{k+s:float(v[i])for i,k in enumerate(metrics)for s,v in [('',point),('_low',lo),('_high',hi)]})
def contrast(data,both,group):
    base=[w['F']for w in both]
    fields=[]
    for a in arms:
        other=[y[a]for y in both]
        for c in [*cells,'all']:
            ids=[j for j,r in enumerate(data) if c=='all'or r['cell']==c]
            if not ids:continue
            z=[other[j]for j in ids];f=[base[j]for j in ids]
            gaps=[v['settled']-u['settled']for v,u in zip(f,z)]
            survivors=[d for v,u,d in zip(f,z,gaps)if v['won']and u['won']]
            row=dict(group=group,m=a,cell=c,n=len(ids),wins=sum(q['won']for q in z),hp=st.mean(q['settled']for q in z),med=st.median(q['settled']for q in z),
             drink=sum(q['drink']for q in z),save=sum(v['won']and not u['won']for v,u in zip(f,z)),drop=sum(u['won']and not v['won']for v,u in zip(f,z)),
             diff=st.mean(gaps),common=len(survivors),survivors=st.mean(survivors)if survivors else '',worst=min(gaps),best=max(gaps))
            fields.append(row)
    by=[]
    for m in arms:
        if m=='F':continue
        x=[[w['F']['settled']-w[m]['settled'],int(w['F']['won'])-int(w[m]['won']),w[m]['settled'],int(w[m]['won'])]for w in both]
        by.append(dict(group=group,m=m,**compare(data,x,['delta','win','base_hp','base_win'])))
    return fields,by
def main():
    data=unpack();paired=[];tables=[];cost=[];detail=[]
    v=W/'trial';fail=[]
    for j,r in enumerate(data):
        row={};times={}
        for m in arms:
            obs=[get(v/f'{i}-{j}-{m}.gz')for i in [0,1]]
            if any('error'in z for z in obs):
                fail.append([j,m]);continue
            p=obs[0];y=p['result']
            for z in obs:
                assert z['r']==r and z['m']==m
                assert all(z['result'][k]==y[k]for k in ('won','tape','settled'))
            ck=get(HOST/f'proof/trial/{j}-{m}.gz')['result']
            assert all(ck[k]==y[k]for k in ('won','tape','settled'))
            times[m]=st.mean(t['whole']for t in obs)/1e9
            row[m]=ck
            detail.append(dict(j=j,donor=r['donor'],cell=r['cell'],id=r['id'],m=m,entry=p['entry'],won=int(ck['won']),hp=ck['settled'],paid=ck['paid'],drink=ck['drink'],
                moves=len(ck['tape']),s=times[m],first=obs[0]['whole']/1e9,back=obs[1]['whole']/1e9,cpu=st.mean(t['cpu']for t in obs)/1e9,
                peak=max(t['peak_workers']for t in obs),setup=st.mean(t['build']for t in obs)/1e9,restore=st.mean(t['result'].get('restore',0)for t in obs)/1e9 if m in configs else ''))
        if len(row)!=len(arms):continue
        paired.append(row)
        tables.append(dict(j=j,id=r['id'],donor=r['donor'],cell=r['cell'],**{m:x['settled']for m,x in row.items()},
         FT=row['F']['settled']-row['T']['settled'],FR=row['F']['settled']-row['R']['settled'],FB=row['F']['settled']-row['B']['settled'],FO=row['F']['settled']-row['O']['settled'],FA=row['F']['settled']-row['A']['settled'],ratio=times['F']/times['P']))
    if fail:print('FAILED',fail);raise ValueError(fail)
    for m in arms:
        z=[row for row in detail if row['m']==m];t=[o['s']for o in z]
        cost.append(dict(m=m,whole=sum(t),cpu=sum(o['cpu']for o in z),mean=st.mean(t),median=st.median(t),p95=float(np.percentile(t,95)),maximum=max(t),
            first=sum(o['first']for o in z),reverse=sum(o['back']for o in z),peak=max(o['peak']for o in z)))
    table('TIME',cost);table('PAIRED',tables);table('INDIVIDUAL',detail)
    summary,weighted=contrast(data,paired,'trial')
    table('GROUP',summary);table('WEIGHTED',weighted)
if __name__=='__main__':main()
