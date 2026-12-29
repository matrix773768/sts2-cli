"""Private close and a portable lightweight handoff. Run outside the monitored job, once it has exited."""
from night8 import *
from post8 import check_light
import msvcrt
HOME=OUT.parent
ZIP=HOME/'COMBAT-TREE-8-NIGHT-HANDOFF.zip'
def checksum(f):
    h=hashlib.sha256()
    with f.open('rb')as fd:
        while part:=fd.read(2**20):h.update(part)
    return h.hexdigest()
def files(base,omit=()):
    ans={}
    for p in sorted(base.rglob('*')):
        key=p.relative_to(base).as_posix()
        if key in omit or '__pycache__'in p.parts:continue
        if not p.is_file():continue
        assert not p.is_symlink()and not p.name.startswith('.eb-'),p
        ans[key]=[p.stat().st_size,checksum(p)]
        if len(ans)%10000==0:print(base.name,len(ans),flush=True)
    return ans
def jobs():
    results=[read(f)for f in sorted((HOME/'jobs').glob('*.json'))]
    assert results and all(not v['active']for v in results)
    wall=sum(r['elapsed']for r in results)
    return dict(n=len(results),wall=round(wall,2),status=dict(Counter(r['result']for r in results)),
      min_free=min(r['free']for r in results),min_ram=min(r['ram']for r in results),
      peak=max(r['peak']for r in results),active_at_end=0)
def other():
    return {'jobs/'+f:v for f,v in files(HOME/'jobs').items()}|{'reserved.json':[(HOME/'reserved.json').stat().st_size,digest(HOME/'reserved.json')]}
def close():
    check_light();verify()
    from blind8 import locked
    f=locked()
    assert get('allocation.json')['pin']==digest(OUT/'freeze.json')
    assert not git('diff','--cached','--name-only')
    assert all((DOC/q).is_file()for q in ['REPORT.md','AUDIT.md','REPLAY_T.csv','NATURAL.csv','FIXED.csv','COVERAGE.csv','PAIRS.csv','RUNBOOK.md'])
    assert (OUT/'review/conclusion.json').is_file()
    assert not (DOC/'SEAL.json').exists()
    book=files(OUT,('closed.json',))
    summary=jobs();doc=files(DOC,('SEAL.json',));code=files(HERE)
    assert all(code[k][1]==v for k,v in f['files'].items())
    assert sha(raw(get('plan.json')))==f['plan']
    receipt=dict(episode=HERE.name,base=HEAD,branch=BRANCH,at=now(),start=START,deadline=get('start.json')['end'],
        pin=digest(OUT/'freeze.json'),allocation=digest(OUT/'allocation.json'),policy=f['sha'],
        review=digest(OUT/'review/conclusion.json'),space=check_light(),seconds_left=remain(),job_summary=summary,
        private_bytes=sum(n for n,_ in book.values()),private_files=len(book),code_files=len(code),reports_excluding_seal=len(doc))
    write(OUT/'closed.json',dict(private=book,code=code,docs=doc,sidecars=other(),receipt=receipt))
    write(DOC/'SEAL.json',dict(receipt,closed_sha256=digest(OUT/'closed.json')))
    print('closed',receipt)
def check(full=False):
    r=read(DOC/'SEAL.json')
    assert r['closed_sha256']==digest(OUT/'closed.json')
    b=get('closed.json')
    assert b['receipt']=={k:v for k,v in r.items()if k!='closed_sha256'}
    assert b['code']==files(HERE)and b['docs']==files(DOC,('SEAL.json',))
    assert b['sidecars']==other()
    for k in ('review/conclusion.json','allocation.json','freeze.json','native/dune1/tree8.exe','registry.json','plan.json'):
        assert b['private'][k][1]==checksum(OUT/k)
    for k,v in get('freeze.json')['files'].items():assert b['code'][k][1]==v
    if full:assert b['private']==files(OUT,('closed.json',))
    print('seal verified',r['closed_sha256'],r['private_files'],'full',full)
def handoff():
    check()
    buf=io.BytesIO()
    manifest={}
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7)as z:
        for base in [HERE,DOC]:
            for k,(_,sig)in files(base).items():
                name=(base/k).relative_to(ROOT).as_posix()
                data=(base/k).read_bytes()
                assert sha(data)==sig
                manifest[name]=sig
                z.writestr(name,data)
        z.writestr('SHA256SUMS',''.join(v+'  '+k+'\n'for k,v in manifest.items()).encode('utf8'))
    write(ZIP,buf.getvalue())
    with zipfile.ZipFile(ZIP)as z:
        assert z.testzip()is None and set(z.namelist())==set(manifest)|{'SHA256SUMS'}
        for k,v in manifest.items():assert sha(z.read(k))==v
    sig=digest(ZIP)
    write(ZIP.with_suffix('.sha256'),(sig+'  '+ZIP.name+'\n').encode())
    print('handoff',ZIP,len(manifest),ZIP.stat().st_size,sig,watch(),now())
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='check':check('--full'in sys.argv)
    elif mode=='jobs':print(jobs())
    elif mode in ['close','handoff']:
        with (HOME/'writer.lock').open('r+b')as file:
            msvcrt.locking(file.fileno(),msvcrt.LK_NBLCK,1)
            try:
                if mode=='close':close()
                handoff()
            finally:
                file.seek(0);msvcrt.locking(file.fileno(),msvcrt.LK_UNLCK,1)
    else:raise ValueError(mode)
