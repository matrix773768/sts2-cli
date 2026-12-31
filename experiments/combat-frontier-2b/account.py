"""Master-paired matched-deck analysis. R is regret up to the last observable decision."""
from choices import *
import numpy as np
import sea_live as sl
B=9999
E=1.e-8
def truth():
    root={int(r['a']):F(r['L']) for r in rows(R/'docs/combat-optimal-4/MATRIX.csv')
        if r['i']=='19' and r['L']==r['U'] and int(r['a'])in sl.published}
    assert len(root)==7
    for a in sl.extra:
        z=[r for r in rows(OLD/'SEA-ROOTS.csv')if int(r['a'])==a]
        assert len(z)==12 and len({r['hp']for r in z})==12
        root[a]=mean(F(r['value'])for r in z)
    assert sorted(root)==list(range(28))
    return {a:float(v)for a,v in root.items()}
def ci(row,name,u):
    assert u.shape==(B+1,)
    row[name]=u[0];row[name+'_lo'],row[name+'_hi']=np.quantile(u[1:],[.025,.975])
    return row
def inputs(a):
    p=ST/f'C-{a:02}.gz'
    rec=read(p.with_suffix('.ok'))
    assert rec['sha']==digest(p)and rec['Q']==digest(result(a))
    with gzip.open(p)as h:v=orjson.loads(h.read())
    assert len(v['rows'])==rec['count']and len(v['issues'])==rec['gaps']
    return v
def draw(a):
    return '+'.join(op.CARDS[x]for x in op.COMB[a])or 'skip'
def groups():
    sub=dict(all=list(range(28)),new21=sl.extra,old7=sl.published)
    for c,t in [(3,'R'),(2,'P'),(4,'F')]:
        sub['with'+t]=[a for a in sl.extra if c in op.COMB[a]]
        sub['no'+t]=[a for a in sl.extra if c not in op.COMB[a]]
    return sub
def collapse(a,masters):
    z=inputs(a);q=defaultdict(Counter)
    issues=z['issues']
    for r in z['rows']:
        t=r['metrics']
        t['start']=float(t['regret'])*(r['idx']==0)
        t['on_death']=float(t['regret'])*r['dead']
        if r['m']=='T':
            t['fix_off']=int(t['fix']>0)
            t['harm_off']=int(t['harm']>0)
            t['strict_miss']=int(t['miss']>0)
            t['strict_rank']=int(t['rank']>0)
        q[r['m'],r['s']].update(t)
    assert len(q)==1800
    payoff={}
    stat={}
    for m in M:
        ks=list(q[m,masters[0]])
        mat=np.array([[q[m,k][f]for k in masters] for f in ks])
        stat[m]=dict(zip(ks,mat))
        d=stat[m]
        assert np.all(d['events']>0)
        assert np.max(d['regret_hi']-d['regret'])<E or issues
        if not issues:
            assert np.max(abs(d['regret']-sum(d[x]for x in ('event','target','other','delay'))))<E
            if m=='T':assert np.max(abs(d['regret']-d['miss']-d['rank']))<E
    for b in range(6):
        for s,seed,t in unpack(path('pass',b,a)):
            assert s==t['master']and seed==t['n']and t['a']==a
            payoff[s]=t
    for m in M:
        for f in ('win','hp','loss','segments'):
            stat[m][f]=np.array([payoff[k][m+'_'+f]for k in masters])
        assert np.all(stat[m]['events']==stat[m]['segments'])
    return stat,z['examples'],issues
def tabulate():
    safe()
    level=truth()
    masters=sorted(validate()['seeds'])
    weights=np.random.default_rng(698383).multinomial(360,np.ones(360)/360,size=B)/360
    weights=np.vstack([np.ones(360)/360,weights])
    data={};full={};ex=[];holes=[];cells=[];agg=[];gain=[];pairs=[];comb=defaultdict(list)
    for a in range(28):
        stats,x,u=collapse(a,masters)
        ex.extend(x);holes.extend(u)
        for m,d in stats.items():
            data[a,m]=d
            columns=list(d)
            y=np.stack([d[k]for k in columns])
            vals=np.mean(y,axis=1)
            full[a,m]=dict(zip(columns,(weights@y.T).T))
            v=full[a,m]
            row=dict(a=a,deck=draw(a),m=m,n=360,V=level[a],**dict(zip(columns,vals)))
            for name in ('regret','regret_hi','hp','win'):ci(row,name,v[name])
            cells.append(row)
    def uniform(t):
        fields=list(dict.fromkeys(k for u in t for k in u))
        return [{k:u.get(k,'')for k in fields}for u in t]
    save(DOC/'ORDER-CELLS.csv',uniform(cells))
    save(DOC/'ORDER-EXAMPLES.csv',ex)
    if holes:save(DOC/'ORDER-OPEN.csv',holes)
    print('gaps',len(holes),flush=True)
    for name,group in groups().items():
        def pool(arm,f):return np.mean([full[a,arm][f]for a in group],axis=0)
        for m in M:
            row=dict(group=name,m=m,cells=len(group),n=360*len(group))
            for field in full[group[0],m]:ci(row,field,pool(m,field))
            agg.append(row)
        for x,y in [('P','T'),('T','D21'),('T','A21'),('A21','D21'),('M21','D21')]:
            row=dict(group=name,test=y,against=x,cells=len(group),n=360*len(group))
            for field in ['regret','event','target','other','delay','early','both','start','on_death']:
                ci(row,field,pool(x,field)-pool(y,field))
            ci(row,'safe_gain',pool(x,'regret')-pool(y,'regret_hi'))
            gain.append(row)
    save(DOC/'ORDER-GROUP.csv',uniform(agg));save(DOC/'ORDER-CHANGE.csv',gain)
    # Identical master population and resampling indices across the two decks, skip,
    # and both methods. Each matched deck gets one equal vote.
    for base,a,b in read(DOC/'LOCK-ORDER.json')['plan']['pairs']:
        for m in M:
            def series(k):return full[k,m]['regret']
            da,db,ds=map(series,(a,b,base))
            da_hi,db_hi,ds_hi=[full[k,m]['regret_hi']for k in (a,b,base)]
            D=da-db
            l=da-db_hi;h=da_hi-db
            opt=level[b]-level[a]
            gap=opt-D
            row=dict(base=base,a=a,b=b,deckA=draw(a),deckB=draw(b),arm=m,opt=opt,
                optA=level[base]-level[a],optB=level[base]-level[b],
                flip=int(gap[0]*opt<0),cost=abs(opt)if gap[0]*opt<0 else 0)
            q=dict(Ra=da,Rb=db,Rs=ds,D=D,abs_D=abs(D),abs_low=np.maximum(0,np.maximum(l,-h)),
                abs_high=np.maximum(-l,h),high_a=da_hi,high_b=db_hi)
            for k,v in dict(**q,margin=gap,gain_a=row['optA']+ds-da,gain_b=row['optB']+ds-db).items():ci(row,k,v)
            row.update(unclear=int(row['D_lo']<=0<=row['D_hi']),sign_open=int(row['margin_lo']<=0<=row['margin_hi']))
            pairs.append(row)
            comb[m].append(q)
    save(DOC/'ORDER-PAIRS.csv',pairs)
    summary=[];contrast=[]
    av={m:{k:np.mean([u[k]for u in comb[m]],axis=0)for k in comb[m][0]}for m in M}
    for m,u in av.items():
        row=dict(arm=m,n=len(comb[m]),flips=sum(x['flip']for x in pairs if x['arm']==m))
        for k,v in u.items():ci(row,k,v)
        summary.append(row)
    for x,y in [('P','T'),('T','D21'),('T','A21'),('P','D21'),('P','A21'),('M21','D21')]:
        row=dict(test=y,against=x)
        for k in ('abs_D','Ra','Rb','D','Rs'):ci(row,k,av[x][k]-av[y][k])
        for k,j in [('abs_low','abs_high'),('Ra','high_a'),('Rb','high_b')]:ci(row,k+'_floor',av[x][k]-av[y][j])
        contrast.append(row)
    save(DOC/'ORDER-SUMMARY.csv',summary);save(DOC/'ORDER-PAIRED-CHANGE.csv',contrast)
    for item in summary+contrast:print(list(item.values())[:2],*[round(item[k],5)for k in ('abs_D','abs_D_lo','abs_D_hi','Ra','Rb')])
if __name__=='__main__':tabulate()
