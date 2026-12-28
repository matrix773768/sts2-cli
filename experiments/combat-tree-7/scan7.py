"""Pre-lock engineering panel. Preserve per-key cold accounting, baseline trace and per-stage solver meters."""
from site7 import *
def limit_key(r,k):return makekeys(r,k,'pilot')
def trace4(tr,r,k,v):
    u=old.ask(tr,r,'trace',[k,*sum(old.tape(v),[])])
    assert u['C']==[[x[3],x[22]]for x in v['T']] and u['B']==[v['B'][0][1:3]]
    assert [h['s']for h in old.roots(v)]==u['S']
    return u['S']
def probe(p,r,k,s):
    q=prior.band(p,r,s,k)
    assert q['O'][0][6]==0
    return q
def scan(n,repeat,levels):
    n,repeat,levels=map(int,(n,repeat,levels));workers=4
    pins();rows=group('pilot');at=elapsed()
    (OUT/'scan').mkdir(exist_ok=True)
    def task(w):
        with pilot.serve('c')as p,old.serve('v35p')as tr,old.serve('v1',MODELS)as base:
            for ix in range(w,n*repeat,workers):
                i=ix%n;k=ix//n;r=rows[i];key=limit_key(r,k);dest=f'scan/{i}-{k}.gz'
                if (OUT/dest).is_file():continue
                vs={};work={}
                for b in rotate([0,8,12,24,40,58,80],ix):
                    t=cpu(p);v=old.play(p,r,key,0,b,flags=1);v['cpu']=cpu(p)-t;assert old.check(v)
                    vs[str(b)]=v
                    seq=trace4(tr,r,key,v)
                    if b==58 and k==0:
                        z=old.play(base,r,key)
                        assert z['B']==v['B']and old.tape(z)==old.tape(v)
                    if b not in (12,58):continue
                    for j,s in enumerate(seq):
                        idx=tuple(s)
                        if idx not in work:
                            q=probe(p,r,levels if j else 2,s)
                            work[idx]=dict(s=s,band=q,on=[])
                        work[idx]['on'].append([b,j])
                save(dest,dict(i=i,k=k,key=key,entry=r['entry'],games=vs,work=list(work.values())))
                if ix%12==0:print(ix,round(elapsed()-at,2))
    with ThreadPoolExecutor(workers)as pool:list(pool.map(task,range(workers)))
    print('scan',n,repeat,elapsed()-at)
def results(n,repeat):
    n,repeat=map(int,(n,repeat));qs=[get(f'scan/{i}-{k}.gz')for k in range(repeat)for i in range(n)]
    agg=[]
    for arm in ('0','8','12','24','40','58','80'):
        v=[q['games'][arm]for q in qs]
        s=Counter()
        for q,g in zip(qs,v):
            for j,t in enumerate(g['T']):
                if arm not in ('12','58'):continue
                row,=[r['band']for r in q['work']if [int(arm),j]in r['on']]
                u,l,h,fi,f,sel,_=row['O'][0]
                s['query']+=1;s['steps']+=f;s['solved']+=l==h;s['zero']+=h==0;s['finite']+=h<INF
                s['cheaper']+=h<t[3]*u;s['positive']+=l==h and l>0
                if l==h:
                    s['saved_ns']+=t[16]
                    s['solver_ns']+=row['ns']
                if h==0 and not t[3] and t[6]>0:s['zero_with_price']+=1
        ts=[sum(t[16]for t in b['T'])/1e6 for b in v]
        agg.append(dict(budget=arm,games=len(v),cost=mean(b['B'][0][0]for b in v),potions=sum(b['B'][0][3]for b in v),
            decisions=sum(len(b['T'])for b in v),different=sum(flat(b)!=flat(q['games']['58'])for b,q in zip(v,qs)),
            visits=mean(sum(t[7] for t in b['T'])for b in v),engine_ms=mean(ts),cpu_ms=mean(b['cpu']for b in v)/1e6,
            wall_ms=mean(b['wall']for b in v)/1e6,**s))
    table(f'BASE{len(qs)}.csv',agg)
    for t in agg:print(t['budget'],t['games'],t['cost'],t['engine_ms'],t.get('solved'),t.get('zero'),t.get('cheaper'))
    return agg
if __name__=='__main__':
    method=sys.argv[1];globals()[method](*sys.argv[2:])
