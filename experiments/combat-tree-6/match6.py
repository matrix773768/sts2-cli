"""Lock roster, arms and analysis before opening migration results. All timings are online."""
from trial6 import *
TAG='b'
PROGRAM=dict(B=config('B'),P=arms()['high'],T=config('T',12500,5,4,760,1,4),H=config('H',15800,5,4,760,2,4,10000000),
             C=config('B'),X=[1,1,3,3])
ALL=['E-B','E-P','J51-B','J51-P','J173-B','J173-P','E-H','E-C']
def labels(i,k):return ALL+(['E-T','E-X']if not k else [])
def measure_pilot():
    rows=[]
    for folder,n in [('screen',16),('trial',24),('scale',16)]:
        batch=[get(f'{folder}/{i}.gz')for i in range(n)]
        for label in list(batch[0]['games'])+['X']:
            vs=[r['games'][label]if label!='X'else r['X']for r in batch]
            wall=sum(v['wall']for v in vs)
            rows.append(dict(panel=folder,arm=label,n=n,wall_s=wall/1e9,ratio=wall/sum(r['games']['B']['wall']for r in batch),
                cpu_s=sum(v['cpu']for v in vs)/1e9,paid=sum(v['B'][0][0]for v in vs),doses=sum(v['B'][0][-1]for v in vs),
                changed=sum(flat(v)!=flat(r['games']['B'])for v,r in zip(vs,batch)),
                approved=sum(z[4]==1 for v in vs for z in v['T']),work=sum(x[12]for v in vs for x in v['T'])if label!='X'else '',
                requests=sum(len(v.get('J',[]))for v in vs)))
    return rows
def freeze():
    pins()
    meta=get('start.json');roster=get('pool.gz')
    assert digest(OUT/'pool.gz')==meta['worlds']and len({r['master']for r in roster})==len(roster)==128
    blocked={group('test')[j]['master']for j in meta['blocked']}|{r['master']for r in group('pilot')+group('native')}
    for r in roster:assert r['room']=='Normal' and r['split']==1 and r['master']not in blocked
    pilot=measure_pilot()
    scale={r['arm']:r['wall_s']for r in pilot if r['panel']=='trial'}
    assert min(['b62','b69','b84'],key=lambda a:abs(scale[a]-scale['high']))=='b69'
    grid=[[i,k,number('tree6-locked',r['entry'],k),r['master'],r['entry']]for i,r in enumerate(roster)for k in range(4)]
    assert len(set(v[2]for v in grid))==512
    priors=set(y[2]for y in prev('lock.json')['roster']['test'])
    assert not {x[2]for x in grid}&priors
    for i in (126,53,313):assert get(f'controls/{i}.gz')['mid']['T'][0][4]==1
    assert get('controls/478.gz')['mid']['T'][0][4]==0
    engine=get('build/b/meta.json')
    assert all(digest(HOME/n)==h for n,h in engine['new'].items())
    keys=table('KEYS.csv',[dict(index=4*i+k,world=w,entry=e,cond=k,key=t)for i,k,t,w,e in grid])
    rec=dict(time=now(),tier='L+',base=BASE,engine=engine,models=prev('start.json')['weights'],program=PROGRAM,plans=CONF,
      authority=meta,scope='historical DEV. No training. Never use archived conditional prices for execution.',
      grid=grid,labels=ALL,keys=keys,table=table('PILOT.csv',pilot),native=prev('lock.json')['roster']['native'],serial=['P','B','R'],
      primary='E-P strict R versus E-B, paid before healing. Same comparison with both S chains at 50 from own states.',
      extra='E-H proof or projected reinjection, E-C pure E69. Condition 0 only: E-X TREE5 and E-T injection without root projection.',
      stats='initial master clusters, two S seeds averaged first, then conditions. 10000 resamples with replacement Random(62025), floor percentile 0.025 and .975. Leave largest absolute contribution out. All keys. Slowest per arm remeasure independently.',
      native_policy='32 historical keys P/E58/R. Strict only, certified worst below current life and no life-dependent bindings. Full cold replay.',
      failed='no partial handoff; keep key; restore baseline for unresolved requests, retire on invalid continuation. No replacement.',
      hashes={p.name:digest(p)for p in HOME.iterdir()if p.suffix in ('.py','.rs')},workers=6,free=watch())
    print('locked',save('lock.json',rec))
def lock():
    pins();z=get('lock.json')
    assert z['program']==PROGRAM and z['plans']==CONF and z['labels']==ALL
    for n,h in z['hashes'].items():assert digest(HOME/n)==h,n
    assert digest(OUT/'pool.gz')==z['authority']['worlds'] and digest(OUT/'build/b/serve.exe')==z['engine']['sha']
    assert z['keys']==digest(DOC/'KEYS.csv') and z['table']==digest(DOC/'PILOT.csv')
    return z
def execute(p,r,key,label):
    arm,variant=label.split('-')
    if variant=='X':
        v=prior.battle(p,r,key)
        prior.valid(v);return v
    x=PROGRAM[variant]
    v=game(p,r,key,x,arm,1,budget=69 if variant=='C'else None)
    valid(v,x[0]);assert sum(z[12]for z in v['T'])<=x[1]*x[2]
    return v
def live():
    z=lock();workers=z['workers'];rows=get('pool.gz');at=elapsed()
    def worker(w):
        start=elapsed()
        with serve(TAG)as p:
            warm=group('pilot')[6]
            a=game(p,warm,number('pilot6',warm['entry']),config('B'))
            f=f'cold/{w}.json'
            if not (OUT/f).is_file():save(f,dict(total=elapsed()-start,cpu=a['cpu'],wall=a['wall']))
            for pos in range(w,512,workers):
                i,k,key,world,e=z['grid'][pos]
                assert divmod(pos,4)==(i,k)
                path=f'math/{pos}.gz'
                if (OUT/path).exists():continue
                r=rows[i];assert r['entry']==e and r['master']==world
                games={}
                try:
                    for name in rotate(labels(i,k),pos):
                        games[name]=execute(p,r,key,name)
                    for name,v in games.items():
                        arm,var=name.split('-')
                        if var in ('H','P','T'):prefix(games[arm+'-B'],v)
                    save(path,dict(pos=pos,i=i,k=k,key=key,world=world,entry=e,games=games))
                except Exception:
                    save(f'error/{pos}-{time.time_ns()}.gz',dict(games=games,detail=traceback.format_exc()))
                    raise
                if pos%48==0:print(pos,round(elapsed()-at,1),watch())
    with ThreadPoolExecutor(workers)as pool:list(pool.map(worker,range(workers)))
    print('math',elapsed()-at)
if __name__=='__main__':
    for k in sys.argv[1:]:globals()[k]()
