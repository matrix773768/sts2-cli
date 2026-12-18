"""Paired accounting by original ancestor, with separate outcomes and one-boundary condition labels."""
from night import *
from library import digest,split
from statistics import fmean
HOME=X/'paired'
LOCKED=HOME/'allocation.json.gz'
ARMS=('P0','P1-MC','P1-TD')
def triple():
    plan=obj(LOCKED)
    receipt=read(HOME/'triple.json')
    assert receipt['assignment']==pin(LOCKED)
    rows=[];missing=[]
    for ref in receipt['refs']:
        shard=read(open_pin(ref));ix=obj(open_pin(shard['index']))
        missing+=shard['extra']['failed']
        for j,link in enumerate(ix['parents']):
            d=obj(open_pin(link));item=d['item'];seed=item['seed']
            out={};root=None
            for name in ARMS:
                a=d['answers'][name]
                assert a['version']==name and a['certified']
                w=a['world'];f,=w['settled']
                if root is None:root=w['audit_root_public']
                assert w['audit_root_public']==root
                before=f['entry'];y=f['hp']
                assert y==a['summary']['Y'] and (y>0)==f['win'] and a['proof']
                if name!='P0':
                    v,=[v for v in ix['fights'] if v['policy']==name and v['receipt']==j]
                    assert (v['Y'],v['seed'],v['C'])==(y,seed,len(f['cs']))
                points={k:digest(b) for k,b in f['cs']}
                if name=='P0':anchor=points
                overlap=sum(anchor.get(k)==b for k,b in points.items())
                out[name]=dict(win=int(f['win']),Y=y,loss=before-y,used=f['potions'],actions=len(f['actions']),
                               C=len(points),overlap=overlap,tape=digest(w['tape']),query=a['conditional']['B'],
                               seconds=a['summary']['service_s'],start=f['entry'])
            rows.append(dict(seed=seed,room=item['room'],step=item['start'],enc=item['enc'],partition=split(seed),
                             before=before,arms=out,ref=link))
    assert len(rows)==receipt['passed'] and len(rows)+len(missing)==len(plan['entries'])
    assert len(set((r['seed'],r['room']) for r in rows))==len(rows)
    return rows,missing
def conditional():
    plan=obj(LOCKED);rows=[];missing=[];labels=[]
    receipt=read(HOME/'common.json')
    assert receipt['assignment']==pin(LOCKED)
    for link,item in zip(receipt['refs'],plan['roots'],strict=True):
        raw=obj(open_pin(link));s=item['seed']
        assert raw['allocation']==item
        if not raw['ok']:missing.append(link);continue
        root=raw['root'];data=raw['data']
        assert digest(root)==item['slate'] and len(item['keys'])==len(data['observations'])==8
        for ci,c in enumerate(root['candidates']):
            b=c['endpoint'];h=b['hp']
            labels.append(dict(seed=s,partition=split(s),room=root['room'],enc=root['enc'],
                     origin='P0-actual' if ci==0 else 'same-menu alternative',path=c['path'],board=b,deck=root['deck'],
                     identity=digest([b,root['deck']]),reference=link,targets=[]))
            for j,g in enumerate(data['observations']):
                arms={};assert item['keys'][j]==g['key']
                for name in ARMS:
                    r,=[r for r in g['results'] if r['version']==name and r['candidate']==c['id']]
                    f=r['settlement'];stop=len(c['path'])
                    assert r['verified'] and r['proof'] and r['key']==g['key']
                    assert r['tape'][:stop]==c['path'] and f['cs'][0]==[stop-1,b]
                    assert r['Y']==f['hp'] and r['win']==f['win']==(r['Y']>0)
                    used=f['potions']-sum(a[2].startswith('DrinkPotion') for a in f['actions'][:stop])
                    assert r['labels']==dict(H=h,Y=r['Y'],loss=h-r['Y'],used=used)
                    arms[name]=dict(win=int(r['win']),Y=r['Y'],loss=h-r['Y'],used=used,tape=digest(r['tape']),
                                    C=1,seconds=r['seconds'],start=h,query=len(r['B']),actions=len(r['tape'])-stop)
                    labels[-1]['targets'].append([name,g['key'],h,r['Y'],h-r['Y']])
                rows.append(dict(seed=s,room=root['room'],step=item['start'],enc=root['enc'],partition=split(s),
                                 key=j,candidate=ci,arms=arms))
    assert len(missing)+receipt['passed']==len(plan['roots'])
    assert len(set(r['seed'] for r in rows))==receipt['passed']
    return rows,missing,labels
def boot(s,values,tag):
    u,group=np.unique(s,return_inverse=True)
    sizes=np.bincount(group)
    mat=np.zeros((len(u),values.shape[1]))
    np.add.at(mat,group,values)
    rng=np.random.default_rng(int(digest(['paired-data1',tag])[:15],16))
    parts=[]
    for _ in range(40):
        w=rng.integers(len(u),size=(250,len(u)))
        parts.append(mat[w].sum(1)/sizes[w].sum(1)[:,None])
    return np.quantile(np.concatenate(parts),[.025,.975],axis=0)
def comparison(rows,tag):
    stats=[];outputs=[]
    for room in ('all',*TIERS):
        sel=[v for v in rows if room=='all' or v['room']==room]
        if not sel:continue
        base=dict(panel=tag,room=room,N=len(sel),families=len(set(v['seed'] for v in sel)))
        for name in ARMS:
            g=[v['arms'][name] for v in sel]
            outputs.append(dict(**base,policy=name,win=sum(v['win'] for v in g),hp=fmean(v['Y'] for v in g),
                used=fmean(v['used'] for v in g),seconds=sum(v['seconds'] for v in g),C=sum(v['C'] for v in g),
                B=sum(v['query'] for v in g),actions=sum(v['actions'] for v in g)))
        for a,b in [('P0','P1-MC'),('P0','P1-TD'),('P1-MC','P1-TD')]:
            pairs=[(v['arms'][a],v['arms'][b]) for v in sel]
            fields=['win','Y','used','loss','abs_label']
            data=np.array([[y[k]-x[k] for k in fields[:4]]+[abs(y['Y']-x['Y'])] for x,y in pairs],float)
            assert np.all(data[:,1]==-data[:,3])
            assert all(x['start']==y['start'] for x,y in pairs)
            lo,hi=boot([v['seed'] for v in sel],data,[tag,room,a,b])
            v=dict(**base,before=a,after=b,gain=int((data[:,0]>0).sum()),lost=int((data[:,0]<0).sum()),
                   both=sum(x['win'] and y['win'] for x,y in pairs),neither=sum(not(x['win'] or y['win']) for x,y in pairs),
                   changed=sum(x['tape']!=y['tape'] for x,y in pairs),new_Y=int((data[:,1]!=0).sum()))
            for j,k in enumerate(fields):v.update({k:data[:,j].mean(),k+'_lo':lo[j],k+'_hi':hi[j]})
            stats.append(v)
    return stats,outputs
def ranking(rows):
    by=defaultdict(list)
    for r in rows:by[r['seed']].append(r)
    values=[]
    for s,v in by.items():
        if {x['candidate'] for x in v}!={0,1}:continue
        assert len(v)==16
        summary=dict(seed=s,room=v[0]['room'])
        for n in ARMS:
            for fold in ('all','left','right'):
                a=[x for x in v if fold=='all' or (x['key']<4)==(fold=='left')]
                scores=[fmean(x['arms'][n]['Y'] for x in a if x['candidate']==j) for j in (0,1)]
                summary[n+'_'+fold]=scores[0]-scores[1]
        values.append(summary)
    stats=[]
    for n in ARMS[1:]:
        angles=[]
        for v in values:
            a,b=[int(np.sign(v[t+'_all'])) for t in ('P0',n)]
            angles.append([int(a!=b),int(a*b<0),int(a==0),int(b==0),
                int(v[n+'_left']*v[n+'_right']<0),v[n+'_all']-v['P0_all']])
        arr=np.asarray(angles)
        lo,hi=boot([x['seed'] for x in values],arr,['ranks',n])
        for k,m in enumerate(('change','reversal','P0_tie','new_tie','new_crossfold_reversal','delta_contrast')):
            stats.append(dict(policy=n,roots=len(values),metric=m,mean=arr[:,k].mean(),lo=lo[k],hi=hi[k]))
    return values,stats
def report(kind):
    gate(1100000000,True)
    if kind=='triple':
        rows,bad=triple();panels={'entry':rows}
    else:
        rows,bad,labels=conditional()
        panels={'C':[r for r in rows if r['candidate']==0],'alternative':[r for r in rows if r['candidate']==1]}
        destination=HOME/'shared-C-mc.json.gz'
        assert all(len(v['targets'])==24 for v in labels)
        if not destination.exists():put(destination,dict(labels=labels,assignment=pin(LOCKED),MC_only=True))
        assert obj(destination)['labels']==labels
        records,ranks=ranking(rows)
        table('C-rank.csv',ranks);table('C-differences.csv',records)
    effects=[];aggregates=[]
    for k,v in panels.items():
        one,two=comparison(v,k);effects+=one;aggregates+=two
    print(kind,len(rows),len(bad),[(v['after'],v['gain'],v['lost'],round(v['Y'],4)) for v in effects[:3]],flush=True)
    table(kind+'-effects.csv',effects);table(kind+'-arms.csv',aggregates)
    emit(kind+'-readout.json.gz',dict(assigned=pin(LOCKED),paired=rows,missing=bad))
if __name__=='__main__':report(sys.argv[1])
