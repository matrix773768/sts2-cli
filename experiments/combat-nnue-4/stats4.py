"""One entry per donor. Equal seed and condition weights before inference.
Bootstrap indices match the supplied independent implementation."""
from series4 import *
import random
from functools import lru_cache
from statistics import fmean
@lru_cache(None)
def indices(n):
    rnd=random.Random(42791)
    return np.array([rnd.choices(range(n),k=n) for _ in range(10000)],'i4')
def ci(x):
    d=np.asarray(x,dtype='f8')
    if len(d)<2:return [None,None]
    return np.percentile(d[indices(len(d))].mean(axis=1),[2.5,97.5]).tolist()
def effect(x,rows):
    d=np.asarray(x,dtype='f8')
    lo,hi=ci(x)
    worst=int(d.argmin())
    return dict(n=len(x),gain=float(d.mean()),lo=lo,hi=hi,better=int(sum(d>1e-9)),tied=int(sum(abs(d)<=1e-9)),
        worse=int(sum(d< -1e-9)),without=float((d.sum()-d.max())/(len(d)-1)) if d.max()>0 else None,
        worst=rows[worst]['rank'],min=float(d.min()))
def flatten(x):return [r for v in x for r in v]
def member(a):
    return [a+s for s in 'abc'] if a in STUDENTS else [a]
def alias(a):return a[:-1] if a in NETWORKS else a
def base_arms(group):return ['mu','G1','G3a',*STUDENTS]+(SEARCH if group=='H' else [])
def pairs(group):
    cols=[(a,'Focus') for a in ['G1','B8','Rand','Raw','Same','Only','G3a','mu','B4','B16','B32','B64']]
    cols += [('G1',a) for a in STUDENTS if a!='Focus']+[('B8',a) for a in ['B4','B16','B32','B64','Only','Rand']]+[('Same','Raw'),('G1','Focusa'),('B8a','Focusa')]
    if group=='H':cols += [('T','TG'),('G1','T'),('G1','TG'),('Focus','T'),('Focus','TG')]
    return cols
def bill(b):
    steps=b['steps']
    return dict(paid=b['paid'],drink=drinks(b),wall=b['wall']/1e6,cpu=b['cpu']/1e6,decisions=len(steps),choice=sum(v[13] for v in steps),
        calls=sum(v[22] for v in steps),trials=sum(v[24] for v in steps),cut=sum(v[-1] for v in steps),
        fallback=sum(bool(v[-1]) for v in steps),finish=b['won'],engine=b['ns']/1e6)
def scores():
    cfg=valid()
    avg=[];delta=[];cases=[];progress=[];timings=[];condition=[];participant=[]
    for stage in ['L','R','H']:
        pool=sel(stage,cfg)
        for room in ['Normal','Weak']:
            rows=sorted([r for r in pool if r['room']==room],key=lambda v:v['donor'])
            data=[load(stage,r) for r in rows]
            n=cfg['subtails' if stage=='H' else 'tails']
            assert all(len(v)==n for v in data)
            names=MAIN+(SEARCH if stage=='H' else [])
            info=dict(group=stage,room=room)
            for r,l in zip(rows,data,strict=True):
                for j,t in enumerate(l):
                    assert set(t)==set(names)
                    assert all(b['salt']==number('outer4',r['key'],j) for b in t.values())
                    condition.append(dict(**info,donor=r['donor'],entry=r['rank'],condition=j,**{a:t[a]['paid'] for a in names},
                       unfinished=' '.join(a for a in names if not t[a]['won'])))
            stats={a:[[bill(item[a]) for item in entry] for entry in data] for a in names}
            means={}
            for a in names+STUDENTS:
                records=[flatten([stats[tag][k] for tag in member(a)]) for k in range(len(rows))]
                allrows=flatten(records)
                total={k:fmean(v[k] for v in allrows) for k in allrows[0]}
                means[a]=np.array([fmean(v['paid'] for v in row) for row in records])
                avg.append(dict(**info,arm=a,donors=len(rows),runs=len(allrows),**total,unfinished=sum(not v['finish'] for v in allrows),
                       fallback_count=sum(v['fallback'] for v in allrows),cut_count=sum(v['cut'] for v in allrows),
                       per_decision=total['wall']/total['decisions']))
                if a in names:
                    for r,values in zip(rows,records):
                        timings.append(dict(**info,entry=r['rank'],arm=a,**{k:round(fmean(v[k] for v in values),7) for k in total}))
            baseline=next(v for v in avg if v['group']==stage and v['room']==room and v['arm']=='G1')
            for q in avg:
                if (q['group'],q['room'])==(stage,room):q['ratio']=q['wall']/baseline['wall']
            for a,b in pairs(stage):
                x=means[a]-means[b]
                by={s:float((means[a+s if a+s in names else a]-means[b+s if b+s in names else b]).mean()) for s in 'abc'}
                delta.append(dict(**info,base=a,test=b,**effect(x,rows),**by))
                assert abs(np.mean(x)-fmean(by.values()))<1e-10
            for j,r in enumerate(rows):
                cases.append(dict(**info,donor=r['donor'],rank=r['rank'],enemy=r['enemy'],
                       **{a:means[a][j] for a in base_arms(stage)}))
            if stage=='H':
                den=means['G1']-means['T'];num=means['G1']-means['Focus']
                obj=dict(**info,baseline_gap=den.mean(),gap_ci=ci(den),gain=num.mean(),gain_ci=ci(num),half_ci=ci(num-.5*den))
                if obj['gap_ci'][0]>0:
                    idx=indices(len(rows))
                    d=den[idx].mean(axis=1)
                    vec=num[idx].mean(axis=1)
                    obj.update(share=float(num.mean()/den.mean()),positive=int(sum(d>0)),
                     share_ci_positive=np.percentile(vec[d>0]/d[d>0],[2.5,97.5]).tolist())
                progress.append(obj)
    table('AVERAGES.csv',avg);table('PAIRED.csv',delta);table('DONORS.csv',cases);table('PAID.csv',condition)
    table('PER_ENTRY.csv',timings)
    save(DOC/'CHALLENGE.json',progress)
    for r in delta:
        if r['room']=='Normal' and r['test']=='Focus':print(r['group'],r['base'],r['test'],*[round(r[k],4) for k in ['gain','lo','hi','a','b','c']])
    print('challenge',progress[0])
def physical():
    from physical4 import DECODE
    cfg=valid()
    labels=cfg['native']
    lock=get('native/lock.json')
    logs=[]
    by=sel('physical',cfg)
    for i,r in enumerate(by,1):
        z=get(f'native/{i}.gz')
        assert r['key']==z['key']==lock['sample'][i]['key']
        for wave in ('results','repeat'):
            if wave not in z:continue
            batch=z[wave]
            for a in labels:
                v=batch[a]
                assert not v.get('error') and v['loss']==sum(v['bills'])
                q=v.get('quotes',[])
                logs.append(dict(rank=r['rank'],donor=r['donor'],room=r['room'],enemy=r['enemy'],wave=wave,arm=DECODE[a],
                     paid=v['loss'],death=int(v['death']),settled=v['settled'],drink=v['drink'],discard=v['discard'],steps=len(v['tape']),
                     decisions=len(q),wall=v['clock']['wall']/1e6,cpu=v['clock']['cpu']/1e6,ratio=v['clock']['wall']/batch['P']['clock']['wall'],
                     fallback=sum(x.get('cuts',0)>0 for x in q),off=v.get('off',0),proof=v['proof'] if a=='P' else v['full']['fingerprint']))
    table('NATIVE.csv',logs)
    avg=[];ds=[]
    for room in ('Normal','Weak'):
        data={}
        for a in map(DECODE.get,labels):
            allrows=[v for v in logs if v['room']==room and v['arm']==a]
            s=data[a]=sorted([v for v in allrows if v['wave']=='results'],key=lambda v:v['donor'])
            avg.append(dict(room=room,arm=a,n=len(s),clocks=len(allrows),max_ratio=max(v['ratio'] for v in allrows),
                slowest=max(allrows,key=lambda v:v['ratio'])['rank'],
                **{k:mean(v[k] for v in s) for k in ('paid','wall','cpu','drink','decisions')},
                **{k:sum(v[k] for v in s) for k in ('death','discard','off','fallback')}))
        for a,b in [(u,'Focusa') for u in ['G1','B8a','Randa','G3a','mu','r','P']]+[('G1','B8a'),('G1','Randa'),('G1','G3a')]:
            v,w=data[a],data[b]
            assert [u['donor'] for u in v]==[u['donor'] for u in w]
            x=[i['paid']-j['paid'] for i,j in zip(v,w)]
            live=[d for d,i,j in zip(x,v,w) if not i['death'] and not j['death']]
            ds.append(dict(room=room,base=a,test=b,**effect(x,v),rescued=sum(i['death']>j['death'] for i,j in zip(v,w)),
                lost=sum(i['death']<j['death'] for i,j in zip(v,w)),live=len(live),survivor_delta=mean(live) if live else None))
    table('NATIVE_AVG.csv',avg);table('NATIVE_PAIRS.csv',ds)
    print('native',[(v['arm'],round(v['paid'],3),v['death'],round(v['max_ratio'],3)) for v in avg])
if __name__=='__main__':
    for op in sys.argv[1:]: (physical if op=='physical' else scores)()
