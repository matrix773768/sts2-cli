"""Targeted sensitivity for two remaining material intervals and one missed historical positive."""
from aggregate import *
def intersect(q,x,y):
    n=q['n'];out={'RC':[],'RS':[]}
    old=x['RS'][-1];new=y['RS'][-1]
    mid=old[:];mid[0]=0;mid[3]=max(old[3],new[3]);mid[4]=min(old[4],new[4])
    out['RS'].append(mid)
    for a,b in zip(x['RC'][-n:],y['RC'][-n:],strict=True):
        assert a[1:5]==b[1:5]
        m=a[:];m[0]=0
        for j in (5,7):
            m[j]=max(a[j],b[j]);m[j+1]=min(a[j+1],b[j+1])
            assert m[j]<=m[j+1]
        out['RC'].append(m)
    return point(q,out)
def main():
    lock();records=[]
    tasks=[('panel',404,2),('hist',3105,1),('panel',141,1)]
    save('cases/wide.json',dict(code=digest(HOME/'width.py'),at=now(),cases=tasks,scope='Remaining widths > 1e-9 and historical miss, not pooled.'))
    for name,ix,h in tasks:
        x,qs=read(name,ix);q=qs[h];r=rows(name)[x['i']]
        f=f'cases/extra/{ix}-{h}.gz'if name=='panel'else f'bridge/old/{ix}.gz'
        prior=get(f);a=point(q,prior)
        with serve('c'if ix==141 else 'b')as sv:
            v=solve(sv,r,q,GIANT,1,6000,7100000 if ix==141 else 1900000)
        save(f'cases/wide/{ix}.gz',v)
        b=point(q,v);c=intersect(q,prior,v)
        assert a['reg']<=c['reg']<=c['cap']<=a['cap']
        records.append(dict(name=name,ix=ix,h=h,old_lower=hp(a['reg']),old_upper=hp(a['cap']),wide_lower=hp(b['reg']),wide_upper=hp(b['cap']),
             nodes=b['calls'],states=b['states'],spill=b['spilled'],ms=b['elapsed'],**{k:hp(c[k])for k in 'reg cap sl su gl gu B H ML MH L U'.split()}))
        print(records[-1])
    table('WIDE.csv',records)
if __name__=='__main__':main()
