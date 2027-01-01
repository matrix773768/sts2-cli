"""Top-level ledger of the fixed evidence and independent reviews.
Only the roots named below belong to this run. Never enumerate other campaigns."""
import archive7 as arch
from scores7 import R,D,W,H,X,load
from pathlib import Path
import sys,hashlib,json
def roots():
    groups=['run01','try7a','try7b','try7c','try7d','try7e','reader7','unsharedTry','unsharedAll','baseline7','order7a']
    for group in groups:
        for path in ((W,H)if group=='run01'else (W.parent/(W.name+'-'+group),H.parent/group)):
            yield group,path
def fingerprint(group,p):
    note=p/'closed.json'
    manifest=p/'evidence.sha256'
    meta=load(note)
    source=arch.digest(manifest)
    assert source==next(meta[n]for n in ['evidence','checksum','manifest','marker']if n in meta)
    files=arch.contents(p)
    target=sum(n for f,n in files)
    assert len(files)==next(meta[n]for n in ['files','records','count']if n in meta)
    assert target==meta['bytes']
    assert arch.hashblock(p,[f for f,n in files])==manifest.read_bytes(),p
    tag=arch.digest(note)
    if group=='reader7':
        ref=load(D/'PORTABLE.json')['marks'][p.name]
        assert ref['marker']==tag and ref['checksum']==source
    if group=='run01':
        ref,=[v for v in load(D/'CLOSED.json')if v['name']==p.relative_to(R.parent).as_posix()]
        assert ref['marker']==tag and ref['evidence']==source
    return dict(root=p.relative_to(R.parent).as_posix(),count=len(files),bytes=target,seal=tag,index=source)
def main(store=False):
    assert __debug__
    arch.inputs()
    for tag in ('UNSHARED','DIRECT_F6','ORDER','PORTABLE','CLOSED','REVIEWED'):
        assert (D/(tag+'.json')).is_file()
    proof={};markers=[]
    for group,p in roots():
        markers.append(fingerprint(group,p))
        print(markers[-1]['root'],markers[-1]['count'],markers[-1]['bytes'],flush=True)
        for suffix in ('closed.json','evidence.sha256'):
            path=p/suffix;proof[path.relative_to(R.parent).as_posix()]=arch.digest(path)
    for p in [X/'integrity7.py',X/'outcomes7.py']+[p for p in D.glob('*.json')if p.name!='EVIDENCE.json']:
        proof[p.relative_to(R.parent).as_posix()]=arch.digest(p)
    # Ensure every delivered program and score table is in the receipt chain.
    checked=set(proof)
    for p in D.glob('*.json'):
        if p.name=='EVIDENCE.json':continue
        obj=load(p)
        if isinstance(obj,dict)and isinstance(obj.get('files'),dict):
            checked.update(obj['files'])
    for p in [*X.glob('*.py'),*X.glob('*.rs'),*D.glob('*.csv')]:
        assert p.relative_to(R.parent).as_posix() in checked,p
    stats=dict(count=sum(k['count']for k in markers),bytes=sum(k['bytes']for k in markers))
    data=dict(scope='W and H pairs. Count excludes the outer manifest and closure marker per root.',
          totals=stats,roots=markers,files=proof)
    path=D/'EVIDENCE.json'
    if store:arch.record(path,data)
    assert load(path)==data
    print(stats,arch.digest(path))
if __name__=='__main__':main('record'in sys.argv)
