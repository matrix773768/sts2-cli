"""External inventory and independent verifier for this BV8 run only."""
from bv import *
from collections import Counter
import zipfile
DOC=R/'docs/outer-bv-8-results.md'
INDEX=U/'inventory.json.gz'
CLOSED=U/'closed.json'
def independent(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def files(root):
    assert root in (E,U)
    def fail(exc):raise exc
    for d,sub,names in os.walk(root,onerror=fail):
        sub.sort()
        for name in sub:
            assert not (Path(d)/name).is_symlink()
        assert '__pycache__' not in sub
        for name in sorted(names):
            path=Path(d)/name
            if path in (INDEX,CLOSED,OUT/'closed.json'):continue
            assert path.is_file() and not path.is_symlink() and not path.name.endswith('.partial'),path
            yield path
def footprint(p):
    with p.open('rb') as f:
        st=os.fstat(f.fileno())
        h=hashlib.sha256()
        for b in iter(lambda:f.read(4194304),b''):h.update(b)
    return [st.st_size,h.hexdigest()]
def index():
    assert not INDEX.exists() and not CLOSED.exists()
    begin=time.time()
    totals=Counter();entries={}
    for p in files(U):
        key=p.relative_to(U)
        size,h=footprint(p)
        totals[key.parts[0]]+=size
        entries[key.as_posix()]=[size,h]
    record=dict(roots=dict(totals),bytes=sum(totals.values()),files=entries,elapsed=elapsed(),start=begin,wall=time.time()-begin)
    save(INDEX,record)
    print('indexed',len(entries),record['bytes'],record['wall'],stamp())
def check_files():
    entries=load(INDEX)['files']
    assert set(entries)=={p.relative_to(U).as_posix() for p in files(U)}
    count=0
    for name,(size,h) in entries.items():
        p=U/name
        assert p.stat().st_size==size and independent(p)==h,p
        count+=1
    return count
def references():
    reg=load(OUT/'registration.json')
    assert digest(CFG)==load(OUT/'protocol.json')['parent']==load(U/'start.json')['p2']
    assert reg['reserved']==digest(U/'reservation.json')
    assert all(independent(A/p)==h for p,h in reg['parents'].items())
    assert all(independent(A/x['source'])==x['file'] for x in reg['warm'].values())
    assert all(independent(H/n)==h for n,h in reg['attachment'].items())
    assert all(independent(E/'history'/(n+'.txt'))==load(OUT/'protocol.json')['source'][n] for n in ('active.py','world.py'))
    assert load(OUT/'trained.json')['frozen']==digest(U/'models/main/frozen.json')==load(OUT/'confirmation-lock.json')['frozen']
    assert load(OUT/'confirmation-lock.json')['handler']==digest(E/'deploy8.py')
    assert load(OUT/'confirmation-lock.json')['scores']==digest(E/'scoring.py')
    assert digest(U/'cache/training/cache.json')==load(U/'models/main/frozen.json')['dataset']
    assert load(OUT/'reference.json')['roster']==digest(OUT/'roster.csv')
    for field,v in load(OUT/'reference.json')['csv'].items():assert digest(OUT/(field+'.csv'))==v['hash']
    reverse=load(U/'blocks/reverse/00000.gz')
    assert [(v['seed'],v['arm']) for v in reverse['receipts']]==[(s,k) for s in load(OUT/'confirmation-lock.json')['reverse'] for k in ARMS[::-1]]
    for r in reverse['receipts']:
        a=load(U/r['path']);b=load(U/'confirm'/Path(r['path']).name)
        assert a['signature']==b['signature'] and a['world']==b['world'] and a['model_requests']==b['model_requests']
    assert not (ROOT/'outer-learn-1').exists()
    protect()
def publish():
    assert not CLOSED.exists() and not (OUT/'closed.json').exists()
    assert elapsed()<36000 and DOC.exists()
    references()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
    assert not subprocess.check_output(['git','diff','HEAD','--','engine','configs'],cwd=R)
    reg=load(OUT/'registration.json')
    z=load(INDEX)
    repo={p.relative_to(R).as_posix():digest(p) for p in [*files(E),DOC]}
    record=dict(status='research-only',base=BASE,root=U.relative_to(A).as_posix(),
        pin=digest(CFG),start=T0,end=stamp(),elapsed=elapsed(),deadline=DUE,inventory=digest(INDEX),
        source=reg['attachment'],zip=load(U/'start.json')['zip'],models=load(OUT/'trained.json')['frozen'],
        count=len(z['files']),bytes=z['bytes'],free=shutil.disk_usage(U).free,repo=repo,held=True,learn=False)
    put(CLOSED,record)
    put(OUT/'closed.json',record)
    print('published',record['count'],record['bytes'],record['elapsed'],digest(CLOSED))
def check():
    begin=time.time()
    ref=load(OUT/'closed.json')
    assert ref==load(CLOSED) and ref['inventory']==independent(INDEX)
    assert ref['base']==BASE and not ref['learn'] and ref['held']
    references()
    for name,h in ref['repo'].items():
        p=R/name
        # The project-wide Git attributes permit a Windows checkout of the report.
        if p==DOC:
            assert hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,name
        else:assert independent(p)==h,name
    count=check_files()
    assert ref['count']==count
    print('checked',count,len(ref['repo']),digest(CLOSED),round(time.time()-begin,1),stamp())
if __name__=='__main__':dict(index=index,publish=publish,check=check)[sys.argv[1]]()
