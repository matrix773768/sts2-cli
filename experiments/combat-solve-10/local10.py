"""Exact finite-menu regret. Split selection from what was available."""
from small10 import *
from evaluate10 import plans
from statistics import mean
def rnd(x):return round(float(x),7)
def word(w):return ' '.join(map(str,w[0].to_bytes(w[1],'little')))
def formula(z):
    m=z['records']
    if not m:return {}
    q={}
    for d in range(len(m[0]['vals'])):
        for j,a in enumerate(('Q0','Q'+str(d),'X'+str(d),'E'+str(d),'Y'+str(d))):
            q[a]=[F(v['vals'][d][j])for v in m]
    return q
def sampled(z):
    cfg=plans()
    q={k:[F(v,1000*cfg[k][6])for v in t['values']]for k,t in z['results'].items()}
    assert not any(t['stats']['cuts']for t in z['results'].values())
    for a in 'FVH':q[a]=[(x+y)/2 for x,y in zip(q[a+'0'],q[a+'1'],strict=True)]
    return q
def at(q):return q.index(min(q))
def unit(meta,pool,prices,ref,method,prev,phase):
    q=prices[ref];z=prices[method];p=prices[prev]
    i,j=at(z),at(p);best=min(q)
    diff=[float(a-b)for a,b in zip(z,q,strict=True)]
    pairs=[1 if z[a]<z[b] else 0 if z[a]>z[b]else .5 for a in range(len(z))for b in range(len(z))if q[a]<q[b]]
    return dict(**meta,space=phase,target=ref,method=method,prev=prev,n=len(q),ae=sum(map(abs,diff)),se=sum(x*x for x in diff),bias=sum(diff),
        correct=sum(pairs),comparisons=len(pairs),regret=float(q[i]-best),hit=int(q[i]==best),within=int(q[i]<=best+F(1,4)),
        better=int(q[i]<q[j]),worse=int(q[i]>q[j]),fix=int(q[i]==best<q[j]),spoil=int(q[j]==best<q[i]),changed=int(i!=j),
        pick=word(pool[i]),before=word(pool[j]),minimum=float(best))
def losses(meta,space,pool,q,ref,z):
    out=[]
    for a in 'aABCWKD':
        x=z[a];ids=[pool.index(v)for v in menu(x)]
        i=ids[x['winner']];f=min(q);k=min(q[j]for j in ids)
        assert q[i]-f==k-f+q[i]-k
        out.append(dict(**meta,space=space,target=ref,arm=a,size=len(ids),union=len(pool),cover=rnd(k-f),
                     select=rnd(q[i]-k),regret=rnd(q[i]-f),best=int(f==k),hit=int(q[i]==f),winner=word(pool[i])))
    return out
def grouped(rows,keys):
    group=defaultdict(list)
    for r in rows:group[tuple(r[k]for k in keys)].append(r)
    for key,v in sorted(group.items()):yield dict(zip(keys,key)),v
def metric(rows):
    for ids,v in grouped(rows,['space','room','target','method','prev']):
        tot=lambda a:sum(t[a]for t in v)
        pairs=tot('comparisons')
        yield dict(**ids,roots=len(v),donors=len(set(t['donor']for t in v)),moves=tot('n'),
             mae=rnd(tot('ae')/tot('n')),rmse=rnd((tot('se')/tot('n'))**.5),bias=rnd(tot('bias')/tot('n')),
             concord=rnd(tot('correct')/pairs)if pairs else '',pairs=pairs,regret=rnd(tot('regret')/len(v)),
             **{a:tot(a)for a in ('hit','within','changed','better','worse','fix','spoil')})

def generate():
    moves=[];ses=[];proof=[];groups=[];offers=[];coverage=[];pol=[];times=[];slices=[]
    for k in load('costs/lock.json')['ids']:
        meta=roots(k)['meta'].copy()
        del meta['key']
        m=load('diag/'+k+'.gz');p=load('small/'+k+'.gz');s=load('costs/'+k+'.gz')
        for a,q in m.items():
            assert q['cuts']==0
            w=q['winner']
            offers.append(dict(**meta,arm=a,**{j:q[j]for j in FIELDS if j!='key'},ns=q['ns'],
                addition=int(w>=q['initial']),new=q['pool'][w][5],path=word(q['pool'][w]),size=len(q['pool']),
                distinct_B=sum(v not in menu(m['B'])for v in menu(q)),diff_B=int(q['path']!=m['B']['path'])))
        pr=formula(p);mc=sampled(s)
        proof.append(dict(**meta,old=len(p['old']),union=len(p['paths']),status=p['attempts'][-1][1],
            level_or_reason=p['attempts'][-1][2][0],calls=sum(t[2][1]for t in p['attempts']),
            atoms=sum(t[2][2]for t in p['attempts']),ns=sum(t[2][-1]for t in p['attempts']),
            digest=hashfile(OUT/f'small/{k}.gz'),**{a:str(min(pr[a]))for a in ('Q0','Q1','Q2')if a in pr}))
        for a,t in s['results'].items():
            stats=t['stats']
            times.append(dict(**meta,method=a,ns=t['ns'],**{i:stats[i]for i in FIELDS[15:]}))
        for phase,pool,q in [('shift',s['paths'],mc),('exact',p['paths'],pr)]:
            if not q:continue
            for i,a in enumerate(pool):
                mx=next((v for j in 'BCW'for v in m[j]['pool']if v[:2]==a),None)
                prior=next((v for v in p['old']if v[0]==a),None)
                move='turn'if mx and mx[3]else 'draw'if mx and mx[4]else 'rest'
                row=dict(**meta,space=phase,i=i,path=word(a),kind=move,paid=mx[2]if mx else '',arms=''.join(b for b in 'aBCW'if a in menu(m[b])),
                       old0=prior[1]if prior else '',old1=prior[2]if prior else '')
                moves.append(dict(**row,**{t:rnd(q[t][i])for t in q}))
                if phase=='shift':
                    for t in ('E0','X1','X2','T0'):
                        slices.append(dict(room=meta['room'],kind=move,method=t,error=abs(float(q[t][i]-q['F'][i]))))
            targets=['Q0','Q1','Q2']if phase=='exact'else ['F','V','H']
            for ref in targets:
                if ref in q:coverage.extend(losses(meta,phase,pool,q[ref],ref,m))
            if phase=='exact':
                if 'Q2'not in q:continue
                todo={'Q0':'E0 X1 X2','Q2':'E0 E1 E2 Q0 Q1'}
                for d in (0,1,2):
                    i=at(q['E'+str(d)])
                    pol.append(dict(**meta,d=d,optimal=rnd(min(q['Q'+str(d)])),same_root_mean=rnd(mean(q['Q'+str(d)])),
                                    chosen_cost=rnd(q['Y'+str(d)][i]),base_mean=rnd(mean(q['Q0'])),base_best=rnd(min(q['Q0'])),
                                    actual_mean=rnd(mean(q['Y'+str(d)])),best2=rnd(min(q['Q2'])),path=word(pool[i])))
            else:
                todo={'F':'E0 X1 X2 T0 E1 E2','V':'E0 E1 E2 T0 T1 J1','H':'E0 E1 J1','F1':'F0','V1':'V0'}
            for target,methods in todo.items():
                for method in methods.split():
                    prev={'X2':'X1','E2':'E1','J1':'E1','T1':'T0','Q1':'Q0'}.get(method,'E0')
                    groups.append(unit(meta,pool,q,target,method,prev,phase))
    for k,v in grouped(slices,['room','kind','method']):
        ses.append(dict(**k,n=len(v),mae=rnd(mean(t['error']for t in v))))
    reports=list(metric(groups))
    cats=[]
    for k,v in grouped(coverage,['space','room','target','arm']):
        cats.append(dict(**k,n=len(v),**{j:rnd(mean(t[j]for t in v))for j in ('size','cover','select','regret')},
                         best=sum(t['best']for t in v),hit=sum(t['hit']for t in v)))
    timings=[]
    for k,v in grouped(times,['room','method']):
        n=sum(t['net_calls']for t in v)
        timings.append(dict(**k,roots=len(v),ms=rnd(mean(t['ns']for t in v)/1e6),forward_ns=rnd(sum(t['net_ns']for t in v)/n)if n else '',
                       **{j:sum(t[j]for t in v)for j in FIELDS[15:]}))
    return {'POOL':moves,'DEPTH':ses,'ENUM':proof,'PRICE':reports,'COVER':cats,'OPT':pol,
            'ROOT':offers,'COST':timings,'DETAIL':coverage,'ERROR':groups}
if __name__=='__main__':
    for n,t in generate().items():print(n,len(t),table(n+'.csv',t))
