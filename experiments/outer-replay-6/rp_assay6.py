"""A separately bound query, proof process, settlement checks and immutable FULL payload."""
from domain6 import *
from rp_source6 import *
from rp_build6 import STAGE
from rp_single5 import (p,ARM,Lab2,FIX,verify_finish,DEFAULT,cross,CROSS,result_check,
                        runtime20,perf_counter,tail,measure)
from native22 import Proof
from multiprocessing.util import Finalize
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
import traceback

READY=DES/'ready.json'
BANK={}

def worker(kind):
    if kind not in BANK:
        if kind=='inspect':
            obj=Proof(open_pin(read(JOB/STAGE/'backend.json')['proof3']),False)
        else:
            obj=Lab2(JOB/'workers'/f'{kind}-{os.getpid()}-{time.time_ns()}',FIX,
                kind=='stage2',kind)
        BANK[kind]=obj
        from multiprocessing import current_process
        if current_process().name=='MainProcess':
            # Close native stderr handles before TemporaryDirectory's atexit pass.
            import atexit
            atexit.register(obj.close)
        else:
            Finalize(None,obj.close,exitpriority=5)
    return BANK[kind]

def preview(seed,q):
    out,=worker('inspect').check([p.full(seed,task='C',open=True,rp6_preflight=q,paired_audit=[])])
    return out['rp6']

def endpoint(u,picks):
    assert len(picks)<=len(u['menus'])
    base=u['start']
    deck=list(base['deck'])
    ids=list(base['instances'])
    for j,i in enumerate(picks):
        assert 0<=i<=u['menus'][j]['skip']
        c=u['menus'][j]['options'][i]
        if c['stored'] is not None:
            deck.append(c['stored'])
            ids.append(c['uid'])
    return dict(base,deck=deck,instances=ids)

def same(actual,expected):
    for k,v in actual.items():
        assert expected[k]==v,(k,str(v)[:90],str(expected[k])[:90])

def binding(u,picks,root,q):
    cross(root,q)
    info=root['rp6']
    assert info['domain']==q['rp6']['domain']==NATIVE and len(info['audit'])==len(picks)
    same(info['base'],u['start'])
    same(root['source'],endpoint(u,picks))
    size=len(u['start']['deck'])
    for j,(a,i) in enumerate(zip(info['audit'],picks,strict=True)):
        skip=i==u['menus'][j]['skip']
        assert (a['step'],a['pick'],a['slot'])==(u['menus'][j]['step'],i,None if skip else size)
        size+=int(not skip)

def accept(u):
    seed=u['seed']
    picks=[3]*len(u['menus'])
    q,_=query(u,picks,BOSSES[0],0,'check',True)
    root=preview(seed,q)
    if 'rejected' in root:
        return root
    for m,row in zip(u['menus'],root['rp6']['audit'],strict=True):
        opts=row['checks']
        assert len(opts)==m['skip']+1 and all(x['adjacent'] for x in opts)
        for i,c in enumerate(opts[:-1]):
            d=c['display']
            assert m['offers'][i]==[d['kind'],bool(d['level'])] and m['ench'][i]==d['enchantments']
            assert c['stored']['level']>=d['level'] and c['stored']['kind']==d['kind']
        assert opts[-1]['display'] is opts[-1]['stored'] is None
        m['options']=opts
    binding(u,picks,root,q)
    actual=[m['history'] for m in u['menus']]
    q,_=query(u,actual,BOSSES[1],1,'check')
    again=preview(seed,q)
    if 'rejected' in again:
        return again
    binding(u,actual,again,q)
    return dict(problem=u,skip=root,historical=again)

def register(seed):
    dest=DES/f'checked/{seed}.json.gz'
    if dest.exists():
        return pin(dest)
    r=read(DES/f'pool/{seed}.json.gz')
    u=r['problem']
    obj=dict(rejected='no-window') if not u else accept(u)
    print(seed,obj.get('rejected','ok'),flush=True)
    return put5(dest,dict(seed=seed,role=r['role'],**obj))

def checked(seed):
    return read(DES/f'checked/{seed}.json.gz')['problem']

def register_all():
    roles=read(SPLIT)['roles']
    seeds=sum(roles.values(),[])
    with ProcessPoolExecutor(4) as pool:
        records=list(pool.map(register,seeds))
    eligible={}
    for role,group in roles.items():
        eligible[role]=[s for s in group if 'problem' in read(DES/f'checked/{s}.json.gz')]
    print(eligible)
    put5(READY,dict(eligible=eligible,records=records,split=pin(SPLIT),backend=pin(JOB/STAGE/'backend.json')))

def fight(u,picks,enemy,k,tag):
    check()
    lab=worker(STAGE)
    start=perf_counter()
    c0=lab.cpu()
    seed=u['seed']
    q,actor=query(u,picks,enemy,k,tag)
    source=endpoint(u,picks)
    job=p.full(actor,infer=True,extended=True,outer_query=q,act2_chance=True)
    exchange=lab.begin_exchange(job,ARM)
    req,score,extra,clocks=next(exchange)
    assert req['rp2_guard']
    result=lab.bridge.run(dict(req,seed=seed),score,extra,clocks)
    try:
        exchange.send(result)
    except StopIteration as done:
        world,data=done.value
    else:
        raise AssertionError('additional exchange')
    c1=lab.cpu()
    assert lab.who==FIX and lab.glory_proof and runtime20.crosscheck_query is CROSS
    lab.check=lab.glory_proof
    runtime20.crosscheck_query=cross
    try:
        proof=runtime20.Lab.prove_battle(lab,seed,q,ARM,world,data)
    finally:
        runtime20.crosscheck_query=CROSS
        lab.check=lab.outer_proof
    assert proof['verified'],(seed,k,enemy,proof['status'])
    offers=world['tp8_offers']
    z,counts=result_check(proof,offers,actor,source)
    root=proof['entry']
    binding(u,picks,root,q)
    fix=verify_finish(world)
    f=proof['fight']
    if not f['win']:
        assert world['rr_dead']==proof['actual_proof']['ov_enemies']
    assert world['rr_entries']==[[0,enemy,3,root['rp5']['roster']]]
    final=proof['after']
    assert final['hp']==f['hp'] or not f['win']
    out=dict(domain=NATIVE,seed=seed,actor=actor,key=str(q['key']),enemy=enemy,k=k,tag=tag,
        before=sig(source),picks=picks,win=int(f['win']),hp=f['entry'],end=f['hp'],paid=f['hp'] if f['win'] else 0,
        max_hp=source['max'],tail=tail(final),actions=len(proof['actions']),trace=sig(proof['actions']),
        profile=counts,fix=fix,wall=perf_counter()-start,play_cpu=c1-c0,proof_cpu=lab.cpu()-c1)
    out.update(z)
    return dict(label=out,proof=proof,offers=offers)

def pilot():
    gate(250000000)
    h=JOB/'pilot'
    seed=CASE
    u=checked(seed)
    assert not (h/'passed.json').exists()
    checked_rows=[]
    for enemy in BOSSES:
        d=recover(u['ref'])
        old=measure(worker('stage5a'),d,enemy,0,'rp6-unchanged')
        new=measure(worker(STAGE),d,enemy,0,'rp6-unchanged')
        for key in ('entry','actions','after','fight'):
            assert old['proof'][key]==new['proof'][key],key
        checked_rows.append(put5(h/(enemy+'.json.gz'),dict(old=old,new=new)))
        print('identical',enemy,flush=True)
    picks=[0,0,3,0]
    root,actor=query(u,picks,BOSSES[0],0,'aba')
    bad=[]
    for change in ('index','order','domain','resource'):
        q=deepcopy(root)
        v=q['rp6']['items']
        if change=='index':
            v[0]['pick']=4
        if change=='order':
            v[0],v[1]=v[1],v[0]
        if change=='domain':
            q['rp6']['domain']='H'
        if change=='resource':
            q['hp']='actual'
        bad.append(preview(seed,q)['rejected'])
    assert len(set(bad))>=3
    a=fight(u,picks,BOSSES[0],0,'aba')
    b=fight(u,[3,0,2,1],BOSSES[0],0,'aba')
    c=fight(u,picks,BOSSES[0],0,'aba')
    for key in ('entry','actions','after','fight'):
        assert a['proof'][key]==c['proof'][key]
    assert a['label']['before']!=b['label']['before'] and a['label']['key']==b['label']['key']
    assert a['proof']['entry']['source']['deck'][-1]['level']==1
    assert a['proof']['entry']['source']['deck'][-1]['kind']==a['proof']['entry']['source']['deck'][-3]['kind']
    for i,x in enumerate([a,b,c]+[fight(u,picks,e,0,'aba') for e in BOSSES[1:]]):
        checked_rows.append(put5(h/f'aba-{i}.json.gz',x))
        print('timing',x['label']['play_cpu'],x['label']['proof_cpu'],x['label']['z'],flush=True)
    dyn=read(TWO/'results/paired/turning.json.gz')
    assert sha(TWO/'results/paired/turning.json.gz')==read(TWO/'results/manifest.json')['paired/turning.json.gz']
    variants={}
    for key,item in dyn['branches'].items():
        d=recover(item['ref'])
        w=d['world']
        from rp_chain import point
        row=point(w)
        vis=public(row['ov_pre'],w['rows'],row['step'])
        assert vis['tinker_history'][-1]==key
        hit=measure(worker(STAGE),d,BOSSES[0],0,'rp6-dynamic')
        assert hit['proof']['entry']['source']['deck']==row['ov_pre']['deck']
        variants[key]=put5(h/f'dynamic-{key}.json.gz',hit)
    assert len(variants)==4
    print(put5(h/'passed.json',dict(exact=checked_rows,variants=variants,rejected=bad,ready=pin(READY))))

if __name__=='__main__':
    {'check':register_all,'pilot':pilot}[sys.argv[1]]()
