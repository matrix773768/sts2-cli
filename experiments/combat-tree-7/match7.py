"""Freeze all transfer choices before opening any new outcome. Schedule optional waves by cost only."""
from compare7 import *
TAG='g'
CAND=[58,62,66,72,78]
# Short ladder. Exact method names in lock. S labels are searched independently.
PRIMARY=['E-B','E-P','E-Q','E-D','J51-B','J51-P','J51-D','J173-B','J173-P','J173-D']
EXT=PRIMARY+['L-B','L-G','E-H','E-C','E-R']
EXTRA=['J51-Q','J173-Q','E-W','E-F','E-V','K-B','K-Q','E-G','E-A','E-U','E-Z',
       'L-A','L-U','L-R','L-X','L-Y','L-Z','L-H','L-F','L-Q','L-O','E-Gcost','E-Gfree']
ORDERS=[EXT+EXTRA,EXT,EXT]
def details(nearest):
    out={}
    for family,(m,b) in dict(**CONF,L=[0,24]).items():
        for t,label in [('B','tree'),('P','legacy'),('Q','modest'),('D','dual'),('W','rank'),('F','speed'),
                        ('V','early'),('G','i:93'),('H','c:both'),('Z','c:debit')]:
            out[family+'-'+t]=[label,b,m]
    out.update({'K-B':['tree',52,0],'K-Q':['modest',52,0],'E-C':['tree',nearest,0]})
    for name,num in {'E-A':7,'E-U':-7,'E-R':8,'E-Gcost':-93,'E-Gfree':349,'L-A':-93,'L-U':349,'L-R':8,'L-X':7,'L-Y':263,'L-O':-7}.items():
        out[name]=['i:'+str(num),58 if name.startswith('E')else 24,0]
    return {s:out[s]for s in ORDERS[0]}
def sourcehashes():
    fn=['site7','tools7','run7','joint7','scan7','trial7','adapt7','inline7','attest7','child7','compare7','match7','build7','job7','real7']
    return {n+'.py':digest(HOME/(n+'.py'))for n in fn}
def freeze():
    guard();pins()
    start7=get('start.json');r=past('pool.gz');n=group('native')
    assert sh('rev-parse','HEAD')==BASE and sh('branch','--show-current')==BRANCH
    assert len(r)==128 and len(n)==32 and start7['cohort']==digest(R6/'pool.gz')
    assert set(v['master']for v in r).isdisjoint(v['master']for v in n+group('pilot'))
    oldnames={x['master']for x in group('test')};fresh5=[i for i,row in enumerate(r)if row['master']not in oldnames]
    assert len(fresh5)==35 and past('lock.json')['program']['P']==R6PLAN
    assert len({row['master']for row in r})==128 and not any(row['split']!=1 or row['room']!='Normal' or row['state'][124]for row in r)
    model=get(f'build/{TAG}/meta.json')
    assert all(digest(HOME/f)==h for f,h in model['new'].items())
    assert get('check/guard-'+TAG+'.gz')['c']['negative']==17
    challenge={q[0]:q[3]['T'][0][4]for q in get(f'check/joint-{TAG}.gz')['rows']}
    assert [challenge[x]for x in ('53','126','313','478','392-1520')]==[6,6,6,0,5]
    summaries={x['key']:x for x in tab('FOLLOW_'+TAG+'.csv')}
    assert all(int(x['n'])==384 for x in summaries.values())
    timings={b:float(summaries[f'{b}_tree']['ms'])for b in CAND}
    goal=float(summaries['58_dual']['ms'])
    near=min(CAND,key=lambda b:abs(timings[b]-goal))
    past_keys={t[2]for t in prev('lock.json')['roster']['test']+past('lock.json')['grid']}
    devkeys={limit_key(x,k)for x in group('pilot')for k in range(24)}
    grid=[];tabrows=[]
    for k in range(32):
        for i,row in enumerate(r):
            key=makekeys(row,k,'locked')
            wave=int(k>=4)+int(k>=16);pos=len(grid)
            grid.append([i,k,key,row['master'],row['entry']])
            tabrows.append(dict(index=pos,i=i,k=k,wave=wave,key=key,entry=row['entry'],master=row['master'],new5=int(i in fresh5),seen6=int(i in start7['observed6'])))
    assert len({v[2]for v in grid}-past_keys-devkeys)==len(grid)
    names=details(near)
    assert len(names)==len(ORDERS[0]) and not any(set(y)-set(names)for y in ORDERS)
    z=dict(time=now(),tier='L+',base=BASE,start=start7,models=start7['models'],library=digest(LIB),
           note='Historical DEV only. Primary 4 keys per world. Wave 1 adds 12. Wave 2 adds 16. Breadth by predeclared cost, never payoffs.',
           authority='No training, no changes to P, BV9 parked, XL paused. No lookahead tickets outside physical draw().',
           program=names,old_menu=R6PLAN,post=exact_low(),q=adaptive()['low'],W=rank_plan(),speed=adaptive()['fast'],early=adaptive()['skip'],
           comparisons=ORDERS,grid=grid,phases=[[0,512],[512,2048],[2048,4096]],keys=table(OUT/'KEYS.csv',tabrows),fresh5=fresh5,
           cohort=table('COHORT.csv',[{f:row[f] for f in ('i','entry','master','new5','seen6')}for row in tabrows[:128]]),
           old=past('lock.json')['native'],native=['P','B','D','F'],engine=model,code=sourcehashes(),workers=6,free=watch(),
           schedules=dict(control_ms=timings,chosen=near,dual_ms=goal,screen=digest(DOC/('FOLLOW_'+TAG+'.csv'))),
           gates='Complete wave on the fixed roster only. Start next if maximum elapsed projection plus 3000 seconds reserved for review fits before 3h55 and disk guard. No partial-wave estimates.',
           primary='Paired E-D against E-B and marginal against E-P. S equally weighted across both models on the same worlds. Compare E-Q with E-B. No claim of strict D over P.',
           others='E-C closest pure tree time to D on later pilot. K-Q against E-B. L-G, E-H exploratory, remaining controls descriptive. Single-run elapsed costs reported; no timing-based choice.',
           method='Per world average over conditions after fixed S averaging. Random(62025), 10000 replacement master bootstraps, sorted endpoints [249,9749], omit largest absolute world. Also 115 excluding previous intervention worlds, 35 first used in TREE6.',
           accounting='Cumulative paid including self payments. Explicit drinks separated from discards. New upper must prove victory and worst strictly below live HP. Positive contribution is baseline minus candidate. No final healing in signs.',
           audit='Physical replay all. Alternate v1 root and all legal lower and selected policy checks on each strict takeover. Negative tests. Independent G3 FULL native. Integrate frozen continuation conditional on observed prefix with caps, leave incomplete unpriced.')
    print(save('lock.json',z),near,goal,elapsed7())
def lock():
    pins();z=get('lock.json')
    assert z['code']==sourcehashes() and z['base']==BASE and z['start']['cohort']==digest(R6/'pool.gz') and z['library']==digest(LIB)
    assert z['engine']==get(f'build/{TAG}/meta.json') and z['program']==details(z['schedules']['chosen'])
    assert z['comparisons']==ORDERS and z['keys']==digest(OUT/'KEYS.csv') and z['cohort']==digest(DOC/'COHORT.csv')
    return z
def validpairs(games):
    for family in ('E','J51','J173'):
        bv=games[family+'-B'];pv=games[family+'-P'];dv=games[family+'-D']
        cross(bv,pv);cross(bv,dv,pv)
        if take(dv)!=None and dv['T'][take(dv)][4]in (1,5):
            assert take(pv)==None or take(pv)>take(dv)
        q=family+'-Q'
        if q in games:pair(bv,games[q])
    for name in ('E-F','E-V','E-W','L-F','L-Q','K-Q'):
        if name in games:pair(games[name[:2]+'B'],games[name])
    for v in games.values():
        assert old.check(v) and v['B'][0][3]==sum(t in DRINK for t in flat(v))
def destination(ix):return OUT/f'transfer/{ix}.gz'
def execute(wave):
    wave=int(wave);z=lock();a=past('pool.gz')
    assert wave in range(3)
    if wave:assert get(f'schedule/{wave}.json')['go']
    labels=z['comparisons'][wave];lo,hi=z['phases'][wave]
    wall=elapsed();record=[]
    def worker(w,items):
        with serve(TAG)as p:
            tick=elapsed();warm=game(p,a[0],0,param(),8)
            cold=OUT/f'cold/{wave}-{w}.gz'
            if not cold.exists():save(cold,dict(elapsed=elapsed()-tick,first=warm))
            for ix in items:
                f=destination(ix)
                if f.is_file():continue
                i,k,key,master,entry=z['grid'][ix];r=a[i]
                assert master==r['master']and entry==r['entry'] and key==makekeys(r,k,'locked')
                games={}
                try:
                    for name in rotate(labels,ix):
                        opt,b,m=z['program'][name]
                        games[name]=start(opt,p,r,key,b,m)
                    validpairs(games)
                except Exception:
                    save(f'errors/math-{ix}-{time.time_ns()}.gz',dict(games=games,error=traceback.format_exc()))
                    raise
                save(f,dict(pos=ix,wave=wave,world=master,entry=entry,i=i,k=k,key=key,games=games))
                record.append(ix)
                if len(record)%128==0:print('wave',wave,'complete',len(record),'of',hi-lo,round(elapsed()-wall),watch())
    schedule(range(lo,hi),z['workers'],worker)
    assert all(destination(j).exists()for j in range(lo,hi))
    meter=dict(wave=wave,windows=hi-lo,conditions=len(record),labels=labels,elapsed=elapsed()-wall,now=elapsed7(),stamp=now())
    save(f'wave/{wave}.json',meter);print(meter)
def next_wave(wave):
    z=lock();w=int(wave);assert w in (1,2)
    meter=get(f'wave/{w-1}.json')
    lo,hi=z['phases'][w]
    # Measured end-to-end throughput and a second conservative extrapolation from total service time.
    gross=0;count=0
    for ix in range(*z['phases'][w-1]):
        q=get(destination(ix));gross+=sum(q['games'][a]['wall']for a in EXT)/1e9;count+=1
    projection=(hi-lo)*max(gross/count/6*1.16,meter['elapsed']/max(1,meter['conditions'])*len(EXT)/len(meter['labels'])*1.12)
    spare=14100-elapsed7()-3000
    path=OUT/f'schedule/{w}.json'
    x=get(path)if path.exists()else dict(projected=projection,spare=spare,go=spare>projection and watch()>101e9,time=now())
    save(path,x);print('capacity',x)
    return x['go']
def completed():
    dirs=sorted((OUT/'wave').glob('*.json'));assert dirs
    return sum(get(p)['windows']for p in dirs)
def fullrun():
    z=lock()
    for w in range(3):
        if (OUT/f'wave/{w}.json').exists():continue
        if w and not next_wave(w):break
        execute(w)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
