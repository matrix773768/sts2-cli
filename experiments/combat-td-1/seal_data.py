"""Close both linked stores after all jobs have drained. --deep performs read-only replay of hashes."""
from night import *
from rp_seal12 import entries,jobs,fileid
from resume import recover

import csv

AMENDMENT=CONTRACT.with_name('combat-data-1-night-amendment.md')
PRODUCTION={'rp_history','rp_direct','rp_recover','rp_sources','rp_trial','rp_audit','rp_fresh','rp_third','rp_trace'}
EXCLUDE=['closed.json','inventory.json.gz']

def meter(folder,pattern):
    m=[orjson.loads(row) for p in sorted(folder.glob(pattern)) for row in p.read_bytes().splitlines()]
    assert m and all(i['ac'] and i['free']>HARD for i in m)
    assert all(b['epoch']>=a['epoch'] for a,b in zip(m,m[1:]))
    return m

def union(intervals):
    n=end=0
    for a,b in sorted(intervals):
        if b<=a:continue
        n+=max(0,b-max(a,end))
        end=max(b,end)
    return n

def combine(rows):
    u=meter(JOB/'meters','*.jsonl');v=meter(X,'*.meter.jsonl')
    series=[]
    for group,cases in [('TD',u),('DATA',v)]:
        for t in cases:
            series.append(dict(group=group,at=t['at'],allocated=t['allocated'],logical=t['logical'],
                repository=t['groups'].get('repository',0),free=t['free'],files=t['n'],ac=t['ac']))
    table('meters.csv',series)
    first=AMEND['mono']-META['mono']
    end=read(X/'production-end.json')['elapsed']
    cpu=Counter();cut=datetime.strptime(AMEND['time'],'%Y-%m-%dT%H:%M:%S%z').timestamp()
    allocated=[];pre=0.;prep=0.
    for r in rows:
        a,b=(datetime.fromisoformat(r[k]).timestamp() for k in ('start','end'))
        frac=max(0,min(1,(cut-a)/max(1,b-a)))
        m=r['module'];cpu[m]+=r['cpu']
        pre+=r['cpu']*frac
        if m in PRODUCTION:
            allocated.append((max(a,cut),min(b,CUTOFF.timestamp())))
            prep+=r['cpu']*frac
    gross=sum(cpu.values());prod=sum(cpu[k] for k in PRODUCTION)
    with (RES/'train.csv').open(encoding='utf8',newline='') as stream:training=list(csv.DictReader(stream))
    seconds=(CUTOFF-START).total_seconds()-first
    info=dict(job_cpu=gross,cpu_hours=gross/3600,n=len(rows),by_module=cpu,production=prod,
        pre_revision_cpu_est=pre,post_revision_cpu_est=gross-pre,post_revision_prod_share=(prod-prep)/(gross-pre),
        production_union_s=union(allocated),time_available_s=seconds,union_share=union(allocated)/seconds,
        production_drained_at=end,ac=True,initial=META['initial'],device=read(JOB/'training/lock.json')['device'],
        train_block_wall=sum(float(v['wall']) for v in training),train_peak_bytes=max(int(v['peak_bytes']) for v in training),
        gpu_job_wall=sum(r['wall'] for r in rows if r['module'] in ('rp_train','rp_cold','rp_smoke','rp_cases')
                         or (r['module']=='rp_finish' and not r['args'])),
        min_free=min(META['initial'],min(r['free_min'] for r in rows),min(t['free'] for t in series)),
        peak_mb=max(r['peak'] for r in rows),min_commit=min(r['commit_min'] for r in rows),
        min_ram=min(r['ram_min'] for r in rows),last=max(t['at'] for t in series),
        high_water=sum(max(t['allocated']-t['groups'].get('repository',0) for t in z) for z in (u,v))+
                   max(t['repository'] for t in series),
        temporary=max(t['groups'].get('runtime',0) for t in v),
        job_samples=sum(r['samples'] for r in rows),task_max_gap=max(r['gap'] for r in rows),
        watch_samples=len(series),max_active_after=max(r['final'] for r in rows),
        failures=[r['name'] for r in rows if r['exit']],failed_cpu=sum(r['cpu'] for r in rows if r['exit']))
    assert info['min_free']>HARD and not info['max_active_after']
    return info

def rates(rows):
    timing=[]
    config=read(RES/'coverage.json')['sources']
    checks=read(RES/'verified.json')['counts']
    for k,rule in [('act','rp_direct'),('legacy','rp_recover'),('routes','rp_recover'),('diverse','rp_recover'),
                    ('paired','rp_sources'),('fresh','rp_fresh'),('third','rp_third')]:
        group=[x for x in config if x==k or (k=='third' and x.startswith('third-'))]
        t=Counter();c=Counter()
        for g in group:
            t.update(config[g]);c.update(checks[g])
        a=[r for r in rows if r['module']==rule and (rule!='rp_recover' or r['args'].split()[0]==k)]
        wall=union((datetime.fromisoformat(y['start']).timestamp(),datetime.fromisoformat(y['end']).timestamp()) for y in a)
        cpu=sum(v['cpu'] for v in a)
        timing.append(dict(group=k,jobs=len(a),wall_s=wall,cpu_s=cpu,
           allocated=c['packets']+c['assigned'],physical=t['physical'],distinct=t['unique'],usable=t['unique']-t['zero'],
           public_C=t['C'],inner_B=c['b'],inner_C=c['c'],C_per_h=t['C']*3600/cpu,rows_per_s=t['C']/wall,
           physical_per_s=t['physical']/wall,usable_per_h=(t['unique']-t['zero'])*3600/cpu))
    table('rates.csv',timing)
    with (RES/'repeat-cost.csv').open(encoding='utf8') as f:items=list(csv.DictReader(f))
    results=[]
    for mode in ('entry','common'):
        for name in ('P0','P1-MC','P1-TD'):
            sample=[r for r in items if r['mode']==mode and r['policy']==name]
            def total(k):return sum(int(r[k]) for r in sample)
            cpu=total('cpu_ns')/1e9
            results.append(dict(mode=mode,policy=name,worlds=len(sample),physical=total('physical'),rows=total('MC'),
                   nested=total('inner'),cpu_s=cpu,labels_per_core_h=3600*total('MC')/cpu,
                   physical_per_core_h=3600*total('physical')/cpu))
    table('cross-rates.csv',results)

def freeze(root):
    path=root/'inventory.json.gz'
    idx=entries(root,EXCLUDE)
    if not path.exists():put(path,idx)
    assert obj(path)==idx
    doc=dict(inventory=pin(path),files=len(idx),bytes=sum(p[0] for p in idx.values()),head=HEAD,
             end=END.isoformat(),policy=META['policy'],contract=META['contract'],amendment=AMEND['amendment'],
             confirmed=False,promotion=False)
    if not (root/'closed.json').exists():put(root/'closed.json',doc)
    assert read(root/'closed.json')==doc
    return dict(manifest=pin(root/'closed.json'),**doc)

def source_hashes():
    return {p.name:fileid(p) for p in [*sorted(HERE.glob('*.py')),HERE/'retracer.rs',CONTRACT,AMENDMENT]}

def deep():
    fixed()
    doc=read(RES/'archive.json')
    assert source_hashes()==doc['source']
    assert entries(RES,['archive.json'])==doc['results']
    for root,key in [(X,'library'),(JOB,'run')]:
        meta=doc[key].copy()
        assert read(open_pin(meta.pop('manifest')))==meta
        actual=entries(root,EXCLUDE)
        assert actual==obj(open_pin(meta['inventory']))
        assert len(actual)==meta['files'] and sum(p[0] for p in actual.values())==meta['bytes']
        print(key,meta['files'],meta['bytes'],flush=True)
    assert recover()==read(RES/'resume.json')
    assert jobs() and sha(AMENDMENT)==AMEND['amendment']
    print('verified',fileid(RES/'archive.json'),free(),now(),flush=True)

def seal():
    fixed()
    assert (JOB/'finish-watch.json').is_file() and not (JOB/'stop.json').exists()
    assert now()<END and free()>STOP and power() and sha(AMENDMENT)==AMEND['amendment']
    assert read(RES/'verified.json')['catalog']==pin(X/'catalog/release.json')
    tests=list((X/'accept').glob('smoke-release*.json'))
    assert len(tests)==1 and read(tests[0])['catalog']==pin(X/'catalog/release.json')
    emit('loader.json',read(tests[0]))
    emit('resume.json',recover())
    for name in ['production.csv','exclusions.csv','natural.csv','fresh-dev.json','fresh-dev-paired.csv']:
        assert (RES/name).is_file()
    rows=jobs()
    assert all(not r['exit'] for r in rows if r['module'] in ('rp_watch','rp_datawatch'))
    assert {'rp_watch','rp_datawatch','rp_verify','rp_review','rp_cross','rp_train','rp_audit','rp_catalog',
            'rp_finish','rp_smoke','rp_report','rp_cases','rp_proof'}<={
        r['module'] for r in rows if not r['exit']}
    table('jobs.csv',rows)
    cost=combine(rows)
    emit('cost.json',cost)
    rates(rows)
    print('jobs',len(rows),cost['cpu_hours'],cost['failures'],flush=True)
    library=freeze(X);run=freeze(JOB)
    print('frozen',library['bytes'],run['bytes'],flush=True)
    if not (RES/'archive.json').exists():
        emit('archive.json',dict(library=library,run=run,at=now().isoformat(),free=free(),
            results=entries(RES,['archive.json']),source=source_hashes(),head=HEAD))
    deep()

if __name__=='__main__':
    if sys.argv[1:]==['--deep']:deep()
    elif sys.argv[1:]==['--seal']:seal()
    else:raise SystemExit('require --deep (read only) or --seal (after shutdown)')
