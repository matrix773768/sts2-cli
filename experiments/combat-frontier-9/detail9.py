"""Supplementary readings from the fixed gates. Never select another policy."""
from f9 import *
def rank():
    prob=[]
    for q in rows(D/'DCASE.csv'):
        if q['order']!='0':continue
        m=q['arm'];counts=[]
        for n,draw in ((0,5),(1,4)):
            a=list(itertools.combinations(range(11),draw))
            if m in ('D1','exact'):pool=a
            else:
                k=2 if m=='D0'else int(m[1:])
                pool=[a[(2*j+1)*len(a)//(2*k)]for j in range(k)]
            b=Counter(tuple(sum(i in h for i in s)for s in (range(7),range(7,10),[10]))for h in pool)
            value=sum(v for h,v in b.items()if h[2])
            counts.append(str(F(value,len(pool))))
            prob.append(dict(mode=m,pin=n,draw=draw,physical=len(a),hands=len(b),key=counts[-1],
                counts=' '.join(''.join(map(str,h))+'x'+str(v)for h,v in sorted(b.items())),gap=q['estimate']))
        if m=='D1':assert counts==['5/11','4/11']
        if m=='D0':assert counts==['0','0']
    table('RANK256',prob)
    data=rows(D/'DIAG.csv')
    def cells(k,g):return {(r['a'],r['j']):r for r in data if r['arm']==k and (g=='total'or g==r['phase'])}
    out=[]
    for m in sorted(set(x['arm']for x in data)):
        for g in ['total']+sorted(set(x['phase']for x in data)):
            v=cells(m,g);old=cells('D0E0',g);assert v.keys()==old.keys()
            loss=[float(z['regret'])for z in v.values()]
            cost=[float(z['ns'])/1e6 for z in v.values()]
            out.append(dict(mode=m,group=g,ok=sum(z['status']=='ok'for z in v.values()),size=len(v),mean=st.mean(loss),
               ge1=sum(x>=1 for x in loss),ge3=sum(x>=3 for x in loss),worst=max(loss),
               better=sum(float(z['regret'])+1e-8<float(old[k]['regret'])for k,z in v.items()),
               worse=sum(float(z['regret'])-1e-8>float(old[k]['regret'])for k,z in v.items()),
               moves=sum(old[k]['ix']!=z['ix']for k,z in v.items()),ms=sum(cost),slow=max(cost),
               **{k:sum(int(r[k])for r in v.values())for k in ['calls','hits','states','uniqueHands']}))
    table('MENUS',out)
def extra():
    z=get(W/'weather.gz');q=z['all'];result=[]
    by=defaultdict(list)
    for r in q:
        if r['d']>1 and not r['reason']:by[r['n'],r['slot'],r['enemy'],r['d']].append(r)
    for spec in ('base','next','requireFull'):
        scores=defaultdict(list)
        for (n,i,k,d),v in sorted(by.items()):
            use='next'if spec=='requireFull'and v[0]['ok']else ('base' if spec=='requireFull'else spec)
            scores[n].append(abs(st.mean(r[use]-r['actual'] for r in v)))
        for n,vals in scores.items():result.append(dict(n=n,arm=spec,opportunities=len(vals),mae=st.mean(vals)))
        print(spec,st.mean(st.mean(b)for b in scores.values()))
    table('CONSERVATIVE',result)
    stats=[];by=defaultdict(list)
    for i in range(96):
        f=get(W/f'fixed/{i}.gz')
        for m,s in f.items():
            for c,world in enumerate(s['worlds']):
                for j,item in enumerate(world):by[m].append(item)
    for m,items in by.items():
        u=[x for x in items if 'states'in x];t=[x for x in u if not x['hit']];states=sorted(x['states']for x in u)
        count=Counter(x['reason'] for x in items if x['score']is None)
        stats.append(dict(m=m,all=len(items),projected=len(u),other=len(items)-len(u),terminal=sum('terminal'in x for x in items),
            hits=len(u)-len(t),median=st.median(states),p95=states[math.ceil(.95*len(states))-1],maximum=max(states),
            **{k:sum(x[k]for x in t)for k in ('states','plans','cache','distinct','laws','memoHits','exact','reduced')},
            errors=json.dumps(count,sort_keys=True)))
    table('WORK',stats)
def errors():
    # Only changed pairs. Each world and pair stays separate until the accounting identity holds.
    zs=[];samples=[]
    for n in verify('UNPACK')['roots']:
        raw=get(W/f'paired/{n}.gz');s=raw['plan'];f=get(W/f'fixed/{n}.gz')
        a,b=[s['best'][k]for k in ('D0E0','D1E1')]
        event={(r['a'],r['u']):r for r in raw['trials']};vals=[]
        names=['now','d1','d2','d3','d4','later','all','hp','end','win']
        for u in range(16):
            def decompose(i):
                r=event[i,u];p={int(k):v for k,v in r['paid'].items()}
                assert min(p,default=0)>=0
                due=[p.get(i,0)for i in range(5)]+[sum(v for k,v in p.items()if k>=5)]
                return due+[sum(due),r['hp'],r['hp']+sum(due),int(r['hp']>0)]
            left,right=map(decompose,(a,b))
            vals.append([v-w for v,w in zip(right,left)])
            samples.append(dict(n=n,u=u,**dict(zip(names,vals[-1]))))
        row=dict(n=n,id=s['o']['id'],donor=s['o']['donor'],cell=s['o']['cell'],**dict(zip(names,map(st.mean,zip(*vals)))))
        assert row['hp']==row['end']-row['all']
        for m in ('D0E0','D1E0','D0E1','D1E1'):
            assert f[m]['supported']
            row[m]=f[m]['values'][b]-f[m]['values'][a]
        row['originalScore']=s['best']['plan'];row['fromIx']=a;row['toIx']=b
        row['Donly']=int(s['best']['D1E0']==b);row['Eonly']=int(s['best']['D0E1']==b)
        zs.append(row)
    table('PAYDIFF',zs);table('DRAWS',samples)
    print('total',{k:sum(r[k]for r in zs)for k in ('hp','all','now','d1','d2','d3','d4','later','end')})
if __name__=='__main__':rank();extra();errors()
