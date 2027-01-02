"""Reconcile actual NTFS allocation, exposures, retries and nonoverlapping wall clocks."""
from contract2 import *
from bisect import bisect_left
from collections import Counter
def logs():
    bytag={};jobs=[];idle=[]
    for p in (W/'meter').glob('*.jsonl'):
        trace=[orjson.loads(x)for x in p.read_bytes().splitlines() if x.endswith(b'}')]
        if not trace:continue
        first,z=trace[0],trace[-1]
        if not z.get('drained'):
            assert z['args'][0]in ('account2','seal2')
            continue
        assert not z['active']
        j=dict(from_s=first['elapsed'],to_s=z['elapsed'],name=p.name,args=z['args'],
               cpu=z['cpu'],peak=z['peak'],minimum_B=min(q['free']for q in trace),
               min_ram=min(q['ram']for q in trace),max_commit=max(q['commit']for q in trace),
               changes=first['free']-min(q['free']for q in trace),processes=z['processes'],exit=z['exit'])
        jobs.append(j)
        if j['args'][0]=='produce2':
            tag=j['args'][1]
            assert tag not in bytag
            bytag[tag]=j
    jobs.sort(key=lambda x:x['from_s'])
    return jobs,bytag
def allocated():
    """Charge only retained files. No compressed credits, no directory estimates."""
    group=defaultdict(Counter);seen=set();bills=[];n=0
    for root in [W,H,E]:
        for p in root.rglob('*'):
            if not p.is_file():continue
            s=p.stat();ident=(s.st_dev,s.st_ino)
            if ident in seen:continue
            seen.add(ident);n+=1
            assert root in p.resolve().parents and not p.is_symlink()
            rel=p.relative_to(root).parts;prefix=rel[0]if root==W else ('host' if root==H else 'code')
            size=alloc(p);group[prefix].update(count=1,logical=s.st_size,allocated=size)
            if prefix in ('host','incidents','runs','errors','meter','transport','stage'):
                bills.append((s.st_mtime-START['t0'],size))
    return dict(group),sorted(bills)
def evidence():
    guard(120_000_000,195)
    start=elapsed()
    jobs,bytag=logs()
    groups,bills=allocated()
    acc=Counter();stamps=[];prod=[];smoke=Counter();fail=Counter();replay=Counter()
    scopes=defaultdict(Counter);timings=[];phases=[];stops=Counter();duplicates=Counter()
    times=[p[0]for p in bills]
    for tag,job in sorted(bytag.items(),key=lambda x:x[1]['from_s']):
        path=W/'runs'/tag
        if not(path/'open.json').exists():continue
        spec=read(path/'open.json')['spec']
        batches=[read(p)for p in sorted(path.glob('[0-9]*.json'))]
        if not spec['publish']:
            for v in batches:
                cell=spec['source']
                smoke.update({cell:v['attempts']})
                for k,n in v['cells'].items():duplicates[cell+'/'+k]+=n
            continue
        prod.append(job)
        t0,t1=job['from_s'],job['to_s']
        if not batches:continue
        stamps.extend([t0,t1])
        ends=[x['end_s']for x in batches]
        extras=[0]*len(ends)
        for t,size in bills[bisect_left(times,t0):bisect_left(times,t1+.002)]:
            extras[min(bisect_left(ends,t),len(extras)-1)]+=size
        rows=[]
        for v,extra in zip(batches,extras,strict=True):
            key=spec['source'];label=key+'/'+v['config']
            for k in ('attempts','verified','with_c','new_ancestors','train_c','persistent_B','seconds','cpu','active','proof','plan','failed'):
                scopes[key][k]+=v[k];acc[k]+=v[k]
            scopes[key]['charged_B']+=extra
            for k,n in v['cells'].items():scopes[key][k]+=n
            receipt=read(W/'shards'/v['published']/'receipt.gz')
            if receipt['failed']:
                for x in receipt['failed']:
                    replay[key]+=x['try_no']==0
                    if x['try_no']==1:fail[key]+=1
            config=label+'/'+sig(v['cells'])[:12]
            compact={k:v[k]for k in ('start_s','end_s','verified','new_ancestors','with_c','train_c','attempts','published')}
            compact.update(config=config,persistent_B=v['persistent_B']+extra,cells=v['cells'])
            if not rows or rows[-1][-1]['config']!=config:rows.append([])
            rows[-1].append(compact)
        timings.extend(rows)
        phases.append(dict(tag=tag,brief=spec,first_s=ends[0]-t0,warm_s=batches[0]['start_s']-t0,
          drain_s=t1-ends[-1],cpu=job['cpu'],peak=job['peak'],train_c=sum(x['train_c']for x in batches),
          verified=sum(x['verified']for x in batches),ancestors=sum(x['new_ancestors']for x in batches),
          wall=t1-t0,p95_plan=max(v['p95']for v in batches)))
    assert acc['persistent_B']==groups['shards']['allocated']
    assert all(a['to_s']<=b['from_s'] for a,b in zip(prod,prod[1:]))
    assert sum(fail.values())==acc['failed']
    assert digest(W/'brief/meter.py')=='8a70de7ce438999dfc89789fcb9fbba6bdb17f0805eadc4ea5e400b2f76471a5'
    sys.path.insert(0,str(W/'brief'));import meter
    forecasts=[]
    obs=stamp()
    for rows in timings:
        obj=dict(config=rows[0]['config'],elapsed_s=obs['elapsed'],tail_s=2100,free_B=obs['free'],
                 reserve_B=75*GB,other_peak_B=1_300_000_000,batches=rows)
        if len(rows)>=3:forecasts.append(meter.forecast(obj))
    for p in sorted((W/'incidents').glob('*.json')):
        x=read(p);e=x['error']
        kind='public mismatch'if 'f.view().combat' in e else 'closed pipe'if 'Invalid argument'in e else 'sender verification'if 'evidence7.py'in e else 'other'
        stops[kind]+=1
    no_output=[]
    for path in (W/'runs').glob('*'):
        if not path.is_dir():continue
        for p in path.glob('assign-*.gz'):
            if not (path/(p.stem[7:]+'.json')).exists():
                no_output.append([path.name,p.name,read(p)['source'],len(read(p)['indices'])])
    physical_total=sum(g['allocated']for g in groups.values())
    wall=sum(z['to_s']-z['from_s'] for z in prod)
    add=dict(physical=physical_total,change=START['free']-obs['free'],unattributed_volume_change=START['free']-obs['free']-physical_total,
        retained_shards_per_C=acc['persistent_B']/acc['train_c'],aggregate_per_C=physical_total/acc['train_c'],
        production_jobs_s=wall,production_cpu=sum(z['cpu']for z in prod),
        production_net=acc['train_c']/wall,day_net_at_observation=acc['train_c']/obs['elapsed'],
        job_cpu_total=sum(z['cpu']for z in jobs),min_drive=min(z['minimum_B']for z in jobs),peak_job=max(z['peak']for z in jobs),
        min_ram=min(z['min_ram']for z in jobs),max_commit=max(z['max_commit']for z in jobs),compressed_old_B=0,
        longest_job_drive_drop=max(z['changes']for z in jobs))
    return dict(jobs=jobs,periods=timings,forecasts=forecasts,phases=phases,groups=groups,sources=scopes,completed=acc,
        temporary_failures=fail,retried=replay,incidents=stops,incomplete=no_output,controls=smoke,control_cells=duplicates,
        physical=add,at=obs,measurement_s=elapsed()-start)
def run():
    e=evidence()
    publish(W/'accounts'/f'{time.time_ns()}.gz',e)
    print(e['completed'],e['physical'],e['incomplete'],e['incidents'],e['measurement_s'],flush=True)
