"""Compact dataset and readable ledgers. No second copy of the historical corpus."""
from domain9 import *
from rp_lock9 import (configure,check_fit,fit_file,model_file,MODELS9,RULES,PR,R,GROUPS,
                      TEST,PLAN,DES,LOCK,fast,make_tasks,PHASES9,FIELDS)
from rp_native9 import AUDIT,donefile
from rp_export7 import put
from rp_export8 import release_part
from metrics7 import write_csv,groups
from metrics9 import statistics9
from joint9 import joint_tables
from history9 import interactions9
from collections import Counter
from statistics import fmean
import gc

def store_tables(tables):
    for k,v in tables.items():
        if v:write_csv(R/(k+'.csv'),v)
        else:print(k,'empty',flush=True)

def setup_tables(p,g,fits,keys,lock):
    out={'scales':g['scales'],'keys':keys['keys'],'overlap':keys['overlap']}
    out['groups']=[dict(v,**{'uses_'+str(fit['seed']):g['streams'][i]['uses'][v['j']] for i,fit in enumerate(fits)})
                  for v in g['groups']]
    out['sources']=[dict(seed=s['seed'],role=s['role'],origin=s['origin'],status=s.get('status'),
        technical=s.get('technical',False),path=s.get('ref'),rejections=s['rejected'],reached=s['root'],
        singles=[k for k in s['eligible'] if k.endswith('-one')]) for s in p['subjects']]
    out['curve']=[r for f in fits for r in f['curve']]
    out['exposure']=[r for f in fits for r in f['shares']]
    out['training']=[]
    out['predictions']=[]
    for f,entry in zip(fits,lock['predictions'],strict=True):
        for a in MODELS9:
            best=f['best'][a]
            rows=[v for v in f['curve'] if v['arm']==a]
            out['training'].append(dict(run=f['seed'],arm=a,step=best['step'],selected=best['selected_hp'],
                skips=best['skips'],hash=best['hash'],initial=f['init'][a]['full'],common=f['init'][a]['common'],
                stream=f['stream'],curve_time=sum(v['arm_seconds'] for v in rows),grad=fmean(v['grad'] for v in rows),
                encoder_grad=fmean(v['encoder_grad'] for v in rows),loss=fmean(v['loss'] for v in rows),
                cpu_dev=entry['precision'][a]['cpu'],device_switches=entry['precision'][a]['different'],
                **{k:fmean(v[k] for v in rows) for k in FIELDS}))
        for r in entry['rows']:
            for a in MODELS9:
                out['predictions'].append(dict(run=f['seed'],arm=a,id=r['id'],enemy=r['enemy'],
                    p=r['p'][a],chosen=r['choice'][a],fingerprint=f['best'][a]['hash']))
    return out

def models_on_disk():
    return {seed:R/f'weights-{seed}.npz' for seed in RULES['seeds']}

def setup_export():
    gate(500000000,False)
    configure('cpu')
    R.mkdir(exist_ok=True)
    p=fast(TEST)
    g=fast(GROUPS)
    k=fast(DES/'keys.json.gz')
    lock=fast(LOCK)
    assert lock['blind']==pin(TEST) and lock['groups']==pin(GROUPS) and lock['keys']==pin(DES/'keys.json.gz')
    cfg=read(PLAN)
    assert cfg['rules']==RULES and p['units']==make_tasks(p['db'],cfg['order']['held'])
    assert cfg['prior']==pin(JOB/'previous.json')
    fits=[]
    for i,(s,dest) in enumerate(models_on_disk().items()):
        f=fast(fit_file(s))
        check_fit(f,g['streams'][i],RULES['seeds'])
        assert f['model']==pin(model_file(s)) and lock['fits'][i]==pin(fit_file(s))
        if not dest.exists():
            tmp=dest.with_suffix('.stage')
            shutil.copyfile(open_pin(f['model']),tmp)
            tmp.rename(dest)
        assert sha(dest)==f['model']['sha256']
        fits.append(f)
    tests=dict(synthetic=fast(DES/'synthetic.json.gz'),units=fast(DES/'tests.json'),previous=read(JOB/'previous.json'),
        extra=fast(open_pin(lock['extra'])),cpu_rehearsal=fast(DES/'first-reload.json'))
    setup={'config.json':cfg,'tests.json.gz':tests,'groups.json.gz':g,'partition.json.gz':p,'keys.json.gz':k,
           'training.json.gz':fits,'lock.json.gz':lock}
    for name,v in setup.items():put(R/name,v)
    store_tables(setup_tables(p,g,fits,k,lock))
    m=fast(PR/'corpus.json.gz')['meta']
    store_tables(interactions9(models_on_disk(),m['atlas'],g['scale']))
    print('exported setup',len(fits),len(g['groups']),len(p['db']),len(k['keys']),flush=True)

def costs(obs,audit):
    rows=[]
    for g in PHASES9:
        blocks=obs[g]
        allrows=[v for b in blocks for v in b['rows']]
        seconds=audit['phases'][g]['wall']
        for tier in ['all','ELITE','BOSS']:
            values=[r for b in blocks if tier=='all' or b['t']['enemy'].endswith('_'+tier) for r in b['rows']]
            t=Counter()
            for v in values:
                t.update(cpu_play=v['play'],cpu_proof=v['verify'],sum_worker_wall=v['wall'],actions=v['n'],
                    deaths=1-v['won'],net_heal=int(v['net']<0),revive=int(v['revive']))
            rows.append(dict(panel=g,protocol=PHASES9[g],scope=tier,accepted=len(values),**dict(t),
                per_fight_core_seconds=(t['cpu_play']+t['cpu_proof'])/len(values),
                batch_wall=seconds if tier=='all' else None,throughput=len(allrows)/seconds if tier=='all' else None,
                longest=max(r['n'] for r in values)))
    return rows

def observations():
    gate(500000000,False)
    audit=dict(ledger={},unresolved=[],phases={})
    obs={}
    for g in PHASES9:
        closed=fast(donefile(g))
        verified=fast(AUDIT/(g+'.json.gz'))
        assert verified['lock']==pin(donefile(g))
        assert closed['panel']==pin(LOCK) and closed['at']>datetime.fromisoformat(fast(LOCK)['time']).timestamp()
        blocks,summary,missing=release_part(g,closed)
        assert summary['fights']==verified['total']['battles']
        assert summary['planned']==summary['blocks']+len(missing)
        obs[g]=blocks
        audit['phases'][g]=summary
        audit['ledger'][g]=verified
        audit['unresolved'].extend(missing)
        print(g,summary['fights'],summary['failures'],flush=True)
    put(R/'observations.json.gz',obs)
    put(R/'audit.json.gz',audit)
    write_csv(R/'phases.csv',[audit['phases'][k] for k in PHASES9])
    write_csv(R/'protocols.csv',costs(obs,audit))

def tables():
    gate(500000000,False)
    p=fast(R/'partition.json.gz');d=p['db']
    lock=fast(R/'lock.json.gz')
    obs=fast(R/'observations.json.gz')
    overlap={v['id'] for v in fast(R/'keys.json.gz')['overlap']}
    stat=statistics9(obs,lock,d,overlap)
    store_tables(stat)
    store_tables(joint_tables(obs,lock,d))
    from secondary9 import secondary
    store_tables(secondary(obs,lock,d))
    from signal9 import signal_tables
    store_tables(signal_tables(obs,d,fast(R/'groups.json.gz')))
    print(next(r for r in stat['paired'] if r['panel']=='primary' and r['arm']=='M999-P' and
           r['control']=='V7' and r['run']=='mean' and r['scope']=='all'),flush=True)

if __name__=='__main__':
    gc.disable()
    for cmd in sys.argv[1:]:
        {'setup':setup_export,'observations':observations,'tables':tables}[cmd]()
