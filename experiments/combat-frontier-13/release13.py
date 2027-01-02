"""Local evidence hashes. Read-only verification: python -B release13.py verify."""
from base13 import *
def entries():
    for b in (W,H,E):
        for p in sorted(b.rglob('*')):
            # Windows rejects reads of our own locked byte even through another
            # handle. The live, empty lock is synchronization only, never evidence.
            if p==W/'writer.lock':
                assert p.stat().st_size==0
                continue
            if p in (W/'closed.json',W/'release.json'):continue
            assert p.resolve().is_relative_to(b) and not p.is_symlink()
            if p.is_file():
                assert '.part'not in p.name and p.suffix!='.pyc'
                yield p.relative_to(ROOT).as_posix(),[digest(p),p.stat().st_size]
def verify():
    assert __debug__ and digest(W/'release.json')==stage('closed')['manifest']
    lock=stage('release');assert lock['head']==HEAD and lock['plan']==PLAN and lock['source']==SEAL
    assert lock['entries']==dict(entries())
    assert digest(D/'release.json')==SEAL and sig(read(D/'plan.json')['contract'])==PLAN
    print(stage('closed'))
def meter():
    steps=[]
    for p in sorted((W/'meter').glob('*.jsonl')):
        a=[orjson.loads(x)for x in p.read_bytes().splitlines()];r=a[-1]
        assert r['drained'] and r['active']==0 and r['exit']is not None
        assert all(t['ac']==1 and t['ram']>3500000000 and t['free']>72*GB and t['commit']<.85 for t in a)
        steps.append(dict(start=a[0]['at'],end=r['at'],args=r['args'],log=p.name,
            seconds=r['elapsed']-a[0]['elapsed'],cpu=r['cpu'],peak=r['peak'],free=min(t['free']for t in a),status=r['exit']))
    return sorted(steps,key=lambda x:x['start'])
def check():
    from ast import parse
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')=='research/m1-rep-9d2a'
    for p in E.glob('*.py'):parse(p.read_text(encoding='utf-8'),str(p))
    assert all(p.suffix in ('.py','.rs') or p.name=='.gitattributes'for p in E.iterdir())
    assert all(stage(n)['head']==HEAD for n in ('models','wire','challenge','scored','natural_results','drawB','live_clock',
           'clock_fix','choices','full','control','paired','recount','reload','done_cost','done_actual','done_ticket','done_whole'))
    assert digest(W/'predictions.jsonl')==stage('scored')['jsonl']
    assert stage('full')['counts']['submitted']==462 and stage('full')['counts']['tamper']==3
    assert stage('paired')['result']['rows']==9600
    assert stage('control')['protect']==stage('start')['protected']
    assert len(read(W/'checked/replica.gz')['items'])==48
    assert read(W/'checked/tickets.gz')['stats']['tickets']==1680
    assert len(read(W/'checked/cost.gz')['proof'])==154
    for name in ('examples','swing','order','reach','arrivals'):assert read(W/f'checked/{name}.gz')
    arrival=read(W/'checked/arrivals.gz')
    assert not arrival['cases'] and arrival['counter']['full/ok']==arrival['counter']['applicable']
    assert stage('cost_control')['previous']==digest(W/'checked/cost.gz')
    assert stage('raw_cost')['samples']==9600 and set(stage('raw_cost')['us'])=={'0','1','4','16'}
    assert len(stage('full')['aliases'])==51 and len(stage('reload')['windows'])>=2
    assert stage('challenge')['n']==24 and len(stage('wire')['results'])==4
    assert stage('clock_fix')['fixed_exposure']==0 and stage('clock_fix')['models']==digest(W/'models.json')
    assert all(stage('models')['weights'][key]['step']==8192 for key in ('H1313','M1313','H1314','M1314'))
    assert stage('done_whole')['stamp']['at']<stage('time_rule')['stamp']['at']
    assert stage('choices')['stamp']['at']<stage('done_ticket')['stamp']['at']
    for k in ('actual','ticket','whole'):
        workers=[read(p)for p in (W/'workers').glob(k+'_*.gz')]
        assert all(not w['ident']['denied'] for w in workers)
        assert sorted(i for w in workers for i in w['ids'])==list(range(154 if k=='whole'else 96))
    for k in ('fixed','whole'):assert read(W/f'outcome/{k}.gz')['pairs']
    for a in ('Plan','H0','H16'):
        for r in read(W/'exercise0.gz')['items'].values():
            assert r[a]['base']['picks'][0]==r[a]['alt']['picks'][0]
    for k in ('whole','cost','actual','ticket'):
        assert [digest(W/k/f'{i:03d}.gz')for i in range(154 if k in ('whole','cost')else 96)]==stage('done_'+k)['files']
    steps=meter()
    print(len(steps),sum(t['cpu']for t in steps),max(t['peak']for t in steps),min(t['free']for t in steps),stamp())
    return steps
def close():
    from job13 import writer
    with writer():
        jobs=check()
        replay=dict(cwd=str(E),command='python -B -u job13.py <module> <method> [args...]',jobs=jobs,
            verify='python -B release13.py verify',paired=stage('paired')['argv'],
            env=dict(OMP_NUM_THREADS=1,OPENBLAS_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONUTF8=1),
            scope='Local only. The sealed folder rejects production calls. For fresh runs provision a new empty sibling lab with a verified brief, change W and H together. Historical inputs remain read-only. Use the successful run order, one nativecase13 draw, no failed diagnostic iterations. clock_fix and depth0 are migration attestations, not new model selections.')
        table=dict(entries())
        freeze('release',entries=table,plan=PLAN,source=SEAL,replay=replay)
        freeze('closed',manifest=digest(W/'release.json'),count=len(table),bytes=sum(v[1]for v in table.values()),plan=PLAN,source=SEAL)
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    {'verify':verify,'close':close,'check':check}[sys.argv[1]]()
