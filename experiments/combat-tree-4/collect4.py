"""Prefix population, exact post-action billing and fresh continuation labels."""
from runner4 import *
from statistics import mean,variance
sys.path.insert(1,str(HOME.parent/'combat-solve-8'))
from clocks8 import stamp,duration
def stats():
    lab=[get(f'pilotB/{j}.gz')for j in range(24)]
    out={}
    for a in ('a','b','g','direct','e','old'):
        x=[z[a]for z in lab]
        out[a]=[round(mean(v['wall'] for v in x)/1e6,4),sum(v['B'][0][0] for v in x)]
    rs=[r for v in lab for r in ledger(v['a'])]
    act=[r for r in rs if not r['win']]
    out.update(n=len(rs),eligible=sum(bool(r['law'][0])for r in act),live=len(act),
        delta=mean(r['weak']-r['y']for r in act),bytes=sum(f.stat().st_size for f in (OUT/'pilotB').glob('*')),
        overhead=[sum(t[k]for v in lab for t in v['a']['T'])/1e6 for k in [20,21]])
    print(out)
    return out
def integrate(v):
    assert check(v)
    rr=ledger(v)
    return Counter(games=1,roots=len(rr),live=sum(not z['win']for z in rr),actions=len(v['A']),paid=v['B'][0][0],error=0,
        law=sum(z['law'][0]>0 for z in rr),elapsed=v['wall'],cv=sum(t[20]for t in v['T']),weak=sum(t[21]for t in v['T']))
def collect(tag,label,n,lanes,unit):
    pins();start=stamp();n,lanes,unit=map(int,(n,lanes,unit));rows=group('fit')
    plan=[(i%len(rows),number('T4.fit',rows[i%len(rows)]['entry'],i//len(rows)))for i in range(n)]
    save(label+'/plan.gz',dict(assigned=plan,tag=tag,chunk=unit,lanes=lanes,roles=digest(OUT/'groups/fit.gz'),args=[n,lanes,unit]))
    def lane(l):
        st=Counter()
        with serve(tag)as p:
            for k in range(l*unit,n,lanes*unit):
                guard();path=f'{label}/{k}.gz'
                if (OUT/path).is_file():st.update(get(path)['cnt']);continue
                data=[];cnt=Counter()
                for idx,key in plan[k:k+unit]:
                    r=rows[idx]
                    try:
                        v=play(p,r,key,flags=17)
                        try:cnt.update(integrate(v))
                        except Exception:
                            v['error']=traceback.format_exc()[-550:];cnt['error']+=1
                    except Exception:
                        print('service fault',idx,r['entry'])
                        raise
                    data.append(v)
                save(path,dict(k=k,data=data,cnt=cnt))
                st.update(cnt)
                if l==0 and k%(lanes*unit*4)==0:print(k,round((stamp()[0]-start[0])/1e9),cnt['live'],st['error'])
        return st
    with ThreadPoolExecutor(max_workers=lanes)as pool:
        totals=sum(pool.map(lane,range(lanes)),Counter())
    out=dict(totals=totals,clock=duration(start,stamp()),bytes=sum(p.stat().st_size for p in (OUT/label).glob('*.gz')))
    print(out)
    assert totals['games']+totals['error']==n
    save(label+'/cost.json',out)
def cvpilot(tag,name):
    import control4
    pilot=group('pilot');plans=[]
    for i,r in enumerate(pilot):
        z=get(f'pilotB/{i}.gz')['a']
        ok=[q for q in ledger(z)if q['law'][0]]
        if ok:plans.append((i,min(ok,key=lambda u:number('cv-state',r['entry'],u['id']))))
    ids=[(i,q['id'])for i,q in plans]
    save(f'{name}/plan.json',dict(roots=ids,repeats=12,split='alternate'))
    def sample(item):
        j,(i,u)=item;r=pilot[i];w=u['law'];records=[]
        lut={state:k for k,state in enumerate(w[2::3])}
        with serve(tag)as p:
            for n in range(12):
                key=number('T4.cv',r['entry'],u['id'],n)
                out=play(p,r,key,state=u['s'],force=(u['path'],u['l']))
                assert check(out) and out['X'][0][2:4]==[u['c'],u['code']]
                obs=lut[out['X'][0][-1]]
                records.append([key,obs,out['B'][0][0]-u['c'],w[4+obs*3],correct(w,obs),out])
        save(f'{name}/{j}.gz',dict(i=i,j=u['id'],law=w,rows=records))
        return records
    with ThreadPoolExecutor(max_workers=4)as ex:rec=list(ex.map(sample,enumerate(plans)))
    alpha=float(control4.alpha_pilot([[(row[2],control4.F(row[3],10**9))for row in z]for z in rec[::2]]))
    out=[]
    for j,rs in enumerate(rec):
        v=dict(id=j,i=ids[j][0],step=ids[j][1],part='hold' if j%2 else 'fit')
        for a,b in [('raw',0),('half',.5),('unit',1.),('estimated',alpha)]:
            y=[row[2]+b*row[4]for row in rs]
            v[a]=mean(y);v['v_'+a]=variance(y)
        out.append(v)
    table('CV-PILOT.csv',out)
    ho=out[1::2]
    c=dict(alpha=alpha,repeat=12,count=len(rec),variances={k:mean(t['v_'+k]for t in ho)for k in ('raw','half','unit','estimated')})
    print(c);save(f'{name}/cal.json',c)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
