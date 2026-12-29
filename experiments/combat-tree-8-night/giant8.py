"""Forced phase regression on ALL development Waterfall Giant appearances and direct baseline comparisons."""
from experiments8 import *
from pairs8 import combat,tip
def roots():
    out=[]
    for i in range(192):
        w=get(f'p2/dev/{i:04}.gz')['world']
        for j,e in enumerate(w['ov_fights']):
            if e['enc']=='WATERFALL_GIANT_BOSS':
                assert label(e)=='1Boss'
                out.append([i,j])
    return out
def trial(label,tag):
    verify();targets=roots()
    arms={'P':None,'beforeU':COMMON,'beforeE':PAIR,'U':COMMON,'E':PAIR,'B':dict(PAIR,belt=1)}
    old='select1'
    base='giant/'+label
    design=dict(tag=tag,targets=targets,old=old,before=digest(binary(old)),after=digest(binary(tag)),arms=arms,source=pins(),at=now())
    if not (OUT/base/'giant.json').exists():save(base+'/giant.json',design)
    assert all(get(base+'/giant.json')[k]==design[k]for k in ('tag','targets','before','after','arms'))
    info('giant',len(targets))
    with closing(Verify())as v,closing(Host(old))as first,closing(Host(tag))as latest:
        for idx,pair in enumerate(targets):
            dest=f'{base}/g{idx:03}.gz'
            if (OUT/dest).exists():continue
            r=from_p2(v.probe,'dev',pair)
            a=list(arms)
            point=idx%len(a);seq=a[point:]+a[:point]
            if (idx//len(a))%2:seq.reverse()
            data={}
            for key in seq:
                b=first if key.startswith('before')else latest
                u=one(v,b,None,r,key,arms[key])
                assert 'gap'not in u
                data[key]=u
            save(dest,orjson.dumps(dict(i=idx,source=pair,donor=r['donor'],arms=data,order=seq)))
            if idx%8==7:info('giant',idx+1,len(targets))
def worst(row):
    return max([0.]+[abs(z)for x in row['rows']for a in x['s'].get('q',[])for z in a[1:4]])
def report(label):
    base='giant/'+label
    spec=get(base+'/giant.json')
    summary=[];rec=[];allrows=[]
    for idx,p in enumerate(spec['targets']):
        row=get(f'{base}/g{idx:03}.gz')
        assert row['source']==p
        allrows.append((row['donor'],{k:tip(x)for k,x in row['arms'].items()}))
        for a,x in row['arms'].items():
            gross=worst(x)if 'rows'in x else 0.
            extra=sum(q['s'].get('interrupt',[0])[0]for q in x.get('rows',[]))
            turns=sum(q['s'].get('interrupt',[0,0])[1]for q in x.get('rows',[]))
            if not a.startswith('before'):assert gross<10000
            rec.append(dict(id=idx,donor=row['donor'],arm=a,won=int(x['won']),hp=x['settled'],paid=x['paid'],drink=x['drink'],
                            excess=gross>10000,peak=round(gross,3),extra_edges=extra,extra_end=turns,ms=round(x['whole']/1e6,4)))
    for a in spec['arms']:
        rows=[x for x in rec if x['arm']==a]
        summary.append(dict(arm=a,n=len(rows),wins=sum(x['won']for x in rows),hp=round(mean(x['hp']for x in rows),3),
            contaminated=sum(x['excess']for x in rows),peak=max(x['peak']for x in rows),edges=sum(x['extra_edges']for x in rows),
            turns=sum(x['extra_end']for x in rows),ms=round(mean(x['ms']for x in rows),2)))
        print(summary[-1])
    pairs=[]
    for x,y in [('U','beforeU'),('E','beforeE'),('B','E'),('E','U'),('U','P'),('E','P')]:
        v=combat([(d,r[x],r[y])for d,r in allrows])
        pairs.append(dict(test=x,reference=y,**v))
        print(x,y,v['rescued'],v['lost'],v['hp'],v['hp_lo'],v['hp_hi'])
    publish('GIANT.csv',rec);publish('GIANT_PAIRED.csv',pairs)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
