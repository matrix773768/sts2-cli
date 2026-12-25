"""Explicit independent accounting and seal of this already-completed overnight run.
No run, model update, disposal, git change, or remote operation is available here."""
from nbase import *
import csv,io,msvcrt,zipfile,statistics,math
from concurrent.futures import ThreadPoolExecutor
from ncp import csvtext
import s3release as s3
RESULT=R/'docs/storage-3-results.md'
ARCHIVE=HOME/'COMBAT-NIGHT-20261224-v2-handoff.zip'
RECEIPT=HOME/'HANDOFF-RECEIPT.json'
LIST=HOME/'assets.json.gz'
CLOSED=T/'closed.json'
BOOK=D/'SEAL.json'
def preconditions():
    assert __debug__ and read(T/'protocol.json')==read(D/'PROTOCOL.json')
    prot=read(D/'PROTOCOL.json')
    assert all(fh(W/k)==h for k,h in prot['files'].items())
    assert prot['start']==fh(T/'start.json') and prot['sha_roles']==fh(T/'roles.gz')
    assert prot['base']==BASE and prot['floor']==BEGIN['floor']
    pinned(prot['executable'])
    q=read(U/'closed.json')['inventory']
    assert fh(U/q['path'])==q['hash']
    ledger={name:[size,h]for name,size,h in read(U/q['path'])}
    olds={}
    for key,n in (('fresh',27736),('n32768',32768)):
        path='snapshots/'+key+'.gz';file=U/path
        assert ledger[path]==[file.stat().st_size,fh(file)]
        desc=read(file);assert len(desc['worlds'])==n
        if key=='fresh':assert fh(file)==prot['source'] and desc['roles']==['training']
        olds[key]=dict(n=n,digest=fh(file))
    assert fh(T/'root-freeze.json')==fh(D/'FINAL-LOCK.json')
    ctrl=read(T/'root-freeze.json')
    assert all(fh(H/name)==h for name,h in ctrl['reading'].items())
    assert ctrl['exe']==fh(T/'build/n12/night.exe')
    for f in sorted((T/'build').glob('n*/meta.json')):pinned(read(f)['binary'])
    assert fh(D/'DECISION.md')==ctrl['decision'] and fh(H/'late_diag.py')==ctrl['diagnosis']
    seed=read(T/'roles.gz');seen=set()
    for k,v in seed.items():
        assert prot['count'][k]==len(v)
        for row in v:
            assert row[3] not in seen;seen.add(row[3])
    assert len(seen)==36440
    fit={r['master']for r in read(T/'student/fit.gz')}
    active={r['master']for r in read(T/'roots/late/roster.gz')}
    assert len(active)==2048 and active=={r[3]for r in seed['late_roots_only']}
    with (T/'pool/b2/bound-v12/bound-32768.csv').open(encoding='utf-8-sig')as stream:
        used={x['world_key']for x in csv.DictReader(stream)}
    assert not (fit&active or active&used or fit&used)
    assert len(fit)==7168 and len(used)==6265
    w=read(T/'fixed/f4/spec.json')['runtime']
    assert all(fh(A/p)==digest for p,digest in w['weights'].items())
    saved=[]
    for r in (D/'handoff/SHA256SUMS').read_text('utf-8-sig').splitlines():
        if not r:continue
        h,x=r.split(None,1);p=(D/'handoff'/x.strip()).resolve()
        assert D/'handoff'in p.parents and fh(p)==h
        saved.append(x.strip())
    assert len(set(saved))==len(saved)
    return dict(start=fh(T/'start.json'),protocol=fh(T/'protocol.json'),registered=fh(T/'root-freeze.json'),
        archive=BEGIN['zip_sha'],manifest=len(saved),splits={k:len(v)for k,v in seed.items()},trained=olds,
        common_identity=len(seen),fit=len(fit),blind_within_task=len(active),panel=len(used),
        weights=w['weights'],runtime=w['engines'],official=fh(R/'configs/rep-battle-official.json'))
def idle():
    assert not (HOME/'stop.json').exists()
    with (HOME/'exclusive.lock').open('rb')as f:
        msvcrt.locking(f.fileno(),msvcrt.LK_NBRLCK,1)
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
    log,=list((HOME/'power').glob('*.jsonl'))
    first,last=[orjson.loads(k)for k in log.read_bytes().splitlines()]
    assert first['pid']==last['pid']and last['mode']=='released' and (HOME/'let-sleep').is_file()
    return last
def meters():
    records=[];states=[]
    for p in sorted([*(HOME/'meter').glob('*.jsonl'),*(HOME/'extensions/meter').glob('*.jsonl')]):
        data=[orjson.loads(r)for r in p.read_bytes().splitlines()if r]
        first,last=data[0],data[-1]
        assert last['exit']is not None and last['drained']and not last['active']
        assert all(q['ac']==1 for q in data)
        assert first['args']==last['args']
        states.append(dict(start=first['at'],end=last['at'],elapsed=last['t']-first['t'],host=first['pid'],leader=first['leader'],
            final=last['active'],peak=max(v['active']for v in data),started=last['totalProc'],exit=last['exit'],
            user_s=last['user'],kernel_s=last['kernel'],cpu_s=last['user']+last['kernel'],peak_commit=last['jobPeakCommit'],
            min_ram=min(v['ram']for v in data),min_disk=min(v['free']for v in data),io_read=last['ioread'],io_write=last['write'],
            min_mhz=min((i for v in data for i in v['MHz']if i),default=None),
            max_mhz=max((i for v in data for i in v['MHz']if i),default=None),samples=len(data),file=p.relative_to(HOME).as_posix(),digest=fh(p),
            args=subprocess.list2cmdline(first['args'])))
    states.sort(key=lambda x:x['start'])
    q=read(D/'storage/receipt.json')
    b=min(min(x['min_disk']for x in states),BEGIN['disk']['free'],q['volume']['low'])
    assert b>=70000000000
    return states,dict(start=BEGIN['start'],deadline=BEGIN['deadline'],before=BEGIN['disk']['free'],min_free=b,
       min_available_ram=min(x['min_ram']for x in states),max_job_commit=max(x['peak_commit']for x in states),
       cpu_seconds=sum(x['cpu_s']for x in states),service_seconds=sum(x['elapsed']for x in states),
       jobs=len(states),exit_nonzero=sum(x['exit']!=0 for x in states),final_active=sum(x['final']for x in states),
       command_hours='Only sampled supervisor Jobs. Includes failed initiations, warmup and drain. Not additive with policy rows. Excludes separate readers, Git and cleanup.')
def collect_proofs():
    files=['FINAL-LOCK.json','LEARNING-RECHECK.json','PANEL-INDEX.json','PLAN-REPLAYS.json',
        'perf-paired.json','TABLES.json','FUNNEL.json','INDEPENDENT-DECISION.json','DIRECT.json',
        'SURVEY.json','DEEP-HISTORICAL.json','DEEP-INDEX.json','DEEP-CHECK.json','FIRST-DIVERGENCE.json','SURVIVAL.json','WIDTH-BUDGET.json','WIDTH-LIVE.json','COST-CURVES.svg','C-COST.json','C-SHADOW.json','storage/receipt.json']
    files={f:fh(D/f) for f in files}
    assert all(k in files for k in ('TABLES.json','INDEPENDENT-DECISION.json','DIRECT.json'))
    assert all(fh(D/(k+'.csv'))==v for k,v in read(D/'TABLES.json')['tables'].items())
    assert fh(D/'DIRECT.csv')==read(D/'DIRECT.json')['ledger']
    if 'WIDTH-BUDGET.json'in files:
        x=read(D/'WIDTH-BUDGET.json')
        assert all(fh(D/(k+'.csv'))==h for k,h in x['derived'].items())
        assert x['source']==fh(T/'deeper/registered-wide.json')
        assert x['proof']==fh(T/'chance/dwide/physical.json')
        y=read(D/'WIDTH-LIVE.json')
        assert y['table']==fh(D/'WIDTH-LIVE.csv') and y['tariff']==files['WIDTH-BUDGET.json']
        assert y['inputs']==fh(T/'deeper'/y['run']/'actual.gz') and y['script']==fh(H/'price_check.py')
        assert y['matched']==dict(changed=23,replayed=288)
    assert read(D/'SURVIVAL.json')['table']==fh(D/'SURVIVAL.csv')
    if 'FIRST-DIVERGENCE.json'in files:
        notes=read(D/'FIRST-DIVERGENCE.json')
        assert notes['details']==fh(T/'fixed/f5/switches.gz')and notes['summary']==fh(D/'FIRST-DIVERGENCE.csv')
        assert notes['matrix']==fh(T/'fixed/f5/matrix.gz')and notes['cases']==fh(D/'FIRST-CASES.csv')
    if 'DEEP-INDEX.json'in files:
        evidence=read(D/'DEEP-INDEX.json');mirror=read(D/'DEEP-CHECK.json')
        assert mirror['proof']==files['DEEP-INDEX.json']
        for name,dig in ({'DEEP-'+k:h for k,h in evidence['tables'].items()}|mirror['files']).items():assert fh(D/(name+'.csv'))==dig
        for test in evidence['runs']:
            d=T/'deeper'/test['tag'];e=T/'chance'/test['tag']
            assert test['series']==fh(d/'tables.gz')and test['method']==read(d/'locked.json')
            assert test['method']['frozen']==fh(d/'decisions.gz')and test['method']['keyproof']==fh(d/'replay/readback.gz')
            assert test['proof']==read(e/'physical.json')and test['proof']['observations']==fh(e/'observations.gz')
    if 'C-SHADOW.json'in files:
        q=read(D/'C-SHADOW.json')
        assert q['stamp']==fh(T/'cprobe'/q['tag']/'done.gz')
        assert all(fh(D/(k+'.csv'))==v for k,v in q['tables'].items())
    fresh=0;cache=0;panels={}
    for tag in ('f1','f2','f3','f4','f5','f6'):
        p=T/'fixed'/tag;v=read(p/'verified.json');proof=read(p/'paired/independent.json')
        assert fh(p/'matrix.gz')==v['results']and fh(p/'done.gz')==v['done']
        assert proof['inputs']==fh(p/'paired/main.json') and v['grade']=='FULL'
        conf=read(p/'spec.json');assert conf['count']==v['entries']
        assert v['new']+conf['cached']==v['attempts']==len(conf['arms'])*conf['count']
        fresh+=v['new'];cache+=conf['cached']
        panels[tag]=[fh(p/'verified.json'),fh(p/'paired/independent.json'),v['entries'],v['attempts'],v['unresolved']]
    for name in ['f5','f6']:
        d=T/'fixed'/name
        assert fh(d/'done.gz')==read(d/'drains.json')['completion']
    exact=T/'fixed/f5/ordered-W-N2816m28.gz'
    assert len(read(exact)['rows'])==8192 and read(exact)['proof']==read(T/'fixed/f5/verified.json')['results']
    assert read(T/'roots/late/cold.json')['primary']==fh(T/'roots/late/done.gz')
    return dict(registered=files,controls=panels,full_new=fresh,cache_hits=cache,strict=fh(exact),
        snapshots=fh(T/'restore/snap12/passed.gz'),growth='P and W unchanged, experimental proposals only',
        extra_natural=0,extra_independent_fights=0)
def relative(p):return p.relative_to(R).as_posix()
def browse(start):
    for p in sorted(start.rglob('*')):
        assert not p.is_symlink() and not p.lstat().st_file_attributes&1024,p
        if not p.is_file():continue
        yield p
def fingerprint(p):
    a=p.stat();h=fh(p)
    assert (a.st_size,a.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns)
    return [p.relative_to(HOME).as_posix(),a.st_size,h]
def assets():
    known={ARCHIVE,RECEIPT,LIST,CLOSED}
    paths=[p for p in browse(HOME)if p not in known]
    return paths
def measure():
    # Separate partitions: storage-3, the overnight engine namespace, light Git payload.
    # S3 experiment scripts / its public report are included only once.
    charge=s3.count([s3.S,H,D,RESULT,HOME])
    cleanup=s3.measure();gross=read(D/'storage/receipt.json')['gross']
    one=s3.count([H,D,RESULT])
    core=s3.count([HOME])
    assert charge==one+core+read(D/'storage/receipt.json')['s_dir']
    v=health()['free']
    delta=v-BEGIN['disk']['free']
    return dict(sample=now(),accounted=charge,cleanup_assets=cleanup,cleanup_net=gross-cleanup,payload=one,
        external=core,other_assets=charge-cleanup,whole_net=gross-charge,free=v,delta=delta,unattributed=delta-(gross-charge),
        convention='decimal bytes; allocations of S3, external workspace, H, D, storage results; excludes git internals, common filesystem overhead and unrelated directories')
def costs():
    return dict(physical=s3.count([HOME]),T=s3.count([T]),legacy=s3.measure())
def offload():
    assert not CLOSED.exists()and not ARCHIVE.exists()
    ended=idle();who=preconditions();r,power=meters();check=collect_proofs()
    assert fh(s3.S/'closed.json')==read(D/'storage/receipt.json')['external']
    journal=put(D/'JOBS.csv',csvtext(r))
    out=put(D/'HEALTH.json',dict(sources=who,proof=check,cost=power,wake=ended,journal=journal))
    files=assets();group=[]
    print('inputs',len(files),sum(x.stat().st_size for x in files),now(),flush=True)
    with ThreadPoolExecutor(max_workers=4)as ex:
        for i,row in enumerate(ex.map(fingerprint,files)):
            group.append(row)
            if i%18000==0:print(now(),i,len(files),round(guard()['free']/1e9,2),flush=True)
    assert not any(x[0].endswith(('.pending','.partial'))for x in group),[x[0]for x in group if x[0].endswith(('.pending','.partial'))][:10]
    digest=put(LIST,group)
    seal=dict(version=1,count=len(group),logical=sum(x[1]for x in group),artifacts=digest,timestamp=now(),
        processor=fh(H/'nightseal.py'),study=fh(T/'root-freeze.json'),audit=out,readers=check,
        retention='No automatic resume. Full manifests, failed attempts and independent receipts retained. No promotion.')
    print('sealed',put(CLOSED,seal),power,flush=True)
    print('pre-zip',measure(),flush=True)
def payload():
    return sorted([p for r in (H,D)for p in browse(r)]+[RESULT])
def close():
    assert idle()and not BOOK.exists() and not ARCHIVE.exists()
    assert fh(LIST)==read(CLOSED)['artifacts']and read(CLOSED)['audit']==fh(D/'HEALTH.json')
    assert all((D/p).exists()for p in ('REPORT.md','EVIDENCE.md','METHOD.md','USAGE.md','CASES.md','ROOT-FINDINGS.md'))
    files={relative(p):fh(p)for p in payload()}
    receipt=put(BOOK,dict(artifacts=files,night=fh(CLOSED),external=fh(LIST),origin=BASE,
       branch='research/m1-rep-9d2a',assembly='Reproducibility and analysis only. All work remains local.',at=now()))
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED,compresslevel=8)as z:
        for f in payload():
            k=relative(f);info=zipfile.ZipInfo(k,(2026,12,25,0,0,0));content=f.read_bytes()
            assert k==relative(BOOK)or files[k]==sha(content)
            assert len(content)<24e6 and '__pycache__' not in k and k.split('.')[-1]not in ('exe','dll','pyd','pt','ckpt','bin')
            z.writestr(info,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
    h=put(ARCHIVE,b.getvalue())
    report=measure()
    out=dict(file=ARCHIVE.name,sha256=h,bytes=ARCHIVE.stat().st_size,items=len(files)+1,seal=receipt,experiment=fh(CLOSED),
        at=now(),before_this_receipt=report,basis='includes archive. Receipt allocation measured independently at verification. Git internals excluded.')
    assert not RECEIPT.exists()
    print(put(RECEIPT,out),out,flush=True)
def review(which='full'):
    import nightverify
    nightverify.run(which)
if __name__=='__main__':
    name=sys.argv[1];assert name in ('preconditions','measure','offload','close','review','costs')
    value=globals()[name](*sys.argv[2:])
    if value is not None:print(value)
