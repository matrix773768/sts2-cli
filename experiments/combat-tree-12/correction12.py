"""Repeat all historical entries after a rule-only amendment. No old tapes are used."""
from repair12 import *
import panel12 as panel
import verify12
api=inputs()
TAG='b6'
LOCK=REPAIR/'freeze.json'
OLD='ba6b060fe65083e8c9ccc71bc8a9c7111c1e876993ccd3d4b7a3e65e4d1cdad1'
AMEND='repair12.py rebind12.py correction12.py verify12.py'
def binds(tag,check=False):
    verify()
    assert digest(OUT/'freeze.json')==OLD and tag==TAG
    original=get('freeze.json')['binds']
    assert original['config']==digest(ROOT/'configs/rep-outer-official.json')
    assert original['weights']==digest(ft.G1) and original['setup']==ft.limb(58).vec()
    assert api.pv.h.OUT==api.pv.ac.OUT==OUT
    d=NEW/tag
    p=read(d/'pin.json')
    assert p['input']==digest(d/'inputs.json') and p['model']==original['model']==digest(b9.network())
    assert p['exe']==digest(d/'tree9.exe')
    assert '72 passed; 0 failed' in (OUT/TARGET/'tests.txt').read_text()
    assert all(digest(HOME/k)==v for k,v in original['code'].items())
    amended={k:digest(HOME/k) for k in AMEND.split()}
    if check:
        old=get('unified/b5/inputs.json')
        now_=read(d/'inputs.json')
        assert old['args'][:-1]==now_['args'][:-1]
        for k,folder in (('src','source'),('rules','rules')):
            assert set(old[k])==set(now_[k])
            for f,h in now_[k].items():assert digest(NEW/folder/f)==h,f
        changed={k for k,v in old['src'].items()if now_['src'][k]!=v}
        assert changed=={'Cargo.toml',*['engine/'+n+'.rs' for n in ('actions','effects','enemies','health','listeners')]}
        assert (BUILD/'source/Cargo.toml').read_text().replace(BUILD.as_posix(),NEW.as_posix())==(NEW/'source/Cargo.toml').read_text()
        name='crates/sts2-core/src/algebra9.rs'
        assert [k for k,v in old['rules'].items()if now_['rules'][k]!=v]==[name]
        assert project((BUILD/'rules'/name).read_text())==(NEW/'rules'/name).read_text()
        for k,data in corrected().items():
            assert sha(data.encode())==digest(OUT/TARGET/k)
            if k.startswith('engine/'):assert digest(NEW/'source'/k)==digest(OUT/TARGET/k)
        assert all(digest(OUT/TARGET/k)==h for k,h in get(TARGET+'/pin.json')['files'].items())
        assert (NEW/'source/src/bin/math12.rs').read_text()==joined()
        assert oldmath.inputs()==get('start.json')['assets']
    return dict(original,code=dict(original['code'],**amended),exe=p['exe'],build=digest(d/'pin.json'),
        compiler=p['input'],pack=digest(OUT/TARGET/'pin.json'))
def precheck():
    panel.locked()
    apply()
    mapping.unit_test()
    run=types.FunctionType(verify12.tests.__code__,dict(vars(verify12),binding=binds))
    run(TAG,'repaired')
def freeze():
    panel.locked()
    assert not git('diff','--cached','--name-only') and len(ordered())==4352
    controls=get(f'tests/{TAG}.json')
    pin=binds(TAG,True)
    assert controls['code']==pin['exe'] and all(controls['reject'].values())
    probe=get('repair/final.json')
    assert probe['src']==digest(HOME/'repair12.py') and probe['service']==pin['pack']
    assert len(probe['records'])==10 and all(v['action']=='matched' for v in probe['records'].values())
    info('second lock',save('repair/freeze.json',dict(tag=TAG,at=now(),binds=pin,parent=OLD,
        tests=digest(OUT/f'tests/{TAG}.json'),first_edges=digest(REPAIR/'final.json'),
        policy='Rule repairs only. Same weights, search and thresholds. Repeat all 4352 from physical roots, failures count as zero. No change to the baseline or the analysis. Historical regression only.')))
def amended_lock():
    z=get('repair/freeze.json')
    assert z['parent']==OLD and z['binds']==binds(TAG)
    return TAG,digest(LOCK)
def lane(i,n):
    apply()
    engine=types.FunctionType(panel.lane.__code__,dict(vars(panel),locked=amended_lock,OUT=REPAIR,
         get=lambda k:get('repair/'+k),save=lambda k,a:save('repair/'+k,a)))
    return engine(i,n)
def run(n):
    amended_lock()
    types.FunctionType(panel.run.__code__,dict(vars(panel),lane=lane))(n)
if __name__=='__main__':
    {'test':precheck,'freeze':freeze,'run':lambda:run(int(sys.argv[2]))}[sys.argv[1]]()
