"""Aggregate on complete pairs. No use in an online decision."""
from series5 import *
from fractions import Fraction as F
import random,math,room5
def avg(a):return round(mean(a),7)
def times(name,kind,x):
    z=sorted(t/1e6 for t in x)
    return dict(arm=name,clock=kind,n=len(z),mean=avg(z),median=median(z),p95=z[math.ceil(.95*len(z))-1],maximum=z[-1],sum_ms=round(sum(z),4))
def effect(name,what,arr):
    vals=list(arr.values())
    n=len(vals);assert n>1
    rng=random.Random(7251)
    xs=sorted(sum(rng.choices(vals,k=n))/n for _ in range(10000))
    worst=min(arr,key=arr.get);best=max(arr,key=arr.get);k=max(arr,key=lambda j:abs(arr[j]))
    return dict(arm=name,metric=what,N=n,mean=avg(vals),low=round(xs[249],7),high=round(xs[9749],7),plus=sum(v>0 for v in vals),
     flat=vals.count(0),minus=sum(v<0 for v in vals),worst=round(arr[worst],6),world=worst,best=round(arr[best],6),top=best,omitted=k,drop=avg(v for j,v in arr.items()if j!=k))
def kind(v):
    h=control(v)
    if h==None:return 'none'
    head=v['K'][0]
    if head[4]>0:return 'positive'if next(x for x in v['J']if x[0]==h)[3]>0 else 'possible'
    return 'random0'if head[6]else 'turn0'if head[7]else 'immediate'
def category(base,v):
    h=control(v)
    if h==None:return 'no'
    if flat(base)==flat(v):return 'identical'
    prefix=sum(z[2]for z in base['T'][:h]);m=base['T'][h][2]
    if flat(v)[prefix]!=flat(base)[prefix]:return 'first'
    return 'later'if flat(v)[prefix:prefix+m]==flat(base)[prefix:prefix+m]else 'segment'
def norm(hi):return '' if hi==INF else str(F(hi,Q))
def outcomes():
    z=lock();games=[get(f'math/{i}.gz')['games']for i in range(512)]
    offline=[get(f'offline/{i}.gz')for i in range(512)]
    timeline=[];stages=[];totals=[];pairs=[];people=[];cost=[];rows=[];saves=[]
    for name in MODES+['E-78']:
        vs=[g[name]for g in games if name in g]
        for field in ('wall','cpu','ns'):
            if field in vs[0]:timeline.append(times(name,field,(v[field]for v in vs)))
        if '-B'in name or name=='E-78':continue
        js=[j for v in vs for j in v.get('J',[])]
        ts=[j[-1]for j in js]
        timeline.append(times(name,'request',ts))
        for ok in [True,False]:
            timeline.append(times(name,'success'if ok else 'rejected',(j[-1]for j in js if (j[2]==0)==ok)))
        bins=defaultdict(list)
        for v in vs:
            for j in v.get('J',[]):
                rr=[r for r in v['R']if r[0]==j[0]]
                for label,fn in [('finite',lambda r:r[21]<INF),('first',lambda r:r[22]),('2',lambda r:r[21]-r[20]<=2*Q),
                                ('0.25',lambda r:r[21]-r[20]<=Q//4),('closed',lambda r:r[20]==r[21])]:
                    r=next((r for r in rr if fn(r)),None)
                    if r:bins[label].append((r[23],r[25]))
        for label,data in bins.items():
            stages.append(dict(arm=name,milestone=label,requests=len(js),reached=len(data),median_nodes=median(x[0]for x in data),mean_nodes=avg(x[0]for x in data),median_ms=median(x[1]for x in data)/1e6))
        rs=[r for v in vs for r in v.get('R',[])]
        cost.append(dict(arm=name,requests=len(js),ok=sum(j[2]==0 for j in js),no_witness=sum(j[2]==3 for j in js),wide=sum(j[2]==4 for j in js),
                         nodes=sum(r[9]for r in rs),edges=sum(r[10]for r in rs),hits=sum(r[11]for r in rs),rows=sum(r[12]for r in rs),
                         turn=sum(r[13]for r in rs),step=sum(r[14]for r in rs),work=sum(r[15]for r in rs),support=sum(r[16]for r in rs),pruned=sum(r[17]for r in rs),binding=sum(r[19]for r in rs)))
    for label,names,xname in [('E',['E'],'X'),('S',['J51','J173'],'X'),('Y',['E'],'Y')]:
        metrics=[];grid=[];by=defaultdict(list);funnel=Counter();stats=[]
        for pos,(i,k,t,w,e)in enumerate(z['roster']['test']):
            o=offline[pos];assert o['pos']==pos and o['ticket']==t
            for arm in names:
                g=games[pos];v=g[arm+'-'+xname];base=g[arm+'-B']
                bit=4 if label=='Y'else 2
                h=first(base,bit);j=control(v)
                u=o['data']['early'if bit==4 else arm]
                assert (u is None and h is None)or u[0]==h
                key=dict(world=w,entry=e,condition=t,seed=58 if arm=='E'else int(arm[1:]))
                a,b=base['B'][0],v['B'][0]
                assert a[1]==b[1]==1
                hit=int(h!=None);took=int(j!=None)
                y=lo=hi='';left=right=resolved=0;size=0
                if hit:
                    result=o['solves'][u[1]];_,l,q,f,n,sel,_=result['O'][0]
                    assert l<=q and n<=173500
                    y=sum(z[3]for z in base['T'][h:])
                    lo=norm(l);hi=norm(q)
                    left=0 if q==INF else float(y-F(q,Q))
                    right=float(y-F(l,Q))
                    resolved=left if q==l else 0
                    funnel['finite']+=q<INF;funnel['exact']+=q==l;funnel['offline_first_proven']+=f
                    funnel['cut']+=q==INF;funnel['wide']+=l<q<INF
                    funnel['negative_right']+=right<0;funnel['negative_left']+=left<0
                    for cause,idx in [('turn_limit',13),('step_limit',14),('budget_limit',15),('atom_limit',16),('binding',19)]:
                        if l<q and any(r[idx] for r in result['R']):funnel[cause]+=1
                    size=n
                grid.append(dict(**key,hit=hit,suffix=y,lo=lo,hi=hi,base_hp=a[0],hybrid_hp=b[0],
                                 base_ms=base['wall']/1e6,hybrid_ms=v['wall']/1e6,taken=took))
                shoot=v.get('J',[])
                c=category(base,v);knd=kind(v)
                if shoot:assert shoot[0][0]==h
                random0=any(z[10]>1 for z in v['T'])
                if took:
                    firsttake=next(z for z in shoot if z[0]==j)
                    funnel['exact_take']+=firsttake[4]==firsttake[3]
                    funnel['on_first']+=h==j;funnel['delayed']+=h!=j
                    funnel['across']+=random0
                    funnel['responded']+=any(z[10]>1 for z in v['T'][:-1])
                    funnel['new_turn']+=any(z[11]for z in v['T'][j:])
                    funnel['inside_turn']+=any(z[10]>1 and not z[11]for z in v['T'][j:])
                    funnel['follows']+=sum(z[4]==2 for z in v['T'])
                    funnel['replaced']+=len(base['T'])-j
                    funnel['rerun']+=sum(z[4]==3 for z in v['T'])
                    funnel[knd]+=1;funnel['change_'+c]+=1
                funnel['games']+=1;funnel['eligible']+=first(base,4)!=None;funnel['trigger']+=hit
                funnel['any_finite']+=any(q[4]<INF for q in shoot);funnel['any_first']+=any(q[5]for q in shoot)
                funnel['supported']+=bool(shoot)and all(z[19]==0 for z in v['R'])
                funnel['complete']+=took;funnel['requests']+=len(shoot)
                funnel['failed']+=len(shoot)-took;funnel['no_take']+=bool(hit and not took)
                funnel['first_finite']+=bool(shoot and shoot[0][4]<INF);funnel['first_proved']+=bool(shoot and shoot[0][5])
                funnel['first_exact']+=bool(shoot and shoot[0][3]==shoot[0][4])
                delta=a[0]-b[0]
                row=dict(arm=label,seed=key['seed'],pos=pos,world=w,entry=i,condition=k,hit=hit,at=h,take=j,kind=knd,change=c,
                         random=int(random0),base=a[0],paid=b[0],saved=delta,base_pot=a[-1],x_pot=b[-1],y=y,lo=lo,hi=hi,off_nodes=size,
                         left=left,right=right,ms0=base['wall']/1e6,ms1=v['wall']/1e6,tries=len(shoot))
                rows.append(row)
                gain=sum(z[6]for z in base['T'][j:])/1e6 if took else 0
                solver=sum(q[-1]for q in shoot)/1e6
                by[w].append(dict(hp=delta,left=left,right=right,exact_subset=resolved,time=(base['wall']-v['wall'])/1e6,pot=a[-1]-b[-1]))
                stats.append(dict(paid0=a[0],paid=b[0],pot0=a[-1],pot=b[-1],ms0=base['wall']/1e6,ms=v['wall']/1e6,
                        cpu0=base['cpu']/1e6,cpu=v['cpu']/1e6,request=solver,replaced=gain,
                        same_replaced=gain if c=='identical'else 0,battle_ratio=v['wall']/base['wall']))
        totals.append(dict(arm=label,**funnel))
        assert len(by)==128 and all(len(x)==4*len(names)for x in by.values())
        central={k:avg(d[k]for d in stats)for k in stats[0]}
        saves.append(dict(arm=label,**central,ratio=round(central['ms']/central['ms0'],6)))
        for field in next(iter(by.values()))[0]:
            pairs.append(effect(label,field,{w:mean(d[field]for d in by[w])for w in sorted(by)}))
        file=OUT/f'arithmetic/{label}.csv'
        b=io.StringIO();a0=csv.DictWriter(b,room5.DATA,lineterminator='\n');a0.writeheader();a0.writerows(grid)
        save(file,b.getvalue().encode())
        print(label,totals[-1],saves[-1]);print([x['mean']for x in pairs[-6:]])
    for a in ('E-B','E-X','E-Y','E-78'):
        v=[games[j][a]for j in range(0,128,4)]
        people.append(dict(arm=a,n=len(v),paid=avg(z['B'][0][0]for z in v),ms=avg(z['wall']/1e6 for z in v)))
    for name in ('E-X','E-Y'):
        x={z['roster']['test'][j][3]:games[j]['E-78']['B'][0][0]-games[j][name]['B'][0][0]for j in range(0,128,4)}
        pairs.append(effect(name,'vs78',x))
    off=[v for o in offline for v in o['solves']]
    timeline.append(times('offline','wall',(v['wall']for v in off)))
    timeline.append(times('offline','service-wall',(v['ns']for v in off)))
    for i,p in enumerate(z['stages']):
        rr=[r for v in off for r in v['R']if r[1]==i+1]
        stages.append(dict(arm='offline',milestone=i+1,requests=len(rr),reached=sum(r[20]==r[21]for r in rr),median_nodes=median(r[23]for r in rr),mean_nodes=avg(r[23]for r in rr),median_ms=median(r[25]for r in rr)/1e6))
    save('score/entries.gz',rows)
    for n,v in [('FLOW',totals),('SUMMARY',saves),('TIME',timeline),('BUDGET',cost),('STAGES',stages),('PAIR',pairs),('EQUAL',people)]:
        table(n+'.csv',v)
def physical():
    z=lock();rows=[];times0=[];ratios=[];by={};worlds={};c=Counter()
    for i,_,_,w,e in z['roster']['native']:
        games=get(f'native/{i}.gz')['games'];p=games['P'];b=games['B'];x=games['X']
        assert p['clock']['wall']>0
        for a,v in games.items():
            took=[d for d in v.get('decisions',[])if d['ctrl']['T'][0][4]==1]
            rows.append(dict(i=i,world=w,arm=a,entry=e,won=1-int(v['death']),paid=v['loss'],hp=v['settled'],pot=v['drink'],
                ms=v['clock']['wall']/1e6,cpu=v['clock']['cpu']/1e6,vsP=v['clock']['wall']/p['clock']['wall'],take=int(bool(took)),
                chance=int(any(d['ctrl']['T'][0][10]>1 for d in v.get('decisions',[]))),
                requests=sum(len(d['ctrl'].get('J',[]))for d in v.get('decisions',[]))))
        if not b['death']and not x['death']:by[w]=b['loss']-x['loss']
        worlds[w]=x['settled']-b['settled']
        c['rescue']+=b['death']and not x['death'];c['reverse']+=x['death']and not b['death']
    for a in ['P','B','X']:
        f=[v for v in rows if v['arm']==a]
        for what in ['ms','cpu']:times0.append(times(a,what,[v[what]*1e6 for v in f]))
        ratios.append(dict(arm=a,n=len(f),**{k:sum(v[k]for v in f)for k in ('won','pot','take','chance','requests')},
             mean_hp=avg(v['hp']for v in f),mean_paid=avg(v['paid']for v in f),max_ratio=max(v['vsP']for v in f),
             above=sum(v['vsP']>20 for v in f),worst_i=max(f,key=lambda v:v['vsP'])['i']))
    table('REAL.csv',rows);table('NATIVE.csv',ratios);table('NATIVE_TIME.csv',times0)
    table('NATIVE_PAIR.csv',[effect('X','settled',worlds),effect('X','common_paid',by)])
    print(ratios,c);save('score/finite.json',c)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
