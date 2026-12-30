"""Local light handoff, raw inventory and read-only integrity check."""
from metrics_guard_ss import safety
from envss import *
import ast,io,msvcrt,stat,zipfile,csv,math
TOP=OUT.parent
KEY='dd33684ca303461c6381e4798bf1863a2a0705dcaa1bd672066f7065f1270761'
INV=OUT/'inventory.gz'
FINAL=OUT/'closed.json'
ZIP=TOP/'COMBAT-SEARCH-SHARING-1-HANDOFF.zip'
def entry(p):
    assert p.resolve()==p and not p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
    return dict(bytes=p.stat().st_size,sha256=digest(p))
def raw_manifest():
    return {p.relative_to(TOP).as_posix():entry(p)for d in (OUT,TOP/'jobs')for p in sorted(d.rglob('*'))if p.is_file()and p not in (INV,FINAL)}
def light():
    return {p.relative_to(ROOT).as_posix():entry(p)for d in (DOC,HOME)for p in sorted(d.rglob('*'))if p.is_file()}
def pack(files,create=False):
    prefix='COMBAT-SEARCH-SHARING-1/'
    lines=''.join(f"{files[k]['sha256']}  {k}\n"for k in sorted(files)).encode('utf8')
    if create and not ZIP.exists():
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED,compresslevel=8)as arch:
            for key in sorted(files):arch.writestr(prefix+key,(ROOT/key).read_bytes())
            arch.writestr(prefix+'SHA256SUMS',lines)
        write(ZIP,b.getvalue())
    with zipfile.ZipFile(ZIP)as z:
        assert z.testzip()is None and len(z.namelist())==len(files)+1
        assert z.read(prefix+'SHA256SUMS')==lines
        for k,m in files.items():assert sha(z.read(prefix+k))==m['sha256']
    return entry(ZIP)
def sources():
    original=get('frozen-source.gz')
    lock=get('freeze.json')
    assert {k:sha(v.encode('utf8'))for k,v in original.items()}==lock['code']
    cleaned=[]
    for name,value in original.items():
        t=(HOME/name).read_text('utf8')
        if t==value:continue
        assert name in ('buildonline.py','compactss.py')
        assert t==''.join(v.rstrip(' \t')+'\n'for v in value.splitlines())
        assert ast.dump(ast.parse(t))==ast.dump(ast.parse(value))
        cleaned.append(name)
    return sorted(cleaned)
def reversals():
    rec=get('verify/flips.json')
    assert rec['plan']==digest(OUT/'cont/flips/plan.json') and rec['results']==digest(DOC/'REVERSALS.csv')
    plan=get('cont/flips/plan.json')
    assert plan['domain']==81 and len(plan['rows'])==5
    n=rec['completed']
    assert n>0 and n%3==0 and n<=36 and rec['amount']==10*n
    cases={r['key']:r for r in csv.DictReader((DOC/'REVERSALS.csv').read_text('utf8').splitlines())}
    assert len(cases)==5
    repeat=0
    for root in plan['rows']:
        key=root['r']['key']
        expected=cases[key]
        assert [int(expected[t])for t in ('old','new')]==root['ids']
        assert int(expected['n'])==n and int(expected['winner'])==root['winner']
        pos=neg=hp=sq=0
        for j in range(n):
            t=get(f'cont/flips/full/{key}-{j:02}.gz')
            assert t['start']==root['base']+4096*j and t['ids']==root['ids']and not t['roll']
            assert t['menu']==root['menu']and len(t['runs'])==1
            a,b=[p[0]for p in t['runs'][0]]
            hp+=b-a;pos+=int(a==0<b);neg+=int(b==0<a)
            sq+=(b-a+48*((b>0)-(a>0)))**2
            if j==0:repeat+=t['checks']
        assert (pos,neg)==(int(expected['rescued']),int(expected['lost']))
        total=hp+48*(pos-neg)
        stderr=math.sqrt(max(0,n*sq-total**2)/(n*n*(n-1)))
        for k,val in [('mean',total/n),('hp',hp/n),('se',stderr)]:
            assert abs(float(expected[k])-val)<1.e-6
    assert repeat==rec['checked']>0
    return rec
def finish():
    verify();guard(True)
    a=get('audit.json')
    assert a['lock']==KEY and a['snapshot']==digest(OUT/'frozen-source.gz')
    report=[]
    for f in sorted((TOP/'jobs').glob('*.json')):
        v=read(f)
        report.append(dict(job=f.stem,start=v['start'],exit=v['result'],seconds=round(v['elapsed'],3),
             peak=v['peak'],free=v['free'],ram=v['ram'],arguments=' '.join(v['args']),sha256=digest(f)))
    export('JOBS.csv',report)
    extra=get('extra-audit.json')
    assert extra['per_scheme']==2240 and all(digest(DOC/k)==h for k,h in extra['files'].items())
    audit=dict(a,final_guard=safety(),audit=digest(OUT/'audit.json'),source=code(),
        diagnostic=extra,diagnostic_hash=digest(OUT/'extra-audit.json'),reversals=reversals(),
        trailing_space_only=sources(),tables={p.name:digest(p)for p in DOC.glob('*.csv')},
        cases={p.name:digest(p)for p in DOC.glob('*.json')if p.name!='REVIEW.json'})
    assert get('freeze.json')['agreement']==digest(DOC/'LOCK.md')
    if not (OUT/'review.json').exists():save('review.json',audit)
    export('REVIEW.json',(OUT/'review.json').read_bytes())
    info('review',digest(OUT/'review.json'),audit['final_guard'])
def check():
    assert digest(OUT/'freeze.json')==digest(DOC/'FREEZE.json')==KEY
    assert digest(OUT/'review.json')==digest(DOC/'REVIEW.json')
    a=get('review.json')
    assert a['lock']==KEY and a['trailing_space_only']==sources()
    assert a['audit']==digest(OUT/'audit.json') and a['source']==code()
    assert a['diagnostic_hash']==digest(OUT/'extra-audit.json') and a['diagnostic']==get('extra-audit.json')
    assert a['reversals']==reversals()
    assert a['tables']=={p.name:digest(p)for p in DOC.glob('*.csv')}
    assert a['cases']=={p.name:digest(p)for p in DOC.glob('*.json')if p.name!='REVIEW.json'}
    assert all((DOC/(name+'.md')).is_file()for name in ('PLAN','LOCK','MECHANISM','REPORT','SUMMARY','REPRODUCE','CASES'))
    assert all(f['bytes']<2000000 for f in light().values())
def run(op):
    assert op in ('prepare','seal','verify')
    with (TOP/'lab.lock').open('r+b')as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:
            if op=='prepare':finish();return
            check();files=light()
            if op=='seal':
                guard(True);verify()
                assert not git('diff','--cached','--name-only')and not git('diff','--name-only')
                assert not FINAL.exists()and not INV.exists()
                lightmeta=pack(files,True)
                rows=raw_manifest()
                write(INV,dict(light=files,heavy=rows))
                write(FINAL,dict(at=now(),branch=BRANCH,base=HEAD,plan=KEY,review=digest(OUT/'review.json'),
                    inventory=entry(INV),handoff=lightmeta,light=len(files),items=len(rows),bytes=sum(f['bytes']for f in rows.values()),
                    seconds=round(36000-remaining(),2),space=watch(),scope='Local research only. No change to active strategy or protected data.'))
            v=read(FINAL)
            assert v['inventory']==entry(INV)and v['handoff']==pack(files)
            assert v['plan']==KEY and v['review']==digest(OUT/'review.json')
            assert read(INV)==dict(light=files,heavy=raw_manifest())
            info('verified',digest(FINAL),v)
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
if __name__=='__main__':run(sys.argv[1])
