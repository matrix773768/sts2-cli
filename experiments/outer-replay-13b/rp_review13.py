"""Recheck old seals, training draws, settings, checkpoints and published payloads from cold storage."""
from lab13b import *
from rp_table12 import RES,emit,table
from rp_seal12 import entries,fileid
from rp_sources13 import partition
from collections import Counter
import gc
def history():
    verify()
    rule=read(RULE)
    assert sha(RULE)=='559611ca729c9e8b36358774a7a1d25c020395d09919da88b105bad655c7b71d'
    assert rule['plan']==pin(PLAN) and partition()==read(PLAN)
    for k,h in rule['scripts'].items():assert sha(HERE/k)==h
    for k,h in rule['reference'].items():assert sha(HERE/'reference'/k)==h
    for k,h in read(TWELVE/'results/manifest.json').items():assert sha(TWELVE/'results'/k)==h
    a=DIR.with_name('outer-replay-13a')
    for k,h in read(a/'results/manifest.json').items():assert sha(a/'results'/k)==h
    assert read(OLD13/'closed.json')['inventory']==sha(OLD13/'inventory.json')
    assert {k:h for k,(_,h) in entries(OLD13,['inventory.json','closed.json']).items()}==read(OLD13/'inventory.json')
    gold=fast(OLD12/'inventory.json.gz')
    print('RP12 original inventory',len(gold),flush=True)
    assert entries(OLD12,['closed.json','inventory.json.gz'])==gold
    print('RP12 complete set and files verified',flush=True)
    emit('legacy_integrity.json',dict(old12=sha(OLD12/'closed.json'),files12=len(gold),bytes12=sum(v[0] for v in gold.values()),
          old13=sha(OLD13/'closed.json'),files13=len(read(OLD13/'inventory.json')),policy=sha(POLICY)))
def inputs():
    from rp_order13 import ORDER,make
    assert fast(ORDER)==orjson.loads(orjson.dumps(make()))
    z=fast(ORDER);a=fast(JOB/'second/K1.json.gz')
    f=fast(JOB/'design/K1-questions.json.gz')
    lookup={q['id']:v for q,v in zip(f['questions'],a['results'],strict=True)}
    prior=fast(JOB/'training/legacy.json.gz')
    valid={r['q']['id']:r for r in prior['items'] if r['source']=='old'}
    assert len(valid)==11996
    seen=set()
    for r in z['items']:
        q=r['q'];key=q['id']
        assert r['receipt']['sha256'] not in seen
        seen.add(r['receipt']['sha256'])
        if r['source']=='old':assert valid.pop(key)==r
        else:assert r['y']==[v[0] for v in lookup.pop(key)[0]]
    assert not valid and set(lookup)==set(z['missing'])
    assert all(v[0] is None for v in lookup.values())
    assert len(z['items'])==max(z['sizes'])
    print('recreated order, inputs, provenance',len(seen),flush=True)
def weights():
    from rp_fit13 import RUNS,CFG,FIT13,ORDER
    from risk12 import load,torch,optimizer,np,fingerprint9,configure
    configure('cpu')
    data=fast(ORDER)
    finished=fast(FIT13)
    assert finished['cfg']==CFG==read(RULE)['fit']['recipe']
    assert finished['order']==pin(ORDER)
    ledger=[];curve=[];checkpoints=[]
    for ref in finished['runs']:
        run=fast(open_pin(ref));meta=run['meta']
        s=meta['seed'];n=meta['menus']
        net=load(s);initial=fingerprint9(net)
        frozen={k:v.clone() for k,v in net.state_dict().items() if k.split('.')[0] in CFG['freeze']}
        assert meta['initial']==initial and meta['steps']==4499 and meta['input']==pin(ORDER)
        gen=np.random.default_rng(CFG['draw'][RUNS.index(s)])
        seq=[]
        while len(seq)<143968:seq.extend(gen.permutation(n).tolist())
        order=np.array(seq[:143968],dtype='<i8')
        uses=np.bincount(order,minlength=n)
        assert meta['stream']==sha256(order.tobytes()).hexdigest()
        assert meta['frequencies']==dict(Counter(map(str,uses))) and uses.min()>=6
        assert meta['distinct']==n*4 and meta['exposures']==len(order)
        assert [c['step'] for c in run['curve']]==sorted({round(4499*k/8) for k in range(9)}|{min(4499,(6*n+31)//32)})
        for step,name in [(2250,'middle'),(4499,'last')]:
            ck=torch.load(open_pin(run[name]),map_location='cpu',weights_only=True)
            net.load_state_dict(ck['net'])
            assert all(torch.equal(frozen[k],net.state_dict()[k]) for k in frozen)
            opt=optimizer(net);opt.load_state_dict(ck['opt'])
            assert opt.state and {int(state['step']) for state in opt.state.values()}=={step}
            assert all(t.isfinite().all() for t in net.state_dict().values())
            assert [p['lr'] for p in opt.param_groups]==[.0001,.00035]
            assert all(p['weight_decay']==.01 for p in opt.param_groups)
            h=fingerprint9(net)
            checkpoints.append(dict(labels=n*4,seed=s,step=step,network=h,file=run[name]['sha256']))
        assert h==run['hash']
        ledger.append(dict(labels=n*4,seed=s,menus=n,steps=4499,menu_exposures=len(order),min_visits=int(uses.min()),
            max_visits=int(uses.max()),distinct=meta['distinct'],sequence=meta['stream'],initial=initial,final=h,
            actual_epochs=len(order)/n,elapsed=run['curve'][-1]['elapsed']))
        for row in run['curve']:
            curve.append(dict(labels=n*4,seed=s,step=row['step'],epochs=row['epochs'],regular=row['regular'],six=row['six'],
                train_rmse=row['subset']['rmse'],train_n=row['subset']['n'],dev_rmse=row['dev']['rmse'],
                train_mse=row['subset']['mse'],dev_mse=row['dev']['mse'],dev_rank=row['dev']['rank'],
                dev_bias=row['dev']['bias'],dev_loss=row['dev']['loss'],elapsed=row['elapsed'],segments=row['objective']))
    assert {(r['seed'],r['menus']) for r in ledger}=={(s,n) for n in data['sizes'] for s in RUNS}
    table('fits.csv',ledger);table('curves.csv',curve);table('checkpoints.csv',checkpoints)
    print('reproduced every pass and cold loaded',len(checkpoints),'checkpoints',flush=True)
def origins():
    ledger=[]
    cfg=read(PLAN)
    for tag in ('pilot','trial','train','held','transfer'):
        f=JOB/'origins'/tag/'manifest.json.gz'
        v=fast(f)
        expected=cfg['order'][tag][:read(RULE)['count'].get(tag,len(cfg['order'][tag]))]
        records={r['seed']:r for r in v['items']}
        assert len(expected)==len(v['items']) and set(expected)==set(records)
        status=Counter()
        proof=Counter()
        for i,s in enumerate(expected):
            if i%100==0:gate(0,False);gc.collect()
            item=records[s]
            x=fast(open_pin(item['file']))
            assert item['status']==x['status'] and x['verified'] and x['seed']==s
            assert x['identity']==item['policy']==cfg['identity']
            for method in ['b','c']:
                counts=x['proof']['counts']
                if method+'_submitted' not in counts:
                    assert not counts.get(method+'_quotes',0) and not counts[method+'_passed']
                assert counts[method+'_passed']==counts.get(method+'_submitted',0)
            proof.update(x['proof']['counts'])
            status.update([x['status']])
            assert len(x['world']['ov_fights'])==item['n']
        print(tag,status,proof,flush=True)
        ledger.append(dict(group=tag,manifest=sha(f),statuses=dict(status),
               recorded_entries=sum(t['n'] for t in records.values()),**v['stats'],**proof))
    table('origins.csv',ledger)
if __name__=='__main__':
    gate(0,False)
    for word in sys.argv[1:]:
        assert word in ['history','inputs','weights','origins']
        globals()[word]()
