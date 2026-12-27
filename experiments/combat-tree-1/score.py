"""Registered donor-cluster bootstrap. Raw panels, no winner filtering."""
from main_tree import *
import numpy as np
@lru_cache(None)
def samples(n):
    rnd=random.Random(57031)
    return np.array([rnd.choices(range(n),k=n) for _ in range(10000)],'i4')
def ci(y):
    t=np.array(y)
    return np.percentile(t[samples(len(t))].mean(1),[2.5,97.5]).tolist()
def effect(rows,x):
    y=np.array(x,dtype=float)
    lo,hi=ci(y)
    return dict(n=len(rows),gain=y.mean(),lo=lo,hi=hi,better=sum(y>0),tied=sum(y==0),worse=sum(y<0),
        drop_best=(sum(y)-max(y))/(len(y)-1) if max(y)>0 else y.mean(),min=min(y),worst=rows[int(y.argmin())]['rank'])
def per_arm(items):
    return {key:mean(r.get(key,0) for r in items) for key in setkeys(items)}
def setkeys(items):
    return list(dict.fromkeys(k for r in items for k in r))
def compare():
    return [('U640','C640'),('G1','C640'),('R640','C640'),('E2','C640'),('D1','C640'),('C160','C640'),('C130','C640'),
            ('G1','D1'),('D1','U640'),('G1','W0'),('W0','W15'),('B15','W15'),('W15','D1'),('W0','D1'),('G1','W15'),
            ('G1','B15'),('G1','U640'),('G1','A1'),('G1','A2'),('G1','C130'),('G1','E2'),('A1','A2'),('A1','D1'),
            ('A2','U640'),('A2','C640'),('A2','C130'),('E2','D1'),('E2','W15'),('E2','C130')]
def math_stats():
    checkplan()
    avg=[];cond=[];effects=[];meter=[];entries=[];rare=[]
    for room in ['Normal','Weak']:
        rows=sorted([r for r in roster() if r['room']==room],key=lambda r:r['donor'])
        vector={a:[] for a in PANEL};ev={a:[] for a in PANEL}
        for r in rows:
            meta=dict(rank=r['rank'],donor=r['donor'],room=r['room'],enemy=r['enemy'])
            data=[group(r,j) for j in range(8)]
            for j,v in enumerate(data):
                cond.append(dict(**meta,condition=j,**{a:v[a]['paid'] for a in PANEL},
                    incomplete=' '.join(a for a in PANEL if not v[a]['won'])))
            means={}
            for a in PANEL:
                v=[describe(y[a],a) for y in data]
                vec=[data[j][a] for j in range(8)]
                vector[a].append(vec)
                ev[a]+=v
                q=per_arm(v);means[a]=q['paid']
                meter.append(dict(**meta,arm=a,solo_ms=v[0]['ms'],solo_cpu=v[0]['cpu'],**q))
                for j,b in enumerate(vec):
                    if not b['won'] or v[j]['failed'] or v[j]['cuts']:
                        rare.append(dict(**meta,condition=j,a=a,won=b['won'],failed=v[j]['failed'],cuts=v[j]['cuts'],fallback=v[j].get('d0return',0)))
            entries.append(dict(**meta,**means))
        for a,rec in ev.items():
            solo=rec[::8];many=[q for i,q in enumerate(rec) if i%8]
            avg.append(dict(room=room,arm=a,donors=len(rows),runs=len(rec),solo=mean(q['ms'] for q in solo),solo_cpu=mean(q['cpu'] for q in solo),
                many=mean(q['ms'] for q in many),many_cpu=mean(q['cpu'] for q in many),p95=np.percentile([q['ms'] for q in solo],95),
                incomplete=sum(1-q['won'] for q in rec),fails=sum(q['failed'] for q in rec),**per_arm(rec)))
        for old,new in compare():
            losses=[];changes=[];first=[];gains=[]
            for left,right in zip(vector[old],vector[new]):
                gains.append(mean(b['paid']-t['paid'] for b,t in zip(left,right)))
                for b,t in zip(left,right):
                    losses.append(t['paid']-b['paid'])
                    changes.append([q[3:5] for q in b['steps']]!=[q[3:5] for q in t['steps']])
                    first.append(b['steps'][0][3:5]!=t['steps'][0][3:5])
            f=lambda a:mean(q['ms'] for q in ev[a][::8])
            effects.append(dict(room=room,base=old,test=new,**effect(rows,gains),ratio=f(new)/f(old),
                 change=mean(changes),first=mean(first),over1=sum(t>1 for t in losses),over5=sum(t>5 for t in losses),
                 save5=sum(t< -5 for t in losses),worst_run=max(losses),incomplete=sum(1-v['won'] for a in [old,new] for v in ev[a])))
    for name,values in [('MEANS',avg),('PAID',cond),('PAIRS',effects),('TIMING',meter),('DONORS',entries),('LIMITS',rare)]:
        table(name+'.csv',values)
    print([(r['arm'],round(r['paid'],3),round(r['solo'],1),r['incomplete'],r['fails']) for r in avg if r['room']=='Normal'])
def native_stats():
    plan=checkplan();out=[];av=[];diff=[]
    rows=roster()[:10]
    for i,r in enumerate(rows,1):
        v=get(f'native/{i}.gz')
        assert v['key']==r['key']
        for wave in ['results','repeat']:
            if wave not in v:continue
            for a,arm in NATIVE.items():
                x=v[wave][a]
                assert not x.get('error') and x['loss']==sum(x['bills'])
                out.append(dict(rank=r['rank'],donor=r['donor'],enemy=r['enemy'],wave=wave,arm=arm,paid=x['loss'],death=int(x['death']),
                    settled=x['settled'],drink=x['drink'],discard=x['discard'],steps=len(x['tape']),decisions=len(x.get('quotes',[])),
                    wall=x['clock']['wall']/1e6,cpu=x['clock']['cpu']/1e6,ratio=x['clock']['wall']/v[wave]['P']['clock']['wall'],
                    downgrade=sum(int(bool(q.get('failed'))) for q in x.get('quotes',[])),off=x.get('off',0)))
    data={}
    for a in NATIVE.values():
        logged=[r for r in out if r['arm']==a]
        items=data[a]=sorted([r for r in logged if r['wave']=='results'],key=lambda r:r['donor'])
        av.append(dict(arm=a,clocks=len(logged),maximum=max(q['ratio'] for q in logged),slowest=max(logged,key=lambda r:r['ratio'])['rank'],
            above=sum(r['ratio']>20 for r in logged),**{k:mean(q[k] for q in items) for k in ('paid','drink','wall','cpu','steps')},
            **{k:sum(q[k] for q in items) for k in ['death','off','downgrade']}))
    for b,a in [('P','C640'),('r','C640'),('G1','C640'),('D1','C640'),('G1','W0'),('G1','W15'),('W0','W15'),('W15','D1'),('G1','D1'),('r','W15'),('r','D1')]:
        old,new=data[b],data[a]
        u=[x['paid']-y['paid'] for x,y in zip(old,new)]
        lives=[v for x,y,v in zip(old,new,u) if not x['death'] and not y['death']]
        diff.append(dict(base=b,test=a,**effect(old,u),losses=sum(y['death']>x['death'] for x,y in zip(old,new)),
              saves=sum(y['death']<x['death'] for x,y in zip(old,new)),survivors=len(lives),survivor_gain=mean(lives) if lives else None))
    table('NATIVE.csv',out);table('NATIVE_AVG.csv',av);table('NATIVE_DIFF.csv',diff)
    print([(r['arm'],r['paid'],r['death'],round(r['maximum'],2)) for r in av])
if __name__=='__main__':
    for key in sys.argv[1:]:globals()[key]()
