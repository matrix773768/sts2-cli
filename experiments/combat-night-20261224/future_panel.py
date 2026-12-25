"""One command for the reusable fixed panel. Isolated extensions, no natural rollouts.
Example: python -B -X utf8 future_panel.py run demo n8 128 P,N192m10 --cache f3
"""
from nbase import *
import argparse,re
OUT=HOME/'extensions'
SIZES=[128,512,1024,2048,4096,8192,16384,32768]
def legal(s):
    if not re.fullmatch(r'[A-Za-z0-9]{1,32}',s):raise ValueError(s)
    return s
def locate(tag):
    tag=legal(tag)
    p=OUT/tag if (OUT/tag).is_dir()else T/'fixed'/tag
    assert p.resolve()==p and p.is_dir()
    return p
def review(tag,workers,read_only=False,repeat=4096):
    import panelcheck as check,panelstats as stats,compactread
    compactread.install()
    p=locate(tag);spec=read(p/'spec.json')
    if read_only:
        def match(file,value):
            z=value if type(value)==bytes else value.encode() if type(value)==str else raw(value)
            if file.suffix=='.gz':z=gzip.compress(z,compresslevel=1,mtime=0)
            if file.name=='main.json' and p.name=='f1' and p.parent==T/'fixed':
                # f1 preceded the missing timing log correction for interrupted jobs. Its
                # original uninterrupted ledger is compared including every numeric field.
                saved=read(file)
                assert saved['code']=='8fa6860e8388002d10965c623d571662755ac4554305343469fa8550799ab1d9'
                assert value['code']==fh(Path(stats.__file__))
                z=raw(dict(value,code=saved['code']))
                print('compatibility: f1 historical reader',saved['code'])
            assert z==file.read_bytes(),file
            return sha(z)
        check.put=stats.put=match
    if read_only or not (p/'verified.json').exists():check.verify(p,n=workers)
    if read_only and not (p/'paired/main.json').exists():
        print('verified raw FULL ledger and matrix; no paired report published for',tag)
        return
    if read_only or not (p/'paired/main.json').exists():
        if (p/'paired/main.json').exists():
            o=read(p/'paired/main.json')['scores']
            repeat=next(iter(o.values()))['summary']['draws']if o else repeat
        stats.analyze(p,repeats=repeat)
    book=read(p/'paired/main.json');ledger=read(p/'verified.json')
    assert ledger['results']==fh(p/'matrix.gz')and ledger['done']==fh(p/'done.gz')
    assert book['inputs']==fh(p/'verified.json')
    print('verified',tag,'cached',spec['cached'],'total',ledger['attempts'],'unresolved',ledger['unresolved'])
    print('paired results',p/'paired')
def explain(tag,limit):
    p=locate(tag)
    import panelstats
    cfg,_=panelstats.get(p)
    info=read(p/'paired/main.json')
    assert info['inputs']==fh(p/'verified.json')
    print('cache',cfg['cached'],'arms',list(cfg['arms']),info['time'])
    for label,value in info['scores'].items():
        print(label,value['summary']['main'],value['summary']['intervals'].get('main',{}).get('hp'))
    pairs=read(p/'paired/pairs.gz')
    for direction in (1,-1):
        for row in sorted([r for r in pairs if direction*r['hp']>0],key=lambda z:-direction*z['hp'])[:limit]:
            print('case',row['rank'],row['cell'],row['enc'],row['base'],row['test'],'save',row['hp'])
def setup():
    import argparse
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    run=s.add_parser('run')
    run.add_argument('tag',type=legal);run.add_argument('build',type=legal)
    run.add_argument('size',type=int,choices=SIZES)
    run.add_argument('arms',help='registered P/W/N... arms, comma separated')
    run.add_argument('--cache',default='-');run.add_argument('--minutes',type=int,default=180)
    run.add_argument('--workers',type=int,default=11,choices=range(1,17))
    run.add_argument('--bind',type=int,default=0,choices=(0,6))
    run.add_argument('--json',help='additional named configurations of the selected research binary, file with a JSON object')
    run.add_argument('--resume',action='store_true')
    run.add_argument('--plan-only',action='store_true',help='check origin receipts and count hits without starting a job')
    x=s.add_parser('view');x.add_argument('tag',type=legal);x.add_argument('--cases',type=int,default=5)
    v=s.add_parser('verify');v.add_argument('tag',type=legal);v.add_argument('--workers',type=int,default=3,choices=range(1,9))
    z=s.add_parser('selftest');z.add_argument('tag',type=legal)
    return p.parse_args()
def validate(a):
    import nightfixed as n
    legal(a.build);legal(a.tag)
    assert not (T/'fixed'/a.tag).exists() and a.size in SIZES
    if a.cache!='-':
        for tag in a.cache.split(','):
            assert tag!=a.tag
            locate(tag)
    for s in a.arms.split(','):
        z=n.policy(s);assert z.get('night',0)not in (1,12)
    user=read(Path(a.json).resolve()) if a.json else {}
    assert isinstance(user,dict)
    for key,item in user.items():
        legal(key)
        assert key not in a.arms.split(',') and type(item)==dict
        assert set(item)<=set(n.P)|{'ntie','night','nlines','nwork'}
        assert item.get('night',0)not in (1,12)
        assert all(item[k]==v for k,v in n.P.items() if k!='cap')
    return user
def work(payload):
    # Runs only inside the supervised child, after the exclusive lock.
    # The legacy supervisor owns the common byte lock. Its failure writer must
    # now publish below extensions too. The lock is held by its file object.
    from panel_guard import audit,isolate
    isolate(sys.modules['__main__'])
    a=argparse.Namespace(**orjson.loads(payload))
    assert not a.plan_only
    import diag,nightfixed as n,compactfixed,compactread
    n.generate=compactfixed.generate
    n.read=compactread.lazy
    deadline=float(os.environ['FIXED_FUTURE_END'])
    assert (T/'closed.json').is_file()or deadline<=END
    assert os.environ['PANEL_EXT']==str(OUT)
    user=validate(a)
    assert sig(user)==a.request_hash
    check=audit(a,user)
    print('verified origin files before production',check,flush=True)
    dest=OUT/a.tag
    n.HOME=OUT
    # Same drain policy as the two large fixed runs. Use the same identity, schedule
    # and receipt checks. The per-run job header keeps partial resumes distinct.
    if a.size*(len(a.arms.split(','))+len(user))>16384:
        import relay
        n.ProcessPoolExecutor=relay.Pools
    assert not (OUT/'stop.json').exists()
    if (dest/'done.gz').exists():assert a.resume
    else:
        if a.resume:n.init=diag.restart
        n.run(a.tag,a.build,a.size,a.workers,a.bind,a.arms,a.cache,150,'1' if a.resume else '0',base=OUT,user=user)
    if not (dest/'done.gz').is_file():
        print('paused; rerun the same command with --resume');return
    spec=read(dest/'spec.json')
    settings={x:n.policy(x)|dict(nshare=True)for x in a.arms.split(',')}
    settings.update({k:v|dict(nshare=True)for k,v in user.items()})
    assert settings==spec['arms']and a.size==spec['count']and n.runtime(a.build)==spec['runtime']
    assert spec['entry_manifest']==check['inputs'] and spec['schedule']==check['plan']
    assert spec['cached']==check['keys'] and spec['miss']==check['remaining'] and sig(spec['runtime'])==check['runtime']
    review(a.tag,min(a.workers,5))
    explain(a.tag,3)
def test(tag):
    import nightfixed as n,copy
    p=locate(tag);s=read(p/'spec.json');x=n.runtime(s['program'])
    assert s['runtime']==x
    q=n.history(p)
    z=next(t for t in q if t['full'])
    row=read(p/'matrix.gz');cfg=copy.deepcopy(s['arms'][z['arm']])
    assert n.ident(x,cfg)==z['contract']
    for key in sorted(x['weights']):
        mutated=copy.deepcopy(x);mutated['weights'][key]='unrelated'
        assert n.ident(mutated,cfg)!=z['contract']
    assert n.ident(x,cfg|dict(cap=cfg['cap']+1))!=z['contract']
    assert len(row)==s['count']*len(s['arms'])
    pool,rows=n.xp.roster('b2',s['count'])
    jobs,hit,total=n.partition(pool,rows,s['contracts'],{t['key']:t for t in q})
    assert len(hit)==len(q) and sum(total.values())==len(row)-len(q)
    print('matched',tag,len(hit),'miss',dict(total),'dependency mutations',len(x['weights']),'and one cap miss')
def main():
    a=setup()
    if a.cmd=='verify':return review(a.tag,a.workers,True)
    if a.cmd=='view':return explain(a.tag,a.cases)
    if a.cmd=='selftest':return test(a.tag)
    assert a.cmd=='run'and a.minutes>=3
    if a.json:a.json=str(Path(a.json).resolve())
    user=validate(a)
    a.request_hash=sig(user)
    if a.plan_only:
        from panel_guard import audit
        print(orjson.dumps(audit(a,user),option=orjson.OPT_INDENT_2).decode())
        return
    if not a.resume:assert not (OUT/a.tag).exists()
    if (T/'closed.json').exists():
        # Separate runs after close. This does not reopen a campaign or authorize new jobs.
        assert (D/'SEAL.json').is_file()
        limit=time.time()+a.minutes*60
    else:
        limit=min(END,time.time()+a.minutes*60)
    assert OUT.resolve()==OUT and not (OUT/'stop.json').exists()
    os.environ.update(FIXED_FUTURE_END=str(limit),PANEL_EXT=str(OUT))
    import nightjob as host
    host.HOME=OUT;host.END=limit
    def remaining(r):
        assert time.time()+r<limit
        return guard()
    host.checktime=remaining
    return host.supervise(['diag','reuse',raw(vars(a)).decode()])
if __name__=='__main__':sys.exit(main())
