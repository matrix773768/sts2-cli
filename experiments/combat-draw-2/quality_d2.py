"""Independent post-decision price book. All candidate differences within one public root."""
from labd import *
import math,statistics as stat
from statistics import fmean as avg
from collections import defaultdict
def indices(group):
    assert group=='pilot' or (group=='confirm'and (OUT/'freeze.json').is_file())
    for p in get('sample.json')['roles'][group]:
        u=get('base/'+p['id']+'.gz')
        if 'result' not in u:continue
        for i,d in enumerate(u['roots']):
            stage='open'if i==0 else'mid'
            yield dict(key=p['id']+'-'+stage,stage=stage,arm=u['result']['arm'],donor=p['donor'],cell=p['cell'])
def trial_at(r,c):
    return get(f"trial/{c}/{r['key']}.gz")
def argmin(m,ix):
    best=0
    for j in range(1,len(m)):
        if m[j][ix]<m[best][ix]-1e-8:best=j
    return best
def stats(z):
    m=z['menu'];pre=z['pre'];post=z['post'];w=z['work']
    assert pre==argmin(m,2)
    j=m[pre]
    return dict(n=len(m),opened=sum(x[6]>0 for x in m),pre=pre,post=post,static=argmin(m,1),shadow=argmin(m,3),
        base=j[1]*.001,tree=j[2]*.001,frozen=j[3]*.001,residualL1=j[7][8],realL1=j[7][9],D1=j[7][0],D2=j[7][1],D3=j[7][2],nextD=j[7][3],
        term=j[7][4],unopened=j[7][5],Hgap=j[7][6],Mgap=j[7][7],fuel=w[0],nodes=w[1],laws=w[14],closed=w[15],unsafe=w[19],
        menuCount=w[11],reopen=w[5],est=w[6],exit=w[8],cuts=z['counter'][1],pair=z['counter'][5],focusM=z['counter'][4],
        pre_ms=z['clock'][0]/1e6,risk_ms=z['clock'][1]/1e6)
def value(h,finite):
    return (h+48*(h>0)) if finite else -h
def prepare(r,n):
    b=trial_at(r,'b')['trace']
    a=trial_at(r,'prices')['trace']
    assert a['menu']==b['menu']and a['pre']==b['pre']and a['post']==b['post']
    finite,seed,grid=a['book']
    assert len(grid)==n and all(len(t)==len(b['menu'])for t in grid)
    valid=[row for row in grid if None not in row]
    return b,finite,seed,valid
def cross(x):
    def best(v):return max(range(len(v[0])),key=lambda i:sum(t[i]for t in v))
    return avg(avg(t[best_v]for t in x[k::2]) for k,best_v in [(0,best(x[1::2])),(1,best(x[::2]))])
def analyze(group,variants,num,save_csv=True):
    results=[];quotes=[];books=[]
    for r in indices(group):
        b,l,seed,rawgrid=prepare(r,num)
        paths=[v[0]for v in b['menu']]
        assert len({str(k)for k in paths})==len(paths)
        table=[[value(h,l)for h in t]for t in rawgrid]
        books.append(dict(**r,seed=seed,finite=int(l),menu=len(paths),tickets=num,complete=len(table)))
        ok=len(table)==num
        unit='U'if l else'paid'
        if ok:
            cf=cross(table)
            mu=list(map(avg,zip(*table)))
            for j,v in enumerate(b['menu']):
                col=[a[j]for a in rawgrid]
                quotes.append(dict(**r,j=j,path=str(v[0]),static=v[1]/1000,tree=v[2]/1000,shadow=v[3]/1000,unit=unit,utility=mu[j],
                    hp_or_paid=avg(col),survival=avg(h>0 for h in col)if l else'',crossfit=cf))
        for c in ['b',*variants[r['arm']]]:
            trial=trial_at(r,c)
            z=trial['trace'];s=stats(z)
            ids=[paths.index(v[0]) for v in z['menu']]
            a,d,t,h=[ids[s[k]]for k in ('pre','post','static','shadow')]
            p=b['pre'];q=b['post']
            row=dict(**r,variant=c,unit=unit,tickets=len(table),**s,refPre=a,refPost=d,preChange=int(a!=p),postChange=int(d!=q),
                     swapped=int(a!=d),shadowChange=int(a!=h),menuChange=int(len(ids)!=len(paths)),paired=int(ok))
            if ok:
                dif=[v[d]-v[q]for v in table]
                se=stat.stdev(dif)/math.sqrt(num)
                row.update(dPre=mu[a]-mu[p],dPost=mu[d]-mu[q],dShadow=mu[h]-mu[p],riskGain=mu[d]-mu[a],
                    headroom=cf-mu[d],staticGain=mu[d]-mu[t],deltaSE=se,adv=avg(x[d]-x[q]for x in rawgrid),
                    win=avg(int(x[d]>0)-int(x[q]>0)for x in rawgrid)if l else'')
            else:row.update({k:''for k in ('dPre','dPost','dShadow','riskGain','headroom','staticGain','deltaSE','adv','win')})
            results.append(row)
    if save_csv:
        for key,data in [('POINTS',results),('BOOKS',books),('CANDIDATES',quotes)]:export(group.upper()+'_'+key+'.csv',data)
    return results
PILOT={'M':['mfull','mroot','mfocus'],'H':['bounds','value','reach','both','k8','k16','share','shift','split','pair','pair_shift']}
def groupby(rows,*keys):
    d=defaultdict(list)
    for r in rows:d[tuple(r[k]for k in keys)].append(r)
    return d
def summary(rows):
    for key,z in groupby(rows,'arm','unit','variant').items():
        good=[r for r in z if r['paired']]
        print(*key,len(z),len(good),*[sum(r[k]for r in z)for k in ('preChange','postChange','menuChange')],
            *[round(avg(r[k]for r in good),4)if good else'-'for k in ('dPre','dPost','adv','riskGain','headroom','D1','D2','cuts','focusM')])
if __name__=='__main__':summary(analyze('pilot',PILOT,96))
