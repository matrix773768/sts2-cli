"""Issue exactly one scoped fixed-fight certificate after replay and quarantine checks."""
from common import *
import gate
def qualify():
    v=sig(gate.identity('fixed'))
    gate.clear(v)
    a=read(T/'independent.json')
    assert len(a['panels'])==1 and a['reader']==fh(H/'verify_release.py')
    f,=a['panels']
    assert f['version']==v and f['panel']=='checkF' and len(f['blocks'])==4
    d=T/'checkF'
    assert fh(d/'drained.json')==read(T/'pause-user.json')['fixed']
    assert read(T/'resume-fixed.json')['fixed_version']==v
    for i,b in enumerate(f['blocks']):
        audit=read(d/f'b{i}/match.json')
        assert audit['match'] and audit['units']==b['rows']['units'] and audit['validated']==b['rows']['passed']
        assert b['rows']['units']==b['rows']['rooms']
    z=read(T/'restore-fixed/restored.json')
    assert z['version']==v and len(z['items'])==4
    skip={int(s) for p in d.glob('b*/TRAIN/block.json') for k in ('uniform','risk') for s in read(p)['coverage'][k]}
    assert not {r[0] for r in z['items']}&skip
    reg=HOME/'regression/fixed-gates/regression.json'
    iso=HOME/'regression/fixed-isolation/passed.json'
    assert read(iso)['pilotF4']['failed'] and read(iso)['pilotF4']['replayed']
    assert len(read(reg)['passed'])==29 and all(x['passed'] for x in read(reg)['passed'])
    assert read(reg)['cache']['warm']['create']==0
    info=dict(scope='isolated fixed only; P/W-safe@192; no conditional labels or natural runs',
        versions={'fixed':v},launcher=fh(H/'recover.py'),profiles=fh(H/'profiles.json'),reader=a['reader'],
        audit=fh(T/'independent.json'),matrix=fh(reg),isolation=fh(iso),recovery={'fixed':fh(T/'restore-fixed/restored.json')},
        baseline=fh(d/'identity.json'),blocks=read(T/'pause-user.json')['fixed_matches'])
    print('qualified fixed',v,put(D/'qualification.json',info))
if __name__=='__main__':qualify()
