"""Local immutable inventory and lightweight source/report handoff."""
from env11 import *
import stat,msvcrt
from contextlib import contextmanager
TOP=OUT.parent
SEAL=OUT/'closed.json'
INV=OUT/'inventory.gz'
ZIP=TOP/'COMBAT-TREE-11-HANDOFF.zip'
LOCK='7905afdde94d9b143f219328a3bb6a882ff26951fa9abef1476bb4ec2d75e079'
def index(p):
    assert p.resolve()==p and not p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
    return dict(bytes=p.stat().st_size,sha256=digest(p))
def light():
    return {p.relative_to(ROOT).as_posix():index(p)for d in (HOME,DOC)for p in sorted(d.iterdir())if p.is_file()}
def manifest():
    return {p.relative_to(TOP).as_posix():index(p)for d in (OUT,TOP/'jobs') for p in sorted(d.rglob('*'))
            if p.is_file()and p not in (INV,SEAL)}
@contextmanager
def exclusive():
    with (TOP/'lab.lock').open('r+b')as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def archive(files):
    prefix='COMBAT-TREE-11/'
    sums=''.join(v['sha256']+'  '+k+'\n'for k,v in sorted(files.items()))
    if not ZIP.exists():
        assert not SEAL.exists()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=8)as z:
            for name in files:z.writestr(prefix+name,(ROOT/name).read_bytes())
            z.writestr(prefix+'SHA256SUMS',sums)
        write(ZIP,buf.getvalue())
    with zipfile.ZipFile(ZIP)as z:
        assert z.testzip()is None and len(z.namelist())==len(files)+1
        assert z.read(prefix+'SHA256SUMS').decode()==sums
        for k,v in files.items():assert sha(z.read(prefix+k))==v['sha256']
    return index(ZIP)
def check():
    assert digest(ten.OUT/'closed.json')==PARENT and digest(ten.OUT/'assignment.json')==PLAN
    assert digest(OUT/'freeze.json')==LOCK
    f=get('freeze.json')['binds']
    assert all(digest(HOME/n)==v for n,v in f['code'].items())
    assert digest(ROOT/'configs/rep-outer-official.json')==f['config']
    assert digest(OUT/'rule3/pin.json')==f['build']
    assert '67 passed; 0 failed' in (OUT/'rule3/tests.txt').read_text()
    assert digest(HOME/'checks11.py')==get('negative.json')['tests']
    neg=get('negative.json')
    assert len(neg['bad_records'])==6 and all(neg['bad_records'].values())and neg['blocked_inputs']==4
    r=read(DOC/'CHECKS.json')
    assert r['reviewer']==digest(HOME/'audit11.py') and r['review']==digest(OUT/'review.gz') and r['freeze']==LOCK
    cases=table(DOC/'SLOTS.csv')
    records={(z['group'],z['slot']):z for z in get('review.gz')['rows']}
    assert len(records)==len(cases)==len({(z['group'],z['slot'])for z in cases})==4352
    for v in cases:
        ref=records[v['group'],v['slot']]
        assert all(str(ref.get(k,''))==t for k,t in v.items())
    assert len(table(DOC/'GAPS.csv'))==r['step_gaps']==10
    done=[v for v in cases if v['status']=='complete']
    assert r['complete']==len(done)==1385
    assert r['added']==sum(v['old']=='0' for v in done)==753
    assert sum(int(v['T_won'])-int(v['P_won']) for v in done)==-29
    legacy=[v for v in done if v['anchor']=='1']
    assert len(legacy)==316 and sum(int(v['candidates'])for v in legacy)==12406
    assert all(v['same']==v['quotes']=='1'and v['delta']=='0'for v in done if v['old']=='1')
    assert sum(v['old']=='1' for v in done)==632
    for v in table(DOC/'PAIRED.csv'):
        p=[a for a in done if v['group']in ('all',a['group'])and
           (v['cell']in ('all','A1',a['cell'])or(v['cell']=='ordinary'and a['cell']in CELLS[:2]))
           and v['region']in ('completed','original' if a['old']=='1'else 'new')]
        assert int(v['n'])==len(p) and abs(mean(int(a['T_hp'])-int(a['P_hp']) for a in p)-float(v['gain']))<1e-6
        assert int(v['wins'])==sum(int(a['T_won'])for a in p)and int(v['P_wins'])==sum(int(a['P_won'])for a in p)
    return r
def run(seal):
    with exclusive():
        files=light()
        checks=check()
        jobs=[read(p)for p in (TOP/'jobs').glob('*.json')]
        assert all(not j['active']for j in jobs)
        for tool in ('rules11','dev11','panel11','audit11','report11','gaps11','depth11','sensitivity11','checks11'):
            assert any(j['args'][0]==tool and j['result']==0 for j in jobs)
        index_all=manifest()
        for r in table(DOC/'SLOTS.csv'):
            assert index_all['run01/physical/'+r['group']+'/'+r['slot']+'.gz']['sha256']==r['hash']
        if seal:
            verify();guard(True)
            assert not SEAL.exists()
            write(INV,orjson.dumps(index_all,option=orjson.OPT_SORT_KEYS))
            meta=dict(at=now(),branch=BRANCH,base=HEAD,parent=PARENT,files=files,checks=checks,inventory=index(INV),
             archive=archive(files),free=min(j['free']for j in jobs),peak=max(j['peak']for j in jobs),
             failures=[j['args']for j in jobs if j['result']],private_bytes=sum(v['bytes']for v in index_all.values()))
            write(SEAL,meta)
        obj=read(SEAL)
        assert obj['files']==files and obj['checks']==checks and obj['archive']==archive(files)
        assert obj['inventory']==index(INV) and index_all==read(INV)
        info('sealed',digest(SEAL),obj['archive'],obj['free'],obj['peak'],obj['failures'],obj['private_bytes'],watch())
if __name__=='__main__':
    assert sys.argv[1:] in (['seal'],['verify'])
    run(sys.argv[1]=='seal')
