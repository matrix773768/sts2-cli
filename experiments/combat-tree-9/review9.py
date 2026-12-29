"""Cold read, without invoking a searcher. Reconstruct actual physical prefixes.
Ignore any aggregate table. Never assign credit merely because a file was issued.
"""
from panel9 import *
import coldread8 as cold
from meter9 import Meter,read_damage
from datetime import datetime
FREEZE='d9af15404e3e3fbe1588169d7eb4efa222b68bdae76da9b0db0c2db6936145ce'
ALLOCATION='de4de134d66bc8b1e7932ab4a0ce97cca451550017877a4ee5eae03e55e5b30c'
PLAN='1158c4a2f0b6199cd4b2f36ca4b815ee7ab271a0698088b2cf60e61aebfd3d6d'
def base(tag):
    assert digest(OUT/tag/'freeze.json')==FREEZE
    assert digest(OUT/tag/'allocation.json')==ALLOCATION
    assert digest(OUT/tag/'plan.csv')==PLAN
    z=read(OUT.parent/f'{tag}-assignment.json')
    assert (z['allocation'],z['manifest'],z['freeze'])==(ALLOCATION,PLAN,FREEZE)
    return get(tag+'/allocation.json')['items']
def exclusive(p,data):
    if not p.exists():write(p,data)
    if isinstance(data,bytes):assert p.read_bytes()==data
    else:assert read(p)==orjson.loads(orjson.dumps(data))
    return digest(p)
def pick(price):
    w=0
    for i,y in enumerate(price):
        if y+1e-9<price[w]:w=i
    return w
def close(x,y):assert math.isclose(x,y,rel_tol=1e-9,abs_tol=1e-10),(x,y)
def checkroots(x,a):
    totals=Counter();use=Counter();queue=0;roots=[];mass={};kinds=Counter()
    for j,r in enumerate(x['rows']):
        s=r['s']
        assert r['a']==x['tape'][j] and 0<=r['a']<r['menu']
        if queue:
            queue-=1
            assert s is None
        else:
            assert s and s['trace']is None and s['legal']==r['menu']
            assert s['cap']=={'D':0,'S':1,'E':7}[a] and 0<=s['levels']<=s['cap']
            w=s['work'];p=s['prices'];free=s['free']
            assert w['checks']==0 and 0<len(p)<=11 and w['menus']>=s['nodes']>=1+free
            assert all(1<=len(path)<=11 and min(v,q)>-1e-5 and math.isfinite(v+q) for path,v,q,t in p)
            assert len({tuple(b[0])for b in p})==len(p)
            assert s['first']==pick([b[1]for b in p])and s['win']==pick([b[2]for b in p])
            route,v,q,tip=p[s['win']]
            assert x['tape'][j:j+len(route)]==route
            queue=len(route)-1
            if free:
                assert s['kind']=='recursive' and w['opens'] and w['prob'] and s['levels']
            elif s['kind']=='exact':
                assert tip=='terminal' and q==0.
            elif s['kind']=='forced':assert r['menu']==1
            else:assert s['kind']=='shallow'
            if a=='D':
                assert not(free or w['opens'] or w['prob'] or s['back']) and all(v==q for _,v,q,_ in p)
            assert w['opens']+w['refine']==w['full_law']+w['deferred']
            assert w['calls']==sum(w['borrow'].values())>=w['g']>=w['rejoin']>=0
            assert bool(w['calls'])==bool(w['g']) and w['m']>=w['back']
            assert s['budget']==(w['fuel']>=58000) and (not w['rolled']or w['fuel']>58000)
            assert w['fuel']>=32*(w['m']+w['g'])+99*w['net']+180*w['prob']
            assert len(s['mass'])==min(2,len(p))
            for k,m in enumerate(s['mass']):
                assert len(m)==15 and min(m)>=-1e-10 and max(m)<1.00000001 and m[11]==0
                close(sum(m[8:12]),1)
                for d in range(1,7):assert m[d]<=m[d-1]+1e-8
                for d in range(3):assert m[d]+m[d+12]<=1.00000001
                assert m[7]<=m[0]+1e-8 and (free or not m[0])
                code=('next' if j else 'first')+str(k)
                v=mass.setdefault(code,[0.]*16);v[15]+=1
                for u,y in enumerate(m):v[u]+=y
            kinds[s['kind']]+=1
            roots.append([j,s['win'],s['first'],s['kind'],s['legal'],tip,len(p),s['levels']])
            totals.update({k:n for k,n in w.items() if type(n)is int})
            totals.update(dict(free=free,ancestors=s['back'],budget=int(s['budget']),moves=len(p),
               heads=int(s['first']!=s['win']),reranked=s['changes'],nodes=s['nodes'],
               excess=max(w['fuel']-58000,0),reveal=int(bool(r['reveal']))))
            use.update(w['borrow'])
        assert queue==r['queue'] and (not queue or not r['reveal'])
    assert not queue and roots
    audit='recursive' if kinds['recursive'] else 'forced' if kinds['forced']==len(roots) else 'exact' if not kinds['shallow'] else 'shallow'
    return dict(work=totals,mass=mass,kinds=kinds,roots=roots,borrow=use,audit=audit)
def inspect_bind(it,tag,a):
    file=OUT/tag/'fixed'/a/(it['slot']+'.gz')
    z=read(file)
    assert z['freeze']==FREEZE and z['arm']==a and z['slot']==it['slot']
    assert z['donor']==it['donor'] and z['identity']==it['entry_sha256']
    src=OUT/tag/'issued'/a/it['slot']
    attempts=sorted(src.glob('*.json'))
    assert attempts and digest(attempts[-1])==z['issue']
    at=[]
    for p in attempts:
        v=read(p)
        assert v['item']==it and v['freeze']==FREEZE
        at.append(v['at'])
    assert max(at)<=z['when']
    return z,dict(status=z['status'],receipt=digest(file),attempts=at)
def checkone(it,tag,bun,pr,meter):
    s=it['slot'];b=restore1.trusted_entry(bun,s)['prefix']if it['source']=='eb' else proof.slim(get("p2/{source}/{i:04}.gz".format(**it))['world'],it['j'])
    req=dict(seed=b['seed'],prefix=b['prefix'])
    assert sha(raw([req['seed'],req['prefix']]))==it['entry_sha256'] and it['cell']==str(b['act'])+b['room']
    out=dict(slot=s,donor=it['donor'],cell=it['cell'],rank=it['rank'],enc=b['enc'],start=b['entry'],arms={})
    public=it.get('public');prices=None;times=[]
    for a in it['order']:
        z,u=inspect_bind(it,tag,a);out['arms'][a]=u
        times.append(u['attempts'][-1])
        assert z['start']==b['entry']and z['enc']==b['enc']
        if public is None:public=z['public']
        assert z['public']==public
        if u['status']!='FULL':
            u['reason']=z.get('exception',z.get('result',{}).get('bars',u['status']))
            continue
        x=z['result']
        assert a==x['arm'] and cold.settlement(x)==len(req['prefix'])
        assert x['proof']['trace']['world']==req['seed'] and x['projection'][0]==public
        if pr is not None:
            frame=cold.physical_replay(pr,req,x)
            assert frame['board']['hp']==b['entry'] and frame['enc'][:2]==[b['enc'],b['room']]
            if meter is not None:u.update(read_damage(meter,req,x))
        assert x['fees']==x['ledger']['fees'] and x['ledger']['hp']==x['settled']
        if 'rows'in x:assert x['ledger']['keys']==[q['k']for q in x['rows']]
        if a=='G':cold.branches(x,Counter())
        if a in 'EDS':
            u.update(checkroots(x,a))
            qs=[(v[0],v[1])for v in x['rows'][0]['s']['prices']]
            if prices is not None:assert qs==prices
            prices=qs
            u.update(policy_ns=sum(q['ns']for q in x['rows']),live_ns=sum(q['live']for q in x['rows']),
                     restore_ns=x['restore_ns'],roll_ns=x['wall'])
            if u['audit']=='shallow'and a=='E':u.update(status='no-reselection',reason=u['roots'])
        assert x['whole']>0 and x['cpu']>=0 and x['proof_time']>0
        u.update({k:x[k]for k in ('whole','cpu','proof_time','won','paid','drink','discard','settled')})
        u.update(steps=len(x['tape']),tapehash=sha(raw(x['tape'])),first=x['tape'][0],healing=sum(max(0,v[-1]-v[-2])for v in x['ledger']['events']))
    assert sorted(times)==times
    out['public']=public
    return out

def review_path(tag,slot):return OUT/'review'/tag/'full'/(slot+'.gz')
def collection(tag):
    items=base(tag)
    for it in items:
        p=review_path(tag,it['slot'])
        x=read(p)
        assert x['slot']==it['slot'] and x['cell']==it['cell'] and x['donor']==it['donor']
        assert set(x['arms'])==set(it['order'])
        for a,u in x['arms'].items():
            assert digest(OUT/tag/'fixed'/a/p.name)==u['receipt']
        yield it,x
def panel_rows(tag):
    d={a:[]for a in 'PEU'}
    for it,x in collection(tag):
        if it['source']!='eb':continue
        for a in d:
            r=x['arms'][a];s=r['status']
            nums=[int(r['won']),*[r[k] for k in ('settled','paid','drink','discard','whole')]] if s=='FULL' else ['']*6
            d[a].append(dict(zip(pair1.COLUMNS,map(str,[MANIFEST,x['slot'],x['public'],a,s,*nums,r['receipt']]),strict=True)))
    return d
def panel_pair(tag,m):
    origin=table(PANEL/'P.csv');d=panel_rows(tag)
    actual={v['slot']:v for v in origin}
    delta=[]
    for row in d['P']:
        w=actual[row['slot']]
        if any(row[k]!=w[k] for k in pair1.COLUMNS[:10]):delta.append(row['slot'])
    stats={}
    for a in 'EU':
        for h,p in [('published',origin),('current',d['P'])]:
            u=pair1.compare(m,MANIFEST,p,d[a],64)
            stats[a+'-'+h]=u
            info(a,h,'rankable',u['rankable'],'P diffs',len(delta))
    for a,records in d.items():exclusive(OUT/f'review/{tag}/eb-{a}.csv',csvbytes(records))
    exclusive(OUT/f'review/{tag}/eb.json',dict(scores=stats,p_changes=delta))
def auditinputs(tag):
    items=base(tag);f=locked(tag);reg()
    assert f['tag']==tag and f['model']==digest(network()) and f['h2']==digest(H2/'meta.json')
    assert f['compiler']['input']==digest(BASE/tag/'inputs.json')
    inp=get(f'build/{tag}/inputs.json')
    for k,h in inp['rules'].items():assert digest(SIM9/k)==h,k
    for k,h in inp['src'].items():assert digest(SRC/k)==h,k
    assert f['controller']=='E58' and f['foreign']==0
    assert f['arms']['E']==dict(depth=7,fuel=58000)
    assert f['arms']['D']==dict(depth=0,fuel=58000) and f['arms']['S']==dict(depth=1,fuel=58000)
    assert f['panel']==MANIFEST and digest(old.OUT/'closed.json')==f['old']
    assert len(items)==2304==len({v['slot']for v in items})==len({v['entry_sha256']for v in items})
    assert Counter(v['cell']for v in items)==f['quota']
    issued={(p.parent.name,p.stem)for p in (OUT/tag/'fixed').glob('*/*.gz')}
    assert issued=={(a,i['slot'])for i in items for a in i['order']}
    assert assignments(tag)==planned(tag)
    for j,i in enumerate(items):
        expected=set('EPU'+('G'if i['cell']in CELLS[:2]else'')+('DS'if i['rank']<=12 else''))
        assert i['n']==j and expected==set(i['order'])and len(expected)==len(i['order'])
        assert (i['source']=='eb')==(i['cell']in CELLS[2:4])
    return items
def check(tag):
    start=time.time();items=auditinputs(tag)
    bun=bundle();progress=Counter()
    code=digest(__file__)
    with closing(proof.g.Probe('g3'))as pr,closing(Meter(tag))as meter:
        for j,it in enumerate(items,1):
            guard()
            p=review_path(tag,it['slot'])
            if p.exists():
                y=read(p);assert y['verifier']==code
            else:
                try:y=checkone(it,tag,bun,pr,meter)
                except Exception:
                    save(f'incidents/review-{time.time_ns()}.json',dict(slot=it['slot'],error=traceback.format_exc(),code=code))
                    raise
                y['verifier']=code
                save(p.relative_to(OUT),orjson.dumps(y))
            for a,r in y['arms'].items():progress[a,r['status']]+=1
            if j%128==0:info('replayed',j,round(time.time()-start),progress)
    panel_pair(tag,bun[0])
    summary=dict(code=code,n=len(items),rows=[[a,k,n]for (a,k),n in progress.items()],
      pins={i['slot']:digest(review_path(tag,i['slot']))for i in items})
    exclusive(OUT/f'review/{tag}/readback.json',summary)
    info('cold',progress)
if __name__=='__main__':{'check':check,'eb':lambda tag:panel_pair(tag,bundle()[0])}[sys.argv[1]](sys.argv[2])
