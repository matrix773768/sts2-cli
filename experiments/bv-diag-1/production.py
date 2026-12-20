"""Frozen assignment, pre-outcome locks, balanced production and reverse witnesses."""
from schedule import *
import math,contextlib,io
EXP='principal'
def fingerprint():
    return {p.name:digest(p) for p in sorted(D.glob('*.py'))}
def preregister():
    p=RES/'design.json'
    if p.exists():
        z=load(p)
        assert all(digest(D/k)==v for k,v in z['source'].items())
        return z
    pilots=load(RES/'pilot1.json')['result']
    assert [pilots[k]['accepted'] for k in 'BG']==[256,192]
    rates=[math.floor(pilots[k]['rate']*100)/100 for k in 'BG']
    cost=420
    now=elapsed()
    available=int(7200-now-1080-cost)
    c=io.StringIO()
    with contextlib.redirect_stdout(c):reference.budget(available,rates)
    budget=[orjson.loads(line) for line in c.getvalue().splitlines()]
    best=[x['tier'] for x in budget if x['fits']][-1]
    assert best=='M'
    dose=reference.SIZES[best]
    n,k,r,m,u=dose
    b,g=batches(False,*dose)
    assert len({x['world'] for x in b}|{q['rc']['seed'] for q in g})==n+4*r
    assert len({tuple(y) for x in b for y in x['keys']}|{tuple(y) for x in g for row in x['keys'] for y in row})==n*k+4*r*m*u
    frame=load(W/'frame.gz')
    bf=frame['B']
    seed_rows=[dict(world=v['world'],enemy=enemy,rank=i,allocation='include' if i<apportion(bf['pop'],n)[enemy] else 'unselected')
        for enemy,vs in bf['order'].items() for i,v in enumerate(vs)]
    writecsv(RES/'population.csv',seed_rows+[dict(world=v['world'],enemy=v['boss'],rank='',allocation='N/PetrifiedToad') for v in bf['exclude']])
    out=W/'plans'/EXP/'allocation.gz'
    save(out,dict(b=b,g=g))
    data=dict(start=stamp(),elapsed=now,available=available,close=1080,extra=cost,rates=rates,forecast=budget,tier=best,dose=dose,
        parent=PRIOR,weights=WEIGHT,allocation=digest(out),keys=digest(RES/'keys.json.gz'),native=binaries(),source=fingerprint(),
        frame=digest(W/'frame.gz'),eligible=bf['pop'],quota=apportion(bf['pop'],n),root_support=frame['G']['available'],
        interval=dict(boss='5000 world resamples within enemy, eligible weights',growth='5000 roots within stage/window',seed=20261220),
        main_B='P-L (entry-settlement) minus same-batch P-L N forecast. Death=0 terminal. R, win and protocol contrasts secondary.',
        main_G='Equal-root A,B,D combat and corrected menu variance, shared savings. Split keys 1:1. Negative estimates retained.',
        donor='Disjoint from roots. Public standard three-plus-skip, same act/region/stage. Nearest nondecreasing anchor, shuffled ties, fresh first. Shorten if insufficient. End requires real pre-boss boundary.',
        ordering='16 cycles of B32 and G8, all cells locked first. Stop for cost at a cycle boundary. Reverse B first three, G first eight.',
        exclusions='No replacement. Unsupported snapshots, projection/hook failure, unresolved tie, active N potion, technical rejection and unfinished battles excluded as whole worlds/rectangles. Also summarize partial keys.',
        retry='No retry except uncompleted communication on identical inputs. No caching battle results.')
    put(p,data)
    print('design',best,dose,available,rates,data['quota'],stamp(),flush=True)
    return data
def forecast(name):
    safe()
    design=preregister()
    path=W/'plans'/EXP
    assert digest(path/'allocation.gz')==design['allocation']
    rows=load(path/'allocation.gz')
    t=time.perf_counter()
    with ProcessPoolExecutor(3,initializer=boot) as models:
        bp,bt=prepare_list(EXP,'B',models,rows['b'],4,False)
        gp,gt=prepare_list(EXP,'G',models,rows['g'],4,False)
    assert len(set(x['boss'] for x in rows['b'][:3]))==3
    assert {(x['stage'],x['horizon']) for x in rows['g'][:8]}=={(x,y) for x in STAGES for y in ('fixed','end')}
    preds=[];assign=[]
    for p in bp:
        v=load(p);r=v['r']
        preds.append(dict(id=r['id'],world=r['world'],boss=r['boss'],pred=v['pred']))
    for p in gp:
        v=load(p);r=v['r']
        assert len(v['pairs'])==4
        assign.append(dict(id=r['id'],root=r['rc']['seed'],source=r['rc']['path'],step=r['start']['step'],
            stage=r['stage'],t=r['start']['t'],horizon=r['horizon'],h=r['h'],requested=r['requested'],first=[r[x] for x in 'ABL'],
            scores=r['scores'],suffix=r['suffix']))
    save(RES/'forecasts.gz',preds)
    save(RES/'growth-allocation.gz',assign)
    files={p.name:digest(p) for p in [*bp,*gp,path/'first.gz',path/'supply.gz',path/'allocation.gz']}
    put(RES/'lock.json',dict(files=files,at=stamp(),t=elapsed(),prep=[bt,gt],wall=time.perf_counter()-t,
        design=digest(RES/'design.json'),pred=digest(RES/'forecasts.gz'),assign=digest(RES/'growth-allocation.gz')))
    print('frozen',len(bp),len(gp),stamp(),flush=True)
def production(mode):
    design=preregister()
    lock=load(RES/'lock.json')
    assert lock['design']==digest(RES/'design.json') and design['native']==binaries()
    path=W/'plans'/EXP
    for n,h in lock['files'].items():assert digest(path/n)==h
    bp=sorted(path.glob('B*.gz'));gp=sorted(path.glob('G*.gz'))
    assert (len(bp),len(gp))==(512,128)
    gen,rev=pools()
    starts=elapsed()
    complete=0;dur=[]
    with gen,rev:
        for j in range(16):
            if dur and elapsed()+1.2*max(dur[-3:])+180>6100:break
            t=time.perf_counter()
            for unit,plans in [('B',bp[j*32:j*32+32]),('G',gp[j*8:j*8+8])]:
                code=f'{unit}{j:02}'
                p=W/'work'/code/'verified.gz'
                if p.exists():
                    assert load(p)['assigned']==load(p)['dispatched']
                else:part(gen,rev,code,plans)
            dur.append(time.perf_counter()-t)
            complete+=1
        for unit,plans in [('B',bp[:3]),('G',gp[:8])]:
            name='replay-'+unit
            p=W/'work'/name/'verified.gz'
            o=load(p) if p.exists() else part(gen,rev,name,plans[::-1],True)
            compare(o,[unit+'00'])
    put(RES/'production.json',dict(cycles=complete,start=starts,finish=elapsed(),at=stamp(),seconds=dur,
        verified={p.parent.name:digest(p) for p in (W/'work').glob('*/verified.gz')}))
    print('drained',complete,elapsed(),stamp())
if __name__=='__main__':supervise(forecast if sys.argv[-1]=='forecast' else production)
