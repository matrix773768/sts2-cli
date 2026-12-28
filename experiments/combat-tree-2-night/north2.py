"""Forward native comparison on the next 16 disjoint, registered ordinary-play donors."""
from ferryhard import *
from nativecost import extract,describe
from registry import tags,ROOMS
from dataclasses import asdict
import traceback
DST='north'
TAG='v35'
NAT=range(32,48)
def grid(room):
    assert room in ('Elite','Boss')
    h=3 if room=='Elite'else 8
    return {'Leaf':land(h,0,0),'Rotate':land(h,34000,6,3,9,16),
            'Tree':land(h,36000,6,3,9,10),'Long':land(h,108000,7,3,9,10)}
def plan():
    reg=get('registry.json')
    assert len(reg['plan'])==64 and all(reg['plan'][i]['lane']=='extra'for i in NAT)
    return dict(registry=pin(OUT/'registry.json'),donors=list(NAT),tag=TAG,engine=pin(executable(TAG)),driver=pin(OUT/TAG/'service.exe'),
           evidence=[pin(DOC/(k+'.csv'))for k in ['ACROSS-TRACES','SEASON','WINTER','SHELTER']],
           scripts={p:pin(HOME/(p+'.py'))for p in ['north2','human2','ferryhard','shelter','hardrun','dock2','landing','nativecost','acquire']},
           grid={room:{k:asdict(c)for k,c in grid(room).items()}for room in ('Elite','Boss')},
           order=['P',*grid('Elite')],warm=['0_2','14_8'],
           scope='First act natural elites and bosses from masters 32..47. Same prefix. No substitutions or future filters. Restricted combinations quarantined.',
           primary='Wins then both-alive paid HP, Tree vs P / Leaf / Rotate. Elite and Boss separate, by donor. Long exploratory. No r on new domains.',
           retries='Repeat complete trials once in reverse for <20 ms P, ratio >=15, or long scheduling stall. All include observation. Retain every failure. Max ratio over matched trials, also conservative cross comparison.',
           stop='128 native steps; work and memory caps as locked, reserve exit at night deadline. Unsupported or host failure unpaired and retained. Resume only batches with no publication.')
def lock():
    keep(DST+'/plan.json',plan())
    print(pin(OUT/DST/'plan.json'),flush=True)
def database():
    args=plan();lock()
    w=projector()
    fam=fresh(NAT);old=fresh()
    assert not set(r['donor']for r in old.values())&set(r['donor']for r in fam.values())
    assert not set(r['public']for r in old.values())&set(r['public']for r in fam.values())
    blocked=screen(fam)
    ids=list(fam)
    keep(DST+'/lock.json',dict(spec=pin(OUT/DST/'plan.json'),keys=ids,quarantine=blocked,arms=list(grid('Elite')),
      paths={str(i):pin(OUT/f'acquired/{i}.gz')for i in NAT},tapes={k:fam[k]['public']for k in ids},
      frame=[[k,v['donor'],v['prefix']['room'],v['prefix']['enc']]for k,v in fam.items()]))
    print(len(ids),Counter(v['prefix']['room']for v in fam.values()),blocked,flush=True)
    return fam
def trials():
    fam=database()
    spec=get(DST+'/lock.json');outline=get(DST+'/plan.json');old=fresh()
    with human()as info,closing(gates8.Probe('g3'))as probe,service(TAG)as h,observe(TAG)as u,closing(Life())as pr:
        p=Reference(*info)
        def one(r,a):
            if a=='P':
                out=p.battle(r)
                out.update(inspect(r,out,probe))
            else:
                out=live(h,pr,u,TAG,r,a,grid(r['prefix']['room'])[a])
            return out
        def valid():
            return all(z.poll()is None for z in (pr.p,h,u.p))
        for k in outline['warm']:
            for a in outline['order']:
                v=one(old[k],a)
                assert v['ok'],v.get('error')
        for i,k in enumerate(spec['keys']):
            if k in spec['quarantine']:continue
            r=fam[k]
            j=i%len(outline['order'])
            names=outline['order'][j:]+outline['order'][:j]
            def trial(order,folder):
                scores={}
                for a in order:
                    f=f'{folder}/{k}-{a}.gz'
                    if (OUT/f).exists():scores[a]=get(f);continue
                    guard()
                    try:v=one(r,a)
                    except (AssertionError,RuntimeError,KeyError,ValueError,IndexError,BrokenPipeError,TypeError)as e:
                        v=dict(ok=False,arm=a,key=k,error=repr(e),trace=traceback.format_exc()[-1600:])
                    save(f,v)
                    scores[a]=v
                    print(folder,k,a,v.get('won'),v.get('paid'),round(v.get('whole',0)/1e6),v.get('error','')[:98],flush=True)
                    assert valid()
                return scores
            results=trial(names,DST)
            if all(q['ok']for q in results.values()):
                t=results['P']['whole']
                if t<20e6 or any(v['whole']>=15*t or v['whole']>100e6 and v['whole']-v['cpu']>max(80e6,.4*v['whole'])for v in results.values()):
                    trial(names[::-1],DST+'/repeat')
def report():
    w=projector();cohort=fresh(NAT)
    spec=get(DST+'/lock.json');order=get(DST+'/plan.json')['order']
    dataset=[];data=[]
    for i,k in enumerate(spec['keys']):
        r=cohort[k];j=i%len(order);arms=order[j:]+order[:j]
        h=dict(key=k,room=r['prefix']['room'],donor=r['donor'],enemy=r['prefix']['enc'],order=' '.join(arms))
        quarantined=k in spec['quarantine']
        if not quarantined:
            original={a:get(f'{DST}/{k}-{a}.gz')for a in arms}
            repeat={a:get(f'{DST}/repeat/{k}-{a}.gz')for a in arms}if (OUT/f'{DST}/repeat/{k}-P.gz').exists()else None
            dataset.extend(extract(h,original,repeat,'natural'))
        for a in spec['arms']:
            t={}if quarantined else original[a]
            e=w.math5.FOES[w.math5.ids(r['frame']['board'])]
            flags=tags(e,r['frame'],t)if t.get('ok')else set()
            row=dict(h,arm=a,id=e,quarantine=int(quarantined),encoded=int('initial'in t),bound=int(t.get('bound',False)),
                first=int(bool(t.get('calls'))),ok=int(t.get('ok',False)),win=int(t.get('won',False)),trigger=int(ROOMS[e][-1]in flags),
                witnessed=' '.join(sorted(flags)),error='quarantined'if quarantined else t.get('error','')[:160],
                commands=len(t.get('steps',[])),quotes=len(t.get('calls',[])),online=t.get('online_filter',0),auto_filter=len(t.get('holds',[])),
                wall_ms=t.get('whole',0)/1e6,menu_ms=sum(y['wall']for y in t.get('calls',[]))/1e6)
            data.append(row)
    overview=[]
    for e in ROOMS:
        for a in spec['arms']:
            z=[x for x in data if x['id']==e and x['arm']==a]
            overview.append(dict(id=e,arm=a,entered=len(z),**{k:sum(q[k]for q in z)for k in ('quarantine','encoded','bound','first','ok','trigger','win')},
                                  death=sum(x['ok']-x['win']for x in z)))
    table('NORTH-ROOMS.csv',overview);table('NORTH-ENTRY.csv',data)
    describe(dataset,['P','Leaf','Tree'],'NORTH')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
