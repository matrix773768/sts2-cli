"""Freeze portable reports and immutable local evidence. Only compiler and scratch files are excluded."""
from corerun import *
from zipfile import ZipFile,ZIP_DEFLATED
import io
def key(p):
    assert p.is_file()and p.resolve()==p
    return dict(bytes=p.stat().st_size,sha256=digest(p))
def public():
    return {p.relative_to(ROOT).as_posix():key(p)for d in (HOME,DOC)for p in sorted(d.iterdir())if p.name!='SEAL.json'}
def private():
    paths=list(OUT.glob('*.json'))+[OUT/'historical.gz',OUT/'gap.gz',OUT.parent/'reserved.json']
    for d in ['dev1','dev2','incidents','issued','paired','separate','runlogs','audit','technical','build/src','build/relay1','stderr']:
        paths.extend(p for p in (OUT/d).rglob('*')if p.is_file())
    return {p.relative_to(OUT.parent).as_posix():key(p)for p in sorted(paths)if p.name!='closed.json'}
def check():
    verify()
    assert len(get('registry.json')['worlds']['paired'])==512
    assert get('recount.json')['n']==512
    assert len(table(DOC/'PAIRS.csv'))==512
    assert len(list((OUT/'audit/paired').glob('*.json')))==512
    assert digest(OUT/'freeze.json')==get('separate/lock.json')['main']
    assert get('freeze.json')['policy']==FROZEN
    assert get('separate/lock.json')['code']==digest(HOME/'official.py')
    for f,h in get('freeze.json')['code'].items():assert h==digest(HOME/f)
    assert digest(OUT/'registry.json')==get('start.json')['registry']==read(OUT.parent/'reserved.json')['sha']
    assert all(read(q)['active']==0 for q in (OUT.parent/'jobs').glob('*.json'))
    assert not git('diff','--cached','--name-only')
def inventory():
    check()
    files=private()
    h=save('inventory.gz',orjson.dumps(files,option=orjson.OPT_SORT_KEYS))
    assert get('inventory.gz')==files
    info('inventory',h,len(files),sum(e['bytes']for e in files.values()))
def close():
    check();guard(True)
    assert not (OUT/'closed.json').exists()
    assert get('inventory.gz')==private()
    assert (DOC/'RUNBOOK.md').is_file() and (DOC/'REPORT.md').is_file()
    m=dict(study=HOME.name,at=now(),base=HEAD,policy=FROZEN,roster=digest(OUT/'registry.json'),
        freeze=digest(OUT/'freeze.json'),supplement=digest(OUT/'separate/lock.json'),
        records=key(OUT/'inventory.gz'),readback=key(OUT/'recount.json'),files=public())
    report('SEAL.json',(orjson.dumps(m,option=orjson.OPT_SORT_KEYS|orjson.OPT_INDENT_2)+b'\n'))
    assert read(DOC/'SEAL.json')==m
    z=io.BytesIO();files=public()
    files[(DOC/'SEAL.json').relative_to(ROOT).as_posix()]=key(DOC/'SEAL.json')
    with ZipFile(z,'w',compression=ZIP_DEFLATED,compresslevel=6)as archive:
        for rel in files:archive.write(ROOT/rel,rel)
    path=OUT.parent/'COMBAT-TREE-10-NATURAL-512.zip'
    write(path,z.getvalue())
    with ZipFile(path)as archive:
        assert set(archive.namelist())==set(files) and not archive.testzip()
        assert all(sha(archive.read(k))==v['sha256']for k,v in files.items())
    jobs={k.name:key(k)for k in sorted((OUT.parent/'jobs').glob('*.json'))}
    h=save('closed.json',dict(at=now(),files=files,jobs=jobs,inventory=m['records'],bundle=key(path),free=watch()['free']))
    assert digest(OUT/'closed.json')==h and get('closed.json')['files']==files
    info('closed',h,'bundle',key(path))
if __name__=='__main__':dict(inventory=inventory,close=close)[sys.argv[1]]()
