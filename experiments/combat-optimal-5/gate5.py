"""Frozen external applicability test. Neither past nor trial end loss is an
eligibility criterion. Stop and retain a row on its first discrepancy."""
from support5 import *
from resource5 import ram
import history5,ledger5,re
EXPERIMENT='coverage'
def plan(ver,repeat=10):
    assert not (J/'coverage/transfer').exists()
    safe(15e9)
    code={x.name:hashfile(x) for x in HOME.glob('*')if x.suffix in ['.rs','.py']}
    meta=read(J/f'build/{ver}/meta.json')
    assert all(code[f]==v for f,v in meta['modules'].items())
    structure={k:v for k,v in split().items()if v=='transfer'}
    assert len(structure)==13
    config=dict(at=now(),adapter=ver,engine=meta['src'],native=read(J/'build/g3/meta.json')['binary'],
        protocol='screen and retain every authorized rank, including failures. Public pre-action screen, 1 frozen wider run with replay then random native diagnostics on each admitted rank. No re-selection, extra work levels or retry with changed policy. Offline t=1,2 floor and witness check separate. No online fallback in expansion.',
        work=[[3,1400000,90000],[2,500000,90000],[1,300000,90000],[1,6000000,350000],[1,50000000,350000]],
        maxsteps=180,random_checks=repeat,source=code,src=hashfile(J/'split.gz'),donors=len(structure),
        offline=dict(depths=[1,2],nodes=9000000,cap=350000),free=safe())
    from portfolio5 import review_dev,record
    cohort=review_dev()
    assert Counter(r['agent']for r in cohort)==dict(fixed=55,finite=2,blade=3,defer=2,none=4)
    assert ver=='m40b' and meta['limbs']==32
    grant=read(J/'build/grant32/meta.json')
    config.update(blade=dict(version='grant32',extended=1,engine=grant['src'],binary=grant['binary'],
                  cost='all 33 one-turn suffix quotes on disclosure opportunity; compare mean to retain. Wider after release; no precommitment to play generated card.'),
        deferred='delaygate5, once-per-turn offer-law price vs skip, full opening catalog and skip. Compare first, decide after seeing, choose using only public options. No cross-combat policies.',
        routing='portfolio5 before outcomes. Four admissible regimes fixed dictionary, finite w128, optional attack potion, optional infernal blade. Skip unknown. Independent same-engine terminal repeat and 10 diagnostic trajectories, retain all failures. Offline extension only fixed/finite. No new timing or search changes. P and W both run all authorized entrants separately.',
        development={str(w['rank']):[w['agent'],hashfile(record(w['rank'],'dev',w['agent']))]for w in cohort})
    snap('expand-final')
    config['archive']=hashfile(J/'snap/expand-final.gz')
    store('coverage/expand-lock.json',config);publish('EXPAND-LOCK.json',config)
def locked():
    cfg=read(J/'coverage/expand-lock.json')
    assert cfg['src']==hashfile(J/'split.gz')
    assert all(hashfile(HOME/k)==v for k,v in cfg['source'].items())
    assert hashfile(J/'coverage/expand-lock.json')==hashfile(DOC/'EXPAND-LOCK.json')
    assert read(J/f"build/{cfg['adapter']}/meta.json")['src']==cfg['engine']
    assert hashfile(J/'snap/expand-final.gz')==cfg['archive']
    assert hashfile(J/'build/grant32/math.exe')==cfg['blade']['binary']
    return cfg
def memories(domain):
    out=[]
    for k in roots(domain):
        b=real(k,domain)['board'];rel=dict(b['relics'])
        for name in ['TuningFork','JossPaper','Pendulum']:
            if name not in rel:continue
            try:
                if name=='TuningFork':ledger5.derive(k,domain)
                else:history5.ledger(k,name,domain)
                out.append([k,name,'observed'])
            except (ValueError,KeyError,IndexError,AssertionError)as exc:
                out.append([k,name,'unavailable',traceback.format_exc()[-550:]])
    store(f'coverage/{domain}-memory.json',out)
def paths(k,tag,domain):
    return J/f'qualification/{tag}/{domain}/{k}.gz'
def execute(k,tag,ver,domain,reps):
    safe(15e9)
    dest=paths(k,tag,domain)
    if dest.exists():return
    q=screen(k,domain);case=dict(screen=q,rank=k,adapter=ver,at=now(),actions=[],verified=False,random=[])
    if q['joint']:
        p=Probe('g3');m=Machine(ver)
        step='policy';record=[]
        try:
            inp=prefix(k,domain)
            def choose(g,s,m,moves,n):
                act,quote=wider(g,s,m,moves,n)
                record.append([act,len(moves)])
                return act,quote
            a=stamp(m)
            row=play(p,m,inp,choose);b=stamp(m)
            case.update(actions=record,course=row,wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2])
            step='repeat';p.close();p=None;m.close();m=None
            p=Probe('g3');m=Machine(ver);cold(p,m,inp,row)
            case.update(verified=True)
            step='differential';rng=random.Random(45631897)
            for it in range(reps):
                def jitter(g,s,m,v,i):
                    if it==1 and i==0 and 0 in v:return 0,None
                    if it%3==2 and 0 in v and len(v)>1:return rng.choice(v[1:]),None
                    return rng.choice(v),None
                chosen=play(p,m,inp,jitter)
                if it==0:cold(p,m,inp,chosen)
                case['random'].append(chosen)
            case['pass_all']=True
        except (KeyError,ValueError,AssertionError,IndexError,RuntimeError,TypeError,OverflowError,EOFError,StopIteration,OSError):
            case.update(where=step,error=traceback.format_exc()[-1450:],actions=record)
        finally:
            for tool in (p,m):
                if tool:
                    try:tool.close()
                    except (OSError,AssertionError):case['shutdown']=False
    case['ended']=now();store(dest,case)
    print(k,q['joint'],q['missing'],case.get('course',{}).get('loss'),case.get('where','-'),len(case['random']),now(),flush=True)
def part(tag,ver,domain,reps,j,n):
    items=roots(domain)
    for k in items[j::n]:
        assert left()>3000
        while ram()[1]<6300000000 and left()>3300:time.sleep(15)
        execute(k,tag,ver,domain,reps)
def offline():
    cfg=locked()
    from reach5 import layer
    for k in roots('transfer'):
        a=read(paths(k,'frozen','transfer'))
        if not a.get('pass_all'):continue
        for t in cfg['offline']['depths']:
            while ram()[1]<7000000000 and left()>3600:time.sleep(12)
            if left()<=3600:return
            key='hold-'+str(k)
            z=layer(key,real(k,'transfer'),0,t,'external',cfg['offline']['nodes'],'transfer',cfg['adapter'],cfg['offline']['cap'])
            if z['status'] in ('equal','nodes','memo','width'):break
if __name__=='__main__':
    if sys.argv[1]=='plan':plan(sys.argv[2])
    if sys.argv[1]=='dev':part(sys.argv[2],sys.argv[3],'dev',*map(int,sys.argv[4:]))
    if sys.argv[1]=='admit':
        cfg=locked()
        assert len(roots('transfer'))==43
        memories('transfer')
        store('coverage/first-screen.json',[screen(k,'transfer')for k in roots('transfer')])
    if sys.argv[1]=='apply':
        cfg=locked()
        assert read(J/'coverage/first-screen.json')==[screen(k,'transfer')for k in roots('transfer')]
        part('frozen',cfg['adapter'],'transfer',cfg['random_checks'],*map(int,sys.argv[2:]))
    if sys.argv[1]=='offline':offline()
