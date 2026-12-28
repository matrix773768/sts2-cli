"""Locked L+ cohort. Never read any suffix or archived action in a controller."""
from play5 import *
from fractions import Fraction
from itertools import chain
N=6
NAMES={'E':'E58','J51':'S51','J173':'S173'}
ARMS={'B':[1,0,3,3],'X':[1,1,3,3],'Y':[2,2,3,4]}
MODES=[a+'-'+j for a in CONF for j in ('B','X')]+['E-Y']
def rotation(v,i):
    a=list(v);k=i//2%len(a)
    x=a[k:]+a[:k]
    return x[::-1]if i%2 else x
def cond(i,j):
    return MODES+(['E-78']if i<32 and not j else [])
def define():
    pins()
    oldlock=ro('lock.json');data={k:oldlock['data'][k]for k in ('test','native')}
    for g,num,kk in [('test',128,4),('native',32,1)]:
        rows=group(g)
        assert len(rows)==num and len(data[g])==num*kk
        for off,(i,j,k,w,e)in enumerate(data[g]):
            r=rows[i]
            assert (i,j)==divmod(off,kk)and(w,e)==(r['master'],r['entry'])and not r['state'][124]
            if g=='test':assert r['split']==1 and k==number('T4.migrate',g,e,j)
            else:assert k==0 and r['used5']
    for a in CONF:assert oldlock['arms'][NAMES[a]]==CONF[a]
    stats={}
    for label,mask in [('B',2),('simple',1),('X',2),('Y',2),('early',4)]:
        vs=[get(f'pilot/dev/{i}.gz')['games'][label]for i in range(12)]
        stats[label]=dict(triggered=sum(first(v,mask)!=None for v in vs),taken=sum(control(v)!=None for v in vs),
             chance=sum(any(z[10]>1 for z in v['T'])for v in vs),changed=sum(flat(v)!=flat(get(f'pilot/dev/{i}.gz')['games']['B'])for i,v in enumerate(vs)),
             hp=sum(v['B'][0][0]for v in vs),pots=sum(v['B'][0][3]for v in vs),wall=sum(v['wall']for v in vs),cpu=sum(v['cpu']for v in vs))
    scale={a:sum(row[str(a)]['wall']for row in get('pilot/pure.gz'))for a in [0,58,70,78,90]}
    assert min((abs(scale[a]-scale[0]),a)for a in scale if a)[1]==78
    plans={}
    for name,seeds in [('E',[58]),('S',[51,173]),('Y',[58])]:
        v=[dict(world=w,entry=e,condition=t,seed=seed)for i,j,t,w,e in data['test']for seed in seeds]
        plans[name]=table('keys'+name+'.csv',v)
    assert get('demo/reveal.gz')['info']['value']=='0'
    d=OUT/'build'/TAG
    h=get(d/'meta.json')
    assert all(digest(HOME/f)==v for f,v in h['local'].items())
    print(stats,scale)
    print(save('lock.json',dict(at=now(),level='L+',stats=stats,scale=scale,plans=plans,driver=h['sha'],roster=data,
        reuse='historical DEV only. No fit, validation or promotion. 12 development games only for calibration.',
        main='E58 X; same X for S51 and S173 from their own observations. Two seeds equal weight. Cost trigger. X accepts exact optimal whole-policy only.',
        trigger='turn>=2, legal>=2, not forced. Cost: sum remaining hp +5 per extra live +2 per draw type above six <=36. At free segment boundaries only.',
        secondary='E-Y early first choice turn>=2, whole gap <=0.25. E78 pure control first 32 worlds j=0. No model choice. Not additive with X.',
        conf=CONF,arms=ARMS,variants=MODES,offline='6 cumulative stages on each B first cost (E and each S); also first free E. Identical deterministic requests in one entry may reuse offline only. No actual suffix input. Use any finite upper, otherwise zero contribution on left.',
        stages=[[12,0,700,88],[14,1,1800,112],[16,2,9000,420],[18,1,24000,640],[20,2,48000,900],[22,3,90000,1200]],
        budget='online first three up to 11500/request; X 3 requests, Y 4; stop on first admissible. Row soft guard 22x, generation ticket check. Hard reject finite-bound math. On failure unchanged baseline; missing handle retire.',
        real='unaltered 32 historical transfer/review distinct worlds; P, E, E+X; no enrichment by result. Safety requires strictly smaller worst additional payment than public current life with unbounded compatible engine. Original P same world, key 0. G3 full replay.',
        inference='pair, average chain then conditions per entry then world. 10k with replacement random.Random 7251. Separate marginal .025/.975 floor(n-1)p. Leave one largest abs world out. Raw stopping endpoints with no clipping. Timing recheck slowest per arm.',
        code={p.name:digest(p)for p in HOME.iterdir()if p.suffix in ('.py','.rs')},source=digest(R4/'lock.json'),basis=digest(OUT/'start.json'),free=watch())))
def lock():
    pins();z=get('lock.json')
    assert z['driver']==digest(OUT/'build'/TAG/'serve.exe')
    for name,h in z['code'].items():assert digest(HOME/name)==h,name
    for name,h in z['plans'].items():assert digest(DOC/f'keys{name}.csv')==h
    assert z['conf']==CONF and z['arms']==ARMS and z['variants']==MODES
    return z
def runone(p,r,t,label):
    a,mode=label.split('-')
    if mode=='78':
        x=old.play(p,r,t,0,78);assert old.check(x);return x
    return battle(p,r,t,a,*ARMS[mode])
def batch(folder,fn,n=N):
    z=lock();arr=group('test');keys=z['roster']['test']
    start=elapsed()
    def lane(k):
        with serve()as p,old.serve('v35p')as tr:
            warm=group('dev')[6];warmkey=number('tree5:dev',warm['entry'],0)
            t=elapsed()
            v=battle(p,warm,warmkey);valid(v)
            warmtime=elapsed()-t
            save(f'cold/{folder}-{k}.json',dict(both=warmtime,launch=elapsed()-start,firstwall=v['wall'],cpu=v['cpu']))
            for pos in range(k,len(keys),n):
                path=f'{folder}/{pos}.gz'
                if (OUT/path).exists():continue
                i,j,ticket,w,e=keys[pos];r=arr[i]
                assert (r['master'],r['entry'])==(w,e)
                try:
                    d=fn(p,tr,r,pos,i,j,ticket)
                    save(path,dict(pos=pos,i=i,j=j,ticket=ticket,entry=e,world=w,**d))
                except Exception:
                    save(f'errors/{folder}-{pos}-{time.time_ns()}.json',dict(detail=traceback.format_exc(),pos=pos))
                    raise
                if pos%48==0:print(folder,pos,round(elapsed()-start,1))
    with ThreadPoolExecutor(n)as pool:list(pool.map(lane,range(n)))
    print(folder,'seconds',elapsed()-start)
def measured(p,tr,r,pos,i,j,ticket):
    games={}
    for label in rotation(cond(i,j),pos):
        games[label]=runone(p,r,ticket,label)
    for label,v in games.items():
        if label=='E-78':continue
        valid(v,2 if label=='E-Y'else 1)
        same(games[label.split('-')[0]+'-B'],v)
        assert all(z[2]!=3 or z[4]==INF for z in v.get('J',[]))
    return dict(games=games)
def calc(p,tr,r,pos,i,j,ticket):
    q=get(f'math/{pos}.gz')
    assert q['ticket']==ticket
    data={};states=[];solves=[]
    for a in CONF:
        base=q['games'][a+'-B']
        ss=replay(tr,r,ticket,base)
        for bit,name in [(2,a)]+([(4,'early')]if a=='E'else []):
            j0=first(base,bit)
            if j0==None:data[name]=None;continue
            s=ss[j0]
            if s not in states:
                states.append(s)
                y=band(p,r,s,6)
                solves.append(y)
            ix=states.index(s);z=solves[ix]
            assert z['O'][0][-1]==0
            data[name]=[j0,ix]
    return dict(states=states,solves=solves,data=data)
def live():batch('math',measured)
def offline():batch('offline',calc,5)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
