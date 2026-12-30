"""One new local archive. Does not change any history or Git state."""
from envcx import *
from fixedcx import locked
import csv,io,stat,zipfile,msvcrt,ast
TOP=OUT.parent
INDEX=OUT/'inventory.gz'
CLOSED=OUT/'closed.json'
ZIP=TOP/'COMBAT-CONTEXT-1-HANDOFF.zip'
def meta(p):
    assert p.resolve()==p and not p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
    return dict(size=p.stat().st_size,sha256=digest(p))
def inventory():
    return {p.relative_to(TOP).as_posix():meta(p)for d in (OUT,TOP/'jobs')for p in sorted(d.rglob('*'))if p.is_file()and p not in (INDEX,CLOSED)}
def light():
    return {p.relative_to(ROOT).as_posix():meta(p)for d in (DOC,HOME)for p in sorted(d.glob('*'))if p.is_file()}
def pack(index,create=False):
    prefix='COMBAT-CONTEXT-1/'
    body=''.join(f"{v['sha256']}  {k}\n"for k,v in sorted(index.items())).encode()
    if create and not ZIP.exists():
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=8)as store:
            for k in sorted(index):store.writestr(prefix+k,(ROOT/k).read_bytes())
            store.writestr(prefix+'SHA256SUMS',body)
        write(ZIP,buf.getvalue())
    with zipfile.ZipFile(ZIP)as z:
        assert z.testzip()is None and len(z.namelist())==len(index)+1
        assert z.read(prefix+'SHA256SUMS')==body
        for k,v in index.items():assert sha(z.read(prefix+k))==v['sha256']
    return meta(ZIP)
def inspect_inputs():
    verify()
    a=get('freeze.json')
    assert a==orjson.loads((DOC/'FREEZE.json').read_bytes())
    assert digest(DOC/'LOCK.md')==a['agreement']
    assert all(digest(HOME/k)==v for k,v in a['code'].items())
    locked()
    for key in ('local','view2','grid','recover2','mguard'):
        d=OUT/'bin'/key
        assert digest(d/'tree9.exe')==read(d/'pin.json')['exe']
        assert all(digest(d/k)==v for k,v in read(d/'pin.json')['generated'].items())
    for f in HOME.glob('*.py'):ast.parse(f.read_text('utf8'))
    return a
def prepare():
    guard(True)
    a=inspect_inputs()
    jobs=[]
    for p in sorted((TOP/'jobs').glob('*.json')):
        v=read(p);assert v['active']==0 and v['free']>72e9 and v['ram']>=4e9
        assert v['peak']<=v['limit']<=6e9
        jobs.append(dict(start=v['start'],args=' '.join(v['args']),exit=v['result'],seconds=round(v['elapsed'],3),
                         peak=v['peak'],free=v['free'],ram=v['ram'],hash=digest(p)))
    export('JOBS.csv',jobs)
    x=get('audit.json')
    assert x['freeze']==digest(OUT/'freeze.json')
    report=dict(verification=x,models=get('data/train.json'),source=code(),jobs=len(jobs),
        failures=sum(t['exit']!=0 for t in jobs),lowest_disk=min(v['free']for v in jobs),
        lowest_ram=min(v['ram']for v in jobs),peak=max(v['peak']for v in jobs),
        results={f.name:digest(f)for f in DOC.glob('*.csv')},
        heavy={k:digest(OUT/k)for k in ['start.json','sample.json','freeze.json','choices.json','post.json','independent.json','roles.json','model/group.json','model/extra.json','receipts/locked/commit.json','audit.json','bin/mguard/pin.json','bin/recover2/pin.json']})
    if not (OUT/'review.json').exists():save('review.json',report)
    assert get('review.json')==report
    export('REVIEW.json',(OUT/'review.json').read_bytes())
    info('ready',digest(OUT/'review.json'),len(jobs),report['failures'],report['lowest_disk'],report['peak'])
def finalize(create):
    if create:guard(True)
    inspect_inputs()
    assert digest(OUT/'review.json')==digest(DOC/'REVIEW.json')
    a=get('review.json')
    assert code()==a['source']and all(digest(DOC/k)==v for k,v in a['results'].items())
    assert all(digest(OUT/k)==v for k,v in a['heavy'].items())
    assert all((DOC/f'{p}.md').is_file()for p in ['REPORT','SUMMARY','METHOD','LOCK','CASES','AUDIT','REPRODUCE'])
    assert get('audit.json')['counts']['fights']==192
    index=light()
    assert all(z['size']<2_000_000 for z in index.values())
    hist=inventory()
    if create and not INDEX.exists():save('inventory.gz',orjson.dumps(hist))
    assert hist==read(INDEX)
    body=dict(head=HEAD,branch=BRANCH,freeze=digest(OUT/'freeze.json'),review=digest(OUT/'review.json'),
              handoff=pack(index,create),manifest=meta(INDEX),light=len(index),items=len(hist),
              raw_bytes=sum(v['size']for v in hist.values()),light_bytes=sum(v['size']for v in index.values()))
    if create:
        save('closed.json',dict(body,at=now(),guard=watch(),scope='Research archive only. No external transfer or promotion.'))
    assert body.items()<=read(CLOSED).items()
    info(body,digest(CLOSED))
if __name__=='__main__':
    op=sys.argv[1]
    assert op in ('prepare','seal','verify')
    with (TOP/'lab.lock').open('r+b')as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:
            if op=='prepare':prepare()
            else:finalize(op=='seal')
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
