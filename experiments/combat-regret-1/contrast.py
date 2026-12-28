"""Three questions with separate denominators: quote error, choice effect on the same state, independent full play."""
from aggregate import *
def route(t):return t['path'],t['l']
def pool(q):return [(a[19],a[20])for a in q['a']]
def bill(v):
    return [v['B'][0][0],sum(a in DRINK for a in flat(v)),sum(a in DROP for a in flat(v)),v['wall']/1e6]
def stats(q,z,t):
    # The question is the cost of the *committed* segment with optimal unrestricted continuation.
    c=z['RC'][-q['n']:];same=pool(q)==pool(t);ref=q['idx']
    j=next((k for k in range(q['n'])if route(t)==pool(q)[k]),None)
    indices={ref}
    if j!=None:indices.add(j)
    a=c[ref];b=c[j]if j!=None else None
    out=dict(same=int(same),comparable=int(j!=None),changed=int(route(q)!=route(t)),priced=0,
        win=0,lose=0,tie=0,unsettled=0,better=0.,worse=0.,extra=0)
    if j is not None:
        root=z['RS'][-1][3]
        # Same commitment is an exact tie, even when both unpriced.
        plus=0 if j==ref else max(b[7],diff(max(root,a[5]),b[6]))
        minus=0 if j==ref else diff(max(root,b[5]),a[6])
        assert not(plus and minus)
        priceable=max(a[6],b[6])!=INF
        tie=(route(q)!=route(t)and priceable and a[6]==b[6]==max(root,a[5])==max(root,b[5]))
        out.update(priced=int(priceable),win=int(plus>0),lose=int(minus>0),tie=int(tie),
          unsettled=int(route(q)!=route(t)and not(plus or minus or tie)),
          better=plus/Q,worse=minus/Q,extra=int(ref>=q['init']and route(q)!=route(t)))
    return out
def summarize():
    z=lock();data=panel_data(True)
    outcomes=defaultdict(list);summary=[];comparisons=defaultdict(Counter);prices=defaultdict(Counter)
    pairs=[];hits=[];cache={};counts=Counter()
    for i in range(128):
        x=get(f'contrast/{i}.gz');assert x['i']==i
        cache[i]=x['quotes']
        for k in range(4):
            ix=i+128*k;v,qs=get_input(z,ix);b=v['v'];q=x['games'][str(ix)]
            for a in z['controls']:
                u=q[str(a)];outcomes[a].append((bill(b),bill(u),flat(b)!=flat(u)))
                assert old.check(u)
                counts['games']+=1;counts['segments']+=len(u['T']);counts['moves']+=len(flat(u))
    for a,ls in outcomes.items():
        cost=[x[0]-y[0] for x,y,_ in ls]
        summary.append(dict(name='E'+str(a),base='E58',n=len(ls),changed=sum(t[2]for t in ls),improved=sum(c>0 for c in cost),
          harmed=sum(c<0 for c in cost),total=sum(cost),old=mean(x[0]for x,y,e in ls),paid=mean(y[0]for x,y,e in ls),
          doses=sum(y[1]-x[1]for x,y,e in ls),discard=sum(y[2]-x[2]for x,y,e in ls),
          **interval([sum(cost[i:i+4])/4 for i in range(0,512,4)])))
    for hd,q,v in data:
        a=point(q,v)
        quoted=cache[hd['i']][hd['s']];assert set(quoted)==set(map(str,z['controls']))
        net=dict(q);net['path'],net['l']=pool(q)[a['static']]
        for name,u in [('static',net)]+[('E'+str(k),quoted[str(k)])for k in z['controls']]:
            assert u['s']==q['s'];row=stats(q,v,u)
            for cut in ('all','identical'if row['same']else 'different'):
                comparisons[name,cut].update(row);comparisons[name,cut]['n']+=1
            if row['win'] or row['lose']:
                hits.append(dict(ix=hd['ix'],h=hd['h'],name=name,enc=hd['enc'],**row))
            pairs.append([hd['s'],name,row])
        for x,c in zip(q['a'],v['RC'][-q['n']:]):
            # A REDRAW commitment can be shorter than the internal plan.
            if x[1:3]!=x[19:21]:
                counts['short']+=1;continue
            low=max(c[5],a['L'])/Q;high=c[6]/Q if c[6]!=INF else math.inf
            assert low<=high
            for label in ['all']+(['tight']if high-low<=.01 else [])+(['exact']if high==low else []):
                d=prices[label]
                d['n']+=1
                values=[]
                for n,j in [('static',8),('backed',9)]:
                    pred=x[j]/1e9;dist=max(0,low-pred,pred-high)
                    d[n+'_abs_min']+=dist
                    d[n+'_below']+=int(low-pred>1e-8);d[n+'_above']+=int(pred-high>1e-8)
                    if math.isfinite(high):d[n+'_abs_max']+=max(abs(pred-low),abs(pred-high))
                    values.append(dist)
                d['both_finite']+=int(math.isfinite(high))
                d['better_floor']+=int(values[1]<values[0]-1e-8)
    out=[]
    for label,d in prices.items():
        n=d['n']
        for key in ['static','backed']:
            d[key+'_abs_min']/=n
            d[key+'_abs_max']=d[key+'_abs_max']/n if n==d['both_finite']else ''
        out.append(dict(subset=label,**d))
    choices=[dict(name=l,filter=f,**r)for (l,f),r in comparisons.items()]
    assert all(u['win']+u['lose']+u['tie']+u['unsettled']==u['changed']-(u['n']-u['comparable'])for u in choices)
    table('PLAY.csv',summary);table('QUOTES.csv',out);table('CHOICES.csv',choices)
    if hits:table('SWINGS.csv',hits)
    save('readout/contrast.gz',dict(records=pairs,counts=counts))
    for s in summary:print(s)
    for r in choices:
        if r['filter']=='all':print(r)
    print(out,counts)
if __name__=='__main__':summarize()
