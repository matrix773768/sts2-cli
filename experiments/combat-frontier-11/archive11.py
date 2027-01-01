"""Local custody only. After sealing, verify with python -B archive11.py verify.
Cold quote: python -B unit11.py KB. No archived output belongs in Git.
Run in experiments/combat-frontier-11. For independent regeneration use an isolated
unsealed workspace at the locked BASE. phase11.py separates capture, tickets, truth,
audit, cross and other. For the additional diagnostics use fresh processes for
generate.py fan extra11.py swing 3 and generate.py fan extra11.py extra64 2,
then decision11.py report. Do not reuse a connected host across panels.
"""
from lab11 import *
import ast
LOCAL=W/'local-only'
def locks():
    for k in ['S','M','CONFIRM','PICKS','DIAG']:
        data=read(LOCAL/f'{k}.json')
        assert data['base']==BASE
        for path,sha in data['inputs'].items():
            file=ROOT/path
            if file.parent==D:file=LOCAL/file.name
            assert digest(file)==sha,path
    for f in E.glob('*.py'):ast.parse(f.read_text(encoding='utf8'))
    for g,modes in [('','hard'),('SHORT_','short')]:
        a=rows(LOCAL/f'{g}FIGHTS.csv')
        assert len(a)==len(set((v['id'],v['method'])for v in a))==(1848 if not g else 512)
        assert set(v['method']for v in a)==set(data_conf()[modes])
        assert all((float(v['hp'])>0)==bool(int(v['win']))for v in a)
    assert len(rows(LOCAL/'FIX_ROOTS.csv'))==96 and len(rows(LOCAL/'CROSS.csv'))==154
    assert len(rows(LOCAL/'SWING.csv'))==71
    for k,n in [('Plan16',96),('Plus32',8),('Tree4',16)]:
        assert len(list((W/'checks'/k).glob('*.gz')))==n
def data_conf():return read(LOCAL/'CONFIRM.json')['plan']
def stream():
    for root in [W,H,E]:
        for p in sorted(root.rglob('*')):
            if p.is_file()and p not in (W/'closed.json',W/'ledger.gz')and '__pycache__'not in p.parts:
                yield p
def identity(p):return p.relative_to(ROOT).as_posix()
def close():
    assert not (W/'closed.json').exists()
    guard();locks()
    ledger={}
    for i,p in enumerate(stream()):
        ledger[identity(p)]=[p.stat().st_size,digest(p)]
        if i%2000==0:print(i,flush=True);guard(False)
    store(W/'ledger.gz',ledger)
    for p in stream():assert ledger[identity(p)]==[p.stat().st_size,digest(p)]
    assert read(W/'ledger.gz')==ledger
    log(W/'closed.json',dict(base=BASE,origin=read(LOCAL/'S.json')['plan']['task'],stamp=guard(False),files=len(ledger),
        bytes=sum(t[0]for t in ledger.values()),sha=digest(W/'ledger.gz'),locks={k:digest(LOCAL/(k+'.json')) for k in ('S','M','CONFIRM','PICKS','DIAG')},
        policy='Local only. Historical DEV. Draft text is archived working material. No report or results in Git.'))
    print(read(W/'closed.json'))
def validate():
    stamp=read(W/'closed.json');assert stamp['sha']==digest(W/'ledger.gz')
    ledger=read(W/'ledger.gz')
    for name,(n,h)in ledger.items():
        p=ROOT/name
        assert p.stat().st_size==n and digest(p)==h,name
    locks()
    print('verified',len(ledger),stamp['bytes'])
if __name__=='__main__':
    if sys.argv[1]=='close':close()
    elif sys.argv[1]=='verify':validate()
    else:locks()
