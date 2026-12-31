"""Independent checks from sealed inputs and raw records. No searcher or experiment reader imported."""
from resume import *
import math
import numpy as np
def assert_close(x,y):
    assert math.isclose(float(x),float(y),rel_tol=1e-9,abs_tol=1e-9),(x,y)
def get_gz(p):
    with gzip.open(p)as f:return orjson.loads(f.read())
def field(name,**kw):
    [r]=[p for p in rows(DOC/(name+'.csv'))if all(p[k]==str(v)for k,v in kw.items())]
    return r
def resample(x,counts=None):
    # Different resampling stream, same cluster contract. Use the observed denominator.
    rng=np.random.default_rng(821733)
    mat=rng.integers(0,len(x),size=(9999,len(x)))
    means=np.asarray(x)[mat].sum(axis=1)
    means/=np.asarray(counts)[mat].sum(axis=1)if counts is not None else len(x)
    return list(map(float,np.quantile(means,[.025,.975])))
def proof():
    scores=collections.defaultdict(list)
    locks=read(OLD/'LOCK-SEA.json')['sha256']
    for name in ['duo2.exe','grid3.exe','seapunk/plan.json']:
        p=A/name
        assert digest(p)==locks[p.relative_to(R.parent).as_posix()]
    pl=read(A/'seapunk/plan.json')
    base={(int(x['a']),x['hp']):F(x['value'])for x in rows(OLD/'SEA-ROOTS.csv')}
    v=collections.Counter();err=0.
    for p in sorted((W/'physical').glob('*.ok')):
        r=read(p);m=r['method'];a=r['a'];hp=r['hp']
        assert r['sha']==digest(p.with_suffix('.gz'))and F(r['opt'])==base[a,hp]
        y=F(r['cost'])-base[a,hp]
        assert y==F(r['regret']) and y>=0
        scores[m,a].append(y)
        v[m]+=r['n'];err=max(err,r['err'])
    assert len(scores)==42 and all(len(s)==12 for s in scores.values()) and err<1e-8
    execs={'duo2':['D21','M21'],'grid3':['A21','D21','D10','D20','B21']}
    times=collections.defaultdict(list)
    repeats=set()
    for e,names in execs.items():
        for a in pl['new']:
            for j,hp in enumerate(pl['hp']):
                p=W/'bench'/f'{e}-{a}-{j}.csv'
                with p.open()as f:tab=list(csv.reader(f))
                assert len(tab)==len(names)*16
                for i in range(0,16,2):
                    z=tab[i*len(names):(i+2)*len(names)]
                    for x,y in zip(z[:len(names)],reversed(z[len(names):]),strict=True):
                        assert x[:4]==y[:4]and x[9:]==y[9:] and x[2]+'.'+x[3]==hp
                        assert int(x[4])==i and int(y[4])==i+1
                        k=e,x[1],a,hp,i
                        assert k not in repeats
                        repeats.add(k)
                        times[e,x[1]].extend((int(t[7]),int(t[8]))for t in (x,y))
    for (e,m),series in times.items():
        r=field('TIME',a=-1,exe=e,arm=m)
        assert len(series)==4032
        for k,u in enumerate(('ns','cpu')):assert_close(r[u],mean(t[k]for t in series)/1e6)
    vals={m:[float(mean(scores[m,a]))for a in pl['new']]for m in ('D21','A21')}
    diff=[y-x for x,y in zip(vals['D21'],vals['A21'])]
    for e,m in [('duo2','D21'),('grid3','A21')]:
        r=field('TIME',a=-1,exe=e,arm=m)
        assert_close(mean(vals[m]),r['R']);assert_close(max(vals[m]),r['max_R'])
    speed=[sum(t[k]for t in times['duo2','D21'])/sum(t[k]for t in times['grid3','A21'])for k in (0,1)]
    assert max(diff)<=.50 and mean(diff)<=.10 and min(speed)>=2
    assert max(vals['D21'])<.75 and mean(vals['D21'])<.25
    return dict(states=dict(v),roots=len(base),max_error=err,paired_timings=2*len(repeats),speed=speed,
         extra=mean(diff),worst=max(diff),R={m:mean(u)for m,u in vals.items()})
def assignment():
    pl=read(A/'seapunk/plan.json')
    masters=pl['seeds']
    assert len(set(masters))==360 and len(pl['new'])==21
    keys=set();ret=[];rescue=lost=0
    scores=collections.defaultdict(int);actors=['P','T','D21','A21','M21']
    counted=collections.Counter()
    for z in range(6):
        for a in range(28):
            if not a%8:safe(False)
            paths=[(A/'seapunk/play'if tag=='D'else SEA)/f'{tag}-{z:02}-{a:02}.gz'for tag in ['P','T','D','pass']]
            assert read(paths[-1].with_suffix('.ok'))['sources']==[digest(p)for p in paths[:-1]]
            for p in paths:assert digest(p)==read(p.with_suffix('.ok'))['sha']
            for j,group in enumerate(zip(*map(get_gz,paths),strict=True)):
                s=masters[z*60+j];key=s*2048+32*a+19
                assert all((x[0],x[1])==(s,key)for x in group)and key not in keys
                keys.add(key);pj,t,d,check=[x[2]for x in group]
                assert t['arm']=='S'and 'pass_to_native'not in t and not t.get('error')
                assert (check['T_hp'],check['T_win'],check['T_loss'])==(t['settled'],int(not t['death']),sum(t['paid']))
                assert len(t['tape'])==check['T_steps']and all(0<w<=n for w,n in t['law'])
                for m,y in {**pj,**d}.items():
                    assert [y['hp'],y['won'],y['loss'],len(y['tape'])]==[check[m+'_'+k]for k in ['hp','win','loss','steps']]
                    assert y['root']==check['root']and y['start']==pj['P']['start']
                for m in actors:
                    hp=check[m+'_hp'];paid=check[m+'_loss']
                    assert (hp==70-paid and paid<64)if check[m+'_win']else(hp==0 and paid>=64)
                    counted[m]+=check[m+'_segments']
                if a in pl['new']:
                    delta=check['D21_hp']-check['T_hp'];scores[s]+=delta
                    ret.append((delta,a,s,check['D21_hp'],check['T_hp']))
                    rescue+=check['D21_win']and not check['T_win']
                    lost+=check['T_win']and not check['D21_win']
    assert len(keys)==10080 and len(ret)==7560
    ref=field('SEA-LIVE-TOTAL',group='new21',test='D21',control='T')
    assert rescue==int(ref['saved'])and lost==int(ref['lost'])
    diff=[scores[s]/21 for s in masters];assert_close(mean(diff),ref['delta'])
    interval=resample(diff)
    assert interval[0]>0 and rescue>=lost and all(abs(interval[k]-float(ref[m]))<.02 for k,m in enumerate(('delta_lo','delta_hi')))
    return dict(worlds=len(keys),segments=counted,total=sum(counted.values()),best=max(ret),worst=min(ret),
        interval=interval,delta=mean(diff),saved=rescue,lost=lost)
def commitments():
    pl=read(A/'seapunk/plan.json')
    stats={(int(r['a']),r['m']):r for r in rows(DOC/'ORDER-CELLS.csv')}
    models=['T','P','D21','A21','M21']
    done=collections.defaultdict(dict);arms=collections.Counter();states=actions=0
    follow=[]
    for a in range(28):
        safe(False)
        by=collections.defaultdict(list)
        path=W/'op4'/f'Q-{a:02}.gz'
        assert read(path.with_suffix('.ok'))['sha']==digest(path)
        losses=collections.defaultdict(list);extra=collections.defaultdict(list)
        with gzip.open(path)as f:
            h=orjson.loads(next(f))
            assert h['inputs']==[digest((SEA/f'pass-{z:02}-{a:02}.ok'))for z in range(6)]
            for el in h['events']:by[el[5]].append(el)
            count=0
            for line in f:
                row=orjson.loads(line)
                if row[0]=='retry':continue
                j,t,state,depth,lo,hi,_,top,opts=row
                assert lo==hi and all(l==u for w,c,l,u in opts)
                q={w:F(l)for w,c,l,u in opts}
                assert len(q)==len(opts) and q[top]==min(q.values())==F(lo)
                actions+=len(q);states+=1;count+=1
                for s,m,k,turn,at,key,w,paid,dead,menu,proposal in by.pop(j,[]):
                    loss=q[w]-q[top]
                    assert loss>=0
                    losses[m].append(float(loss));arms[m]+=1
                    if m=='T':
                        assert w in menu
                        ideal=min(q[v]for v in menu)
                        extra['miss'].append(float(ideal-q[top]))
                        extra['rank'].append(float(q[w]-ideal))
                        extra['fix'].append(max(0.,float(q[w]-q[proposal])))
                        extra['harm'].append(max(0.,float(q[proposal]-q[w])))
                        if a==19 and s in (124995,124169)and turn==4:
                            follow.append([s,k,w,proposal,str(q[w]),str(q[proposal])])
            assert not by and count==h['count']
        for m in models:
            v=math.fsum(losses[m])/360
            done[m][a]=v;assert_close(v,stats[a,m]['regret'])
        for k,v in extra.items():assert_close(math.fsum(v)/360,stats[a,'T'][k])
        if a%4==0:print('commits',a,states,now(),flush=True)
    d={}
    for m in models:
        pairs=read(DOC/'LOCK-ORDER.json')['plan']['pairs']
        d[m]=mean(abs(done[m][a]-done[m][b])for skip,a,b in pairs)
        assert_close(d[m],field('ORDER-SUMMARY',arm=m)['abs_D'])
    return dict(arms=arms,total=sum(arms.values()),Q=states,actions=actions,absD=d,cases=follow)
def run(key):
    p=W/'review'/f'{key}.json'
    safe();p.parent.mkdir(exist_ok=True)
    result=globals()[key]()
    if not p.exists():dump(p,result)
    assert read(p)==json.loads(json.dumps(result))
    print(key,result,now(),flush=True)
if __name__=='__main__':
    for key in sys.argv[1:]:
        assert key in ['proof','assignment','commitments']
        run(key)
