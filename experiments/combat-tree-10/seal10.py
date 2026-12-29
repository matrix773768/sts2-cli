"""Byte-preserving local seal. No result or secret weight is installed in production."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from local10 import *
import stat,msvcrt
from contextlib import contextmanager
TOP=OUT.parent
SEAL=OUT/'closed.json'
INV=OUT/'inventory.gz'
ZIP=TOP/'COMBAT-TREE-10-HANDOFF.zip'
LOCK='56055f7644a8a32886d0d5b9e8bbd4e02275de570f98e051787f29df85cb1dfd'
PLAN='bdce6b50bb4ceb573fe3392598ce12535a28457112d1235466e4c86137a32178'
def index(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for z in iter(lambda:f.read(2**20),b''):h.update(z)
    return dict(bytes=p.stat().st_size,sha256=h.hexdigest())
def light():
    return {p.relative_to(ROOT).as_posix():index(p)for d in (HOME,DOC)for p in sorted(d.iterdir()) if p.is_file()}
def private():
    for folder in (OUT,TOP/'jobs'):
        for par,dirs,files in os.walk(folder):
            assert Path(par).resolve()==Path(par)
            for k in sorted(files):
                p=Path(par)/k
                if p in (SEAL,INV):continue
                assert not p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
                yield p
    yield from sorted(TOP.glob('*.json'))
def manifest():
    return {p.relative_to(TOP).as_posix():index(p) for p in private()}
def archive(files):
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for name in files:z.writestr('COMBAT-TREE-10/'+name,(ROOT/name).read_bytes())
        z.writestr('COMBAT-TREE-10/SHA256SUMS',''.join(v['sha256']+'  '+k+'\n'for k,v in sorted(files.items())))
    write(ZIP,data.getvalue())
def checkzip(files):
    with zipfile.ZipFile(ZIP) as z:
        assert z.testzip() is None and len(z.namelist())==len(files)+1
        sums=z.read('COMBAT-TREE-10/SHA256SUMS').decode().splitlines()
        assert len(sums)==len(files)
        for item in sums:
            h,k=item.split('  ')
            assert h==files[k]['sha256']==sha(z.read('COMBAT-TREE-10/'+k))
    return index(ZIP)
def rules():
    assert digest(OUT/'freeze.json')==LOCK and digest(OUT/'assignment.json')==PLAN
    assert digest(HIST/'closed.json')==PARENT
    tests=read(DOC/'CHECKS.json')
    rows=table(DOC/'FIGHTS.csv')
    assert len(rows)==4352==len(set((x['group'],x['slot']) for x in rows))
    assert sum(int(x['full'])for x in rows)==tests['complete']==4352
    assert all(tests['passed'].values())
    g=[r for r in rows if r['anchor']=='1']
    assert len(g)==316 and sum(int(r['matched_menus'])for r in g)==12406
    assert all(r['T_tape_sha']==r['G_tape_sha'] and r['T_hp']==r['G_hp'] and r['T_paid']==r['G_paid'] for r in g)
    assert len(table(DOC/'FLIPS.csv'))==sum(r['T_won']!=r['P_won'] for r in rows)
    for z in table(DOC/'PAIRS.csv'):
        d=g if z['panel']=='anchor'else [r for r in rows if z['panel'] in ('combined',r['group']) and z['cell']in ('all',r['cell'])]
        old=z['old'];assert len(d)==int(z['n']) and int(z['full'])==len(d)
        dw=[int(r['T_won'])-int(r[old+'_won'])for r in d]
        assert dw.count(1)==int(z['saved']) and dw.count(-1)==int(z['lost'])
        assert abs(mean(int(x['T_hp'])-int(x[old+'_hp'])for x in d)-float(z['gain']))<1e-6
        if z['cell']=='all'and old=='P':assert min(float(z[k])for k in ('hp_low','win_low'))>0
    reviews=[read(p)for p in (OUT/'reviewed').glob('*.json')]
    assert any(t['n']==4352 and t['reviewer']==digest(HOME/'audit10.py') and t['math']==digest(HOME/'recount10.py')for t in reviews)
    assert get('parity.json')['rejections']==1 and len(get('parity.json')['checks'])==35
    assert get('smoke.json')['test']==['v30','native']
    return tests
@contextmanager
def exclusive():
    with ExitStack()as stack:
        for lock in sorted(TOP.glob('*.lock')):
            f=stack.enter_context(lock.open('r+b'))
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        yield
def close():
    from audit10 import pre,locked
    guard(True);pre();locked()
    assert not SEAL.exists()
    tests=rules()
    with exclusive():
        files=light();jobs=[read(p)for p in (TOP/'jobs').glob('*.json')]
        assert all(not j['active']for j in jobs)
        for script in ('local10','compat10','take10','build10','dose10','resume10','parity10','audit10','cases10','tables10','smoke10'):
            assert any(j['args'][0]==script and j['result']==0 for j in jobs),script
        private_files=manifest()
        for x in table(DOC/'FIGHTS.csv'):
            s=x['slot']+'.gz'
            for field,path in [('T_receipt','result/'+x['group']+'/T/'),('review','audit/'+x['group']+'/')]+([('P_receipt','result/fresh/P/')] if x['group']=='fresh'else []):
                assert private_files['run01/'+path+s]['sha256']==x[field]
        if not INV.exists():write(INV,orjson.dumps(private_files,option=orjson.OPT_SORT_KEYS))
        assert read(INV)==private_files
        if not ZIP.exists():archive(files)
        meta=dict(at=now(),base=HEAD,branch=BRANCH,files=files,freeze=LOCK,assignment=PLAN,tests=tests,archive=checkzip(files),
            inventory=index(INV),private_count=len(private_files),private_bytes=sum(q['bytes']for q in private_files.values()),
            guard=guard(),jobs=len(jobs),failed=sum(j['result']!=0 for j in jobs),active=sum(j['active']for j in jobs),
            min_free=min(j['free']for j in jobs),min_ram=min(j['ram']for j in jobs),peak=max(j['peak']for j in jobs))
        write(SEAL,meta)
    summary()
def summary():
    z=read(SEAL)
    info('closed',digest(SEAL),z['archive'],z['private_count'],z['private_bytes'],z['active'],watch())
def check(deep):
    x=read(SEAL)
    assert x['files']==light() and x['archive']==checkzip(x['files']) and x['tests']==rules()
    assert x['inventory']==index(INV) and len(read(INV))==x['private_count']
    if deep:assert manifest()==read(INV)
    summary()
if __name__=='__main__':
    if sys.argv[1:] in (['verify'],['verify','deep']):check(len(sys.argv)>2)
    elif sys.argv[1:]==['seal']:close()
    else:raise SystemExit('verify [deep] | seal')
