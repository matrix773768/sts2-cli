from prefix import *
import rp_seal12
def sources():
    return {f.name:sha(f) for f in HERE_N.glob('*.py')}
def jobs():
    out=[]
    for path in (ROOT,SMALL):
        rp_seal12.JOB=path
        out.extend(rp_seal12.jobs())
    assert all(t['final']==0 and not t['forced'] and t['free_min']>105000000000 for t in out)
    assert any(t['module']=='rp_complete_n' and t['exit']==0 for t in out)
    return out
def close():
    check_small();check_parent()
    r=read(RES/'rates.json');assert r['primary']['n']==LIMIT
    out=jobs();table('jobs.csv',out)
    base=read(ROOT/'start.json');plan=obj(PLAN);report=read(SMALL/'confirmation.json')
    lock=read(open_pin(report['prefix']));fixed=lock['fixed']
    assert fixed==plan['roles']['confirmation'][:LIMIT]
    both=[*ROOT.glob('confirmation/*.json.gz'),*SMALL.glob('confirmation/*.json.gz')]
    assert len(both)==len(report['raw'])==LIMIT and {int(f.name.split('.')[0]) for f in both}==set(fixed)
    for s,ref in zip(fixed,report['raw'],strict=True):assert open_pin(ref).name==f'{s}.json.gz'
    for ref in read(ROOT/'pilot.json')['raw']:open_pin(ref)
    for ref in plan['engines']:open_pin(ref)
    open_pin(plan['weight']['ckpt'])
    times=[x['wall'] for x in out if (x['module']=='rp_pairs' and x['args']=='confirmation') or x['module']=='rp_complete_n']
    assert len(times)==2
    emit('plan.json',dict(parent=plan['parent'],initial=pin(PLAN),scope=pin(SMALL/'allocation.json'),
        version=read(ROOT/'execution.json'),selected=plan['model'],weight=plan['weight'],limit=LIMIT,
        retained=len(lock['source']),new=len(lock['missing']),statistic=plan['primary'],interval=plan['interval'],
        free_min=min(x['free_min'] for x in out),jobs=len(out),after=max(x['final'] for x in out),cpu=sum(x['cpu'] for x in out),
        run_wall=sum(times),runs_per_s=LIMIT*2/sum(times),final=pin(SMALL/'confirmation.json')))
    idx=rp_seal12.entries(ROOT,('closed.json','inventory.json.gz'))
    meta=dict(files=len(idx),bytes=sum(v[0] for v in idx.values()),inventory=stable(ROOT/'inventory.json.gz',idx),
              results=rp_seal12.entries(RES,['archive.json']),source=sources(),base=BASE_ID,policy=sha(POLICY),promoted=False)
    ref=stable(ROOT/'closed.json',meta)
    emit('archive.json',dict(closed=ref,meta=meta))
def verify():
    check_parent()
    a=read(RES/'archive.json');m=read(open_pin(a['closed']))
    assert m==a['meta'] and sources()==m['source'] and m['policy']==sha(POLICY)
    assert rp_seal12.entries(RES,['archive.json'])==m['results']
    assert rp_seal12.entries(ROOT,('closed.json','inventory.json.gz'))==obj(open_pin(m['inventory']))
    print('sealed',m['files'],m['bytes'],len(jobs()),free(),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['--seal']:close()
    else:assert sys.argv[1:]==['--verify']
    verify()
