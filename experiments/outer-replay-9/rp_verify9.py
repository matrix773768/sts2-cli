"""Read-only reconstruction of group sampling, locked actions, proof coverage and inference.
No native game or optimizer calls. --local checks individual source and phase pins as well.
"""
from domain9 import *
from rp_export9 import setup_tables,models_on_disk,costs
from rp_lock9 import *
from rp_native9 import config8,paths as battle_paths,find,donefile,AUDIT
from metrics9 import statistics9
from history9 import interactions9
from joint9 import joint_tables
from metrics7 import fmt
from rp_metrics9 import synthetic
from rp_tests9 import unit_math
import csv,io,gc

def load9(name):
    return fast(R/name)
def csv_equal(name,data):
    dest=R/(name+'.csv')
    if not data:
        assert not dest.exists()
        return
    f=io.StringIO()
    w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
    w.writeheader()
    for r in data:w.writerow({k:fmt(v) for k,v in r.items()})
    assert dest.read_bytes()==f.getvalue().encode(),name
def same_tables(tables):
    for name,v in tables.items():csv_equal(name,v)
def check_setup():
    configure('cpu')
    p=load9('partition.json.gz');g=load9('groups.json.gz')
    lock=load9('lock.json.gz')
    tests=load9('tests.json.gz')
    assert tests['synthetic']['unit']==synthetic()
    assert tests['units']['math']['permutations']==unit_math()['permutations']
    plan=load9('config.json')
    assert plan['rules']==RULES and p['units']==make_tasks(p['db'],plan['order']['held'])
    assert [x['seed'] for x in p['subjects']]==plan['order']['held']
    historical=fast(PR/'partition.json.gz')['plan']
    forbidden=set(sum(historical['old'].values(),[])+sum(historical['order'].values(),[]))
    assert not forbidden&set(plan['order']['held'])
    assert sha(PR/'manifest.json')==tests['previous']['manifest']==g['manifest']
    db,d,idx,part,audit=source()
    assert grouping(db,d,idx,part,audit)==g
    keys=load9('keys.json.gz')
    assert keys==domains(g,p['db'],plan,d,fast(PR/'observations.json.gz'))
    assert tests['extra']['keys']==sig(keys['keys'])
    assert {name:sig(v) for name,v in p['db'].items()}==lock['inputs']
    assert lock['atlas']==sig(d['meta']['atlas']) and lock['s0']==g['scale']
    fits=load9('training.json.gz')
    atlas=d['meta']['atlas']
    dev_rows=d['data']['dev']
    dev=build_data(db,dev_rows,atlas,'cpu',False)
    assert len(fits)==len(lock['predictions'])==len(RULES['seeds'])
    for i,(s,path) in enumerate(models_on_disk().items()):
        f=fits[i]
        assert f['seed']==s and f['index']==i and f['at']<lock['time']
        assert sha(path)==f['model']['sha256']
        check_fit(f,g['streams'][i],RULES['seeds'])
        assert replay(f,path,p,atlas,g['scale'],dev,dev_rows)==lock['predictions'][i]
        del f
    same_tables(setup_tables(p,g,fits,keys,lock))
    a=interactions9(models_on_disk(),atlas,g['scale'])
    assert tests['synthetic']['rp8']==a['prior_direct']
    same_tables(a)
    print('sets, weights, groups and decisions',len(g['groups']),len(keys['keys']),len(fits),
          len(p['db']),len(p['units']['primary']),len(a['combos']),flush=True)
    return p,g,lock,keys

def coverage(p,obs,audit,keys):
    cache=set()
    match={(x['panel'],x['id'],x['enemy'],x['k']):(x['key'],x['actor']) for x in keys['keys']}
    lost={sig(v['t']):v for v in audit['unresolved']}
    assert len(lost)==len(audit['unresolved'])
    assert set(obs)==set(p['units'])==set(PHASES9)==set(audit['ledger'])
    all_tasks=set()
    for name in PHASES9:
        tasks=p['units'][name]
        wanted={sig(t) for t in tasks}
        all_tasks.update(wanted)
        d=audit['ledger'][name]
        ledger={v['task']:v for v in d['rows']}
        assert set(ledger)==wanted and len(ledger)==len(tasks)==len(d['rows'])
        assert {k for k,v in ledger.items() if 'partial' in v}==wanted&set(lost)
        for k in wanted&set(lost):assert lost[k]['n']==ledger[k]['partial']
        assert [t for t in tasks if sig(t) not in lost]==[b['t'] for b in obs[name]]
        counts=Counter()
        for b in obs[name]:
            t=b['t'];u=p['db'][t['id']]
            v=ledger[sig(t)]
            assert t['seed']==u['seed'] and u['kind']=='one' and t['arms']==PHASES9[name]
            assert t['moves']==[[0],[1],[2],[3]] and t['n']==8
            assert len(b['rows'])==v['counts']['battles']==32
            assert v['digest']==sig([(r['key'],r['actor'],r['cache'],r['proof']) for r in b['rows']])
            counts.update(v['counts'])
            for i,r in enumerate(b['rows']):
                a,k=divmod(i,8)
                assert (r['a'],r['k'],r['h'])==(a,k,t['arms'])
                assert match[name,t['id'],t['enemy'],k]==(r['key'],r['actor'])
                assert r['cache'] not in cache and r['proof']
                cache.add(r['cache'])
                assert r['start']==(999 if r['h']=='H' else u['start']['max'])
                assert r['net']==r['start']-r['end'] and int(r['end']>0)==r['won']
        assert dict(counts)==d['total'] and counts['battles']==audit['phases'][name]['fights']
    assert set(lost)<=all_tasks
    print('unique FULL receipt rows',len(cache),'isolated blocks',len(lost),flush=True)

def independent(p,lock,obs,stat):
    # Use terminal HP (never subtract two recorded net-loss columns).
    # The only original actions used here are frozen predictions.
    for fold in ('primary','replica'):
        runs=[{(r['id'],r['enemy']):r['p'] for r in v['rows']} for v in lock['predictions']]
        labels=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
        for b in obs[fold]:
            t=b['t']
            u=p['db'][t['id']]
            for lookup in runs:
                scores=lookup[t['id'],t['enemy']]
                def finish(a):
                    i=scores[a].index(min(scores[a]))
                    return fmean(q['end'] for q in b['rows'] if q['a']==i)
                labels[t['seed']][u['act']][t['enemy']].append(finish('M999-P')-finish('V7'))
        values=[fmean(fmean(fmean(a) for a in e.values()) for e in labels[s].values()) for s in sorted(labels)]
        row=next(v for v in stat['paired'] if v['panel']==fold and v['arm']=='M999-P' and
             v['control']=='V7' and v['run']=='mean' and v['scope']=='all')
        x=np.array(values)
        rng=np.random.default_rng(71027)
        interval=np.percentile(rng.choice(x,size=(10000,len(x))).mean(1),[2.5,97.5])
        assert len(x)==row['worlds'] and abs(fmean(x)-row['delta'])<1.e-10
        np.testing.assert_allclose(interval,[row['lo'],row['hi']],atol=1.e-10,rtol=0)
        print('independent',fold,len(x),fmean(x),interval,flush=True)
def outcomes(p,g,lock,keys):
    obs=load9('observations.json.gz');audit=load9('audit.json.gz')
    coverage(p,obs,audit,keys)
    # Canonical JSON sorts object keys. Restore release_part's CSV header order.
    header=('group blocks receipts payload play verify actions fights wall scheduled '
            'measured_dispatch_rate plan failures planned').split()
    assert all(set(v)==set(header) for v in audit['phases'].values())
    csv_equal('phases',[{f:audit['phases'][k][f] for f in header} for k in PHASES9])
    csv_equal('protocols',costs(obs,audit))
    main=statistics9(obs,lock,p['db'],{v['id'] for v in keys['overlap']})
    independent(p,lock,obs,main)
    same_tables(main)
    same_tables(joint_tables(obs,lock,p['db']))
    from secondary9 import secondary
    same_tables(secondary(obs,lock,p['db']))
    from signal9 import signal_tables
    same_tables(signal_tables(obs,p['db'],g))
def local():
    from rp_plan9 import allocation
    from rp_batch8 import backend
    sealed()
    plan=load9('config.json')
    assert plan==read(PLAN)
    assert dict(plan,when=None)==dict(allocation(),when=None)
    p=load9('partition.json.gz')
    assert fast(TEST)==p
    lock=load9('lock.json.gz')
    assert lock==fast(LOCK)
    from rp_domains9 import check_extra
    assert check_extra(load9('keys.json.gz')['keys'])==fast(open_pin(lock['extra']))
    for ref,f in zip(lock['fits'],load9('training.json.gz'),strict=True):
        assert fast(open_pin(ref))==f
        open_pin(f['model'])
    for path,ref in [(PLAN,lock['plan']),(TEST,lock['blind']),(GROUPS,lock['groups']),(DES/'keys.json.gz',lock['keys'])]:
        assert open_pin(ref)==path
    for u in p['subjects']:
        if u.get('ref'):open_pin(u['ref'])
    audit=load9('audit.json.gz');obs=load9('observations.json.gz')
    for g,d in audit['ledger'].items():
        assert d==fast(AUDIT/(g+'.json.gz'))
        assert open_pin(d['lock'])==donefile(g)
        closed=fast(donefile(g))
        assert closed['complete'] and closed['panel']==pin(LOCK)
        assert closed['at']>=datetime.fromisoformat(lock['time']).timestamp()
        assert closed['plan']==sig(p['units'][g])
        assert set(closed['refs'])=={r['task'] for r in d['rows']}
        blocks={sig(b['t']):b for b in obs[g]}
        for k,v in closed['refs'].items():
            path=open_pin(v)
            x=fast(path)
            if path.name.endswith('.missing'):
                raw=fast(open_pin(x['partial']))
                assert len(raw['partial'])==x['n'] and k not in blocks
                continue
            t=x['t'];b=blocks[k]
            assert t==b['t'] and sig(t)==k and v['sha256']==b['receipt']
            assert x['config']==sig(config8(find(t['id']),t))==b['config']
            assert x['payload']['sha256']==b['payload'] and open_pin(x['payload'])==battle_paths(t)[0]
            for raw,lite in zip(x['rows'],b['rows'],strict=True):
                assert all(raw[k]==v for k,v in lite.items())
    print('local raw receipts and original archives matched',flush=True)

def deep():
    from rp_seal9 import fileid,ThreadPoolExecutor
    seal=read(JOB/'closed.json')
    assert seal['inventory']==sha(JOB/'inventory.json.gz')
    assert seal['manifest']==sha(R/'manifest.json')
    for k,h in seal['code'].items():assert sha(HERE/k)==h
    index=read(JOB/'inventory.json.gz')
    def ok(t):
        f,(n,h)=t
        return (JOB/f).stat().st_size==n and fileid(JOB/f)==h
    with ThreadPoolExecutor(6) as pool:assert all(pool.map(ok,index.items()))
    print('deep hashes',len(index),'matched',flush=True)

if __name__=='__main__':
    gc.disable()
    if (R/'manifest.json').exists():
        for name,h in load9('manifest.json').items():assert sha(R/name)==h
    if '--deep' in sys.argv:deep()
    else:
        result=check_setup()
        if '--setup' not in sys.argv:outcomes(*result)
        if '--local' in sys.argv:local()
