"""Close an immutable attempt after all managed jobs drain. Never starts a worker."""
from session import *
from rp_seal12 import entries,jobs,fileid
import re
EXCLUDE=('inventory.json.gz','closed.json')
def sources():
    return {p.relative_to(REPO).as_posix():fileid(p) for p in [*T.glob('*.py'),*(T/'reference').iterdir(),DOC,
                DOC.with_name('combat-train-1-design.md'),T/'README.md',T/'.gitattributes']}
def audit(idx):
    identity();verify_code(read(LOCK)['code'])
    assert read(LOCK)==read(P/'plan.json')
    todo={}
    def walk(v):
        if isinstance(v,dict):
            if {'path','sha256','bytes'}<=v.keys():
                a=v['path'];expected=[v['bytes'],v['sha256']]
                assert todo.setdefault(a,expected)==expected
            else:
                for x in v.values():walk(x)
        if isinstance(v,list):
            for x in v:walk(x)
    for name in ('start.json','domains.json.gz','inputs.json','orders.json','locked.json','cold.json','trained.json',
                 'played.json','frozen.json.gz','eligible.json.gz','checked.json.gz','pilot/parents.json.gz',
                 'confirmation/parents.json.gz','pilot/gate.json','raw-proof.json','ledger.json.gz','proof.json.gz'):
        walk(obj(R/name))
    for path in P.glob('*.json'):
        if path.name!='archive.json':walk(read(path))
    for path in (R/'pilot').glob('native*/*.json'):walk(read(path))
    for path in (R/'train').glob('*/*/block.json'):walk(read(path))
    q=read(POLICY)
    for v in [q['engine'],q['jb'],q['b40'],*q['outside'].values()]:
        assert fileid(ASSET/v['path'])==v['sha256']
    for key,v in todo.items():
        p=ASSET/key
        if R in p.parents:assert idx[p.relative_to(R).as_posix()]==v,key
        else:assert [p.stat().st_size,fileid(p)]==v,key
    assert len(read(R/'trained.json')['all'])==len(list((R/'train').glob('*/*/block.json')))==1536
    assert read(P/'verified.json')['battles']==13312 and read(P/'targets.json')['labels']==62914560
    return len(todo)
def measure():
    assert rp_seal12.JOB==J
    rows=jobs()
    assert all(x['final']==x['forced']==0 for x in rows)
    assert {'rp_monitor','rp_domains','rp_input','rp_pack','rp_pilot','rp_fast','rp_native','rp_draw','rp_gate',
          'rp_fit','rp_cold','rp_donors','rp_collect','rp_play','rp_prove','rp_stats','rp_validate','rp_menu',
          'rp_report','rp_replay','rp_export','rp_eligibility','rp_charts','rp_lock'}<={x['module'] for x in rows if not x['exit']}
    assert len(rows)==len(list((J/'tasks').iterdir()))
    series=[orjson.loads(v) for p in sorted(R.glob('meter-*.jsonl')) for v in p.read_bytes().splitlines()]
    assert all(v['ac'] for v in series)
    assert min(x['free'] for x in series)>105000000000
    table('jobs.csv',rows)
    table('meters.csv',[dict(time=v['time'],elapsed=v['elapsed'],free=v['free'],allocated=v['allocated'],
                    logical=v['logical'],n=v['n'],active=[w.split('-')[0] for w in v['active']]) for v in series])
    sizes=Counter()
    for v in series:
        for k,b in v['groups'].items():sizes[k]=max(sizes[k],b)
    return dict(first_free=META['first_free'],free_min=min(min(v['free'] for v in series),min(t['free_min'] for t in rows)),
        logical_peak=max(v['logical'] for v in series),allocated_peak=max(v['allocated'] for v in series),peaks=sizes,
        watch_samples=len(series),samples=sum(x['samples'] for x in rows),gpu=read(open_pin(read(LOCK)['gpu']))['device'],
        training_peak=read(R/'trained.json')['peak'],training_reserved=read(R/'trained.json')['reserved'],
        train_s=read(R/'trained.json')['elapsed'],play_s=read(R/'played.json')['seconds'],job_cpu=sum(x['cpu'] for x in rows),
        job_count=len(rows),active_after=max(x['final'] for x in rows),failed=[x['name'] for x in rows if x['exit']],
        gap=max(x['gap'] for x in rows),ac=True,commit_min=min(x['commit_min'] for x in rows),ram_min=min(x['ram_min'] for x in rows))
def deep():
    a=read(P/'archive.json')
    assert a['source']==sources()
    assert a['light']==entries(P,['archive.json'])
    assert read(open_pin(a['closed']))==a['index']
    idx=obj(open_pin(a['index']['inventory']))
    assert entries(R,EXCLUDE)==idx
    assert a['index']['verified_paths']==audit(idx)
    assert all(x['final']==0 for x in jobs())
    print('verified',len(idx),a['index']['bytes'],fileid(P/'archive.json'),stamp(),flush=True)
def seal():
    guard(late=True)
    assert (J/'finish-watch.json').is_file()
    cost=measure();emit('resources.json',cost)
    print('cost',cost,flush=True)
    src=sources();idx=entries(R,EXCLUDE);count=audit(idx)
    meta=dict(inventory=stable(R/'inventory.json.gz',idx),files=len(idx),bytes=sum(t[0] for t in idx.values()),verified_paths=count,
              base=META['head'],contract=sha(DOC),policy=sha(POLICY),catalog=pin(RELEASE),research_only=True,promoted=False)
    closed=stable(R/'closed.json',meta)
    emit('archive.json',dict(index=meta,source=src,closed=closed,light=entries(P,['archive.json']),sealed=stamp()))
    deep()
if __name__=='__main__':
    import rp_seal12
    if sys.argv[1:]==['--deep']:deep()
    elif sys.argv[1:]==['--seal']:seal()
    else:raise SystemExit('select --deep or --seal')
