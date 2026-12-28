"""Exclusive local close and small export. Neither raw receipts nor reserve metadata are exported."""
from verify1 import *
import msvcrt,zipfile,re,io
DOCS={'REPORT.md','RUNBOOK.md','AUDIT.md','.gitattributes','BASELINE.csv','DISTRIBUTIONS.csv','CONDITIONS.csv',
      'JOBS.csv','ROSTER.csv','TIERS.csv','REGRESSION.csv','PANEL.json','FAILURES.csv'}
ARCHIVE=ROOT.parent/'COMBAT-A1-EB-PANEL-1-results.zip'
def publish_files():
    files={}
    for base in (HERE,DOC):
        for f in sorted(base.iterdir()):
            if f.name=='__pycache__':continue
            assert f.is_file()and f.resolve()==f
            if base==HERE:assert f.suffix=='.py' or f.name=='.gitattributes'
            else:assert f.name in DOCS|{'SEAL.json'}
            files[f.relative_to(ROOT).as_posix()]=f.read_bytes()
    return files
def leak_check(files):
    text=b'\n'.join(files.values()).decode('utf8')
    reg=get('registry.json');m=get('manifest.json')
    assert not any('C:\\Users' in x or '\x00'in x for x in text.splitlines())
    for r in reg['plan']:
        assert str(r['seed'])not in text and str(r['master'])not in text and r['canon']not in text
        assert panel.tag(r) not in text
    for r in m['rows']:assert r['public']not in text
    for x in get('reference.json')['files'].values():assert x not in text
    assert not {r['donor']for r in panel.old()if r['donor']in text}
def makezip(files):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as archive:
        for name,data in files.items():
            info=zipfile.ZipInfo(name,(2026,12,28,0,0,0))
            archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return buf.getvalue()
def dry():
    guard();assert git('rev-parse','HEAD')==BASE and git('branch','--show-current')==BRANCH
    assert not git('diff','--cached','--name-only')
    pub=verify_inputs()
    assert not ARCHIVE.exists()
    assert set(listing(DOC))==DOCS
    assert not any(q.suffix=='.tmp'for q in OUT.rglob('*'))
    jobs=sorted(map(read,(OUT.parent/'jobs').glob('*.json')),key=lambda v:v['at'])
    assert all(j['active']==0 for j in jobs)
    errors=[j['args']for j in jobs if j['result']]
    faults=sorted(map(read,(OUT/'faults').glob('*.json')),key=lambda v:v['at'])
    assert errors[:3]==[['flow','collect','8'],['reference1'],['reference2']]and all(e==['retry1']for e in errors[3:])
    assert len(faults)==len(errors)and [f['index']for f in faults[:3]]==[8,0,429]
    assert all("0<test['wall']<=timing['wall']"in f['error']for f in faults[2:])
    resumed=sorted(map(read,(OUT/'resumptions').glob('*.json')),key=lambda u:u['at'])
    assert [r['count']for r in resumed]==[f['index']for f in faults[2:]]
    for r in resumed:
        assert r['manifest']==pub['manifest']and len(r['complete'])==r['count']
        assert all(digest(native.baseline_file(s))==h for s,h in r['complete'].items())
    assert not any(f.is_file()for f in (OUT/'hosts').glob('*/faults/**/*'))
    leak_check(publish_files())
    return pub
def seal():
    with (OUT.parent/'writer.lock').open('a+b')as lock:
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        try:
            pub=dry()
            vault=listing(OUT);parents=sidecars()
            closed=dict(name=NAME,at=now(),base=BASE,manifest=pub['manifest'],registry=pub['registry'],
                        audit=pub['audit'],private=vault,sidecars=parents,docs=listing(DOC),code=listing(HERE))
            receipt=dict(closed_sha256=sha(raw(closed)),sealed=closed['at'],base=BASE,manifest=pub['manifest'],
                         audit=pub['audit'],artifacts=len(vault),bytes=sum(v[0]for v in vault.values()),sidecars=len(parents),
                         scope='evaluation only. No training or reuse of any reserved world.')
            files=publish_files()
            files[(DOC/'SEAL.json').relative_to(ROOT).as_posix()]=raw(receipt)
            leak_check(files)
            encoded=makezip(files)
            emit('SEAL.json',receipt)
            writeout('closed.json',closed)
            assert digest(OUT/'closed.json')==receipt['closed_sha256']
            write(ARCHIVE,encoded)
            with zipfile.ZipFile(ARCHIVE)as z:
                assert z.testzip()is None and set(z.namelist())==set(files)
                assert all(z.read(k)==v for k,v in files.items())
            print('sealed',receipt,'zip',digest(ARCHIVE),len(files),len(encoded))
        finally:
            lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
if __name__=='__main__':
    if sys.argv[1]=='dry':print('dry OK',dry()['manifest'])
    elif sys.argv[1]=='seal':seal()
    else:raise ValueError()
