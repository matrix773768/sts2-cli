"""Small console diagnostics for DEV. Do not open prefixed frozen datasets."""
from night8 import *
from plan8 import CELLS
def pct(a,d=.95):return sorted(a)[max(0,math.ceil(len(a)*d)-1)]
def dev(label):
    lock=get('study/'+label+'/study.json')
    assert lock['access']=='DEV'
    rows=[]
    for k,j,i,u in lock['targets']:
        p=OUT/f'study/{label}/{k}/{j:04}.gz'
        if not p.exists():continue
        x=read(p);arms=x['arms']
        if not any('gap'in z for z in arms.values()):rows.append((k,arms))
    return rows
def status(label):
    rows=dev(label);keys=sorted(rows[0][1]);print(label,len(rows),'P95/mean ms, win n, HP, paid, drink, discard n, same donor')
    for a in keys:
        v=[q[a]for _,q in rows]
        w=[z['whole']/1e6 for z in v]
        print(a,round(pct(w),1),round(mean(w),1),sum(z['won']for z in v),round(mean(z['settled']for z in v),3),round(mean(z['paid']for z in v),2),round(mean(z.get('drinks',z.get('drink',0))for z in v),2),sum(z.get('discard',0)for z in v))
    for k in CELLS:
        col=[z for t,z in rows if t==k]
        if col:print(k,len(col),[round(mean(u[a]['settled']for u in col),1)for a in keys])
def paired(label,t,c):
    rows=dev(label)
    for k in ['All',*CELLS]:
        vals=[(u[t],u[c])for r,u in rows if k=='All'or r==k]
        if not vals:continue
        hp=[x['settled']-y['settled']for x,y in vals];flip=[int(x['won'])-int(y['won'])for x,y in vals]
        ratio=mean(x['whole']for x,y in vals)/mean(y['whole']for x,y in vals)
        affected=sum(x['tape']!=y['tape']for x,y in vals)
        print(k,len(vals),affected,round(mean(hp),3),sum(u>0 for u in hp),sum(u<0 for u in hp),sum(u>0 for u in flip),sum(u<0 for u in flip),round(ratio,3))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
