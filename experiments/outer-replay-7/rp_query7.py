"""Only named acts and encounters. A query always starts from a native source prefix."""
from domain7 import *
from rp_build7 import STAGE,PROTOCOL
from rp_origins7 import PLAN,SOURCE,put5,Finalize,Counter,ProcessPoolExecutor,traceback
from rp_source6 import recover,public
from rp_single5 import (p,ARM,Lab2,FIX,verify_finish,CROSS,runtime20,perf_counter,belt,
                        validate_policy,accounted,progress,ENEMIES)
from native22 import Proof
from copy import deepcopy
import atexit,multiprocessing

DES=JOB/'design'
LIB=JOB/'library'
ENG=JOB/'engineering'
BANK={}
# Canonical order in the v0.113.0 encounter definitions.
REGIONS={
    'Overgrowth':'BYGONE_EFFIGY BYRDONIS PHROG_PARASITE VANTOM CEREMONIAL_BEAST THE_KIN',
    'Underdocks':'PHANTASMAL_GARDENERS SKULKING_COLONY TERROR_EEL LAGAVULIN_MATRIARCH SOUL_FYSH WATERFALL_GIANT',
    'Hive':'DECIMILLIPEDE ENTOMANCER INFESTED_PRISMS THE_INSATIABLE KNOWLEDGE_DEMON KAISER_CRAB',
    'Glory':'KNIGHTS MECHA_KNIGHT SOUL_NEXUS AEONGLASS QUEEN TEST_SUBJECT'}
ALL={r:[n+('_ELITE' if j<3 else '_BOSS') for j,n in enumerate(t.split())] for r,t in REGIONS.items()}
SINGLE=dict(zip('BYGONE_EFFIGY BYRDONIS PHROG_PARASITE VANTOM CEREMONIAL_BEAST THE_KIN SKULKING_COLONY TERROR_EEL LAGAVULIN_MATRIARCH SOUL_FYSH ENTOMANCER THE_INSATIABLE KNOWLEDGE_DEMON MECHA_KNIGHT SOUL_NEXUS'.split(),
                'BygoneEffigy Byrdonis PhrogParasite Vantom CeremonialBeast KinPriest SkulkingColony TerrorEel LagavulinMatriarch SoulFysh Entomancer TheInsatiable KnowledgeDemon MechaKnight SoulNexus'.split(),strict=True))

def region(state):
    return {1:state['region'],2:'Hive',3:'Glory'}[state['act']]

def worker(kind=STAGE):
    if kind not in BANK:
        if kind=='preview':
            lab=Proof(open_pin(read(JOB/STAGE/'backend.json')['proof3']),False)
        else:
            lab=Lab2(JOB/'workers'/f'{kind}-{os.getpid()}-{time.time_ns()}',FIX,False,kind)
        BANK[kind]=lab
        if multiprocessing.current_process().name=='MainProcess':
            atexit.register(lab.close)
        else:
            Finalize(None,lab.close,exitpriority=5)
    return BANK[kind]

def preview(seed,q):
    x,=worker('preview').check([p.full(seed,task='C',open=True,rp6_preflight=q,paired_audit=[])])
    return x['rp6']

def source(seed,role,ref,w,row,menus=(),origin='natural',lineage=None):
    s=row['ov_pre']
    assert s['ascension']==10 and s['hp']>0
    cut=row['step']
    return dict(seed=seed,role=role,origin=origin,lineage=lineage,ref=ref,start=s,act=s['act'],
        public=public(s,w['rows'],cut),region=region(s),step=cut,menus=list(menus),
        tape=w['tape'][:menus[-1]['step'] if menus else cut])

def menu_windows(w,act):
    fights={x['floor']:x for x in w['ov_fights'] if x['room'] in ('Elite','Normal','Weak')}
    valid=[]
    for r in w['rows']:
        st=r['ov_pre']
        if st['act']!=act or st['phase']!='CardReward' or st['floor'] not in fights:
            continue
        if r['mask'] is not None or len(r['menu'])!=4 or not r.get('ov') or r['ov']['kind']!='card':
            continue
        t=fights[st['floor']]
        if t['step']>=r['step'] or (valid and valid[-1][1]['floor']==st['floor']):
            continue
        if {'BingBong','BookOfFiveRings','LuckyFysh','PaelsWing'} & {a for a,*_ in st['relics']}:
            continue
        off=r['offers']
        if len(off['cards'])!=3 or off['bundles'] or len(r['ov']['candidates'])!=4:
            continue
        if r['menu']!=[f'PickCardReward {{ idx: Some({i}) }}' for i in range(3)]+['PickCardReward { idx: None }']:
            continue
        assert r['action']==w['tape'][r['step']]
        valid.append((r,dict(step=r['step'],floor=st['floor'],offers=off['cards'],ench=off['enchant'],
                             history=r['action'],act=act,skip=3)))
    return valid

def makeq(u,picks,e,hp,tag,k,adjacent=False,strip=True):
    assert e in ALL[u['region']]
    assert len(picks)==len(u['menus']) and all(type(i) is int and 0<=i<=3 for i in picks)
    s=u['seed']
    ident=['risk7',tag,s,e,k]
    key=int(sig(ident+['engine'])[:16],16)
    actor=int(sig(ident+['actor'])[:16],16)%2100000000+12345
    assert key!=actor and actor!=s and key!=s
    a=u['act']
    t=u['tape']
    begin=u['step']
    q=dict(rp7=PROTOCOL,act7=a,act2_standard=a>1,rp_glory=a==3,rp5_no_manual=strip,
           prefix=t[:begin],enc=e,hp=hp,key=key)
    if picks:
        assert strip
        items=[]
        for m,i in zip(u['menus'],picks,strict=True):
            items.append(dict(act=a,step=m['step'],gap=t[begin:m['step']],pick=i))
            begin=m['step']
        q['rp6']=dict(domain=PROTOCOL,adjacent=adjacent,items=items)
    return q,actor

def endpoint(u,picks):
    s=deepcopy(u['start'])
    for i,m in zip(picks,u['menus'],strict=True):
        o=m['options'][i]
        if i!=3:
            s['deck'].append(o['stored'])
            s['instances'].append(o['uid'])
    return s

def subset(x,y):
    for k,v in x.items():
        assert y.get(k)==v,(k,str(v)[:100],str(y.get(k))[:100])

def cross(root,q):
    s,a=root['source'],root['entered']
    e=q['enc']
    assert s['ascension']==10 and s['act']==q['act7'] and e in ALL[region(s)]
    assert root['room']==('Boss' if e.endswith('_BOSS') else 'Elite')
    assert q['rp7']==root['rp7']['protocol']==PROTOCOL
    assert root['rp7']['key']==q['key'] and root['rp7']['act']==s['act']
    assert root['rp7']['no_manual']==q['rp5_no_manual'] and root['rp7']['roster']
    if e in ENEMIES:
        assert root['rr_stage']==3
    expected=belt(s,q['rp5_no_manual'])
    assert belt(a,False)==expected
    planned=dict(s,potion_slots=[i for i,t in expected],potions=[t for i,t in expected])
    CROSS(dict(root,source=planned),q)
    assert root['initial']['board']['hp']>0

def bind(u,picks,root,q):
    cross(root,q)
    subset(root['source'],endpoint(u,picks))
    if not picks:
        assert 'rp6' not in root
        return
    info=root['rp6']
    assert info['domain']==q['rp6']['domain']==PROTOCOL
    subset(info['base'],u['start'])
    n=len(u['start']['deck'])
    for m,i,b in zip(u['menus'],picks,info['audit'],strict=True):
        assert (b['step'],b['pick'],b['slot'])==(m['step'],i,n if i<3 else None)
        n+=int(i<3)

def qualify(u):
    picks=[3]*len(u['menus'])
    q,_=makeq(u,picks,ALL[u['region']][1],'full','preflight',0,True)
    root=preview(u['seed'],q)
    if 'rejected' in root:
        return root['rejected']
    if picks:
        for m,j in zip(u['menus'],root['rp6']['audit'],strict=True):
            opts=j['checks']
            assert len(opts)==4 and all(o['adjacent'] for o in opts)
            for i,o in enumerate(opts[:3]):
                d=o['display']
                assert m['offers'][i]==[d['kind'],bool(d['level'])] and m['ench'][i]==d['enchantments']
                assert o['stored']['level']>=d['level'] and o['stored']['kind']==d['kind']
            assert opts[3]['stored'] is None
            m['options']=opts
    bind(u,picks,root,q)
    u['preflight']=sig(root)
    return None

def progress7(e,roster,terminal,win):
    if e in ENEMIES:
        p=progress(e,roster,terminal,win)
        return p['z'],p['stage']
    target=SINGLE.get(e.rsplit('_',1)[0])
    if target is None:
        return None,None
    def pool(xx):
        return [(h,m) for n,h,m in xx if n==target]
    if len(pool(roster))!=1:
        return None,None
    if win:
        return 1.,1
    y=pool(terminal)
    if len(y)!=1 or y[0][1]!=pool(roster)[0][1]:
        return None,None
    return min(.999999,max(0.,1-y[0][0]/y[0][1])),0

def audit(u,picks,q,actor,proof,offers):
    assert proof['verified'] and not proof['invalid'] and proof['query']==q and proof['seed']==u['seed']
    root=proof['entry']
    bind(u,picks,root,q)
    actual=proof['actual_proof']
    assert actual['outer_root']==root and actual['outer_after']==proof['after']
    f=proof['fight']
    assert f['entry']==actual['entry']==root['initial']['board']['hp']
    assert f['enc']==q['enc']==root['encounter']
    assert f['win']==actual['win'] and f['hp']==actual['hp']
    assert actual['actions']==[t[2] for t in f['actions']]
    counts=validate_policy(dict(act=u['act'],tier=root['room']),
        dict(proof=dict(proof,seed=actor),search_offers=offers),'o96')
    verified={}
    for k in 'bc':
        samples=[s for r in proof['conditional_'+k.upper()] for s in r['samples']]
        verified[k+'_submitted']=sum(not s.get('failure') for s in samples)
        verified[k+'_passed']=sum(bool(s['verified']) for s in samples)
    accounted(counts,dict(proof=dict(counts=verified),
        result={k+'_receipts':proof['conditional_'+k.upper()] for k in 'bc'}))
    z,stage=progress7(q['enc'],root['rp7']['roster'],actual.get('ov_enemies'),f['win'])
    end=proof['after']
    if f['win']:
        assert end['hp']==f['hp'] and f['hp']>0
    return dict(actor=actor,key=str(q['key']),start=root['entry_hp'],opened=f['entry'],end=f['hp'] if f['win'] else 0,
        net=root['entry_hp']-(f['hp'] if f['win'] else 0),won=int(f['win']),stage=stage,z=z,
        pots=end['potions'],tail=[v for v in end['native_counters'] if v[0]=='LizardTail'],
        trace=sig(proof['actions']),entry=sig(root),n=len(proof['actions']),counts=dict(counts))

def run(lab,u,q,actor,legacy=False):
    check()
    seed=u['seed']
    st=perf_counter()
    t0=lab.cpu()
    job=p.full(actor,infer=True,extended=True,outer_query=q,act2_chance=True)
    gen=lab.begin_exchange(job,ARM)
    req,score,extra,clocks=next(gen)
    assert req['rp2_guard'] and lab.who==FIX
    result=lab.bridge.run(dict(req,seed=seed),score,extra,clocks)
    try:
        gen.send(result)
    except StopIteration as done:
        w,data=done.value
    else:
        raise RuntimeError('multiple')
    t1=lab.cpu()
    assert runtime20.crosscheck_query is CROSS
    lab.check=lab.glory_proof
    runtime20.crosscheck_query=CROSS if legacy else cross
    try:
        proof=runtime20.Lab.prove_battle(lab,seed,q,ARM,w,data)
    finally:
        runtime20.crosscheck_query=CROSS
        lab.check=lab.outer_proof
    assert proof['verified'] and not proof['invalid'],proof['status']
    if not legacy and not proof['fight']['win']:
        assert w['rr_dead']==proof['actual_proof']['ov_enemies']
    return dict(proof=proof,offers=w['tp8_offers'],fix=verify_finish(w),
        play=t1-t0,verify=lab.cpu()-t1,wall=perf_counter()-st)

def fight(u,picks,e,hp,tag,k):
    q,a=makeq(u,picks,e,hp,tag,k)
    block=run(worker(),u,q,a)
    block['label']=audit(u,picks,q,a,block['proof'],block['offers'])
    return block
