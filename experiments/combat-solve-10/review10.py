"""Independent reader. Re-evaluate the graph top down, verify residual pricing,
and reconstruct native paired statistics directly from physical receipts."""
from base10 import *
from fractions import Fraction as F
from functools import lru_cache
from math import sqrt,isclose
import random
from statistics import mean

def verify_dag(record):
    g=record['graph']
    if not record['records']:
        assert g[0][0]=='X'and len(g)==1
        return 0,0
    assert g[-1][0]=='N' and g[-2][0]=='R'
    graph={v[0]:(kind,v[1:])for kind,v in g[:-2]}
    paths=g[-2][1]
    assert len(graph)==len(g)-2 and len(paths)==len(record['records'])
    @lru_cache(None)
    def compute(node,d,rule):
        tag,v=graph[node]
        if tag=='S':
            key,cap,*children=v
            assert 0<=d<=cap
            j=d-(d>0 and len(children)>1)
            take=children[0]
            if d>0 and rule not in ('greedy','fixednet'):
                target='best'if rule=='best'else 'net'
                take=min(children,key=lambda c:compute(c,j,target))
            return compute(take,j,rule)
        assert tag=='A'
        word,size,paid,residual,den,turn,draw,*rest=v
        if d==0 and rule in ('net','fixednet'):return F(1000*paid+residual,1000)
        assert den>=sum(rest[1::2])and den>0 and all(w>0 for w in rest[1::2])
        return F(paid)+sum((F(w,den)*compute(nextnode,d,rule)for nextnode,w in zip(rest[::2],rest[1::2],strict=True)),F(0))
    for node,offer in zip(paths,record['records'],strict=True):
        for d,v in enumerate(offer['vals']):
            actual=[compute(node,d,rule)for rule in ('greedy','best','fixednet','net','executed')]
            assert list(map(F,v))==actual
    compute.cache_clear()
    return len(paths),len(graph)

def diagnostic():
    from local10 import generate
    proof=nodes=offered=0
    for p in sorted((OUT/'small').glob('*.gz')):
        k,n=verify_dag(load(p));proof+=bool(k);nodes+=n;offered+=k
    for name,rows in generate().items():
        assert table(name+'.csv',rows)==hashfile(DOC/(name+'.csv'))
    for t in csvread(DOC/'DETAIL.csv'):
        assert abs(float(t['regret'])-float(t['cover'])-float(t['select']))<2e-7
    errors=csvread(DOC/'ERROR.csv')
    by=defaultdict(list)
    for row in errors:
        key=tuple(row[n]for n in ('space','target','room','method'))
        by[key].append(row)
    for t in csvread(DOC/'PRICE.csv'):
        members=by[tuple(t[n]for n in ('space','target','room','method'))]
        n=sum(int(r['n'])for r in members)
        assert n==int(t['moves'])
        assert abs(sqrt(sum(float(r['se'])for r in members)/n)-float(t['rmse']))<1e-7
        assert abs(sum(float(r['ae'])for r in members)/n-float(t['mae']))<1e-7
    return dict(exact_graphs=proof,nodes=nodes,exact_actions=offered,price_sets=len(by))
def number(rows,k):
    return sum(int(t[k])for t in rows)
def paired():
    tally=Counter()
    pairs=csvread(DOC/'PAIRS.csv')
    repeats=csvread(DOC/'REPEATS.csv')
    seen=owners()
    for name in ('trial','matched','curve'):
        msg=load(name+'/lock.json')
        members=msg['sample'][1:]
        if name!='trial':
            assert not seen.intersection(r['donor']for r in members)
            seen.update(r['donor']for r in members)
        for i,t in enumerate(members,1):
            z=load(f'{name}/{i}.gz')
            proof=load(f'cold/{name}/{i}.gz')
            for stage,dataset in [('results',pairs),('repeat',repeats)]:
                if stage not in z:continue
                y=z[stage]
                rows={r['arm']:r for r in dataset if r['batch']==name and r['rank']==t['rank']}
                assert set(y)==set(rows)==set(msg['arms'])
                for a,v in y.items():
                    evidence=proof[stage][a]
                    assert evidence['ok']and not v.get('error')
                    bill=sum(v['bills'])
                    if a!='P':
                        assert bill==sum(max(0,u-w)for delta in v['full']['paid']for u,w in delta)
                        assert v['off']==0
                        if name!='trial'and stage=='results':
                            assert evidence['calls']['computed']==len(v['quotes'])
                    r=rows[a];timeinfo=v['clock']
                    assert bill==int(r['loss'])==evidence['loss']
                    assert int(r['drink'])==sum(w.startswith('drink.')for w in evidence['effects'])
                    assert int(r['death'])==int(not evidence['settled'])
                    assert int(r['saved'])==sum(y['r']['bills'])-bill
                    assert int(r['wall'])==timeinfo['end'][0]-timeinfo['start'][0]
                    assert int(r['cpu'])==timeinfo['end'][1]-timeinfo['start'][1]
                    assert float(r['overP'])==timeinfo['wall']/y['P']['clock']['wall']
                    tally[stage]+=1;tally['actions']+=len(v['tape'])
    for r in csvread(DOC/'RESULTS.csv'):
        def keep(z):return all(r[k]==z[k]for k in ('batch','arm','room'))
        a=list(filter(keep,pairs));b=list(filter(keep,repeats))
        assert int(r['n'])==len(a)==len({x['donor']for x in a}) or r['batch']=='trial'
        assert int(r['saved'])==number(a,'r_loss')-number(a,'loss')
        assert int(r['better'])==sum(int(z['saved'])>0 for z in a)
        assert int(r['worse'])==sum(int(z['saved'])<0 for z in a)
        assert int(r['tie'])==sum(int(z['saved'])==0 for z in a)
        assert int(r['better'])+int(r['worse'])+int(r['tie'])==len(a)
        assert int(r['deaths'])==number(a,'death')and int(r['drink'])==number(a,'drink')
        assert abs(float(r['maxP'])-max(int(v['wall'])/int(v['p_wall'])for v in a+b))<1e-7
        if r['batch']=='trial':continue
        # Reimplement the donor percentile with independent indexing.
        rng=random.Random(9677);n=len(a);d=[int(v['saved'])for v in a]
        dist=sorted(sum(d[int(rng.random()*n)]for i in range(n))/n for _ in range(10000))
        for k,j in [('low',249),('high',9749)]:assert abs(float(r[k])-dist[j])<1e-7
    return dict(tally)

def compare_quotes():
    raw=csvread(DOC/'POOL.csv')
    # Cluster bootstrap of changes, holding the reference and pool constant.
    result=[]
    for room,scope,target,methods in [('Weak','exact','Q0',['E0','X1','X2']),('Weak','exact','Q2',['E0','E1','E2']),
            ('Normal','shift','F',['E0','X1','X2','T0']),('Normal','shift','V',['E0','E1','E2','T0','T1'])]:
        menus=defaultdict(list)
        for t in raw:
            if t['space']==scope and t['room']==room and (scope=='shift'or t['Q2']):
                menus[t['rank']].append(t)
        for method in methods[1:]:
            agg=defaultdict(list)
            for k,m in menus.items():
                def data(q):return [float(t[q])for t in m]
                ref=data(target)
                def measure(q):
                    p=data(q)
                    i=min(range(len(m)),key=p.__getitem__)
                    return sum(abs(a-b)for a,b in zip(ref,p)),ref[i]-min(ref),i
                x,y,i=measure('E0');z,w,j=measure(method)
                gain=0
                if scope=='shift':
                    u,v=[data(target+t)for t in '01']
                    gain=int(u[i]>u[j]and v[i]>v[j])-int(u[i]<u[j]and v[i]<v[j])
                agg[m[0]['donor']].append([x-z,len(m),y-w,1,gain])
            by=[[sum(v) for v in zip(*g)]for g in agg.values()]
            def reduce(s):
                a,b,c,d,_=[sum(t)for t in zip(*s)]
                return a/b,c/d
            r=random.Random(9677)
            d=[reduce(r.choices(by,k=len(by)))for _ in range(10000)]
            a,b=[sorted(t)for t in zip(*d)]
            x,y=reduce(by)
            result.append(dict(room=room,scope=scope,target=target,method=method,donors=len(by),n=len(menus),
                    mae_gain=x,low=a[249],high=a[9749],regret_gain=y,lo=b[249],hi=b[9749],
                    stable_gain=sum(t[-1]==1 for g in agg.values()for t in g)if scope=='shift'else '',
                    stable_loss=sum(t[-1]==-1 for g in agg.values()for t in g)if scope=='shift'else ''))
    table('UNCERTAINTY.csv',result)
    return len(result)
def failed():
    z=load('match/lock.json');new=load('matched/lock.json')
    assert z['sample']==new['sample']and z['configs']==new['configs']
    rows=[]
    for i in [1,2]:
        v=load(f'match/{i}.gz')['results'];now=load(f'matched/{i}.gz')['results']
        for a,t in v.items():
            err=bool(t.get('error'))
            if not err:
                assert t['hashes']==now[a]['hashes']and t['loss']==now[a]['loss']
            rows.append(dict(rank=z['sample'][i]['rank'],arm=a,incomplete=int(err),loss=t.get('loss',''),
                wall=t.get('clock',{}).get('wall',''),p_wall=v['P']['clock']['wall'],
                ratio=t['clock']['wall']/v['P']['clock']['wall']if not err else '',same=int(not err)))
    table('STARTUP.csv',rows)
    return sum(t['incomplete']for t in rows)
def sliced():
    groups=defaultdict(list)
    for x in csvread(DOC/'POOL.csv'):
        if x['space']!='shift':continue
        if x['path'].split()[-1]=='0':kind='turn_or_deferred'
        elif x['kind']=='draw':kind='mid_draw'
        else:kind='rest'
        groups[x['room'],kind].append(x)
    rows=[]
    for (room,kind),v in sorted(groups.items()):
        for q in ('E0','X1','X2','T0','E1','E2'):
            rows.append(dict(room=room,kind=kind,estimator=q,n=len(v),roots=len({t['rank']for t in v}),
                mae_f=mean(abs(float(x[q])-float(x['F']))for x in v),mae_v=mean(abs(float(x[q])-float(x['V']))for x in v)))
    table('SLICES.csv',rows)
    return len(rows)
def run():
    if 'later' in sys.argv:
        import late10
        late10.run()
        return
    if 'mask' in sys.argv:
        from sensitivity10 import mask
        mask()
        return
    if 'price' in sys.argv:
        count=dict(diagnostic=diagnostic(),intervals=compare_quotes(),startup=failed(),depth=sliced())
        print(count,store(DOC/'RATIONAL.json',count));return
    from trace10 import summarize
    t,z=summarize()
    table('INTERNAL.csv',t);table('PREFIX.csv',z)
    checked=paired()
    for name in ('trial','matched','curve'):
        assert load(name+'/lock.json')==load(DOC/(name.upper()+'-LOCK.json'))
    print(checked,store(DOC/'REVIEW.json',checked))
if __name__=='__main__':run()
