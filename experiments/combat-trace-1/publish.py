"""Publish only the portable diagnostic and seal the external primary evidence separately."""
from trbase import *
from webtest import page
import make_observer,zipfile,csv,re,ast
def selection():
    father=R/'docs/combat-deep-1/paired.gz'
    assert fh(father)=='9c34575ca6c810dfd0d982610895d66e63079de0c128ff0c33737cb27f48a601'
    small=W/'COMBAT-TRACE-1/light.csv';heavy=W/'COMBAT-TRACE-1/roots.csv'
    assert small.read_bytes()==(D/'handoff/shortlist.csv').read_bytes()
    with heavy.open('r',encoding='utf-8-sig') as f:ls=list(csv.DictReader(f))
    assert len(ls)==57 and sum(int(x['fit5_3'])for x in ls)==33 and sum(x['step_t']=='0'for x in ls)==13
    row,=[x for x in ls if x['panel_i']=='204']
    assert row['step_t']=='0'and row['fit5_3']=='1' and row['fight_j']=='2'
    assert row['public_digest']==read(T/'deep.gz')['public']
    z=Path.home()/'Downloads/COMBAT-TRACE-1.zip'
    assert fh(z)=='d970384a0569dc9aced9275f342a6178cc658e7ec6f218fe7bfe9d74d94420f7'
    with zipfile.ZipFile(z)as handle:
        for name in handle.namelist():
            if name.endswith('/'):continue
            assert (D/'handoff'/Path(name).name).read_bytes()==handle.read(name)
    return dict(paired=fh(father),handoff=fh(z),shortlist=fh(small),heavy=fh(heavy),n=57,step0=13,fit=33,chosen=204)
def meter():
    out=[]
    for path in sorted((HOME/'meter').glob('*.jsonl')):
        a=[orjson.loads(x) for x in path.read_bytes().splitlines()]
        z=a[-1];assert z['drained']and z['active']==0 and all(x['ac']==1 for x in a)
        out.append(dict(args=z['args'],cpu=z['user']+z['kernel'],seconds=z['t']-a[0]['t'],peak=z['jobPeakCommit'],
            exit=z['exit'],active=z['active'],minFree=min(x['free']for x in a),start=a[0]['at'],end=z['at']))
    assert len(out)==4 and [x['args'] for x in out if x['exit']] == [['make_observer','r1']]
    return out
def run():
    guard()
    assert base.git('rev-parse','HEAD')=='1550a40cda3035c6d2b51d5415fef7b849939388'
    choice=selection();work=meter()
    delta,diff,meta=make_observer.staged()
    assert diff.encode()==(T/'build/r1/observer.patch').read_bytes()
    for k,v in delta.items():assert (T/'build/r1/source'/k).read_bytes()==v
    build=read(T/'build/r1/meta.json');assert build['patch']==sha(diff.encode())
    data=read(PUBLIC);comp=read(T/'comparison.json');checks=read(T/'ui5.json')
    assert len(checks['results'])==2 and all(r['ok']and r['tests']==158 and r['filters']==48 and r['total']==1227 for r in checks['results'])
    src=page(data);assert sha(src.encode())==checks['sha256']==fh(HOME/'ui/ui5/index.html')
    match=re.search('<script type="application/json" id="data">(.*)</script>',src)
    assert match and orjson.loads(match[1])==data
    assert comp['negative']==10 and comp['summary']['steps']==1227
    put(D/'TRACE.html',src)
    assert put(D/'TRACE.json.gz',data,9)==fh(PUBLIC)
    put(D/'observer.patch.gz',diff,9)
    versions=dict(repo=base.git('rev-parse','HEAD'),deep=base.git('rev-parse','9a5f505a'),
        por3=base.git('rev-parse','d27458e3'),build=dict(source=build['source'],parent=PIN,modified=build['modified'],
        patch=build['patch'],instrumented=build['binary']['sha256'],recipeFiles=len(meta['spec'])),python=sys.version.split()[0])
    put(D/'CHECKS.json',json.dumps(dict(versions=versions,selection=choice,web=checks,meter=work,**comp),ensure_ascii=False,indent=2,sort_keys=True))
    print('OK',versions['build']['recipeFiles'],sum(v['cpu']for v in work),min(v['minFree']for v in work),fh(PUBLIC))
def portable():
    paths=[p for root in (D,H)for p in root.rglob('*')if p.is_file()]
    for p in paths:
        assert p.suffix not in ('.pyc','.partial','.exe','.br','.bin','.pt')
        data=p.read_bytes()
        if p.suffix=='.gz':data=gzip.decompress(data)
        assert str(W).encode().lower()not in data.lower()
        assert not re.search(rb'(?i)(users[\\/][0-9]{4,}|(?:card|creature)uid\([0-9])',data),p
        if p.suffix=='.py':ast.parse(data)
    return sorted(paths)
def manifest(files,base):
    return {p.relative_to(base).as_posix():dict(bytes=p.stat().st_size,sha256=fh(p))for p in sorted(files)}
def verify(reg,base):
    for k,v in reg.items():
        p=base/k
        assert p.stat().st_size==v['bytes']and fh(p)==v['sha256'],k
def validate():
    q=read(D/'SEAL.json')
    assert q['manifest']==fh(D/'MANIFEST.json')
    assert q['closed']==fh(T/'closed.json')
    assert read(T/'closed.json')['archive']==fh(T/'archive.json')
    verify(read(T/'archive.json'),T)
    verify(read(D/'MANIFEST.json'),R)
    assert set(read(D/'MANIFEST.json'))==set(manifest([p for p in portable()if p.name not in ('MANIFEST.json','SEAL.json')],R))
    assert not (HOME/'stop.json').exists()
def seal():
    guard();assert not (D/'SEAL.json').exists()
    files=portable()
    assert (D/'REPORT.md')in files and (D/'REPRODUCE.md')in files
    asset=[p for p in T.rglob('*') if p.is_file()and T/'build/target'not in p.parents and p.name not in ('archive.json','closed.json')]
    for p in asset:assert not p.name.endswith('.partial')
    external=manifest(asset,T)
    a=put(T/'archive.json',external)
    reg=manifest([p for p in files if p.name not in ('MANIFEST.json','SEAL.json')],R)
    b=put(D/'MANIFEST.json',reg)
    verify(reg,R);verify(external,T)
    res=guard()
    c=put(T/'closed.json',dict(manifest=b,archive=a,at=now(),active=0,free=res['free'],runs=RUNS,
        proofs=14,scope='sealed fixed combat replay / no natural starts'))
    put(D/'SEAL.json',dict(manifest=b,closed=c,at=read(T/'closed.json')['at'],summary=read(T/'comparison.json')['summary'],
        active=0,assets='experiment-logs/combat-trace-1/run01',archive=a,status='diagnostic only'))
    validate()
def package():
    validate()
    z=W/'COMBAT-TRACE-1-results.zip'
    assert not z.exists()
    tmp=z.with_suffix('.zip.partial')
    files=portable()
    with zipfile.ZipFile(tmp,'x',zipfile.ZIP_DEFLATED,compresslevel=9)as handle:
        handle.writestr('START-HERE.txt','请先解压。双击 docs/combat-trace-1/TRACE.html。报告与逐步记录在同目录。\n'+
            'python -B -X utf8 experiments/combat-trace-1/reader.py\n')
        for p in files:handle.write(p,p.relative_to(R).as_posix())
    with zipfile.ZipFile(tmp)as handle:
        assert handle.testzip() is None and len(handle.namelist())==len(files)+1
        for p in files:assert handle.read(p.relative_to(R).as_posix())==p.read_bytes()
    tmp.rename(z)
    print('ok',len(files),sum(p.stat().st_size for p in files),z.stat().st_size,fh(z),guard()['free'])
if __name__=='__main__':
    {'run':run,'seal':seal,'verify':validate,'package':package}[sys.argv[1]]()
