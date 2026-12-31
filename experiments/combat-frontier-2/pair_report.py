"""Two-target strategy. Closed-loop prices are independent of any timing stream."""
from duotest import *
def combine(data,name,arms):
    ag=[]
    for i,a in sorted({(int(r['i']),int(r['a']))for r in data}):
        probs={'.'.join(r['root'].split('.')[1:3]):F(r['weight'])for r in roots(i,a)}
        byarm={}
        rs=[r for r in data if int(r['i'])==i and int(r['a'])==a]
        prices={'.'.join(r['root'].split('.')[1:3]):F(r['lower'])for r in roots(i,a)}
        for m in arms:
            obs=[r for r in rs if r['arm']==m]
            assert len(obs)==len(probs)and {r['x']+'.'+r['y']for r in obs}==set(probs)
            assert all(float(r['tail'])==0 for r in obs),(i,a,m)
            def avg(k):return sum(float(probs[r['x']+'.'+r['y']])*float(r[k])for r in obs)
            opt=float(ref(i,a))
            assert abs(avg('ref')-opt)<1e-9 and abs(avg('J')-avg('R')-opt)<1e-9
            for r in obs:assert abs(float(prices[r['x']+'.'+r['y']])-float(r['ref']))<1e-9
            worst=max(obs,key=lambda r:float(r['R']))
            rec=dict(i=i,a=a,deck=roots(i,a)[0]['deck'],transfer=int((i,a)in hold),arm=m,V=opt,J=avg('J'),R=avg('R'),
                worst_hp=worst['x']+'.'+worst['y'],worst_R=float(worst['R']),n=len(obs),tail=0,
                estimates=avg('bid'),surprise=avg('J')-avg('bid'),pay_first=avg('initial'),d1=avg('d1'),d2=avg('d2'),
                first=avg('first'),second=avg('second'),tie=avg('simultaneous'),turns=avg('turns'),segments=avg('segments'),states=avg('count'))
            byarm[m]=rec
        for m,r in byarm.items():
            r['gain_using_D21']=r['R']-byarm['D21']['R']
            ag.append(r)
    save(D/f'{name}-CELL.csv',ag)
    stats=[]
    for group,cells in [('transfer',hold),('transfer7',[x for x in hold if x[0]==7]),('transfer8',[x for x in hold if x[0]==8]),('dev',devpairs),('all',allpairs)]:
        for arm in arms:
            l=[z for z in ag if z['arm']==arm and (z['i'],z['a'])in cells]
            if not l:continue
            assert len(l)==len(cells)
            gaps=[r['gain_using_D21']for r in l]
            high=max(l,key=lambda z:z['R']);best=max(l,key=lambda z:z['gain_using_D21']);low=min(l,key=lambda z:z['gain_using_D21'])
            row=dict(group=group,arm=arm,n=len(l),hp=sum(z['n']for z in l),
                R=statistics.mean(z['R']for z in l),worst=high['R'],i=high['i'],a=high['a'],
                positive=sum(x>1e-8 for x in gaps),negative=sum(x<-1e-8 for x in gaps),
                gained=statistics.mean(max(x,0)for x in gaps),lost=statistics.mean(max(-x,0)for x in gaps),
                net=statistics.mean(gaps),min=min(gaps),max=max(gaps),best_cell='%d/%d'%(best['i'],best['a']),worst_cell='%d/%d'%(low['i'],low['a']))
            stats.append(row)
            if group=='transfer' or arm in ('D21','M21'):
                print(group,arm,*(round(row[k],6)for k in ('R','worst','net','min','max')),row['i'],row['a'],row['positive'],row['negative'])
    save(D/f'{name}-TOTAL.csv',stats)
def dual():
    data=rows(W/'dual-roots.csv')
    for i,a in allpairs:
        for k in range(len(slices(i,a))):
            p=namepath(f'dual-{k}-24','flow',i,a)
            t=read(p.with_suffix('.run'))
            assert t['sha']==digest(p)and t['rc']==0 and t['binary']==digest(W/'duo2.exe')
    combine(data,'DUAL',dual_names.split(','))
def timing(runs,names,stem='pairtime',exe='duo2'):
    data=[]
    for i,a in allpairs:
        path=namepath(stem,'bench',i,a)
        raw=execute(exe,'bench',i,a,24,13,runs,names,path,','.join(pairhp(i,a)))
        log=read(path.with_suffix('.run'))
        cache={}
        for label,*r in csv.reader(raw.splitlines()):
            assert label=='PERF'
            y=dict(zip('arm x y round first play ns cpu code paid turns segments memo work'.split(),r,strict=True))
            k=tuple([y['x'],y['y'],y['arm'],int(y['round'])//2])
            v=tuple(y[z]for z in 'code paid turns segments memo work'.split())
            assert cache.setdefault(k,v)==v
            data.append(dict(i=i,a=a,peak=log['peak'],**y))
        assert len(cache)==(runs//2)*len(names.split(','))*len(pairhp(i,a))
        print(i,a,round(log['elapsed'],1),round(log['peak']/1e6,2),flush=True)
    save(W/f'{stem}.csv',data)
    t=[]
    for i,a in allpairs:
        for m in names.split(','):
            rs=[r for r in data if r['i']==i and r['a']==a and r['arm']==m]
            assert len(rs)==runs*len(pairhp(i,a))
            t.append(dict(i=i,a=a,method=m,n=len(rs),transfer=int((i,a)in hold),peak=max(r['peak']for r in rs),
                max_ms=max(float(r['ns'])for r in rs)/1e6,**{k:statistics.mean(float(r[k])for r in rs)for k in ('first','play','ns','cpu','paid','turns','segments','memo','work')}))
    save(D/f'{stem.upper()}.csv',t)
    for m in names.split(','):
        l=[r for r in t if r['method']==m and r['transfer']]
        print(m,[round(statistics.mean(x[k]for x in l)/1e6,3)for k in ('first','play','ns','cpu')],max(x['peak']for x in l))
if __name__=='__main__':
    if sys.argv[1]=='cost':timing(8,'D21,M21,D00,D11')
    else:dual()
