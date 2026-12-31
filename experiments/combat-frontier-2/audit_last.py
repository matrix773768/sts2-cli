"""Read-only checks against recorded data. No simulation or search."""
from lab import *
from statistics import mean
def expand():
    z=W/'seapunk'
    b=read(z/'plan.json'); costs=rows(z/'flow.csv')
    assert len(costs)==21*7*12
    detail=[];summary=[];opened=[]
    for a in b['new']:
        sets=[read(f) for f in z.glob(f'exact-{a}-*.json')]
        [cert]=[u for u in sets if u['closed']]
        for v in sets:
            assert all(F(lo['lo'])<=F(hi['lo'])<=F(lo['hi'])for lo,hi in zip(v['roots'],cert['roots'],strict=True))
            if not v['closed']:opened.append([a,v['t'],cert['t']])
        opts={r['hp']:F(r['lo'])for r in cert['roots']if F(r['lo'])==F(r['hi'])and F(r['residual'])==0}
        assert sorted(opts)==sorted(b['hp'])
        for k,name in [('duo2','D21'),('duo2','M21')]+[('grid3',m)for m in ('D21','D10','D20','A21','B21')]:
            t=[x for x in costs if int(x['a'])==a and x['engine']==k and x['method']==name]
            assert sorted(x['hp']for x in t)==sorted(opts)
            err=[]
            for x in t:
                d=F(x['J'])-opts[x['hp']]
                assert float(x['tail'])==0 and float(d)>=-1e-9
                err.append(float(d))
                if k=='duo2'and name=='D21':detail.append(dict(a=a,hp=x['hp'],depth=cert['t'],value=str(opts[x['hp']]),D21=x['J'],R=float(d),tail=x['tail'],peak=cert['peak']))
            if k=='duo2'and name=='D21':base=mean(err)
            summary.append(dict(a=a,engine=k,arm=name,V=float(mean(opts.values())),J=mean(float(x['J'])for x in t),
                R=mean(err),extra=mean(err)-base,worst_hp=t[err.index(max(err))]['hp'],worst=max(err),n=len(t)))
    save(D/'SEA-ROOTS.csv',detail);save(D/'SEA-CELLS.csv',summary)
    print('extended',len(detail),opened)
    for k,m in dict.fromkeys((x['engine'],x['arm'])for x in summary):
        t=[x for x in summary if (x['engine'],x['arm'])==(k,m)]
        print(k,m,mean(x['R']for x in t),max((x['R'],x['a'])for x in t),max(x['extra']for x in t))
def recalc():
    a=rows(D/'COSTS.csv'); b=rows(W/'timing1-times.csv')
    for m in ['F21@12','plan0@7','U21@12']:
        t=[r for r in a if r['arm']==m];s=[r for r in b if r['m']+'@'+r['h']==m]
        assert len(s)==len(t)==25
        [y]=[r for r in rows(D/'TECH.csv')if r['group']=='0'and r['arm']==m]
        for v in t:assert abs(float(ref(int(v['i']),int(v['a'])))+float(v['R'])-float(v['J']))<1e-9
        assert abs(mean(float(r['R'])for r in t)-float(y['mean']))<1e-10
        for f in ('actor','cpu','total'):
            assert abs(mean(float(r[f])for r in s)-float(y[f+'_ms']))<1e-9
        print(m,sum(int(r['N'])for r in s),mean(float(r['total'])for r in s))
    e=[r for r in rows(D/'SWITCH.csv')if r['arm']=='U21@12']
    assert len(e)==25 and max(abs(float(x['delta'])-float(x['improve'])+float(x['worsen'])) for x in e)<1e-8
    for f,c in [('PHYSICAL1','error'),('PHYSICAL2','err')]:
        t=rows(D/(f+'.csv'));assert max(abs(float(r[c]))for r in t)<1e-9
        print(f,len(t),sum(int(r['n'])for r in t),max(float(r[c])for r in t))
    t=rows(D/'DUAL-CELL.csv')
    for r in t:assert abs(float(ref(int(r['i']),int(r['a'])))+float(r['R'])-float(r['J']))<1.e-9
    r=rows(D/'COSTDUO.csv')
    for m in ('D21','M21'):
        s=[v for v in r if v['transfer']=='1'and v['method']==m]
        print(m,[mean(float(v[k])for v in s)/1e6 for k in ('ns','cpu')],max(int(v['peak'])for v in s))
    t=rows(D/'APP-PAIRS.csv');print('APP',list(t[0]))
    for m in ['T','D21','P','M21']:
        u=[v for v in rows(D/'NEW-MATCH.csv')if v['arm']==m]
        [r]=[v for v in rows(D/'NEW-BUILD.csv')if v['arm']==m and v['group']=='0']
        assert abs(mean(abs(float(x['D']))for x in u)-float(r['absD']))<1.e-10
        print(m,len(u),sum(int(x['flip'])for x in u),r['absD'])
def live():
    ps=list((W/'a1').glob('check-*.valid'))
    assert len(ps)==420
    seen=set();paired=collections.defaultdict(list);diff=[];wall=[];wins=[0,0]
    counts=collections.Counter();allrows=[]
    for p in ps:
        card=read(p);f=p.with_suffix('.csv')
        assert digest(f)==card['sha']
        group=rows(f);assert len(group)==60
        wall.append(card['wall']);counts.update({x:card[x]for x in ('shared','states')})
        for x in group:
            n=int(x['n']);assert n not in seen;seen.add(n)
            i,a,s=map(int,[x['i'],x['a'],x['master']])
            d=int(x['D21_hp'])-int(x['T_hp'])
            paired[i,s].append(d);diff.append(d)
            w=int(x['D21_win'])-int(x['T_win'])
            if w:wins[int(w<0)]+=1
            assert (i==7 and 0<=a<28)or(i==8 and a in (0,1,2,4,7,10,22))
            allrows.append(x)
    assert len(paired)==1440 and all(len(a)==(28 if i==7 else 7)for (i,s),a in paired.items())
    [y]=[r for r in rows(D/'A1-TOTAL.csv')if (r['group'],r['test'],r['control'])==('all','D21','T')]
    assert wins==[int(y['saved']),int(y['lost'])]and abs(mean(diff)-float(y['delta']))<1e-12
    assert [max(diff),min(diff)]==[int(y['best']),int(y['worst'])]
    print(len(seen),len(paired),sum(diff),wins,min(diff),max(diff),counts,[sum(c)/25.2 for c in zip(*wall)])
    # Independent pairs bootstrap by explicit cluster indexing, no original multinomial weights.
    import numpy as np
    rng=np.random.default_rng(27401756); samples=0
    for i in (7,8):
        v=np.array([sum(t)for (h,s),t in sorted(paired.items())if h==i])
        samples+=np.concatenate([rng.choice(v,size=(n,720)).sum(1)for n in [500]*19+[499]])/25200.
    print('check_interval',np.quantile(samples,[.025,.975]))
    print('last receipt',max(read(p)['when']for p in ps))
    print('batch',len(list((W/'seapunk/play').glob('D*.ok'))))
def bindings():
    n=0;rev=set()
    for p in sorted(D.glob('LOCK-*.json')):
        assert read(p)['base']==HEAD
        for k,h in read(p)['sha256'].items():
            f=R.parent/k;n+=1
            if f.exists()and digest(f)==h:continue
            v=next((v for v in [W/'v1'/f.name,W/'versions'/h/f.name]if v.is_file()and digest(v)==h),None)
            assert v is not None,(p,k,h)
            rev.add(str(v.relative_to(W)))
    print('bindings',n,sorted(rev))
    for f in (D/'HISTORY.csv',D/'SCHEDULE.csv'):
        assert rows(f)
if __name__=='__main__':
    bindings();expand();recalc();live()
