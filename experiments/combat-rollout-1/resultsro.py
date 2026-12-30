from tablesro import *
def duels(ms,principal):
    return [(m,'rank0')for m in ms if m!='rank0']+[(m,'same')for m in ms if m not in ('same','rank0')]+[
        ('target','order'),('target','B0'),('order','B0')]+([('G','B0')]if 'G'in ms else [])+([('G8','G'),('G8','B0')]if 'G8'in ms else [])
def measurement(a,b,book):
    if a==b:
        return dict(changed=0,du=0.,se=0.,uncertain='same',rescue=0,lost=0,dhp=0.,dc=0.,wins=0.,better=0,worse=0)
    v=book[a];w=book[b]
    d=rawdiff(w,v)
    assert d is not None
    delta=mean(d);se=stderr(d)
    f=sum(int(x[0]>0==y[0])for x,y in zip(v,w))
    g=sum(int(y[0]>0==x[0])for x,y in zip(v,w))
    dhp=mean(x[0]-y[0]for x,y in zip(v,w));n=len(d)
    dc=mean((y[1]+128*(y[0]==0))-(x[1]+128*(x[0]==0))for x,y in zip(v,w))
    assert abs(delta-dhp-48*(f-g)/n)<1.e-10
    return dict(changed=1,du=fmt(delta),se=fmt(se),uncertain=('flat'if not any(d)else 'noisy'if abs(delta)<=1.96*se else 'resolved'),
        rescue=f,lost=g,dhp=fmt(dhp),dc=fmt(dc),wins=fmt((f-g)/n),better=sum(x>0 for x in d),worse=sum(x<0 for x in d))
def rootscores(label,n):
    book=judge(label,n);rows=[]
    choices=get('choices/'+label+'.json')
    for r in roots('dev'if label=='extra'else label):
        key=r['key'];p=choices['items'][key];votes=p['votes']
        if label=='extra':
            terms=[('network','same')]
            s=get(original(r))['s']
            records={}
        else:
            terms=duels(votes,'target')
            t=get('path/retest/'+key+'.gz')
            records=t['runs']
            assert choices['records']['path/retest/'+key+'.gz']==digest(OUT/'path/retest'/(key+'.gz'))
            assert votes=={k:v['s']['j']for k,v in records.items()}
            s=records['same']['s']
        if len(set(votes.values()))==1:assert key not in book
        else:assert set(book[key])==set(votes.values())
        grid=[dict(zip(z[2::2],z[3::2]))for z in s['columns']if z[0]==0]
        for a,b in terms:
            i=votes[a];j=votes[b]
            mu=[util(col[i])-util(col[j])for col in grid]
            dx=measurement(i,j,book.get(key))
            strata='absent'if len(grid)!=24 else 'tied'if sum(mu)==0 else 'split'
            d=records.get(a,{}).get('s',{}).get('detail',{})
            screened=int(j not in d['ids'])if 'ids'in d else ''
            rows.append(dict(key=key,donor=r['donor'],cell=r['cell'],stage='mid'if r['idx']else 'open',
               method=a,ref=b,slot=i,old=j,n=n if i!=j else 0,mu=strata,cheap=fmt(mean(mu))if mu else '',
               screened=screened,**dx))
    return rows
def summarize(rows):
    out=[]
    for (m,b),full in groups(rows,['method','ref']):
        subsets=dict(all=full)
        if (m,b)in [('target','rank0'),('target','order'),('B0','rank0'),('G','rank0'),('G8','rank0')]:
            for key in ['open','mid','Boss','nonboss','act1','act2','tied','split','absent']:
                def within(z):
                    if key=='Boss':return 'Boss'in z['cell']
                    if key=='nonboss':return 'Boss'not in z['cell']
                    if key in ('act1','act2'):return z['cell'][0]==key[-1]
                    return key in (z['stage'],z['mu'])
                subsets[key]=list(filter(within,full))
        for kind,x in subsets.items():
            if not x:continue
            want=lambda k:sum(t[k]for t in x)
            nonzero=[u for u in x if u['mu']=='split'and u['du']]
            out.append(dict(method=m,ref=b,stratum=kind,**interval(x,'du'),changed=want('changed'),
                positive=sum(v['du']>0 for v in x),negative=sum(v['du']<0 for v in x),rescue=want('rescue'),lost=want('lost'),
                c_adv=fmt(mean(z['dc']for z in x)),same_sign=sum(t['cheap']*t['du']>0 for t in nonzero),signed=len(nonzero),
                uncertain=sum(z['uncertain']=='noisy'for z in x),flat=sum(z['uncertain']=='flat'for z in x),
                screened=sum(v['screened']==1 for v in x),screen_miss=sum(v['screened']==1 and v['du']<0 for v in x),
                harm=fmt(mean(min(z['du'],0)for z in x)),recover=fmt(mean(max(z['du'],0)for z in x))))
    return out
def native(label,group):
    records=[];first=[]
    for r in entries(group):
        x=get(f"native/{label}/{r['id']}.gz")
        cold=get(f"cold/{label}/{r['id']}.json")
        assert cold['evidence']==digest(OUT/f"native/{label}/{r['id']}.gz")
        for name,v in x['runs'].items():
            if v['status']!='complete':raise ValueError((r['id'],name,v.get('failed')))
            z=v['result'];q=cold['results'][name]
            assert z['settled']==q['hp']and z['paid']==q['paid']
            decisions=[s for s in z.get('rows',[])if s['s']]
            scale=v['ns']/x['runs']['P']['ns']if 'P'in x['runs']else ''
            if name!='P' and label=='live':
                assert decisions
                root=get('path/retest/'+r['id']+'-0.gz')['runs'][name]
                assert z['tape'][0]==root['a']
                assert z['rows'][0]['s']['j']==root['s']['j']
            pending=0;proposed=0
            for k,s in enumerate(decisions):
                a=s['s'].get('detail',{});tr=a.get('trigger')
                if tr:
                    i=a['ids'].index(s['s']['j'])
                    is_patch=tr[i][2]>0
                    proposed+=is_patch
                    pending+=int(is_patch and k+1<len(decisions))
            records.append(dict(id=r['id'],donor=r['donor'],cell=r['cell'],enc=x['enc'],method=name,
                win=int(z['won']),hp=z['settled'],paid=z['paid'],pot=z['drink'],discard=z['discard'],
                ms=fmt(v['ns']*1e-6),vsP=fmt(scale)if scale!=''else '',tape=sha(raw(z['tape']))[:16],
                steps=len(z['tape']),decisions=len(decisions),choice_ms=fmt(sum(s['ns']for s in decisions)*1e-6),
                modified=proposed,replan=pending))
    return records
def live_scores(q):
    a=[]
    for (id_,),items in groups(q,['id']):
        d={v['method']:v for v in items}
        comparisons=duels([s for s in d if s!='P'],'target')+[(s,'P')for s in d if s!='P']if 'P'in d else [('G','F'),('G','mu'),('F','mu')]
        for m,b in comparisons:
            u=d[m];v=d[b]
            a.append(dict(id=id_,cell=u['cell'],donor=u['donor'],method=m,ref=b,dhp=u['hp']-v['hp'],
                wins=u['win']-v['win'],cost=u['ms']-v['ms'],both=int(u['win'] and v['win']),
                paid=u['paid']-v['paid'],pot=u['pot']-v['pot'],diff=int(u['tape']!=v['tape'])))
    return a
def native_sum(q):
    a=[]
    for (m,b),items in groups(q,['method','ref']):
        strata={'all':items}
        if (m,b)in [('target','rank0'),('B0','rank0'),('G','rank0'),('G8','rank0')]:
            for room in ['Boss','Elite','Weak','Normal','1','2']:
                strata[room]=[v for v in items if room in v['cell']]
        for sub,v in strata.items():
            if not v:continue
            win=interval(v,'wins')
            both=[z for z in v if z['both']]
            a.append(dict(method=m,ref=b,group=sub,**interval(v,'dhp'),wins=win['avg'],win_low=win['low'],win_high=win['high'],
              rescue=sum(t['wins']>0 for t in v),lost=sum(t['wins']<0 for t in v),joint=len(both),
              paid=fmt(mean(z['paid']for z in both))if both else '',pot=sum(z['pot']for z in v),changes=sum(z['diff']for z in v),
              worst=min(z['dhp']for z in v),where=min(v,key=lambda z:z['dhp'])['id']))
    return a
def costs(rows):
    v=[]
    for (m,),items in groups(rows,['method']):
        worst=max(items,key=lambda z:z['ms'])
        n=sum(z['decisions']for z in items)
        v.append(dict(method=m,n=len(items),win=sum(z['win']for z in items),hp=fmt(mean(z['hp']for z in items)),
            paid=fmt(mean(z['paid']for z in items)),pot=sum(z['pot']for z in items),ms=fmt(mean(z['ms']for z in items)),
            p95=percentile([z['ms']for z in items]),max_ms=worst['ms'],slow=worst['id'],
            maxP=max(t['vsP'] for t in items),exceed=sum(t['vsP']!=''and t['vsP']>20 for t in items),
            decisions=n,choice_ms=fmt(sum(z['choice_ms']for z in items)/n)if n else '',
            modified=sum(z['modified']for z in items),replan=sum(z['replan']for z in items)))
    return v
