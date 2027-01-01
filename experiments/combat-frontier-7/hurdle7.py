"""Diagnostic of already unstable comparisons. Fresh intervals, no tuning on reserved donors."""
from error7 import *
def features(s,n):
    mean=lambda k,i,m:st.fmean(s[k][i:i+m])
    c=mean('C0',48+4*n,4)
    r=mean('R0',n*6,6)
    y=mean('R14',72+n*6,6)
    t=mean('T0',4*(11-n),4)
    # Drop possible overlap between original terminal and third C when their
    # intervals intersect. Rotate the R0 block to a separate index.
    if max(n*6,4*(11-n))<min(n*6+6,4*(11-n)+4):r=mean('R0',84+6*(n%8),6)
    return c,r,y,t
def run():
    scores=defaultdict(list);costs=defaultdict(list)
    for o in get(H/'varying.json')['rows']:
        d,ns,s,_=load_pair(o);truth=st.fmean(d)
        stats=defaultdict(list)
        for n in range(12):
            c,r,h,t=features(s,n)
            stats['original'].append(.4*c+.6*r)
            stats['equal'].append(.25*(c+r+h+t))
            stats['mix'].append(.15*c+.25*r+.3*h+.3*t)
            stats['late'].append(.25*r+.25*h+.5*t)
            stats['dual'].append(.4*c+.3*(r+h))
            stats['shift'].append(.2*c+.4*r+.4*t)
        for label,k in stats.items():
            level=st.fmean(k)
            sel=st.fmean(x>1.e-5 for x in k)
            scores[label].append([max(0,truth)-truth*sel,max(0,truth)-truth*(level>1e-5),st.pstdev(k),level,truth])
    results=[]
    for label,a in scores.items():
        x,y,h,l,d=zip(*a)
        results.append(dict(label=label,n=len(a),regret=st.fmean(x),pooled=st.fmean(y),noise=st.fmean(h),corr=corr(l,d)))
    table('MIX_TEST',results)
    for t in results:print(t['label'],*[round(t[k],4)for k in ('regret','pooled','noise','corr')])
if __name__=='__main__':run()
