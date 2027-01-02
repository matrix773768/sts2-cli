"""Cold release audit, independent of Plan. Run through watch2, then open the sealed release read-only."""
from contract2 import *
import check2,library2
from sources2 import Inputs,catalog
import math,statistics,random

def origins():
    import pedigree2
    approved,pins=pedigree2.domains()
    assert digest(W/'eligible.gz')==read(W/'intake.json')['eligible']
    assert read(W/'eligible.gz')['pins']==pins
    from extra2 import donors
    train,known=donors()
    assert train.items()<=approved.items() and sig(train)==read(W/'extend.json')['universe']
    if (W/'history-permit.json').exists():
        import history2
        group,contract=history2.universe()
        assert contract==read(W/'history-contract.json')['eligibility']
        assert not train.keys()&group.keys()
        train.update({k:v[0]for k,v in group.items()})
        assert len(set(train.values()))==len(train)
        pins=dict(pins,history=contract)
    return train,pins
def permitted():
    return ['ready','act1']+[k for k in ('history','ordinary')if (W/(k+'-permit.json')).exists()]

def bindings(v,t,train,plan):
    """Derive entry identities from the physical prefix's lineage, never from row counts."""
    a=v['parent'];seed=t['seed']
    assert v['ancestor']==train[seed]==t['donor']
    assert v['entry']==sig([seed,len(t['prefix'])])==t['occurrence']
    assert t['start']==len(t['prefix']) and v['battle']==sig([plan,t['occurrence']])
    assert [v['cell'],v['source'],v['floor'],v['enc']]==[t['cell'],t['src'],t['floor'],t['enc']]
    assert v['initial']==t['public'] and v['initial_before']==t['before']
    assert v['states'][0][0]['hp']==t['entry']
    assert a=={k:t[k]for k in a} and a['master']==catalog()[t['shard']]['sha256']
    if t.get('menu'):assert sig(v['states'][0][2])==t['menu']

def recount(v):
    # Step-by-step, independent of write counters in online accounting.
    c=Counter(battles=1,won=int(v['result']=='win'),death=int(v['result']=='death'),
        zero=int(not v['cuts']),chains=int(bool(v['cuts'])),C=len(v['cuts']),actions=len(v['states']),
        pending_menus=sum(q[0]['choice']is not None for q in v['states']),
        loss=sum(max(0,x-y)for x,y in v['writes']),heal=sum(max(0,y-x)for x,y in v['writes']),
        drink=sum(s.startswith('DrinkPotion')for _,s,_ in v['actions']))
    due=0;later=v['hp_T'];z=v['cuts'];last=len(v['states'])
    for i in range(len(z)-1,-1,-1):
        q=z[i];b=q['state'];step=q['step']
        h=library2.label(v,i)
        due+=h['delta']
        assert due==h['y']==b['hp']-v['hp_T'] and h['hp_next']==later
        assert h['delta']==b['hp']-later and (h['next']=='T')==(i+1==len(z))
        later=b['hp']
        assert 0<=step<=last and q['event']==step+i+1
        prev=z[i-1]['state']if i and step==z[i-1]['step']else v['states'][step][0]
        is_extra=b['round']==prev['round'] and b['turn']>prev['turn']
        assert is_extra==q['extra']
        c['extra_turn']+=int(is_extra)
        c['offset_only']+=int(q['round_offset'] and not is_extra)
        accessible=step<last and step+1<len(v['states'])
        if accessible:
            start=v['states'][step+1]
            accessible=bool(start[2]) and start[0]['turn']==b['turn']
        assert (q['d'] is not None)==accessible
        if accessible:
            assert q['d']==step+1 and start[0]['hand']==library2.d_info(v,i)['hand']
            c['D']+=1
        else:c['no_D']+=1
        c['D_'+q['kind']]+=1
        c['negative']+=int(h['y']<0)
        c['multi']+=int(last==step)
        c['td_internal']+=int(i+1<len(z))
        c['td_terminal']+=int(i+1==len(z))
        c['missing_slots']+=int(q['slot']is None)
        last=step
    assert c['loss']-c['heal']==v['states'][0][0]['hp']-v['hp_T']
    assert c['td_internal']+c['td_terminal']==c['C'] and c['chains']==c['td_terminal']
    return c

def public_keys(v):
    # Incrementally hash the exact public history. Zero reference to future, identity or outcomes.
    h=hashlib.sha256()
    def add(z):
        data=raw(z);h.update(len(data).to_bytes(8,'little'));h.update(data)
    add(v['initial'])
    cursor=0
    for i,c in enumerate(v['cuts']):
        while cursor<=c['step']:
            b,slots,*_=v['states'][cursor]
            add([cursor,b,slots,v['actions'][cursor][1]])
            cursor+=1
        add([c['step'],c['state'],c['slot']])
        yield bytes.fromhex(library2.obs(v,i)),h.digest()

def read_part(name,db,train,inputs,locator,seen,counters,sets):
    path=W/'shards'/name
    receipt=read(path/'receipt.gz');ref=receipt['results'];evidence=Counter();links=[]
    assert name.startswith('s')
    tag,num=name[1:].rsplit('_',1);run=W/'runs'/tag
    opening=read(run/'open.json');source=opening['spec']['source']
    assert opening['plan']==db.plan and opening['spec']['publish']==1
    cost=read(run/(num+'.json'))
    assert cost['published']==name
    positions=[p for p,t in receipt['assigned']]
    assert len(positions)==len(set(positions))
    assigned=run/('assign-'+num+'.gz')
    if assigned.exists():assert read(assigned)['indices']==receipt['assigned']
    assert source in inputs
    family=inputs[source]
    entries={}
    for p in positions:
        t=family[p]
        ident=(source,p)
        assert t['occurrence'] not in entries
        entries[t['occurrence']]=t
        g=t['src']+'/'+t['cell']
        counters[g]['assigned']+=1
        sets[g]['assigned_unique'].add(ident)
        sets[g]['assigned_ancestors'].add(t['donor'])
        if ident in seen:counters[g]['reassigned']+=1
        seen.add(ident)
    for d in receipt['failed']:
        t=family[d['pos']]
        assert t['id']==d['id'] and t['occurrence']in entries
        counters[t['src']+'/'+t['cell']]['attempt_errors']+=1
    for action in receipt['cost'][1:]:
        # Tries without a successful bridge are included in attempts in the parent ledger.
        assert 0<=len(action['workers'])<=action['attempts']
    assert sum(z['attempts'] for z in receipt['cost'])==cost['attempts']
    assert cost['attempts']==cost['verified']+len(receipt['failed'])
    at=0
    hand_path=W/'hands'/(name+'.gz')
    hand=read(hand_path)if hand_path.exists()else None
    arrival=Counter()
    if hand:
        assert hand['seal']==digest(path/'seal.json')
        assert hand['observer']==digest(W/'hand-build/lock.json')
    for row,_,_,_ in library2.index(path,db.plan,True):
        k=row[0];v=db.battle(k);t=entries.pop(v['entry']);at+=1
        bindings(v,t,train,db.plan)
        if hand:
            stamp_hash,lines,trace=hand['results'][k]
            assert stamp_hash==v['proof'] and len(trace)==64
            for i,(q,line)in enumerate(zip(v['cuts'],lines,strict=True)):
                if q['d']is None:assert line is None;continue
                n,flags=line
                assert len(flags)==len(v['states'][q['d']][0]['hand'])
                assert n>=sum(bool(f&2) for f in flags)
                arrival['hands']+=1;arrival['draw_events']+=n
                for f in flags:
                    assert 0<=f<=7 and f&5!=5
                    arrival[library2.provenance(f)]+=1
        locator[v['entry']]=(source,t['id'])
        evidence.update(check2.inspect(v))
        links.append([t['id'],k,v['proof']])
        g=v['source']+'/'+v['cell']
        recounted=recount(v)
        for key in (g,'total'):
            counters[key].update(recounted)
            state=sets[key];state['ancestors'].add(v['ancestor']);state['encounters'].add(v['enc'])
            if v['cuts']:state['useful'].add(v['ancestor'])
        for board,hist in public_keys(v):
            sets[g]['board'].add(board);sets[g]['history'].add(hist)
        yield check2.auditrow(v)
    for key,t in entries.items():
        assert any(d['id']==t['id']for d in receipt['failed'])
        g=t['src']+'/'+t['cell']
        counters[g]['initial_isolation']+=1
        sets[g]['failed_keys'].add(key)
    if hand:
        assert at==len(hand['results']) and dict(arrival)==hand['counts']
        counters['total'].update({'provenance_'+k:v for k,v in arrival.items()})
        counters['total']['hand_fights']+=at
    assert dict(evidence)==ref['counts'] and sig(links)==ref['links']
    assert at==cost['verified'] and evidence['C']==cost['train_c'] and evidence['zero']==at-cost['with_c']
    assert len(entries)==cost['failed'] and physical(path)['allocated']==cost['persistent_B']


def audit_setup(expected):
    global verified,seeds
    verified={name:Inputs(name+'.json')for name in permitted()}
    p=W/'reviews'/(expected+'.gz')
    seeds={int(k):v for k,v in read(p).items()}
    assert sig(seeds)==expected

def chunk(names):
    subset=library2.Dataset(only=[W/'shards'/name for name in names])
    loc={};seen=set();counters=defaultdict(Counter);sets=defaultdict(lambda:defaultdict(set))
    rows=[]
    for name in names:
        rows.extend(read_part(name,subset,seeds,verified,loc,seen,counters,sets))
    return raw(rows),dict(counters),{k:dict(v)for k,v in sets.items()},loc

def partition(db,chronology,train):
    counters=defaultdict(Counter);sets=defaultdict(lambda:defaultdict(set))
    locator={};seen=set()
    def generate():
        from concurrent.futures import ProcessPoolExecutor
        if len(chronology)<25:
            inputs={name:Inputs(name+'.json')for name in permitted()}
            for name in chronology:
                yield from read_part(name,db,train,inputs,locator,seen,counters,sets)
            return
        groups=[chronology[i:i+6] for i in range(0,len(chronology),6)]
        tag=sig(train)
        freeze(W/'reviews'/(tag+'.gz'),train)
        with ProcessPoolExecutor(7,initializer=audit_setup,initargs=(tag,))as pool:
            for i in range(0,len(groups),21):
                guard(64_000_000,360)
                print('audited',i*6,counters['total']['battles'],counters['total']['C'],round(left()),flush=True)
                for data,counts,parts,local in pool.map(chunk,groups[i:i+21]):
                    assert not local.keys()&locator.keys()
                    locator.update(local)
                    for g,stats in counts.items():counters[g].update(stats)
                    for g,states in parts.items():
                        for k,bits in states.items():
                            if k=='assigned_unique':
                                counters[g]['reassigned']+=len(seen&bits)
                                seen.update(bits)
                            sets[g][k].update(bits)
                    yield from orjson.loads(data)
    result=check2.external().audit(generate(),db.plan)
    total=counters['total']
    assert len(locator)==total['battles']==result['train_battles']==len(db.bykey)
    assert result['train_ancestors_with_C']==len(sets['total']['useful'])==len(db.pool)
    assert total['C']==db.n==result['train_C'] and total['D']==result['train_D']
    assert total['zero']==result['train_zero_C']
    missing={}
    for g,val in sets.items():
        for k,v in val.items():
            if k!='failed_keys':counters[g]['distinct_'+k]=len(v)
        if g=='total':continue
        for k in val['failed_keys']:
            if k not in locator:missing[k]=g
        counters[g]['unresolved']=sum(k not in locator for k in val['failed_keys'])
        assert len(val['assigned_unique'])==counters[g]['battles']+counters[g]['unresolved']
        for k in ('assigned','distinct_assigned_unique','unresolved','attempt_errors','reassigned','initial_isolation'):
            total[k]+=counters[g][k]
    for key in ('board','history'):
        total['distinct_'+key]=len(set().union(*(val[key]for g,val in sets.items()if g!='total')))
    assert total['distinct_assigned_unique']==len(seen)==total['battles']+len(missing)
    return dict(groups=counters,external=result,unresolved=missing)

def read_speed(db):
    first=private_bytes();queries=[];times=[]
    for mode in ('public','label','both'):
        ids=db.draw(768,731)
        assert ids==db.draw(len(ids),731)
        if len(db.pool)>=len(ids):assert len({db.bykey[k][1][0][2]for k,i in ids})==len(ids)
        example=None;at=time.perf_counter()
        for j,x in enumerate(db.batch(ids,mode)):
            if not j:example=x
        dt=time.perf_counter()-at
        assert j+1==len(ids)
        times.append([mode,len(ids),dt,len(ids)/dt,private_bytes()])
        queries.append(example)
    assert queries[:2]==list(queries[-1])
    forbidden=set('label hp_T hp_next termination next y delta proof witnesses step_after result seed world id prefix d D drink heal loss'.split())
    def inspect(v):
        if isinstance(v,dict):
            assert forbidden.isdisjoint(v),set(v)&forbidden
            for e in v.values():inspect(e)
        elif type(v)in (list,tuple):
            for e in v:inspect(e)
    strata=sorted({tuple(q[0][3:5])for _,q in db.bykey.values()if q[0][5]})
    cover=set()
    for cell,src in strata:
        ids=db.draw(23,88,cell,src)
        assert ids==db.draw(23,88,cell,src)
        for (k,i),(x,y)in zip(ids,db.batch(ids,'both'),strict=True):
            v=db.battle(k);assert (v['cell'],v['source'])==(cell,src)
            chain=db.chain(k)
            assert x==chain[i]['public']and y==chain[i]['label']
            assert y['y']==sum(q['label']['delta']for q in chain[i:])
            inspect(x);cover.add(db.bykey[k][0].name)
    if len(db.batches)>=10:assert len(cover)>=2
    return dict(bench=times,baseline=first,coverage=len(cover),queries=sig(queries),strata=strata)

def inputs_intact():
    intake=read(W/'intake.json');plan=read(W/'plan.json');cfg=plan['contract']
    assert sig(cfg)==plan['plan']==read(W/'permit.json')['plan']
    assert cfg['verification']['source']==digest(W/'intake.json')
    assert plan['original']==digest(W/'reference/normal.gz') and plan['rev']==digest(W/'reference/rev.gz')
    assert cfg['driver']==digest(H/'build/f8/f5.exe')
    assert read(W/'act1-permit.json')['source']==digest(W/'act1.json')
    assert read(W/'act1.json')['contract']==digest(W/'extend.json')
    for table in [intake['sha'],cfg['model'],cfg['code']]:
        for k,h in table.items():assert digest(ROOT/k)==h,k
    for name in permitted():
        spec=read(W/(name+'.json'))
        if name!='ready':assert read(W/(name+'-permit.json'))['source']==digest(W/(name+'.json'))
        if name=='ordinary':assert spec['contract']==digest(W/'ordinary-roster.gz')
        if name=='history':assert spec['contract']==digest(W/'history-contract.json')
        for a in spec['files']:assert digest(W/spec.get('base','source')/a['path'])==a['sha']
    return dict(digests=len(intake['sha']),models=len(cfg['model']),modules=len(cfg['code']))
def review(take=0):
    start=elapsed();guard(100_000_000,420)
    before=sys.path.copy()
    try:cohort,exclusions=origins()
    finally:
        os.chdir(E);sys.path[:]=[str(E)]+before
    check=inputs_intact();begin=elapsed()
    folders=sorted((W/'shards').glob('s*'))
    if take:
        folders=[folders[i]for i in sorted(random.Random(72).sample(range(len(folders)),min(take,len(folders))))]
    db=library2.Dataset(verify=False,only=folders);loaded=elapsed()
    print('index',len(folders),len(db.bykey),db.n,round(loaded-begin,3),private_bytes(),flush=True)
    speed=read_speed(db);next_time=elapsed()
    sums=partition(db,[p.name for p in folders],cohort)
    end=elapsed()
    print('checked',len(db.bykey),sums['groups']['total'],round(end-start,2),stamp(),flush=True)
    seal={p.name:[digest(p/'closed.json'),digest(p/'seal.json')]for p in folders}
    cards={p.name:digest(W/'hands'/(p.name+'.gz')) for p in folders if (W/'hands'/(p.name+'.gz')).exists()}
    return dict(sample=take,protection=exclusions,checked=check,verified=sums,read=speed,parts=seal,hands=cards,
        plan=db.plan,input_s=begin-start,index_s=loaded-begin,read_s=next_time-loaded,full_s=end-next_time,
        wall=end-start,stamp=stamp(),cpu=cpu(),hash=digest(E/'seal2.py'))
def run(mode='sample',*args):
    if mode in ('sample','review'):
        q=review(int(args[0]if args else 10)if mode=='sample'else 0)
        publish(W/'reviews'/f'{time.time_ns()}.gz',q)
    elif mode=='final':close()
    else:raise ValueError(mode)


def recent(folder,pattern):
    return max((W/folder).glob(pattern),key=lambda p:p.stat().st_mtime_ns)

def conclusion(db,q,inventory):
    ledger=inventory['completed'];t=q['verified']['groups']['total']
    assert [len(db.bykey),db.n,len(db.pool)]==[t['battles'],t['C'],t['distinct_useful']]
    assert [ledger[k]for k in ('verified','with_c','train_c','new_ancestors')]==[t['battles'],t['chains'],t['C'],len(db.pool)]
    assert t['zero']+t['chains']==t['battles']
    assert t['chains']==t['td_terminal'] and t['td_internal']+t['td_terminal']==t['C']
    assert t['assigned']==t['distinct_assigned_unique']+t['reassigned']
    assert len(q['verified']['unresolved'])==t['unresolved']==t['distinct_assigned_unique']-t['battles']
    assert ledger['attempts']==t['battles']+t['attempt_errors']
    assert t['C']==t['D']+t['no_D']
    if t['hand_fights']==t['battles']:assert t['provenance_hands']==t['D']
    present=set()
    for p in db.batches:
        assert q['parts'][p.name]==[digest(p/'closed.json'),digest(p/'seal.json')]
        if p.name in q['hands']:
            assert q['hands'][p.name]==digest(W/'hands'/(p.name+'.gz'))
            present.add(p.name)
    assert present==q['hands'].keys()
    assert set(q['parts'])=={p.name for p in db.batches}
    return t

def close():
    guard(48_000_000,140)
    audit=recent('reviews','[0-9]'*19+'.gz')
    ledger=recent('accounts','*.gz')
    replay=recent('replay','*.json')
    ref=read(audit)
    assert ref['hash']==digest(E/'seal2.py') and not ref['sample']
    db=library2.Dataset()
    assert ref['plan']==db.plan and read(replay)['count']==len(db.bykey)
    meta=read(ledger)
    t=conclusion(db,ref,meta)
    assert not list((W/'stage').glob('*'))
    gates=['plan.json','permit.json','intake.json','eligible.gz','binary64.json','start.json',
           'hand-build/lock.json','entry-build/lock.json','roster.gz','extend.json']
    for name in permitted():
        gates.append(name+'.json')
        if name!='ready':gates.append(name+'-permit.json')
    gates.extend(str(p.relative_to(W))for p in (replay,audit,ledger))
    for name in ('history-contract.json','ordinary-roster.gz'):
        if (W/name).exists():gates.append(name)
    jobs={p.name:digest(p)for p in (W/'meter').glob('*.jsonl')if b'"drained":true'in p.read_bytes()[-1800:]}
    refs={name:digest(W/name)for name in gates}
    proof_files={}
    for folder in ('reference','transport','incidents','fixtures','validation','errors','hand-runs','dry','runs','speed'):
        for p in (W/folder).rglob('*'):
            if p.is_file():proof_files[p.relative_to(W).as_posix()]=digest(p)
    dist=dict(version=1,parts=[[name,v[0]]for name,v in sorted(ref['parts'].items())],
        sealed={name:v[1]for name,v in ref['parts'].items()},hands=ref['hands'],plan=db.plan,
        size=[len(db.bykey),db.n,len(db.pool)],control_files=refs,initial=START['head'],audit=audit.name,account=ledger.name,
        jobs=jobs,evidence=proof_files,code={p.name:digest(p)for p in E.iterdir()if p.suffix in ('.py','.rs')},
        family='training only',schema='v1 round offset decoded to exact extra turn. D provenance available only offline. T contributes zero remaining cost.')
    freeze(W/'release.json',dist)
    guard(12_000_000,80)
    publish(W/'closed.json',dict(plan=db.plan,release=digest(W/'release.json'),size=dist['size'],finished=stamp(),old_compression=0))
    print('released',dist['size'],digest(W/'release.json'),stamp())

def post():
    """Read-only, independent process after seal. No imports of any historical controller."""
    start=elapsed()
    proof=read(W/'closed.json');manifest=read(W/'release.json')
    assert proof['release']==digest(W/'release.json')
    for name,h in manifest['code'].items():assert digest(E/name)==h
    for name,h in manifest['control_files'].items():assert digest(W/name)==h
    db=library2.Dataset(verify=True)
    assert [len(db.bykey),db.n,len(db.pool)]==proof['size']==manifest['size']
    entries=[]
    for i in (0,len(db.batches)//2,-1):
        folder=db.batches[i];ix=library2.index(folder,db.plan)
        key=next((r[0][0]for r in ix if r[0][5]),ix[0][0][0])
        v=db.battle(key);chain=db.chain(key)
        assert len(chain)==v['native_count']
        if chain:
            assert sum(x['label']['delta']for x in chain)==chain[0]['label']['y']
            assert chain[-1]['label']['next']=='T'
        entries.append([folder.name,key,len(v['actions']),len(chain),v['hp_T']])
    x=db.sample(16,73,fields='both')
    assert len(x)==16 and x==db.sample(16,73,fields='both')
    print('sealed reader',proof['size'],entries,round(elapsed()-start,3),stamp())

if __name__=='__main__':
    assert sys.argv[1:]==['post']
    post()
