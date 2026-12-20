"""A manifest of the closed external tree and portable receipts. Full check is read-only."""
from base import *
INDEX=W/'inventory.json.gz'
CLOSE=W/'closed.json'
DOCS=[R/'docs/bv-long-term.md',R/'docs/bv-diag-1-results.md']
def footprint(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(2**20),b''):h.update(chunk)
    return [p.stat().st_size,h.hexdigest()]
def contents(d):
    assert d in (W,D)
    def fail(e):raise e
    for base,ds,files in os.walk(d,onerror=fail):
        assert '__pycache__' not in ds
        ds.sort()
        for k in ds:assert not (Path(base)/k).is_symlink()
        for name in sorted(files):
            p=Path(base)/name
            if p in (INDEX,CLOSE,RES/'closed.json'):continue
            assert p.is_file() and not p.is_symlink() and not name.endswith(('.part','.partial'))
            yield p
def check_source():
    assert digest(OUT/'closed.json')==digest(U/'closed.json')==PRIOR
    assert digest(U/'inventory.json.gz')==load(U/'closed.json')['inventory']
    assert digest(CFG)==load(OUT/'closed.json')['pin']
    for row in (H/'SHA256SUMS').read_text('utf8').splitlines():
        h,n=row.split()
        assert digest(H/n)==h
    assert digest(DOCS[0])==digest(H/'BV-LONG-TERM.md')
    for n,h in load(RES/'independent.json')['inputs'].items():assert digest(RES/n)==h
    for n,h in load(RES/'design.json')['source'].items():assert digest(D/n)==h
    assert load(RES/'parent-check.json')['closed']==PRIOR
    assert load(RES/'input-check.json')['boundaries']==1024
    assert not (ROOT/'outer-learn-1').exists()
    protect()
def repo_files():
    table={}
    for p in [*contents(D),*DOCS]:
        b=p.read_bytes()
        if p.suffix in ('.py','.md') and p.parent!=H and p!=DOCS[0]:b=b.replace(b'\r\n',b'\n')
        table[p.relative_to(R).as_posix()]=hashlib.sha256(b).hexdigest()
    return table
def parent():
    import archive8
    archive8.check()
    z=load(OUT/'closed.json')
    p=RES/'parent-check.json'
    data=dict(closed=PRIOR,files=z['count'],inventory=z['inventory'],repo=len(z['repo']))
    if p.exists():assert load(p)==data
    else:put(p,data)
def inventory():
    # The parent scan is independent. Both manifests are required at seal time.
    assert load(RES/'resources.json')['closing']==digest(RES/'production.json')
    assert digest(U/'closed.json')==PRIOR
    before=time.time()
    data={};size=Counter()
    for p in contents(W):
        name=p.relative_to(W)
        meta=footprint(p)
        data[name.as_posix()]=meta
        size[name.parts[0]]+=meta[0]
    record=dict(files=data,bytes=sum(size.values()),directories=size,seconds=time.time()-before)
    if INDEX.exists():assert load(INDEX)['files']==data
    else:save(INDEX,record)
    print('inventory',len(data),sum(size.values()),size,stamp(),round(time.time()-before,2))
def seal():
    check_source()
    assert elapsed()<7200 and not CLOSE.exists() and not (W/'stop').exists()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==HEAD
    assert not subprocess.check_output(['git','diff','HEAD','--','engine','configs','experiments/outer-bv-8'],cwd=R)
    tab=load(INDEX)
    start=load(RES/'start.json')
    z=dict(status='research-only',base=HEAD,parent=PRIOR,config=digest(CFG),model=WEIGHT,auto=False,
       start=start['t0'],deadline=start['deadline'],at=stamp(),elapsed=elapsed(),zip=start['zip'],root=W.relative_to(A).as_posix(),
       free=shutil.disk_usage(W).free,inventory=digest(INDEX),files=len(tab['files']),bytes=tab['bytes'],repo=repo_files())
    put(CLOSE,z)
    put(RES/'closed.json',z)
    print('closed',digest(CLOSE),z['elapsed'],z['free'],stamp())
def check():
    check_source()
    assert digest(CLOSE)==digest(RES/'closed.json')
    z=load(CLOSE);m=load(INDEX)['files']
    assert digest(INDEX)==z['inventory'] and z['repo']==repo_files()
    assert {p.relative_to(W).as_posix() for p in contents(W)}==set(m)
    for key,(size,h) in m.items():
        p=W/key
        assert p.stat().st_size==size and digest(p)==h,key
    assert z['files']==len(m) and sum(s for s,h in m.values())==z['bytes']
    print('verified',z['files'],len(z['repo']),digest(CLOSE),stamp())
if __name__=='__main__':
    {'parent':parent,'inventory':inventory,'seal':seal,'check':check}[sys.argv[1]]()
