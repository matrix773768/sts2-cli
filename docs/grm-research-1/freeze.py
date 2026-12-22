"""Seal all candidates exactly once. 'check' has no vault access and creates no exam."""
from exam_spec import *
def prepare():
    p=check();m=js('candidate-lock.json')
    assert m['plan']==fh('plan.json')
    assert all(fh(k)==v for k,v in m['files'].items())
    assert m['steps']==p['steps'] and m['seeds']==p['seeds']and m['flat_adapt']=='mild'
    cfg=dict(plan=fh('plan.json'),selection=fh('candidate-lock.json'),arms=[m['reference'],m['primary'],m['additional']],seeds=p['seeds'],steps=p['steps'],words=list(map(str,range(12,18))),doses=p['shots'],limits=p['budget'],tier='full')
    assert cfg['arms']==['flat','bind','bind96']and len(cfg['seeds'])==7 and len(cfg['steps'])==5
    paths={};receipts={}
    def add(f,extra=False):
        d=fh(f)
        (receipts if extra else paths)[f.relative_to(D).as_posix()]=d
        return d
    for arm,seed,step in loops(cfg):
        if arm=='flat':
            d=D/'learn/flat'/str(seed)
            r=js(d/'recipe.json');add(d/'recipe.json',True)
            assert (r['phase'],r['seed'],r['plan'],r['updates'],r['tag'])==('confirm',seed,cfg['plan'],p['updates'],'flat')
            assert all(fh(k)==v for k,v in r['files'].items())
            a=d/(str(step)+'.json');add(a,True)
            rec=js(a)
            assert rec['step']==step and rec['sha']==add(d/(str(step)+'.pt'))
        else:
            cap=32 if arm=='bind96'else 0
            f=D/'bind'/str(cap)/str(seed)/('%05d.json'%step)
            add(f);b=js(f)
            assert (b['step'],b['cap'],b['seed'])==(step,cap,seed) and b['weights']==sha(raw(b['model']))
            assert all(fh(k)==v for k,v in b['files'].items())
    assert len(paths)==105
    files=set(p['files'])|set(m['files'])|set('plan.sha256 candidate-lock.json keeper.py exam_spec.py respond.py judge.py audit_exam.py statistics_exam.py post_exam.py freeze.py'.split())
    return dict(**cfg,code={f:fh(f)for f in sorted(files)},weights=paths,recipes=receipts)
def active():
    events=[json.loads(t)for t in Path('events.jsonl').read_text().splitlines()]
    count=Counter()
    for z in events:
        count[z['job']]+=1 if 'start'in z else -1
    return {k:v for k,v in count.items()if v}
def seal():
    cfg=prepare()
    assert not active()and not Path('PAUSE').exists()
    assert not Path('revealed.json').exists()and not (D/'accept').exists()
    assert left()>3400 and not Path('freeze.json').exists()
    with job('final-freeze'):
        h=put('freeze.json',dict(at=now(),**cfg))
        put('freeze.sha256',h+'  freeze.json\n')
        run_id(True)
        print(h,len(cfg['weights']))
        state('frozen','flat bind bind96','keeper.py live, then forecast and independent scoring only',3000)
if __name__=='__main__':
    if sys.argv[1]=='check':
        with job('freeze-dry'):
            cfg=prepare()
            print('inputs',len(cfg['weights']),'static',len(cfg['code']),'registrants',active())
    else:
        assert sys.argv[1]=='commit' and sys.argv[2]=='end-development'
        seal()
