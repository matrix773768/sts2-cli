"""Validate the cold evidence, inventory immutable inputs and seal once."""
from env2 import *
from light2 import check
from collections import Counter
import re,ast,zipfile

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(2**20),b''):h.update(chunk)
    return h.hexdigest()
def walk(d,ignore):
    assert d.resolve()==d
    result={}
    for f in sorted(d.rglob('*')):
        if f==d/ignore or not f.is_file() or '__pycache__' in f.parts:continue
        assert f.resolve()==f and d in f.parents
        result[f.relative_to(d).as_posix()]=[f.stat().st_size,digest(f)]
    return result
def parents():
    paths=[ROOT/k for k in (
        'configs/rep-battle-official.json','experiments/panel-access-1/access.py',
        'experiments/combat-solve-8/driver/src/main.rs','experiments/combat-solve-8/driver/src/roll.rs',
        'experiments/combat-solve-8/admission8.py','experiments/combat-solve-8/scope8.py',
        'experiments/combat-solve-9/src/exact.rs','experiments/combat-solve-9/battle9.py',
        'experiments/combat-tail-lab/src/main.rs','experiments/combat-nnue-1/build1.py',
        'experiments/combat-nnue-1/model1.py','experiments/combat-nnue-1/fit.py',
        'docs/combat-nnue-1/EXEC.csv','docs/combat-nnue-1/MOVES.csv',
        'docs/combat-nnue-1/RECEIPT.json','docs/combat-solve-8/DOMAIN.json',
        'experiments/m1-rep-12j-hard-learn/first/protocol.json',
        'experiments/m1-rep-12j-hard-learn/first/train-source-policy.json',
        'experiments/m1-rep-12j-hard-learn/first/train-source-progress.json')]
    paths.extend([OLD,LOG/'combat-nnue-1/run01/closed.json',LOG/'combat-solve-8/run01/build/end8/service.exe',
        ASSET/read(ROOT/'configs/rep-battle-official.json')['jb']['path']])
    for name in ['engine/combat-math-engine/src','experiments/combat-nnue-1/src','experiments/combat-solve-10/src']:
        paths.extend(sorted((ROOT/name).glob('*.rs')))
    result={f.relative_to(ROOT.parent).as_posix():digest(f) for f in paths}
    archived=read(LOG/'combat-nnue-1/run01/closed.json')
    assert read(ROOT/'docs/combat-nnue-1/RECEIPT.json')['manifest_sha256']==pin(LOG/'combat-nnue-1/run01/closed.json')
    for n,h in archived['upstream'].items():
        if n in result:assert h==result[n]
    for tag,_,n in get('schedule.json')['ranges']:
        shard=get('sources/'+tag+'.gz')
        assert len(shard['files'])==n
        for rec in shard['files']:
            f=ASSET/rec['path']
            assert digest(f)==rec['sha256']
            result[f.relative_to(ROOT.parent).as_posix()]=rec['sha256']
    return result
def checks():
    assert OUT.name=='run01'
    metric=check()
    s=get('schedule.json')
    plan=get('plan.json')
    assert plan['schedule']==pin(OUT/'schedule.json')
    assert s['base']==BASE and pin(DOC/'DESIGN.md')==s['design']==plan['design']
    assert pin(DOC/'ROSTER.csv')==s['roster'] and pin(OUT/'dev.gz')==s['dev']
    assert s['prior']==pin(OLD) and s['kit']==pin(OUT/'kit/COMBAT-NNUE-2.md')
    for name in ['M','L','R','screen','noise']:
        assert plan[name]==get(name+'/lock.json')
        assert pin(OUT/plan[name]['build']/'full.exe')==plan[name]['exe']
        for model,h in plan[name]['models'].items():
            assert pin(OLD if model=='old' else OUT/model/'PC.bin')==h
    # Reconstruct the two pre-run reader hashes from the two documented
    # fixes. All picker, runtime, teacher and weight hashes must match as-is.
    amendments=[]
    for name,h in plan['files'].items():
        v=(HOME/name).read_bytes()
        if sha(v)==h:continue
        if name=='reprice.py':v=v.replace(b"for m in data['old']['A']",b"for m in data['G']['A']")
        elif name=='review_native.py':v=v.replace(b't.raw(material(check))==t.raw(material(q))',b'material(check)==material(q)')
        else:raise AssertionError(name)
        assert sha(v)==h,name
        amendments.append(name)
    for f in HOME.glob('*.py'):ast.parse(f.read_text('utf8'),filename=str(f))
    for path in [*DOC.glob('*.md'),HOME/'README.md']:
        for k in re.findall(r'\]\(([^)]+)\)',path.read_text('utf8')):
            if k.endswith('RECEIPT.json'):continue
            assert (path.parent/k).is_file(),k
    for f in ['real','enhanced','quarter']:
        assert digest(OUT/f/'sim.npz')==get(f+'/stats.json')['sha']
    assert pin(OUT/'real/source.gz')==get(DOC/'SOURCE.json')['source']
    assert metric['physical']==get('cold/nativeL/summary.json')['runs']==182
    for i in range(1,27):
        assert get(f'cold/nativeL/{i}.gz')['sha']==pin(OUT/f'nativeL/{i}.gz')
    assert get(DOC/'LABELS.json')['calibration']<.002
    assert (DOC/'INDEX.html').read_text('utf8').count('<details>')==88
    with (DOC/'RECURSION.csv').open() as f:
        rr=list(csv.DictReader(f))
        assert len(rr)==260 and sum(int(q['menus']) for q in rr if q['room']=='Normal' and q['arm']=='E2')==146253
    jobs=[read(f) for f in sorted((OUT/'jobs').glob('*.json'))]
    assert all(v['active']==0 and v['free']>=100e9 for v in jobs)
    failed=[v['args'] for v in jobs if v['result']]
    assert [v[0] for v in failed]==['data','native','reprice','review_native','controls2']
    assert all((OUT/f).is_file() for f in ['enhancedNet/model.json','verified-menus.gz','cold/nativeL/summary.json'])
    return dict(light=metric,reader_amendments=amendments,models=plan['L']['models'],cold=get('cold/nativeL/summary.json'),
        process=dict(jobs=len(jobs),failed=failed,minimum_free=min(v['free'] for v in jobs),active_after=0,
        peak=max(v['peak'] for v in jobs)),native_lock=pin(OUT/'nativeL/lock.json'))
def main(mode):
    assert mode in ('seal','verify','precheck')
    if mode!='verify':guard()
    validation=checks()
    spec=dict(private=walk(OUT,'closed.json'),code=walk(HOME,''),docs=walk(DOC,'RECEIPT.json'),inputs=parents())
    data=(json.dumps(spec,sort_keys=True,indent=2)+'\n').encode()
    record=dict(task='COMBAT-NNUE-2',level='L+',scope='DEV ONLY. Local research. No promotion.',
       base=BASE,local=OUT.relative_to(ROOT.parent).as_posix(),manifest=sha(data),selection=pin(OUT/'plan.json'),
       bytes=sum(v[0] for v in spec['private'].values()),counts={k:len(v) for k,v in spec.items()},**validation)
    if mode=='seal':
        env1.write(DOC/'RECEIPT.json',record)
        save('closed.json',data)
    elif mode=='verify':
        assert record==read(DOC/'RECEIPT.json') and data==(OUT/'closed.json').read_bytes()
    print(mode,record['counts'],record['bytes'],record['manifest'],record['light'])
if __name__=='__main__':main(sys.argv[1])
