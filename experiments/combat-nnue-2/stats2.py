"""Primary aggregation. One cluster per donor by construction, never by episode."""
from bridge2 import *
import numpy as np
from statistics import mean
def boot(d):
    return np.random.default_rng(2479).integers(0,d,(10000,d))
def interval(x):
    x=np.asarray(x,float)
    ci=np.percentile(x[boot(len(x))].mean(1),[2.5,97.5])
    return [float(x.mean()),*ci.tolist()]
def delta(a,b,unit='paid'):
    x=np.asarray([r[unit] for r in a])-np.asarray([r[unit] for r in b])
    estimate,lo,hi=interval(x)
    return dict(mean=estimate,lo=lo,hi=hi,better=int((x>0).sum()),same=int((x==0).sum()),worse=int((x<0).sum()),
        max=float(x.max()),min=float(x.min()),without=float((x.sum()-x.max())/(len(x)-1)) if len(x)>1 else None)
def ratio(a,b):
    x=np.array([r['wall'] for r in a]);y=np.array([r['wall'] for r in b])
    idx=boot(len(a))
    lo,hi=np.percentile(1-y[idx].sum(1)/x[idx].sum(1),[2.5,97.5])
    return dict(wall_saved=float(1-y.sum()/x.sum()),wall_lo=float(lo),wall_hi=float(hi))
def samples():
    return {r['rank']:r for part in get('dev.gz')['groups'].values() for r in part}
def load_runs(name):
    spec=get('plan.json')[name]
    registry=samples()
    for rank in spec['ranks']:
        r=registry[rank]
        z=get(f'{name}/{rank}.gz')
        assert r['key']==z['key'] and len(z['rolls'])==spec['tails']
        for j,arms in enumerate(z['rolls']):
            assert set(arms)==set(spec['arms'])
            assert {v['salt'] for v in arms.values()}=={number('trajectory',spec['stage'],r['key'],j)}
        yield r,z['rolls']
def observations():
    manifest=get('plan.json')
    rows=[]
    with service('r2',manifest['L']['weights']['G']) as h:
        for name in ['M','L','R','noise','screen']:
            for r,episodes in load_runs(name):
                row=send(h,'menu',r,*r['state'],'G',12,24)
                draw=int(any(x[4] and not x[5] for x in row['A']))
                for a in manifest[name]['arms']:
                    z=[v[a] for v in episodes]
                    assert all(x['won'] for x in z)
                    costs=[x['paid'] for x in z]
                    steps=[unpack(d) for t in z for d in t['steps']]
                    q=dict(batch=name,rank=r['rank'],donor=r['donor'],room=r['room'],enemy=r['enemy'],multi=int(r['multi']),
                           draws=draw,n0=len(row['A']),arm=a,tails=len(z),paid=mean(costs),
                           wall=mean(x['wall'] for x in z)/1e6,cpu=mean(x['cpu'] for x in z)/1e6,
                           kernel=mean(x['ns'] for x in z)/1e6,done=sum(x['won'] for x in z),nodes=len(steps))
                    for k in ['auto','edges','trials','total','calls','reused','hits','walks','plans','cache','cuts','decisions','kept']:
                        q[k]=sum(t[k] for t in steps)
                    for k in ['gen','filter','score','neural']:
                        q[k]=sum(t[k] for t in steps)/1e6/len(z)
                    q['overrides']=sum(t['ix']!=0 for t in steps)
                    for mark,sub in [('root',[unpack(x['steps'][0]) for x in z]),('inner',[unpack(d) for x in z for d in x['steps'][1:]])]:
                        q[mark+'_n']=len(sub)
                        q[mark+'_count']=sum(t['count'] for t in sub)
                        q[mark+'_full']=sum(t['count']==12 for t in sub)
                        q[mark+'_cap']=sum(t['trunc']>0 for t in sub)
                    q['paid_list']=' '.join(map(str,costs))
                    rows.append(q)
    table('BATTLES.csv',rows)
    return rows
def compare(rows):
    avg=[];effects=[]
    def add(name,room,segment,items,pairs):
        by=defaultdict(list)
        for x in items:
            if x['room']==room:by[x['arm']].append(x)
        if not by:return
        for arm,v in by.items():
            n=len(v)
            assert n==len(set(t['donor'] for t in v))
            tails=sum(t['tails'] for t in v)
            q=dict(batch=name,room=room,part=segment,arm=arm,n=n,tails=tails)
            for k in ['paid','wall','cpu','kernel','gen','filter','score','neural']:
                q[k]=mean(t[k] for t in v)
            for k in ['auto','overrides','edges','trials','total','calls','reused','hits','walks','plans','cache','decisions','kept']:
                q[k]=sum(t[k] for t in v)/tails
            q['cuts']=sum(t['cuts'] for t in v)
            for k in ['root','inner']:
                m=sum(t[k+'_n'] for t in v)
                for j in ['_count','_full','_cap']:
                    q[k+j]=sum(t[k+j] for t in v)/m if m else 0
            avg.append(q)
        for a,b in pairs:
            u,v=by[a],by[b]
            assert [x['donor'] for x in u]==[x['donor'] for x in v]
            effects.append(dict(batch=name,room=room,part=segment,base=a,test=b,n=len(u),**delta(u,v),**ratio(u,v)))
    main=[('mu','G'),('mu','once'),('once','G'),('mu','T'),('T','G'),('old','G'),('small','G'),('other','G')]
    search=[('E2',b) for b in ['G4','T4','wide','T1']]+[('G4','wide'),('T1','wide')]
    for room in ('Normal','Weak'):
        for name in ['M','L','R','screen','noise']:
            chosen=[r for r in rows if r['batch']==name]
            if name=='noise':
                common={r['rank'] for r in chosen}
                chosen.extend(r for r in rows if r['rank'] in common and r['batch']=='M' and r['arm']=='T')
                add(name,room,'all',chosen,[('T','Th')])
                continue
            pairs=search if name=='screen' else main
            add(name,room,'all',chosen,pairs)
            if name=='L':
                for k in ['draws','multi']:
                    for v in [0,1]:add(name,room,k+str(v),[r for r in chosen if r[k]==v],pairs)
            if name=='screen':
                for k in [0,1]:
                    add(name,room,['short','long'][k],[r for r in chosen if (r['n0']>4)==k],pairs)
    table('AVERAGES.csv',avg)
    table('PAIRED.csv',effects)
if __name__=='__main__':
    compare(observations())
