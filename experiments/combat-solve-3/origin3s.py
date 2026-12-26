"""Pin the actual lab, dependency identities and pre-generation split."""
from scan3s import *
LEARN='StrikeIronclad IronWave TwinStrike Inflame Bludgeon UltimateStrike StoneArmor Pyre SwordBoomerang Claw Stack Caltrops'.split()
TRANSFER='DingyDagger RipAndTear RuptureCard Leap'.split()
REJECT='ThrummingHatchet FightMe ExpectAFight StampedeCard Havoc'.split()
CHECK='FightMe ExpectAFight StampedeCard'.split()
def inputs3():
    native=read(NATIVE/'meta.json')
    m=NATIVE/'source'
    assert hashfile(NATIVE/'lab.exe')==native['binary']['sha256']
    assert all(hashfile(m/k)==h for k,h in native['source'].items())
    deps=(m/'Cargo.toml').read_text()
    for name in ('sts2-content','sts2-core'):assert (CR/name).as_posix()in deps
    assert 'V0_113_0'in (m/'src/environment.rs').read_text()
    files={p.relative_to(CR).as_posix():hashfile(p) for d in [CORE,CC]for p in d.rglob('*.rs')}
    for p in (CC.parent/'lib.rs',CC.parent.parent/'Cargo.toml',CORE.parent/'Cargo.toml'):
        files[p.relative_to(CR).as_posix()]=hashfile(p)
    return dict(native=hashfile(NATIVE/'meta.json'),files=files,binary=native['binary'],version='V0_113_0')
def pre():
    baseline()
    assert git('rev-parse','HEAD')==BASE3s and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--cached','--name-only')and not git('diff','--name-only')
    src=inputs3()
    put3s('sources.gz',src)
    kit=Path.home()/'Downloads/COMBAT-SOLVE-3.zip'
    assert hashfile(kit)=='1492d99a2857fea5f2043ee51367355a26a0a4f45d7a5f523a16a4b4e24c0953'
    import zipfile
    with zipfile.ZipFile(kit)as z:
        assert all((KIT3s/Path(s).name).read_bytes()==z.read(s)for s in z.namelist())
    v=dict(at=now(),base=BASE3s,version=src['version'],registry=hashfile(Z3s/'sources.gz'),source_count=len(src['files']),
        archive=hashfile(kit),access=hashfile(access.RECEIPT),scan=hashfile(Z3s/'scan.gz'),prior=hashfile(Zss/'closed.json'),
        learn=LEARN,transfer=TRANSFER,existing=CHECK,reject=REJECT,method='match whole handler and upgrade, pinned helper semantics, no execution of source')
    put3s('start.json',v);print(v)
def pinned(full=False):
    a=read(Z3s/'start.json')
    assert a['learn']==LEARN and a['transfer']==TRANSFER and a['registry']==hashfile(Z3s/'sources.gz')
    d=read(Z3s/'sources.gz')
    if full:assert inputs3()==d
    return d
if __name__=='__main__':pre()
