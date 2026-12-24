"""Shared strict CLI via job.py. Registration, pool, release, downstream access and cold drills."""
from common import *
import argparse,secrets,traceback
import vf_bench as bench,host,gate,records as rec
CFG=read(H/'profiles.json')
assert CFG['schema']==rec.SCHEMA and CFG['purposes']=={'development':'DEV','train':'TRAIN','confirmation':'FULL'}
assert CFG['denominator']==32 and CFG['minimum_free_bytes']==70000000000 and CFG['conditions_as_labels'] is False
def check_tasks(tasks,lane):
    assert lane==host.FIX
    assert tasks and all(t['lane']==lane and type(t['seed'])==int and 0<=t['seed']<2**32 for t in tasks)
    assert len(set(map(gate.token,tasks)))==len(tasks)
    for t in tasks:
        assert t['tag'] in ['Dfight','Droot'] and type(t['i'])==int and t['i']>=0
        assert host.order(lane,t['tag']=='Droot',1,t['i'])[0]==t
def check_cert(lane):
    assert lane==host.FIX
    cert=read(D/'qualification.json')
    version=sig(gate.identity(lane))
    assert cert['profiles']==fh(H/'profiles.json') and cert['launcher']==fh(H/'recover.py')
    assert cert['versions'][lane]==version
    assert cert['audit']==fh(T/'independent.json') and cert['matrix']==fh(HOME/'regression/fixed-gates/regression.json')
    assert cert['isolation']==fh(HOME/'regression/fixed-isolation/passed.json')
    assert cert['recovery'][lane]==fh(T/('restore-'+lane)/'restored.json')
    gate.clear(version)
    return version
def consume(folder,purpose):
    """Only this published envelope is consumable. No conditional values escape as training labels."""
    lane=read(folder/'start.json')['lane']
    v=check_cert(lane);m=CFG['purposes'][purpose]
    assert bench.validate(folder)==v
    d=folder/'b0'/m
    try:
        marker=read(folder/'usable.json')
        assert marker['purpose']==purpose and marker['hash']==fh(d/'release.json')
        assert marker['quality']==m and marker['plan']==fh(folder/'plan.json')
        doc=gate.admit(d,v,m,purpose)
        tasks,plan=gate.schedule(d.parent)
        assert gate.inspect(d,v,m,tasks,plan,doc['rows'],doc['audits'])==doc['coverage']
        for r in doc['rows']:
            x=rec.open_record(d/'main',r['ref'],r['task'],m,v)
            yield dict(seed=x['issued']['seed'],actual=m,request=m,checked=x['checks'],
                sampled=gate.token(r['task']) in doc['coverage']['uniform'],risk=x['risks'],
                eligibility=purpose,pending=[],exception=None,source=r['ref'],
                training=[z['labels'] for z in x['items']] if m=='TRAIN' else None,
                actions=[z['tape'] for z in x['items']])
    except BaseException as e:
        if isinstance(e,Exception) and (folder/'usable.json').exists() and read(folder/'usable.json')['purpose']==purpose:
            gate.isolate(d,v,traceback.format_exc())
        raise
def drill(tag,lane,origin):
    t=clock()
    folder=T/tag;source=T/origin
    assert read(source/'start.json')['lane']==lane
    v=bench.validate(source)
    assert lane==host.FIX and origin=='checkF'
    pool0=[]
    excluded={s for f in source.glob('b*/TRAIN/block.json') for k in ('uniform','risk') for s in read(f)['coverage'][k]}
    for f in source.glob('b*/TRAIN/block.json'):
        doc=read(f)
        if doc['reverse']:continue
        pool0.extend((r['task'],f.parent.parent.name) for r in doc['rows'] if gate.token(r['task']) not in excluded)
    draw=secrets.SystemRandom().sample(sorted(pool0,key=lambda u:u[0]['seed']),4)
    tasks=[task for task,_ in draw]
    assert bench.plan(folder,lane,[tasks],4,'cold-recovery')==v
    put(folder/'restore-plan.json',dict(from_panel=origin,items=draw,at=now()))
    dest=folder/'b0'/host.OLD
    try:
        with bench.pool_at(folder,4) as p:bench.block(p,dest,v,host.OLD,4)
        items=[]
        for task,block in draw:
            def original(d):
                x=gate.admit(d,v,d.name,'benchmark')
                r,=[r for r in x['rows'] if r['task']==task]
                return rec.open_record(d/'main',r['ref'],task,d.name,v)
            y=original(dest)
            for m in host.MODES:rec.compare(original(source/block/m),y)
            items.append([task['seed'],len(y['items']),sig([z['identity'] for z in y['items']])])
        put(folder/'restored.json',dict(version=v,items=items,at=now(),seconds=clock()-t))
        print('cold recovery',lane,len(items),sum(x[1] for x in items))
    except BaseException:
        gate.isolate(folder,v,traceback.format_exc());raise
def run(*args):
    parser=argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('lane',choices=['fixed'])
    parser.add_argument('purpose',choices=[*CFG['purposes'],'drill'])
    parser.add_argument('--panel')
    parser.add_argument('--roster',type=Path)
    parser.add_argument('--example',action='store_true')
    o=parser.parse_args(args)
    assert o.name.replace('-','').isalnum() and len(o.name)<=45
    if o.purpose=='drill':
        assert not (T/'closed.json').exists() and read(T/'resume-fixed.json')['fixed_version']==sig(gate.identity(host.FIX))
        assert o.panel=='checkF'
        return drill(o.name,o.lane,o.panel)
    level=CFG['purposes'][o.purpose]
    v=check_cert(o.lane)
    assert o.example != bool(o.roster)
    tasks=host.order(o.lane,True,8) if o.example else read(o.roster)
    check_tasks(tasks,o.lane)
    folder=HOME/'sessions'/o.name
    assert bench.plan(folder,o.lane,[tasks],CFG['workers'],'engineering-'+o.purpose)==v
    block=folder/'b0'/level
    print(o.purpose,level,read(folder/'identity.json')['producer'],flush=True)
    with bench.pool_at(folder,CFG['workers']) as pool:
        result=bench.block(pool,block,v,level,CFG['workers'],o.purpose)
    assert bench.validate(folder)==v
    put(folder/'usable.json',dict(hash=fh(block/'release.json'),purpose=o.purpose,quality=level,
            plan=fh(folder/'plan.json'),at=now(),scope='isolated; no automatic import'))
    view=list(consume(folder,o.purpose))
    assert len(view)==len(tasks)
    summary=bench.first_block(folder,block)
    doc=read(block/'block.json')
    summary.update(audit_binary=read(folder/'identity.json')['old'],measured=result,scope='main native counters; frozen audit separate',
        frozen_audit_proofs=sum(v for k,v in doc['audit']['cost'].items() if k.endswith('_jobs')),
        audit_ancestors=doc['audit']['n'],triggers=[r['risks'] for r in doc['rows'] if r['risks']],
        seconds_per_usable=1/result['rate'])
    put(folder/'first-block.json',summary)
    print(summary)
