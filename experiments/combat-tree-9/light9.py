"""Seal and verify, without publishing any private trajectory or weight."""
from local9 import *
import stat
TOP=OUT.parent
ZIP=TOP/'COMBAT-TREE-9-HANDOFF.zip'
SEAL=OUT/'closed.json'
MAPPING=OUT/'inventory.gz'
def index(p):
    h=hashlib.sha256()
    with p.open('rb')as fp:
        for part in iter(lambda:fp.read(1<<20),b''):h.update(part)
    return dict(bytes=p.stat().st_size,sha256=h.hexdigest())
def ship():
    return {p.relative_to(ROOT).as_posix():index(p)for folder in [HERE,DOC]for p in sorted(folder.iterdir())if p.is_file()}
def scope():
    for folder in [OUT,TOP/'jobs']:
        for par,dirs,files in os.walk(folder):
            assert Path(par).resolve()==Path(par)
            for k in sorted(files):
                p=Path(par)/k
                if p in (SEAL,MAPPING):continue
                assert not p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
                yield p
    for p in sorted(TOP.glob('*.json')):yield p
def inventory():
    return {p.relative_to(TOP).as_posix():index(p)for p in scope()}
def rules():
    from coverage9 import checker,FREEZE,PLAN,ALLOCATION
    assert digest(OUT/'a4/plan.csv')==digest(DOC/'PLAN.csv')==PLAN
    assert digest(OUT/'a4/freeze.json')==FREEZE and digest(OUT/'a4/allocation.json')==ALLOCATION
    z=checker().run((DOC/'PLAN.csv').read_bytes(),(DOC/'RECEIPTS.csv').read_bytes(),PLAN,FREEZE,True)
    assert z==read(DOC/'COVERAGE.json') and z['count_check_passed']
    rows=table(DOC/'FIGHTS.csv')
    assert len(rows)==2304 and len({r['slot'] for r in rows})==2304
    assert len(table(DOC/'NATURAL.csv'))==64
    totals=table(DOC/'COST.csv')[0]
    assert int(totals['verified'])==sum(int(r['m'])+int(r['g'])for r in rows)
    assert sum(int(r['recursive'])for r in rows)==int(totals['recursive'])
    assert all(int(r['recursive'])>0 and int(r['returns'])>0 for r in rows)
    for r in table(DOC/'SELECTED.csv'):
        assert abs(sum(float(r[k])for k in ['terminal','representative','fixed','unopened'])-1)<1e-7
        assert float(r['D1'])>=float(r['D2'])>=float(r['D3'])
    assert len(table(DOC/'DECISIONS.csv'))==192 and len(table(DOC/'PHASE.csv'))==64
    assert not any(len(r['only_shallow'])for r in table(DOC/'NATURAL.csv'))
    for a in 'PU':
        for v in table(DOC/'PAIRS.csv'):
            if v['versus']!=a or v['group'] not in CELLS+['ALL']:continue
            pairs=[(int(r['E_hp']),int(r[a+'_hp']))for r in rows if v['group']in ('ALL',r['cell'])]
            assert len(pairs)==int(v['paired'])
            assert sum(x>0 and y==0 for x,y in pairs)==int(v['save'])
            assert sum(x==0 and y>0 for x,y in pairs)==int(v['lose'])
            assert abs(mean(x-y for x,y in pairs)-float(v['dHP']))<1e-6
    for c in CELLS:
        part=[r for r in rows if r['cell']==c]
        for k in 'MHX':assert sum(t['path']==k for t in part)==z['cells'][c][k]
        e=next(r for r in table(DOC/'STRENGTH.csv')if r['group']==c and r['arm']=='E')
        assert int(e['n'])==len(part) and int(e['win'])==sum(r['E_hp'].isdigit() and int(r['E_hp'])>0 for r in part)
    assert sum(x['counts']['verified']for x in (read(p)for p in (OUT/'review/a4/counts').glob('*.gz')))==get('review/a4/counts.json')['counts']['verified']
    assert digest(old.OUT/'closed.json')==get('start.json')['old']
    for k,h in get('a4/freeze.json')['source'].items():assert digest(HERE/k)==h
    for k,h in get('a4/freeze.json')['host'].items():assert digest(HERE/k)==h
    return z['overall']
def package():
    files={'COMBAT-TREE-9/'+k:(ROOT/k).read_bytes()for k in sorted(ship())}
    for k in ('CHECK.md','check_coverage.py'):
        files['COMBAT-TREE-9/tools/'+k]=(OUT/'kit'/k).read_bytes()
    return files
def archive_bytes():
    import io
    files=package()
    files['COMBAT-TREE-9/SHA256SUMS']=''.join(sha(v)+'  '+k[14:]+'\n' for k,v in files.items()).encode()
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w') as z:
        for k,v in files.items():
            z.writestr(zipfile.ZipInfo(k),v,zipfile.ZIP_DEFLATED,compresslevel=8)
    return f.getvalue()
def audit_zip():
    with zipfile.ZipFile(ZIP)as z:
        assert z.testzip()is None
        wanted=package()
        assert len(z.namelist())==len(wanted)+1
        for k,v in wanted.items():assert z.read(k)==v
        sums=z.read('COMBAT-TREE-9/SHA256SUMS').decode().splitlines()
        assert len(sums)==len(wanted)
        for row in sums:
            h,k=row.split('  ')
            assert sha(z.read('COMBAT-TREE-9/'+k))==h
    return index(ZIP)
def seal():
    guard(True);verify()
    assert not SEAL.exists()
    from panel9 import locked
    from progress9 import state
    f=locked('a4')
    assert f['base']==HEAD
    p=state('a4');assert p['pending']==p['naturalPending']==[] and p['complete']==2304
    tests=rules()
    jobs=[read(p)for p in sorted((TOP/'jobs').glob('*.json'))]
    assert all(not j['active']for j in jobs)
    for script in ('review9','cost9','develop9','trace9','nature9','coverage9','tables9','cases9','drift9','head9'):
        assert any(j['args'][0]==script and j['result']==0 for j in jobs),script
    from msvcrt import locking,LK_NBLCK,LK_UNLCK
    with (TOP/'lab.lock').open('r+b')as fp:
        locking(fp.fileno(),LK_NBLCK,1)
        try:
            files=inventory()
            if not MAPPING.exists():write(MAPPING,orjson.dumps(files,option=orjson.OPT_SORT_KEYS))
            assert read(MAPPING)==files
            if not ZIP.exists():write(ZIP,archive_bytes())
            package_summary=audit_zip()
            meta=dict(at=now(),base=HEAD,branch=BRANCH,version='a4',files=ship(),archive=package_summary,
                      inventory=index(MAPPING),private_count=len(files),private_bytes=sum(v['bytes']for v in files.values()),
                      jobs=len(jobs),active=sum(j['active']for j in jobs),failed=sum(j['result']!=0 for j in jobs),
                      free_min=min(j['free']for j in jobs),ram_min=min(j['ram']for j in jobs),peak=max(j['peak']for j in jobs),
                      status=guard(),tests=tests,assignment=read(TOP/'a4-assignment.json'))
            write(SEAL,meta)
        finally:locking(fp.fileno(),LK_UNLCK,1)
    summary()
def summary():
    x=read(SEAL)
    print('local seal',digest(SEAL),'zip',x['archive'])
    print({k:x[k]for k in ('private_count','private_bytes','jobs','failed','active','free_min','ram_min','peak','tests')})
    print('space',watch())
def recheck():
    x=read(SEAL)
    assert x['files']==ship()
    assert x['inventory']==index(MAPPING)and read(MAPPING)==inventory()
    assert x['archive']==audit_zip() and x['tests']==rules()
    summary()
if __name__=='__main__':{'verify':recheck,'seal':seal}[sys.argv[1]]()
