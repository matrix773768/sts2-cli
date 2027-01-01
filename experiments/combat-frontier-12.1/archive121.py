"""Byte custody for this local experiment. No data, models or reports in Git."""
from integrity121 import *
import ast
def files():
    for top in (E,W,HOME):
        for p in sorted(top.rglob('*')):
            if p in (W/'closed.json',W/'ledger.gz')or '__pycache__'in p.parts:continue
            if p.is_file():
                assert not p.is_symlink()
                yield p.relative_to(ROOT).as_posix(),p
def index():
    assert old.branch()=='research/m1-rep-9d2a'and git('rev-parse','HEAD')==HEAD
    paths=sorted(p.relative_to(R).as_posix()for p in E.iterdir()if p.is_file())
    staged=sorted(git('diff','--cached','--name-only').splitlines())
    assert staged==paths,(staged,paths)
    assert not git('diff','--cached','--check')
    hashes={}
    for name in paths:
        p=R/name
        assert p.parent==E and (p.suffix in ('.rs','.py') or p.name=='.gitattributes')
        if p.suffix=='.py':ast.parse(p.read_text(encoding='utf-8-sig'))
        hashes[name]=hashlib.sha256(subprocess.check_output(['git','show',':'+name],cwd=R)).hexdigest()
        assert hashes[name]==digest(p),name
    return dict(index=hashes,bytes=sum((R/x).stat().st_size for x in paths),status=git('status','--short'))
def tests():
    checks=B/'checks'
    subprocess.run([sys.executable,'-B',checks/'test_tools.py'],check=True,cwd=checks)
    subprocess.run([sys.executable,'-B',checks/'audit121.py',W/'exports2'],check=True)
def verify():
    guard(False);closed=read(W/'closed.json')
    assert closed['base']==HEAD and closed['archive']==digest(F/'closed.json')
    assert closed['sha256']==digest(W/'ledger.gz')
    ledger=read(W/'ledger.gz');assert len(ledger)==closed['files']
    assert sum(v[0]for v in ledger.values())==closed['bytes']
    for i,(k,p)in enumerate(files()):
        assert ledger.pop(k)==[p.stat().st_size,digest(p)],k
        if not i%5000:guard(False);print(i,flush=True)
    assert not ledger
    binding()
    print('restored',closed['sha256'],closed['files'],closed['bytes'],flush=True)
def requirements():
    guard();binding()
    for key in ('archive','gates','legacy','read','restore','test'):
        assert digest(W/f'{key}.log')==read(W/'start.json')['logs'][key+'.log']
    q=W/'v4/audit'
    cover=read(q/'coverage.gz')
    for name in ('Q5','Q6'):
        n,d,y=cover['questions']['dev']['primary'][name]
        assert n>=24 and d>=4 and y>=6 and n-y>=6
        assert cover['questions']['train']['primary'][name][0]>=64
        intervention=cover['intervention']
        assert sum(any(e[0]==name and e[2] for e in row.values())for row in intervention.values())>=2
    assert cover['strict'][0]>=8 and cover['strict'][1]>=2
    assert len(cover['label']['confirmed'])>=12 and len(cover['label']['coverage'])>=3
    counts={}
    for g,m in [('dev',48),('train',128)]:
        a=read(q/f'p4{g}.gz')['rows'];src=Counter(v['source']for v in a);types=Counter(v['task']for v in a)
        assert len(set(v['root']for v in a))==len(a)>=m and len({v['donor']for v in a})>=8
        assert min(src.values())>=m//8 and min(types.values())>=m//8
        counts[g]=[len(a),len(set(v['donor']for v in a)),src,types]
    rect=read(q/'rect2.gz');full=[v for v in rect['rows']if v['da']!=v['db']]
    assert len(full)>=16 and sum(any(x['parts'])for x in full)>=8
    assert rect['stats']['base_flip']+rect['stats']['challenge_flip']>=4
    assert read(q/'twice.gz')['stats']['different']>=4
    assert len(read(q/'historical.gz')['samples'])==196
    assert len(read(q/'independent.gz')['graph'])==4
    assert len(read(q/'independent.gz')['readlife'])==6
    assert read(q/'independent.gz')['evidence']['stages']==96
    assert len(read(q/'tickets.gz')['primary'])==32
    assert read(q/'battles.gz')['stats']['games']==24
    assert read(q/'cold.gz')['recheck']==32
    assert len(read(q/'streams.gz')['confirmation'])==512
    faults={}
    for k,n in [('clock',10),('pay',8),('price',15),('assets',6)]:
        t=read(W/f'v4/fault/{k}.gz')
        if k=='assets':t=t['trials']
        assert len(t)>=n
        faults[k]=list(t)
    for p in (W/'v4/back').glob('*.gz'):
        if p.stem.startswith('check'):continue
        rows0=read(p)['faults']
        assert set(rows0)=={'detach','leak','erase'}
    return dict(pairs=counts,rect=len(full),faults=faults,links={p.name:digest(p)for p in sorted(q.glob('*.gz'))})
def preflight():
    tests();v=requirements();print('coverage',v['pairs'],v['rect'])
    print('scope',sum(1 for _ in files()))
def seal():
    assert not (W/'closed.json').exists()
    data=requirements()
    stamp=index()
    save(W/'index.json',stamp)
    save(W/'dependencies.json',dict(summary=data,locks={k:digest(W/(k+'.json'))for k in LOCKS},
        historical=digest(F/'ledger.gz'),inputs=digest(old.H/'fixed.gz'),python=sys.version,branch=old.branch(),source=HEAD,
        checks=['python -B archive121.py verify','python -B archive121.py tests','python -B restore121.py'],
        tags=dict(exports='exports2',panels='v4/panel',terminal='pr4',cost='paid',fixed='decisions',commitments='choices.json',
            repair=['pr2→pr3 unknown draws','pr3→pr4 tick owner','signed stock in exports2','aligned2 common only','bounded interventions']),
        calibration='frozen KB, E12, no updates',witness=False,acceptance='historical development',policy='Plan'))
    out={}
    for i,(n,p)in enumerate(files()):
        out[n]=[p.stat().st_size,digest(p)]
        if i%5000==0:print(i,flush=True);guard(False)
    save(W/'ledger.gz',out)
    for key in data['links']:assert digest(W/'v4/audit'/key)==data['links'][key]
    save(W/'closed.json',dict(base=HEAD,stamp=guard(False),archive=digest(F/'closed.json'),sha256=digest(W/'ledger.gz'),
        bytes=sum(v[0]for v in out.values()),files=len(out),index=digest(W/'index.json'),dependencies=digest(W/'dependencies.json')))
    print('sealed',read(W/'closed.json'),len(stamp['index']),stamp['bytes'])
if __name__=='__main__':globals()[sys.argv[1]]()
