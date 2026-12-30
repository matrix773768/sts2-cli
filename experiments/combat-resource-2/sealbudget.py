"""Hash all research inputs and receipts. Package only the lightweight reproducible portion."""
from budgetenv import *
from build10 import H2
from lockbudget import locked
import ast,io,csv,re,stat,msvcrt,zipfile,xml.etree.ElementTree as xml
TOP=OUT.parent
INDEX=OUT/'inventory.gz'
CLOSED=OUT/'closed.json'
PACKAGE=TOP/'COMBAT-RESOURCE-2-HANDOFF.zip'
def meta(f):
    assert f.resolve()==f and not f.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
    return dict(size=f.stat().st_size,sha256=digest(f))
def light():
    return {f.relative_to(ROOT).as_posix():meta(f)for d in (DOC,HOME)for f in sorted(d.iterdir())if f.is_file()}
def heavy():
    return {f.relative_to(TOP).as_posix():meta(f)for d in (OUT,TOP/'jobs')for f in sorted(d.rglob('*'))if f.is_file()and f not in [INDEX,CLOSED]}
def check(pending=()):
    if not CLOSED.exists():
        locked()
        assert git('branch','--show-current')==BRANCH and git('rev-parse','HEAD')==HEAD
    assert get('audit.json')['freeze']==digest(OUT/'freeze.json')
    assert get('audit.json')['scores']['missingPOR']==0
    assert get('audit.json')['native']['FULL']==get('fights.json')['n']
    for tag in ['plain','b1','b2','b3']:
        d=OUT/'build'/tag
        t=read(d/'pin.json')
        assert t['input']==digest(d/'input.json')
        assert digest(LOG.parent/t['binary']['path'])==t['binary']['sha256']
        inputs=read(d/'input.json')['inputs']
        for k,v in inputs.items():
            path=d/Path(k).name if k in ['src/bin/collect.rs','src/bin/look10.rs']else OUT/'build/src'/k
            if tag=='plain' and k=='src/environment.rs':path=H2/'source'/k
            assert digest(path)==v,path
    for d in (DOC,HOME):
        for f in d.iterdir():
            assert f.is_file()and f.stat().st_size<2_000_000,f
            data=f.read_text('utf8')
            assert b'\r'not in f.read_bytes()
            if f.suffix=='.csv':
                rows=list(csv.reader(io.StringIO(data)))
                assert all(len(row)==len(rows[0])for row in rows)
            elif f.suffix=='.md':
                assert all(k in pending or (d/k).is_file()for k in re.findall(r'\]\(([^)]+)\)',data)),f
            elif f.suffix=='.py':ast.parse(data)
            elif f.suffix=='.svg':xml.fromstring(data)
            assert all(s.rstrip()==s for s in data.splitlines()),f
def prepare():
    guard(True);check(('JOBS.csv','FREEZE.json','REVIEW.json'))
    jobs=[]
    for p in sorted((TOP/'jobs').glob('*.json')):
        x=read(p)
        assert x['active']==0 and x['free']>72e9 and x['ram']>=4e9 and x['peak']<=x['limit']<=6e9
        jobs.append(dict(start=x['start'],args=' '.join(x['args']),exit=x['result'],seconds=round(x['elapsed'],3),
           peak=x['peak'],free=x['free'],ram=x['ram'],hash=digest(p)))
    assert jobs
    export('JOBS.csv',jobs)
    export('FREEZE.json',(OUT/'freeze.json').read_bytes())
    summary=dict(verification=get('audit.json'),native=get('fights.json'),scoring=get('roots.json'),code=code(),
        jobs=len(jobs),errors=sum(j['exit']!=0 for j in jobs),min_disk=min(r['free']for r in jobs),
        min_ram=min(r['ram']for r in jobs),peak=max(r['peak']for r in jobs),
        csv={p.name:digest(p)for p in DOC.glob('*.csv')},mandatory={k:digest(OUT/k)for k in [
            'roles.json','freeze.json','scored.gz','audit.json','roots.json','fights.json',
            'development.json','mechanism.gz','revision.gz','hidden.json','safety.json','gaps.json','isolate.json']})
    if not (OUT/'review.json').exists():save('review.json',summary)
    assert summary==get('review.json')
    export('REVIEW.json',(OUT/'review.json').read_bytes())
    info('review',digest(OUT/'review.json'),*[summary[k]for k in ['jobs','errors','min_disk','min_ram','peak']])
def pack(small,create):
    pre='COMBAT-RESOURCE-2/'
    text=''.join(f"{v['sha256']}  {k}\n"for k,v in sorted(small.items())).encode()
    if create and not PACKAGE.exists():
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=8)as z:
            for k in sorted(small):
                z.writestr(pre+k,(ROOT/k).read_bytes())
            z.writestr(pre+'SHA256SUMS',text)
        write(PACKAGE,buf.getvalue())
    with zipfile.ZipFile(PACKAGE)as z:
        assert z.testzip()is None and len(z.namelist())==len(small)+1
        assert z.read(pre+'SHA256SUMS')==text
        for k,v in small.items():assert sha(z.read(pre+k))==v['sha256']
    return meta(PACKAGE)
def finish(create):
    if create:guard(True)
    check()
    r=get('review.json')
    assert digest(OUT/'review.json')==digest(DOC/'REVIEW.json')
    assert digest(OUT/'freeze.json')==digest(DOC/'FREEZE.json')
    assert all(digest(DOC/k)==v for k,v in r['csv'].items())and r['code']==code()
    assert all(digest(OUT/k)==v for k,v in r['mandatory'].items())
    for k in ('REPORT','PILOT','METHOD','LOCK','CASES','AUDIT','REPRODUCE'):assert (DOC/(k+'.md')).is_file()
    small=light();hist=heavy()
    if create and not INDEX.exists():save('inventory.gz',orjson.dumps(hist))
    assert hist==read(INDEX)
    data=dict(head=HEAD,branch=BRANCH,freeze=digest(OUT/'freeze.json'),review=digest(OUT/'review.json'),
        handoff=pack(small,create),manifest=meta(INDEX),light=len(small),items=len(hist),
        raw_bytes=sum(v['size']for v in hist.values()),light_bytes=sum(v['size']for v in small.values()))
    if create:
        save('closed.json',dict(data,at=now(),guard=watch(),scope='Local research only. No promotion or push.'))
    assert data.items()<=read(CLOSED).items()
    info(data,digest(CLOSED))
if __name__=='__main__':
    op=sys.argv[1];assert op in ('prepare','seal','verify')
    with (TOP/'lab.lock').open('r+b')as file:
        file.seek(0);msvcrt.locking(file.fileno(),msvcrt.LK_NBLCK,1)
        try:
            if op=='prepare':prepare()
            else:finish(op=='seal')
        finally:
            file.seek(0);msvcrt.locking(file.fileno(),msvcrt.LK_UNLCK,1)
