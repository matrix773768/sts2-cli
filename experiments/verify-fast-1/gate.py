"""The release index, never a worker's record, is authoritative."""
from common import *
import records as rec,host,secrets
def identity(lane):
    files={p.name:fh(p) for p in H.iterdir() if p.suffix in ('.rs','.py') and p.stem in
        ('vfproof','build','vf_checks','common','host','records','gate','vf_bench','job')}
    old=read(L/'rep22-act2-0/native-query-v4/artifact.json')['act2_proof']['binary']
    assert old['sha256']=='84b2c9ae08b801ce53ab47269bd4284204fd800fc86917c2800cb60be1b6ee2d'
    pinned(old)
    artifact=read(T/'build'/host.VERSION/'meta.json')
    assert artifact['manifest']['src/bin/vfproof.rs']==files['vfproof.rs']
    base.resolve(artifact['binary'],A)
    deps={str(f.relative_to(R)):fh(f) for d in (base.HERE,base.P1P,E/'outer-data-1',E/'outer-bv-8',R/'engine/OuterRoute',E/'outer-deploy-1',E/'outer-route-1') for f in d.glob('*.py')}
    return dict(deps=sig(deps),lane=lane,producer=host.lab.engine('a2' if lane==host.FIX else 'frozen'),
        old=old,verifier=artifact['binary'],config=host.spec.config('P') if lane==host.FIX else ['L','P2','ALL',96,26121911],
        base='9a5f505aefb3e141397e75ac86c2625aee3dfa09',files=files,
        sampler=fh(D/'handoff/audit_sample.py'),schema=rec.SCHEMA,eligible_conditions=False)
def token(task):return str(task['seed'])
def lock(d,block,ids):
    names=list(map(token,ids))
    assert len(set(names))==len(names)
    h=put(d/'issued.json',dict(block=block,all=ids,at=now()))
    plan=audit_sample.draw(names,block,secrets.token_hex(32))
    put(d/'audit.json',dict(plan=plan,at=now(),issued=h))
    return plan
def schedule(d):
    issued=read(d/'issued.json')
    a=read(d/'audit.json')
    assert fh(d/'issued.json')==a['issued']
    ids=issued['all'];names=list(map(token,ids))
    plan=audit_sample.draw(names,issued['block'],a['plan']['salt'])
    assert plan==a['plan']
    return ids,plan
def clear(version):
    assert not (HOME/'halt'/version).exists(),('isolation',version)
    assert not (HOME/'stop.json').exists(),'resource pause'
def isolate(d,version,why):
    info=dict(at=now(),root=str(d.relative_to(HOME)),version=version,reason=why,scope='entire version and derivatives')
    put(HOME/'halt'/version/f'{time.time_ns()}.json',info)
    put(d/'ISOLATED.json',info)
def inspect(d,version,mode,ids,plan,rows,audits):
    assert mode in host.MODES
    expected=set(plan['random_only']) if mode in rec.FAST else set()
    index={token(r['task']):r for r in rows}
    extra={token(r['task']):r for r in audits}
    assert len(rows)==len(index)==len(ids) and len(audits)==len(extra)
    risk=set()
    for task in ids:
        k=token(task);r=index[k]
        assert r['task']==task
        x=rec.open_record(d/'main',r['ref'],task,mode,version)
        assert r['risks']==x['risks'] and r['units']==len(x['items'])
        assert r['quotes']==sum(i['passed'] for i in x['items'])
        c=r['cost']
        assert c.get('train.requests',0)==(r['units'] if mode=='TRAIN' else 0)
        assert c.get('quotes_jobs',0)==(r['quotes'] if mode in rec.FULL else 0)
        assert c.get('boundary_jobs',0)==c.get('act_jobs',0)==(r['units'] if mode in rec.FULL else 0)
        if mode=='FULL':assert c.get('paired.sampled',0)==r['quotes']
        if mode in rec.FAST and x['risks']:risk.add(k)
        if k in expected|risk:
            y=rec.open_record(d/'audit',extra[k]['ref'],task,host.OLD,version)
            rec.compare(x,y)
            assert extra[k]['cost'].get('quotes_jobs',0)==r['quotes']
    assert set(extra)==expected|risk
    return dict(uniform=sorted(expected),risk=sorted(risk),extra=sorted(risk-expected))
def admit(d,version,expected,purpose):
    clear(version)
    assert not (d/'ISOLATED.json').exists()
    r=read(d/'release.json')
    assert r['version']==version and r['request']==expected
    assert r['pending']==[] and r['purpose']==purpose and r['block']==fh(d/'block.json')
    assert expected in dict(train=['TRAIN'],development=['DEV'],confirmation=['FULL'],benchmark=host.MODES)[purpose]
    doc=read(d/'block.json')
    assert doc['mode']==expected and doc['version']==version
    assert doc['evidence']==fh(d.parent/'audit.json')
    assert doc['request']==fh(d/'request.json')
    return doc
