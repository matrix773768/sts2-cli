"""One issued ancestor = one transaction, even when its final battle is lost."""
from common import *
import host,spec,gc,traceback,brotli,importlib.util
_module=importlib.util.spec_from_file_location('vf_checks',H/'vf_checks.py')
checks=importlib.util.module_from_spec(_module)
_module.loader.exec_module(checks)
from host import OLD,FIX,NAT
FULL=(OLD,'FULL')
FAST=('DEV','TRAIN')
SCHEMA='verify-fast/1'
def compact(a):
    # DATA-1 L storage contract. Keep all native full checks upstream of this step.
    ww=host.lab.ww
    w=a['world']
    x=dict(a,signature=ww.sig(ww.runner.core(a)),arm='L',forced=None,model=None)
    x['query']=[dict(step=q['step'],boss=q['boss'],after=q['after'],hash=ww.sig(q),
        **({k:q[k] for k in ('offers','bundle','enchant')} if q['decision']['kind']=='card' else {}))
        for q in x.pop('inputs')]
    x['result']={k:a['result'][k] for k in ('arm','invalid','queries','steps')}
    x['world']={k:w[k] for k in ('world','steps','status','settled','maps','ov_end','ov_fights','rows','od_entries','act2_milestones','tape','hash','cards')}
    x['world']['hard']=[[z['step'],z['co']['actor'],z['co']['limit'],z['stats']['steps']] for z in w['search_log'] if 'co' in z]
    return x
def check_identity(x,task,level,version):
    assert x['schema']==SCHEMA and x['issued']==task and x['version']==version
    assert x['request']==level and x['actual']==('FULL' if level in FULL else level)
    assert x['exception'] is None and x['pending']==['block_gate']
    assert x['eligible']==('engineering' if level!='ONLINE' else 'timing-only')
    assert x['checks']==checks_for(level)
    assert len(x['items'])==task.get('battles',1)>0
    for v in x['items']:
        assert v['seed']==task['seed'] and len(v['tape'])==v['steps'] and v['steps']>0
        assert set(v['identity'])=={'actual','search','inputs','pricing','gate','ledger'}
        assert v['quotes']==v['passed']+v['rejected']
        assert v['quotes']==sum(len(row[-1]) for row in v['keys'])
        assert bool(v['train'])==(level=='TRAIN')
        assert bool(v['evidence'])==(level in FULL)
        assert not v['conditional_labels']
        if level=='TRAIN':assert v['train']['label_sha']==sig(v['labels']) and v['train']['steps']==v['steps']
        if level not in FULL and level!='TRAIN':assert v['labels'] is None
def checks_for(mode):
    return ['binding','online','quotes','digest']+(['native-actual-once'] if mode=='TRAIN' else
        ['full-actual','full-conditions','independent-reader'] if mode in FULL else [])
def evidence(a):
    p=a['proof'];r=a['result'];w=a['world']
    return sig([p['counts'],p['boundary'],p.get('trace'),p.get('settlement'),
               [v.get('proof') for k in 'bc' for z in r[k+'_receipts'] for v in z['samples']],
               [v.get('proof') for z in w.get('por',{}).get('additional',[]) for batch in z['samples'] for v in batch]])
def item(a,b,ct,level,tr):
    w=a['world'];r=a['result'];ls=checks.labels(w)
    keys=[[k,z['step'],z['entry'],[y['key'] for y in z['samples']]] for k in 'bc' for z in r[k+'_receipts']]
    keys.extend(['d',z['step'],z['entry'],[v['key'] for batch in z['samples'] for v in batch]]
        for z in w.get('por',{}).get('additional',[]))
    return dict(seed=a['seed'],status=a['status'],tape=w['tape'],steps=w['steps'],roots=len(w['search_log']),
        prefix=b['hash'] if b else None,offset=a.get('offset',0),end=sig(w['ov_end']),
        searches=r['search_steps'],keys=keys,identity=checks.signatures(a),
        quotes=ct['samples'],rejected=ct['rejected'],passed=ct['submitted'],
        b=ct['bPassed'],c=ct['cPassed'],d=ct['dPassed'],fights=len(ls),
        rooms=[[e['entry']['act'],e['room'],e['enc']] for e in w['ov_fights']],
        many=(sum(z['hp']>0 for z in w['audit_root_public']['board']['enemies']) if b else None),
        conditional_labels=False,labels=ls if level=='TRAIN' or level in FULL else None,
        train=dict(steps=tr['steps'],replay=sig(tr),label_sha=sig(ls)) if tr else None,
        evidence=evidence(a) if level in FULL else None)
def compare(x,y):
    assert x['issued']==y['issued'] and x['version']==y['version']
    for a,b in zip(x['items'],y['items'],strict=True):
        assert checks.without(a,'labels','train','evidence')==checks.without(b,'labels','train','evidence'),(
            a['seed'],a['offset'],[k for k in a['identity'] if a['identity'][k]!=b['identity'][k]])
        if a['labels'] is not None and b['labels'] is not None:assert a['labels']==b['labels']
        if a['evidence'] and b['evidence']:assert a['evidence']==b['evidence']
def full_read(a,d,j,ref):
    if d:
        x=spec.unpack(*ref)
        spec.checkall(x,spec.config('P'),True)
        host.bind3.link(d,j,x);host.bind3.obligation(x)
        assert host.review.calc(x)['ok'] and evidence(x)==evidence(a)
    else:
        y=host.reader.read_one(ref)
        assert y['verification']=='FULL' and y['battles']==len(a['world']['settled'])
def pin_file(path,root):
    return [path.relative_to(root).as_posix(),fh(path),path.stat().st_size]
def one(a,d,j,task,b,level,path):
    s=clock()
    if level in FULL:assert a['verified'] and a['verification']=='FULL'
    ct=checks.online(a,task['seed'],b)
    host.cost['online']+=clock()-s
    tr=None
    if level=='TRAIN':
        s=clock()
        tr,=host.proof('train',[host.request(a,b)])
        checks.actual(a,tr)
        host.cost['train_sec']+=clock()-s
    s=clock()
    v=item(a,b,ct,level,tr)
    host.cost['fingerprint']+=clock()-s
    rawref=None
    if level in FULL:
        s=clock()
        if d:
            f=path/f'{j}.br'
            h=put(f,brotli.compress(host.lab.encode(a),quality=4,lgwin=22))
            args=(f,h)
        else:
            f=path/'L.gz'
            h=put(f,compact(a),level=2)
            args=(task['seed'],'L',f.relative_to(host.lab.base),h,f.stat().st_size)
        rawref=[f.name,h,f.stat().st_size]
        host.cost['archive']+=clock()-s
        s=clock()
        full_read(a,d,j,args)
        host.cost['reader']+=clock()-s
    return v,rawref
def open_record(root,ref,task,level,version):
    p=root/ref['path']
    assert p.stat().st_size==ref['size'] and fh(p)==ref['hash']
    x=read(p);check_identity(x,task,level,version)
    for f,h,size in x['raw']:
        q=p.parent/f
        assert q.stat().st_size==size and fh(q)==h
    assert len(x['raw'])==(len(x['items']) if level in FULL else 0)
    return x
def produce(args):
    root,task,level,version,diag=args
    assert level in host.MODES and task['lane']==host.lane
    s=clock()
    guard(300e6)
    host.tick()
    p=root/str(task['seed'])
    assert not p.exists()
    host.capture=[] if diag and level==OLD else None
    x=dict(schema=SCHEMA,issued=task,request=level,version=version,actual='FULL' if level in FULL else level,
        checks=checks_for(level),pending=['block_gate'],exception=None,items=[],raw=[],
        eligible='timing-only' if level=='ONLINE' else 'engineering',risks=[])
    a=None
    try:
        d=host.donor(task)
        host.cost['source']=clock()-s
        for j in range(len(d['world']['settled']) if d else 1):
            t=clock()
            b=host.poentry.encounter(d,j) if d else None
            a=host.generate(task['seed'],b,level)
            host.cost['service']+=clock()-t
            v,rawref=one(a,d,j,task,b,level,p)
            if v['rejected']:x['risks'].append([j,'conditional-reject',v['rejected']])
            if v['offset']+v['steps']>=2400:x['risks'].append([j,'near-cap'])
            w=a['world']
            if w.get('unsupported'):
                # collect.rs also counts absent optional projections on ordinary
                # fixed CardReward menus. Only exempt the form qualified in pilotN2.
                known=[r['step'] for r in w['rows'] if r['ov']['kind']=='fixed'
                       and not r['opts'] and r['ov_pre']['phase']=='CardReward' and len(r['menu']) in (3,5,6)
                       and r['ov']['base']==r['action'] and r['menu'][r['action']].startswith('PickCardReward')]
                v['covered_fixed']=known
                if len(known)!=w['unsupported']:x['risks'].append([j,'unclassified-projection',w['unsupported']])
            if w.get('act2_fallbacks'):x['risks'].append([j,'act2-fallback'])
            if not b and v['steps']>=650:x['risks'].append([j,'long-tape'])
            if rawref:x['raw'].append(rawref)
            x['items'].append(v)
            if host.capture is not None:
                put(p/f'{j}-wire.gz',host.capture)
                host.capture=[]
            a=None
        if level not in FULL:assert not any(host.cost[k+'_jobs'] for k in ['settle','quotes','act','boundary','outer'])
        if level=='TRAIN':assert host.cost['train.requests']==len(x['items'])
        if level in FULL:assert host.cost['quotes_jobs']==sum(v['passed'] for v in x['items'])
        t=clock()
        f=p/'record.gz';put(f,x)
        ref=bind(f,root)
        assert open_record(root,ref,task,level,version)==x
        host.cost['record']=clock()-t
        gc.collect(0)
        produce.count=getattr(produce,"count",0)+1
        if produce.count%16==0:gc.collect()
        cost=dict(host.cost,worker=clock()-s)
        return dict(task=task,ref=ref,risks=x['risks'],units=len(x['items']),pid=os.getpid(),slot=host.lab.slot,
            quotes=sum(z['passed'] for z in x['items']),cost=cost,size=ref['size']+sum(z[2] for z in x['raw']))
    except BaseException:
        put(p/'failure.gz',dict(record=x,partial=a,trace=traceback.format_exc(),cost=host.cost,at=now()))
        raise
    finally:host.capture=None
