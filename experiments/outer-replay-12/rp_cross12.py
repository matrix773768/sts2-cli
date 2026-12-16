"""Read-only audit, including deterministic sample regeneration and cold prediction verification."""
from domain12 import *
from rp_table12 import *
from rp_pool12 import allocate,identity,SOURCE,PLAN,DOSE,RULE
from rp_select12 import HELD,unit,candidates,roster,world_round,selections,unique,allocate_tiers,exact_quarter,rank,ALL,files,done
from rp_native12 import prime,KEYS
from rp_second12 import dest
import check12,gc
GROUPS=['PN','PO','K1','K3','dev','A','B','TA','TB']
FIT=JOB/'model/trained.json'
PR=JOB/'model/predictions.json.gz'
INFO=JOB/'model/information.json.gz'

def origins():
    config=fast(PLAN)
    assert sha(PLAN)=='f81a53bdd05278287e800e767b7a4c4512f5f067e06d4096c9d9aa4cdc1fca39'
    assert fast(RULE)['policy']==sha(POLICY)==config['policy']
    assert config==dict(allocate(),time=config['time'])
    assert sha(RULE)=='9f961629a992de479a5b331f06129815661867a8398ef23a0aa41f1f744d6510'
    rule=fast(RULE)
    for k,h in rule['scripts'].items():assert sha(HERE/k)==h,k
    counts=dict(pilot=32,pilot2=128,**rule['count'])
    pilots=fast(JOB/'design/cold-source.json')
    roles={}
    for name,count in counts.items():
        order=pilots['seeds'] if name=='pilot2' else config['order'][name][:count]
        if name=='pilot2':assert set(order)<=set(config['order']['train'])
        meta=fast(SOURCE/name/'manifest.json.gz')
        assert [r['seed'] for r in meta['items']]==order and len(order)==count
        assert meta['plan']==pin(PLAN)
        for row in meta['items']:
            assert row==fast(SOURCE/name/(str(row['seed'])+'.json'))
            assert row['seed'] not in roles
            roles[row['seed']]=name
    for k in ('seed','low32','canon','master'):
        # Independently add the RP0-6 inventory, including non-H probes.
        early={identity(int(r['seed']))[k] for r in csv.DictReader((RES/'history.csv').open(encoding='utf8'))}
        assert not early&{x[k] for x in config['canon']}
    plans={}
    for name in ('main-h','main-hot'):
        plan=fast(JOB/'study'/name/'plan.json')
        assert plan['partition']==pin(PLAN) and plan['code']==rule['scripts']['rp_breed12.py']
        assert plan['seeds']==config['order']['train'][:rule['pairs']] and not plan['warm'] and plan['cap']==rule['cap']
        plans[name]=plan
    assert plans['main-h']['stream']!=plans['main-hot']['stream']
    for r in fast(JOB/'study/main.json')['rows']:
        v=fast(open_pin(r['ref']))
        assert v['seed']==r['seed'] in plans[r['arm']]['seeds']
        assert all(fast(open_pin(x))['seed']==r['seed'] for x in v['receipts'])
    print('verified domains, old and new worlds, paired H',counts,flush=True)
    return counts

def regenerate():
    cfg=fast(RULE)
    dose=fast(DOSE)
    assert dose['rule']==pin(RULE)
    assert dose['library']==[pin(roster(g)) for g in ('train','old','main-breed','dev','held')]
    natural=list(unique(world_round([unit(u) for u in candidates('train')],'N')))
    prior={u['keys']['input'] for u in candidates('restore')}
    other=[unit(u) for g in ('old','main-breed') for u in candidates(g) if u['keys']['input'] not in prior]
    dev=list(unique(world_round([unit(u) for u in candidates('dev')],'D')))[:cfg['dev']]
    n,m,q=selections(natural,other,dose['t'])
    assert q==dose['quota']
    combo=list({x['id']:x for x in n+m}.values())
    assert len(combo)==len({x['input'] for x in combo})==dose['distinct']
    allocate_tiers(combo);allocate_tiers(dev)
    k=exact_quarter(m)
    assert dose['sets']=={label:[x['id'] for x in batch] for label,batch in [('natural',n),('mix',m),('k4',k),('dev',dev)]}
    for g,data,count in [('K1',combo,1),('K3',k,3),('dev',dev,4)]:
        z=fast(files(g))
        assert z['questions']==[dict(x,n=count) for x in sorted(data,key=lambda x:(x['tag'],x['seed'],x['id']))]
        del z
    held=fast(HELD)
    assert held['rule']==pin(RULE) and held['source']==pin(roster('held'))
    expected=[]
    for u in candidates('held'):
        x=unit(u)
        opponents=[min(ALL[u['region']][i:i+3],key=lambda e:rank('held',[x['seed'],e])) for i in (0,3)]
        expected.append(dict(x,enemies=opponents,n=8))
    assert expected==held['held']
    roles=[{x['seed'] for x in points} for points in (combo,dev,expected,held['transfer'])]
    assert sum(map(len,roles))==len(set.union(*roles))
    for g in ('A','B'):
        assert fast(files(g))['questions']==[dict(x,enemy=e) for x in expected for e in x['enemies']]
        assert fast(files('T'+g))['questions']==held['transfer']
    print('verified presampling',list(map(len,roles)),flush=True)
    return list(map(len,roles))

def proofs():
    n=check12.registered(GROUPS)
    prior=prime(GROUPS)
    assert len(prior[0])==n+len(fast(KEYS)['keys'])
    z=fast(PR)
    data=fast(INFO)
    stamps=[]
    for i,g in enumerate(GROUPS):
        d=fast(files(g))
        assert d['prior']==[pin(files(k)) for k in GROUPS[:i]]
        assert d['registry']==pin(KEYS) and d['policy']==sha(POLICY)
        assert d['hardware']==sha(JOB/'stage8b/backend.json')
        for r in d['anchors']:open_pin(r)
        batch=fast(done(g))
        assert batch['complete'] and batch['lock']==pin(files(g))
        assert batch['at']>=datetime.fromisoformat(d['at']).timestamp()
        aux=fast(dest(g))
        assert aux['source']==pin(done(g))
        assert len(aux['results'])==batch['n']==len(d['tasks'])
        counts=batch['total']
        meta=aux['meta']
        assert meta==dict(complete=counts['battles'],missing=counts.get('unresolved',0),B=counts['B'],C=counts['C'])
        if g in data['receipts']:
            assert data['receipts'][g]==pin(done(g)) and batch['time']<=fast(FIT)['trained']
        if g in ('A','B','TA','TB'):
            assert d['info']['predictions']==pin(PR) and z['locked']<=d['at']
        stamps.append(dict(phase=g,started=batch['at'],closed=batch['time'],scheduled=batch['scheduled'],workers=batch['workers'],
            wall=batch['wall'],check_s=aux['seconds'],keys=len(d['keys']),redrawn=d['bumped'],**counts))
        del d,batch,aux
        gc.collect()
    return n,stamps

def training():
    import rp_predict12 as pred
    pred.configure('cpu')
    info=fast(INFO)
    fit=fast(FIT)
    assert fit['inputs']==pin(INFO) and fit['cfg']==pred.CFG
    assert info['dose']==pin(DOSE) and info['rule']==pin(RULE) and info['training']==pred.CFG
    t=info['T']
    assert info['steps']==pred.steps(t) and info['labels']==4*t
    sets=fast(DOSE)['sets']
    misses=info['removed']
    for g in ('K1','K3','dev'):
        aux=fast(dest(g))['results']
        qs=fast(files(g))['questions']
        assert [q['id'] for q,a in zip(qs,aux,strict=True) if a[0] is None]==misses[g]
    assert info['dev']==[i for i in sets['dev'] if i not in misses['dev']]
    order=lambda v:sig(['valid12',v])
    n=set(sets['natural'])-set(misses['K1'])
    m=set(sets['mix'])-set(misses['K1'])
    k=(set(sets['k4'])&m)-set(misses['K3'])
    assert t==min(len(n),len(m),4*len(k))//4*4
    ks=sorted(k,key=order)[:t//4]
    mix=sorted(ks+sorted(m-set(ks),key=order)[:t-len(ks)],key=order)
    assert info['arms']=={pred.NAT:sorted(n,key=order)[:t],pred.CARD:mix,pred.ABS:mix,pred.K4:ks}
    f=fast(PR)
    assert f['source']==pin(HELD) and f['prior']==pin(DOSE) and f['policy']==sha(POLICY)
    assert f['fit']==pin(FIT) and f['replacement'] and f['locked']>=fit['trained']
    checkpoints=0
    for r in fit['rows']:
        rec=fast(open_pin(r));arm=rec['arm'];seed=rec['seed']
        init=pred.load(seed)
        assert rec['dataset']==pin(INFO) and rec['initial']==pred.fingerprint9(init)
        schedule=pred.stream(len(info['arms'][arm]),info['steps'],pred.CFG['draw'][pred.RUNS.index(seed)])
        assert pred.sha256(schedule.tobytes()).hexdigest()==rec['schedule']
        assert rec['best']==list(min((v['dev']['cost'],v['step']) for v in rec['curve']))
        path=pred.weights(seed,arm)
        net=pred.read_best(path)
        assert pred.fingerprint9(net)==rec['hash']==f['main']['weights'][arm][pred.RUNS.index(seed)]
        for k,v in init.state_dict().items():
            if k.split('.')[0] in pred.CFG['freeze']:assert pred.torch.equal(net.state_dict()[k],v)
        for h in sorted(path.glob('progress-*.json')):
            state=fast(h)
            assert state['input']==pin(INFO) and state['stream']==rec['schedule']
            b=pred.torch.load(open_pin(state['file']),weights_only=True,map_location='cpu')
            init.load_state_dict(b['net'])
            pred.optimizer(init).load_state_dict(b['opt'])
            assert list(b['best'])==list(min((v['dev']['cost'],v['step']) for v in state['curve']))
            checkpoints+=1
    assert checkpoints==24 and len(fit['rows'])==12
    for ftr,name in ((False,'main'),(True,'transfer')):
        for replace in (False,True):
            assert pred.compute(fast(HELD),ftr,replace)==f[name]
    return dict(T=t,checkpoints=checkpoints,models=len(fit['rows']),replaced=True,steps=info['steps'],
                train_hash=sha(INFO),prediction_hash=sha(PR),locked=f['locked'],trained=fit['trained'])

def verify():
    assert sealed()==fast(JOB/'stage2/backend.json')
    for src,tag in ((SEVENTH,'stage7b'),(EIGHTH,'stage8b')):
        spec=fast(src/tag/'backend.json')
        assert spec==fast(JOB/tag/'backend.json')
        for key in ('collector','proof3'):open_pin(spec[key])
    counts=origins()
    groups=regenerate()
    gc.collect()
    n,stamps=proofs()
    gc.collect()
    train=training()
    return dict(train=train,assigned=counts,domains=groups,unique=n,policy=sha(POLICY),rules=sha(RULE),stamps=stamps)
if __name__=='__main__':
    gate(0,False)
    info=verify()
    emit('audit.json',info)
    table('battles.csv',info['stamps'])
    print('cold OK',info['train'],info['unique'],flush=True)
