"""Finalize this job only. No worker may be active when this starts."""
from extra13 import extend,NOTE
extend()
from lab13b import *
from rp_table12 import RES,emit,publish,table
from rp_seal12 import entries,jobs,fileid
from collections import Counter
import gc

def ledger():
    rows=jobs()
    for row in rows:
        row['launcher']=row['module']
        if row['module']=='rp_extended13':
            row['module'],_,row['args']=row['args'].partition(' ')
    assert sha(NOTE)=='9ddbae29e710bd10053ff32a335a63f67fb8bcefd64d507f28b6e476cff4a169'
    publish('additional-time.json',NOTE.read_bytes())
    done={(v['module'],' '.join(v['args'].split())) for v in rows if not v['exit']}
    for line in ['rp_panels13 train','rp_panels13 evaluation','rp_order13','rp_fit13 train',
                 'rp_scores13 lock','rp_fights13 A B TA TB','rp_scores13 verify','rp_meter13',
                 'rp_report13','rp_profile13']:
        module,_,args=line.partition(' ')
        assert (module,args) in done,(module,args)
    assert {k for name,args in done if name=='rp_review13' for k in args.split()}=={'history','weights','inputs','origins'}
    by=Counter()
    for x in rows:by[x['module']]+=x['cpu']
    table('jobs.csv',rows)
    snapshots=[orjson.loads(line) for p in sorted((JOB/'meters').glob('*.jsonl')) for line in p.read_bytes().splitlines()]
    assert all(t['ac'] for t in snapshots)
    table('meters.csv',[dict(at=t['at'],allocated=t['allocated'],logical=t['logical'],free=t['free'],n=t['n'],
           active=[x.split('-')[0] for x in t['active']],external=t.get('external_net_Bps'),busy=t.get('busy',0)) for t in snapshots])
    phases=[]
    rules=read(RULE)
    checks=fast(JOB/'second/coverage-TB.json')
    assert [c['phase'] for c in checks]==rules['phases']
    for c in checks:
        phase=c['phase']
        path=JOB/'batches'/(phase+'.json.gz')
        z=fast(path)
        assert z['complete'] and z['lock']==c['locked'] and c['seen']==pin(path)
        assert c['complete']==z['total']['battles'] and c['missing']==z['total'].get('unresolved',0)
        assert c['B']==z['total']['B'] and c['C']==z['total']['C']
        assert z['n']==c['shards']
        side=fast(open_pin(c['audit']))
        phases.append(dict(phase=phase,questions=c['questions'],keys=c['keys'],collisions=c['bumped'],shards=z['n'],
              workers=z['workers'],scheduled=z['scheduled'],missing_shards=c['missing'],wall=z['wall'],
              rate=c['complete']/z['wall'],second_s=side['seconds'],**z['total'],
              design=z['lock']['sha256'],batch=sha(path),audit=c['audit']['sha256']))
    table('batches.csv',phases)
    assert sum(q['scheduled'] for q in phases[3:])<=82800
    assert sum(q['scheduled'] for q in phases[4:])<=34816
    fits=fast(JOB/'model/finished.json.gz')
    lock=fast(JOB/'model/predictions.json.gz')
    evidence=fast(JOB/'training/legacy.json.gz')
    emit('identity.json',dict(old={k:evidence[k] for k in ['B','C','battles','count','wall']},
              scores=sha(JOB/'model/predictions.json.gz'),locked=lock['locked'],weights=lock['predicted']['weights'],
              inputs={k:dict(input=z['input'],layout=z['layout']) for k,z in lock['predicted']['data'].items()},
              ordered=fits['order']['sha256'],training_end=fits['end'],public=lock['predicted']['source']['sha256'],
              hardware={k:sha(JOB/k/'backend.json') for k in ['stage2','stage7b','stage8b']}))
    cpu=sum(by.values())
    summary=dict(total_cpu=cpu,cpu_hours=cpu/3600,by_module=by,n=len(rows),
        failures=[t['name'] for t in rows if t['exit']],failed_cpu=sum(t['cpu'] for t in rows if t['exit']),
        power_ac=True,first=read(JOB/'start.json')['free'],train_gpu_bytes=fits['peak'],
        available_min=min(min(v['free_min'] for v in rows),min(t['free'] for t in snapshots)),
        task_samples=sum(x['samples'] for x in rows),meter_samples=len(snapshots),peak_allocated=max(t['allocated'] for t in snapshots),
        peak_logical=max(t['logical'] for t in snapshots),commit_free_min=min(x['commit_min'] for x in rows),
        ram_free_min=min(x['ram_min'] for x in rows),max_job_gap=max(t['gap'] for t in rows),
        max_active_after=max(x['final'] for x in rows),final_meter=snapshots[-1]['at'])
    pause=read(JOB/'resumption.json')
    assert pause['fingerprint']==sha(JOB/'paused-by-meter.json')
    assert pause['lock']==sha(JOB/'design/K1-questions.json.gz')
    assert min(pause['observed'])>pause['required']
    assert summary['available_min']>100000000000
    assert all(r['free_min']>FLOOR+SAFE+EXTERNAL for r in rows if r['module']!='rp_meter13')
    assert sum(r['name']==pause['job'] and r['exit']==1 for r in rows)==1
    assert all(r['start']>=pause['resume'][:19] or r['end'][:19]<=pause['resume'][:19] for r in rows)
    from hashlib import sha256
    b=fast(JOB/'batches/K1.json.gz')
    cached=sorted(b['refs'][:pause['prefix']],key=lambda f:f['path'])
    assert sha256(''.join(f['sha256'] for f in cached).encode()).hexdigest()==pause['receipt_sha256']
    emit('resumption.json',pause)
    emit('cost.json',summary)
    return summary

def seal():
    assert RES==OUT and (JOB/'finish-watch.json').exists()
    assert not any((JOB/f).exists() for f in ['stop.json','closed.json','fallback.json'])
    gate(0,False)
    verify()
    rules=read(RULE)
    for k,h in rules['reference'].items():assert sha(DIR/'reference'/k)==h
    for k,h in rules['scripts'].items():assert sha(DIR/k)==h
    assert rules['plan']==pin(PLAN)
    assert sha(RULE)==read(OUT/'summary.json')['rule']
    assert rules['head']==subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==HEAD
    assert read(JOB/'start.json')['clean']
    for name in ['summary.json','held.npz','transfer.npz','legacy_integrity.json','origins.csv','profiles.csv',
             'curves.csv','fits.csv','checkpoints.csv','paired_worlds.csv','absolute.csv','tree.csv',
             'denominators.csv','missing.csv','membership.json.gz','roots.json.gz','scale.png','updates.png']:
        assert (OUT/name).is_file(),name
    publish('rules.json',RULE.read_bytes())
    publish('partition.json',PLAN.read_bytes())
    cost=ledger()
    code={p.name:fileid(p) for p in sorted(DIR.glob('*.py'))}
    emit('sources.json',code)
    emit('manifest.json',{n:x[1] for n,x in entries(OUT,['manifest.json']).items()})
    print('ledger',cost['cpu_hours'],cost['available_min'],cost['failures'],flush=True)
    index=entries(JOB,['closed.json','inventory.json.gz'])
    inv=JOB/'inventory.json.gz'
    if not inv.exists():put5(inv,index)
    assert fast(inv)==index
    print('inventory',len(index),fileid(inv),flush=True)
    del index
    gc.collect()
    _,alloc=measure({})
    assert not alloc.get('busy')
    verify()
    assert now()<END and power() and shutil.disk_usage(JOB).free>FLOOR+SAFE+EXTERNAL
    info=dict(base=HEAD,start=START.isoformat(),end=now().isoformat(),elapsed_monotonic=time.monotonic()-read(JOB/'timing.json')['mono'],
         active_after=0,automatic_promotion=False,manifest=fileid(OUT/'manifest.json'),inventory=fileid(inv),
         contract=sha(CONTRACT),policy=sha(POLICY),rules=sha(RULE),allocation_before_close=alloc,
         free=shutil.disk_usage(JOB).free,cost=cost,code=code)
    info['extension']=sha(NOTE)
    assert info['elapsed_monotonic']<10800+read(NOTE)['terms']['seconds']
    put5(JOB/'closed.json',info)
    print('closed',info['end'],info['free'],alloc['allocated'],info['manifest'],sha(JOB/'closed.json'),flush=True)
if __name__=='__main__':seal()
