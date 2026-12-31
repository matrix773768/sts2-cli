"""Freeze before any engineering outcome. Historical samples, no blind strength claim."""
from dual5 import *
from contrast_f5 import first
def freeze():
    guard(True)
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
    assert all(not (W/n).exists()for n in ('paired','rebuilt','review'))
    c,r=[get(HOST/f'bench1{k}.json')for k in 'cr']
    assert c['weights']==r['weights']and c['threads']==r['threads']
    assert c['control']=={'entry':3,'binary':1,'records':1}and not c['denied']
    assert all(not first(get(W/'first'/p.name),get(p))for p in (W/'repeat').glob('*'))
    stats=[]
    for name,folder in [('bench1','test_b'),('cases','history_a')]:
        for p in sorted((W/name/'r').glob('*.gz')):
            x=get(p);w=x['result']['world']
            assert not first(x,get(W/name/'c'/p.name))and not first(x,get(W/name/'s'/p.name))
            for mode in 'rcp':
                assert get(W/folder/mode/p.name)['native']['proof']['binding']['status']=='verified'
            stats.append(dict(id=p.stem,cell=x['case']['cell'],roots=len(w['search_log']),hp=w['settled'][0]['hp'],
                head=w['por']['cHead'],lanes=x['result']['lanes'],wall=x['result']['wall'],dispatch=digest(p)))
    assert len(stats)==17 and set(x['cell']for x in stats)==set(CELLS)
    prep=get(HOST/'build/run2/input.json')
    for n,h in prep['inputs'].items():assert digest(HOST/'build/run2/source'/n)==h
    union={Path(q)for z in(c,r)for q in z['modules'].values()}
    pins={p.relative_to(R).as_posix():digest(p) for p in union if X not in p.parents}
    assets={Path(fn)for fn in c['loaded']}|{Path(q[1])for z in (r,c)for q in z['processes']}
    assets={p.relative_to(A).as_posix():digest(p)for p in assets if HOST not in p.parents and p.is_file()}
    deps=dict(code=pins,assets=assets,tool={p.name:digest(p)for p in [Path(prep['args'][0]),Path(prep['args'][2])]},
        rules=digest(ref.build.old.OUT/'native/input.json'),weights=c['weights'],src=prep['inputs'])
    record(HOST/'deps.json',deps)
    pack(sample(),'locked')
    assert not set(r['donor']for r in sample())&{r['donor']for r in dev()+historical()}
    inputs=['deps.json','debug.gz','history.gz','dev.gz','locked.gz','build/run2/input.json','build/run2/pin.json']
    lock('FROZEN',dict(stage='L+ engineering, unopened in F5',ids=sample(),prior=stats,reference=LOCK['binary'],
        config=PC,build=binary('run2'),same_probe=True,cmd=prep['args'],prerequisite='no comparison if receipt/weight/source mismatch',
        reference_route='Verify.original / poentry.battle, task A, B2-NBC, RL 192, dose 2, full natural offset',
        mode='queue EndTurn only on witnessed reserve 1, no bridge. Hold all others. Pressure is visible attack, validate after resolution.',
        samples='TREE8 DEV historical, t for development + four e regressions. h four per cell ordered by SHA256(["F5.1",id]). No replacements.',
        allocation='192 attempted native transitions. D free 4, contest up to 3 immediate, 2 common keys, strict >1. B and C common two.',
        verdict='All 32 strict exact including quote bits as JSON numbers, ordered offers, paths, first non-timing difference, flags, tape, replan, settlement. Failures count. No tolerance.',
        exceptions='Timings, proof status populated after selection, diagnostic f5. No claim for unexposed internal traces. Cold FULL + recompute + mutations. Hidden worlds from development.',
        dispatch=c['weights'],traps=c['control'],threads=c['threads'],
        measurement='Matched resident processes, one warm pilot each, alternate PR/RP, reverse pairs repeated after cold rebuild, full P/compat/Probe/reset sweeps, per-fight warning 20x',
        diagnostics='Duel and free gates, leader binding, overcommit, reserve witness, end turn handoff, active draw, zones, powers, enemies, F4. Missing branches stay untested.',
        source_changes=subprocess.check_output(['git','--no-optional-locks','status','--short','--branch'],cwd=R).decode().splitlines()),
        [HOST/p for p in inputs]+[W/'inputs.json',H2/'meta.json',BIN,HOST/'build/run2/f5.exe'])
    print(len(pins),len(assets),len(stats),sum(x['roots']for x in stats),digest(D/'FROZEN.json'))
if __name__=='__main__':freeze()
