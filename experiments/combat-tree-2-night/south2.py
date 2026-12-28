"""Post-repair forward check on the final 16 authorized developer donors."""
from late import *
from dataclasses import replace
import north2
AREA=range(48,64)
def lineup(room):
    a=grid(room);a.pop('Long')
    a['Press']=replace(a['Tree'],por=a['Tree'].por+128000)
    return a
def plan():
    files=['south2','late','hanging','relay3','bay','widegate','fullclock','crossgift','hardrun','shore44','shrink2','tempered',
           'demise2','window2','chaos2','ferryhard','stitch2','north2','dock2','human2','acquire','registry','tnenv','nativecost']
    reg=get('registry.json')
    assert len(reg['plan'])==64 and all(reg['plan'][i]['lane']=='extra'for i in AREA)
    return dict(donors=list(AREA),registry=pin(OUT/'registry.json'),scripts={k:pin(HOME/(k+'.py'))for k in files},
      binaries={v:[pin(executable(v)),pin(OUT/v/'service.exe')]for v in [BASE,LARGE]},evidence={k:pin(DOC/(k+'.csv'))for k in ['LATE','LATE-PROOF','PRESSURE']},
      grid={room:{a:asdict(q)for a,q in lineup(room).items()}for room in ['Elite','Boss']},
      warm=['0_2','14_8','47_4'],order=['P',*lineup('Boss')],
      scope='All reached native Act 1 Elite, Boss. Quarantine as before. No replacements. Same order across machines. Transfer on development roles only.',
      primary='Press vs P, Leaf, Rotate. First compare paired wins then paid if both alive per donor. Press vs Tree checks forced-boundary scheduling. No r.',
      timing='Serial. Rotate arms by encounter index. On P<20 ms, any ratio >=15 or severe stall rerun all arms once reversed. Use both and report worst. Exclude cold starts, include every decision and verification handoff. Retain every failure.',
      limits='128 commands, 8 GiB job, 100G reserve. Store unsupported, assertion and process failure unpaired. Resume only missing receipts with same inputs.')
def lock():
    path=OUT/'south/plan.json'
    if not path.is_file():assert not any((OUT/f'acquired/{i}.gz').exists()for i in AREA)
    keep('south/plan.json',plan())
    print(pin(path))
def database():
    lock()
    fam=fresh(AREA);old=fresh(range(0,48))
    for attr in ['public','donor']:
        assert not {r[attr]for r in fam.values()}&{r[attr]for r in old.values()}
    blocked=screen(fam);order=list(fam)
    keep('south/lock.json',dict(spec=pin(OUT/'south/plan.json'),keys=order,quarantine=blocked,arms=list(lineup('Elite')),
        paths={str(i):pin(OUT/f'acquired/{i}.gz')for i in AREA},tapes={k:fam[k]['public']for k in order},
        frame=[[k,v['donor'],v['prefix']['room'],v['prefix']['enc']]for k,v in fam.items()]))
    print(len(order),Counter(r['prefix']['room']for r in fam.values()),blocked)
    return fam
def trials():
    fam=database();old=fresh(range(0,48));spec=get('south/lock.json');args=get('south/plan.json')
    with human()as info,closing(gates8.Probe('g3'))as probe,ExitStack()as stack,closing(Life())as pr:
        engines=stage(stack);p=Reference(*info)
        def one(r,a):
            if a=='P':
                v=p.battle(r);v.update(inspect(r,v,probe))
                return v
            return act(engines,pr,r,a,lineup(r['prefix']['room'])[a])
        for k in args['warm']:
            for a in args['order']:
                v=one(old[k],a);assert v['ok'],(k,a,v.get('error'))
        for i,k in enumerate(spec['keys']):
            if k in spec['quarantine']:continue
            r=fam[k];j=i%len(args['order']);order=args['order'][j:]+args['order'][:j]
            def run(order,dst):
                results={}
                for arm in order:
                    path=OUT/dst/(k+'-'+arm+'.gz')
                    if path.is_file():
                        results[arm]=get(path);continue
                    guard()
                    try:v=one(r,arm)
                    except (AssertionError,RuntimeError,BrokenPipeError,ValueError,IndexError,KeyError,TypeError,OverflowError)as e:
                        v=dict(key=k,arm=arm,ok=False,error=repr(e),trace=traceback.format_exc()[-1280:])
                    save(path,v)
                    results[arm]=v
                    print(k,arm,v.get('won'),v.get('paid'),round(v.get('whole',0)/1e6),v.get('error','')[:85],flush=True)
                    assert pr.p.poll()is None and all(h.poll()is None and u.p.poll()is None for h,u in engines.values())
                return results
            got=run(order,'south')
            if got['P']['ok']:
                t=got['P']['whole']
                if t<20e6 or any(z.get('ok')and (z['whole']>=15*t or z['whole']>100e6 and z['whole']-z['cpu']>max(80e6,.4*z['whole']))for z in got.values()):
                    run(order[::-1],'south/repeat')
def report():
    lock();north2.DST='south';north2.NAT=AREA
    def newtable(k,v):table(k.replace('NORTH','SOUTH'),v)
    def compare(results,refs,title):describe(results,['P','Leaf','Tree','Rotate'],'SOUTH')
    north2.table=newtable;north2.describe=compare
    north2.report()
if __name__=='__main__':globals()[sys.argv[1]]()
