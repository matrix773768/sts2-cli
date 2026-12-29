from panel import *
ARMS=dict(archive=[0,58000],direct=[260,58000],plain=[768,58000],shared=[769,58000],
          fast=[260,107000],deep=[769,132000],suffix=[1859,132000])
FULL=['archive','fast','deep','P']
def assets():
    verify()
    cache={}
    for tag in ['next','price']:
        k=f'bin/{tag}/pin.json';z=get(k)
        assert digest(OUT/f'bin/{tag}/tree9.exe')==z['exe']
        for f,h in z['source'].items():assert digest(OUT/f'bin/{tag}'/f)==h
        assert digest(build9.network())==z['model']
        for f,h in z['generator'].items():assert digest(HOME/f)==h,(tag,f)
        cache[tag]=digest(OUT/k)
    return dict(pins=cache,worlds=digest(OUT/'sample.json'),archive=check_bin(A4,'a4')['exe'],teacher=digest(build9.network()),
        calibration=digest(DOC/'NEXT_MATCH.csv'),parent=PARENT,source=HEAD)
def lock():
    guard(True)
    assert not git('diff','--cached','--name-only')
    assert len(table(DOC/'NEXT_MATCH.csv'))==512
    assert len(list((OUT/'smoke/price').glob('*.gz')))==64
    assert sum(int(y['checks'])for y in table(DOC/'NEXT_CHECK.csv'))==56346
    h=save('freeze.json',dict(at=now(),code=src_hash(),assets=assets(),arms=ARMS,full=FULL,depth=7,repeat=2,
      held='48 worlds within two-act DEV, first display plus first a4 new choice turn>=2 if available. Two reversed interleaved repeats. P and other full arms on all 24 Elite/Boss. No substitution. Technical gaps retained unresolved.',
      price='96 independent shared continuation tickets on all a4 menu paths at each held root. Frozen POR style 0 after each committed path. Report fixed choice differences, not policy truth. Mean-min plug-in regret subject to selection bias. Two disjoint halves cross-fit. Suffix secondary.',
      count='Take same root action, first explicit later turn free nodes. Common means identical sequence of actions and ticket cylinders up to first hit. Separate newly opened tree from changes of descendants. No batch credit.',
      decision='primary deep vs archive, isolate incremental shared speed via fast vs deep, suffix development only secondary diagnostics. Keep original ties and first. No adaptation after freeze. Bootstrap worlds, paired 95%.'))
    info('freeze',h)
def locked():
    v=get('freeze.json')
    assert v['assets']==assets() and v['arms']==ARMS and v['full']==FULL
    for f,h in v['code'].items():assert digest(HOME/f)==h,f
    return digest(OUT/'freeze.json')
if __name__=='__main__':lock()
