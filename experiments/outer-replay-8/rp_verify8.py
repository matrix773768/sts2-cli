"""Cold independent read-back. The compact path does not generate or alter any files."""
from domain8 import *
from risk8 import *
from dataset8 import sample8,scale8,index_set,devscore,build_data
from metrics8 import summarise,key,historical
from metrics7 import fmt
from collections import defaultdict,Counter
from statistics import fmean
import gzip,io,csv,hashlib
R=HERE/'results'

def load(name):
    f=R/name
    return orjson.loads(gzip.decompress(f.read_bytes()) if name.endswith('.gz') else f.read_bytes())
def csvcheck(name,rows):
    text=io.StringIO()
    w=csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    for r in rows:w.writerow({k:fmt(v) for k,v in r.items()})
    assert (R/name).read_bytes()==text.getvalue().encode(),name

def reconstruct():
    parts=load('partition.json.gz')
    raw=load('corpus.json.gz')
    idx=load('index.json.gz')
    db=load('problems.json.gz')
    lock=load('lock.json.gz')
    fit=load('training.json.gz')
    meta=raw['meta']
    rules=meta['rules']
    assert parts['blind']['rules']==rules and fit['at']<lock['time']
    assert sha(R/'models.npz')==lock['weights']['sha256']
    assert all(sig(db[k])==v for k,v in lock['inputs'].items())
    expected=sum(parts['blind']['units'].values(),[])+parts['panel']['units']['targetA']
    assert [v['t'] for v in lock['rows']]==expected
    plan=parts['plan']
    old=plan['old']
    total=sum((old|plan['order']).values(),[])
    assert len(total)==len(set(total))
    y,groups,where=index_set(raw['data']['train'],True)
    assert sorted(groups)==meta['worlds'] and set(groups)<=set(old['train'])
    rng=sample8(groups,rules)
    assert hashlib.sha256(rng.tobytes()).hexdigest()==meta['stream']
    count=np.bincount(rng.ravel())
    assert count.tolist()==meta['hits']==[v['uses'] for v in idx]
    assert min(count)>0 and max(v['row'] for v in idx)==len(y)-1 and len(y)==len(idx)
    assert meta['scale']==scale8(y)
    for j,v in enumerate(idx):
        a,i=where[j]
        b=raw['data']['train'][a]
        assert (i,v['row'],v['id'],v['a'],v['H'],v['N'])==(v['a'],j,b['t']['id'],i,int(y[j,5]),int(y[j,1]-y[j,2]))
        assert v['receipt']==b['receipt'] and v['n_receipt']==b['normal']['receipt']
    assert len(set((r['state'],r['enemy'],r['key']) for r in idx))==len(y)
    assert all(s['step']>=len(y)/rules['batch'] for s in fit['best'].values())
    assert len(fit['curve'])==rules['steps']//rules['check']
    for a in ARMS:
        best=min(fit['curve'],key=lambda r:r['dev'][a]['selected_hp'])
        assert best['step']==fit['best'][a]['step']
    torch.set_num_threads(1)
    nets=load_models(R/'models.npz','cpu')
    rows=predict8(nets,db,expected,meta['atlas'],'cpu',meta['scale'])
    assert rows==lock['rows']
    tr=raw['data']['dev']
    dev=build_data(db,tr,meta['atlas'],'cpu',False)
    assert set(dev[3])<=set(old['dev'])
    # Training checkpoints were selected on CUDA. CPU is authoritative for locked choices.
    with (R/'precision.csv').open(encoding='utf8') as f:
        saved={(r['device'],r['arm']):r for r in csv.DictReader(f)}
    for a in ARMS:
        result=devscore(nets[a],a,dev,tr,meta['scale'])
        for device,record in [('cpu',result),('cuda',fit['best'][a]['dev'])]:
            assert all(str(fmt(v))==saved[device,a][k] for k,v in record.items())
        if a!='resource':
            assert result==fit['best'][a]['dev']
    with (R/'dev_precision.csv').open(encoding='utf8') as f:
        diff=list(csv.DictReader(f))
    assert len(diff)==1 and diff[0]['arm']=='resource'
    for device in ('cpu','cuda'):
        x=orjson.loads(diff[0][device])
        assert max(x[:3])-min(x[:3])<1.e-5
    print('cold weights, stream, masks and decisions',len(rows),len(y),flush=True)
    return parts,raw,db,lock

def coverage(parts,raw,obs,audit):
    """Account for every frozen comparison, including partial, non-scored blocks."""
    plan={**parts['panel']['units'],**parts['blind']['units']}
    del plan['dev']
    plan['retest']=load('retest.json.gz')['design']['tasks']
    plan['pair_more']=load('pairs32.json.gz')['tasks']
    plan['cal_ext']=load('extension.json.gz')['tasks']
    assert set(plan)==set(audit['ledger'])==set(obs)|{'train'}
    cal,ext,held=[set(map(key,plan[g])) for g in ('cal','cal_ext','confirm')]
    assert cal.isdisjoint(ext) and cal|ext==held==set(map(key,plan['repeat']))
    assert set(map(key,plan['pair_more']))==set(map(key,plan['pair_held']))
    missed={sig(d['t']):d for d in audit['unresolved']}
    assert len(missed)==len(audit['unresolved'])
    for g,tasks in plan.items():
        entries=audit['ledger'][g]
        ledger={v['task']:v for v in entries['rows']}
        assert len(ledger)==len(entries['rows'])==len(tasks)
        assert set(ledger)==set(map(sig,tasks))
        blocks=raw['data']['train'] if g=='train' else obs[g]
        assert [b['t'] for b in blocks]==[t for t in tasks if sig(t) not in missed]
        assert set(ledger)&set(missed)=={k for k,v in ledger.items() if 'partial' in v}
        for k in set(ledger)&set(missed):
            assert ledger[k]['partial']==missed[k]['n']
        totals=Counter()
        for b in blocks:
            d=ledger[sig(b['t'])]
            rows=b['H'] if g=='train' else b['rows']
            assert d['digest']==sig([(v['key'],v['actor'],v['cache'],v['proof']) for v in rows])
            assert d['counts']['battles']==len(rows)
            totals.update(d['counts'])
        assert dict(totals)==entries['total']
    print('frozen blocks, partial, audit digests',sum(map(len,plan.values())),len(missed),flush=True)

def outcomes(parts,raw,db,lock):
    obs=load('observations.json.gz')
    audit=load('audit.json.gz')
    coverage(parts,raw,obs,audit)
    seen={}
    actor={}
    caches=set()
    source=set()
    marker={}
    def one(t,rows,h):
        tag=t['tag']
        u=db[t['id']]
        assert t['seed']==u['seed']
        assert len(rows)==len(t['moves'])*t['n']
        for index,r in enumerate(rows):
            a,k=divmod(index,t['n'])
            c=(tag,t['seed'],t['enemy'],k)
            assert (a,k,h)==(r['a'],r['k'],r['h'])
            assert str(int(sig(['risk7',*c,'engine'])[:16],16))==r['key']
            assert int(sig(['risk7',*c,'actor'])[:16],16)%2100000000+12345==r['actor']
            assert seen.setdefault(r['key'],c)==c
            assert actor.setdefault(r['actor'],c)==c
            assert r['start']==(999 if h=='H' else u['start']['max'])
            assert r['won']==int(r['end']>0) and r['net']==r['start']-r['end'] and r['proof']
            assert (c,a,h) not in source
            source.add((c,a,h))
            if 'cache' in r:
                assert r['cache'] not in caches
                caches.add(r['cache'])
    for g,batches in raw['data'].items():
        for b in batches:
            one(b['t'],b['N'],'N')
            if g=='train':
                one(b['t'],b['H'],'H')
    for g,batches in obs.items():
        assert len(batches)==len(set(key(b['t']) for b in batches))
        for b in batches:
            t=b['t']
            assert t['g']==g and b['receipt'] and b['payload']
            for h in t['arms']:
                one(t,[r for r in b['rows'] if r['h']==h],h)
    assert len(caches)==sum(x['total']['battles'] for x in audit['ledger'].values())
    tabs=summarise(obs,lock['rows'],db,{v['id'] for v in parts['overlap']})
    tabs['seven']=list(historical(parts['panel']['regression'],lock['rows'],obs))
    for name,rows in tabs.items():csvcheck(name+'.csv',rows)
    if 'pair_more' in obs:
        from rp_pairs8 import read32
        csvcheck('interactions.csv',read32(obs,lock['rows'],db))
    # Independent implementation: settle in HP, then enemy, act, source. No model utilities used.
    actions={key(x['t']):x['choice'] for x in lock['rows'] if x['t']['g']=='confirm'}
    by=defaultdict(lambda:defaultdict(list))
    for b in obs['confirm']:
        t=b['t']
        c=actions[key(t)]
        yy={a:fmean(r['end'] for r in b['rows'] if r['a']==c[a]) for a in ('V7','V999')}
        by[t['seed']][db[t['id']]['act']].append(yy['V999']-yy['V7'])
    alt=fmean(fmean(fmean(labels) for labels in x.values()) for x in by.values())
    main=next(v for v in tabs['paired'] if v['panel']=='confirm' and v['arm']=='V999' and v['control']=='V7' and v['scope']=='all')
    assert abs(main['delta']-alt)<1e-9
    print('engine groups',len(seen),'actor groups',len(actor),'cache',len(caches),'worlds',len(by),'delta',alt,flush=True)

def local():
    from rp_batch8 import donefile,paths,find,LIB,fast,DATA
    from rp_pilot8 import evaluate,memo
    from rp_trace8 import results
    audit=load('audit.json.gz')
    for g,d in audit['ledger'].items():
        assert open_pin(d['lock'])==donefile(g)
        ledger=fast(donefile(g))
        assert ledger['complete'] and {v['task'] for v in d['rows']}==set(ledger['refs'])
        for k,v in ledger['refs'].items():
            f=open_pin(v)
            x=fast(f)
            if f.name.endswith('.missing'):
                open_pin(x['partial'])
            else:
                assert sig(x['t'])==k and f==paths(x['t'])[1]
                assert x['payload']['bytes']==paths(x['t'])[0].stat().st_size
        if g in ('confirm','cal','repeat','late','pair_held','pair_train','retest','cal_ext','pair_more'):
            assert ledger['panel']==pin(JOB/'design/choices.json.gz')
            assert ledger['at']>=datetime.fromisoformat(load('lock.json.gz')['time']).timestamp()
    rows,refs=memo(['target','pilot'])
    g=load('gate.json.gz')
    assert g['rows']==rows and g['refs']==refs and g['report']==evaluate(rows)['report']
    obs,db=load('observations.json.gz'),load('problems.json.gz')
    # The pre-training trace followed the atomic receipt ledger, whereas the
    # compact corpus follows the frozen plan. Reconstruct the original order.
    pilot={}
    for group in ('pilotA','pilotB'):
        by_id={sig(b['t']):b for b in obs[group]}
        refs=fast(donefile(group))['refs']
        assert set(by_id)==set(refs)
        pilot[group]=[by_id[k] for k in refs]
    tr=results(rows,pilot,db)
    assert tr==fast(DESIGN_ROOT/'trace.json.gz')
    csvcheck('first.csv',tr['first'])
    csvcheck('trend.csv',[{k:r.get(k) for k in sorted(set().union(*(v.keys() for v in rows)))} for r in rows])
    if tr['reversals']:csvcheck('reversals.csv',tr['reversals'])
    from rp_mechanisms8 import diagnose
    controls,crossed=diagnose(rows,pilot,db)
    csvcheck('mechanisms.csv',controls)
    csvcheck('same_keys.csv',crossed)
    if 'retest' in obs:
        from rp_retest8 import followup,EXTRA8
        desc=fast(EXTRA8)
        assert desc['prior']==pin(DESIGN_ROOT/'gate.json') and desc['cases']==tr['reversals']
        again=followup(obs,db,desc['cases'])
        assert load('retest.json.gz')==dict(design=desc,**again)
    # Check archive origins against the input pins. No synthesis writes to these paths.
    refs={v['ref']['path']:v['ref'] for v in load('problems.json.gz').values()}
    for v in refs.values():open_pin(v)
    for f in LIB.glob('*.json.gz'):
        d=fast(f)['summary']
        if d.get('ref'):open_pin(d['ref'])
    sealed()
    print('archives, phase receipts, gate, trace',len(refs),tr['totals'],flush=True)

def deep():
    from rp_seal8 import fileid,ThreadPoolExecutor
    f=read(JOB/'closed.json')
    assert f['inventory']==sha(JOB/'inventory.json.gz')
    assert f['manifest']==sha(R/'manifest.json')
    for k,v in f['code'].items():assert sha(HERE/k)==v
    entries=read(JOB/'inventory.json.gz')
    def ok(pair):
        k,(n,h)=pair
        return (JOB/k).stat().st_size==n and fileid(JOB/k)==h
    with ThreadPoolExecutor(8) as ex:assert all(ex.map(ok,entries.items()))
    print('local inventory',len(entries),'matched')
DESIGN_ROOT=JOB/'design'
if __name__=='__main__':
    if (R/'manifest.json').exists():
        for k,v in load('manifest.json').items():assert sha(R/k)==v
    if '--deep' in sys.argv:
        deep()
    else:
        p,d,db,lock=reconstruct()
        if '--setup' not in sys.argv:outcomes(p,d,db,lock)
        if '--local' in sys.argv:local()
