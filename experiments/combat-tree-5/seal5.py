"""Create once. The independent check reads the archive, not the writer's arrays."""
from series5 import lock
from site5 import *
import ast,re
ZIP=ROOT.parent/'COMBAT-TREE-5-results.zip'
LOCK='504466c994d06dc06098313b7d8fe3ef870301aaf75488ee7933a5915bddb5f2'
def scan(d,skip=()):
    assert d.is_dir()
    result={}
    for p in sorted(d.rglob('*')):
        if not p.is_file():continue
        assert p.resolve()==p and d in p.parents
        rel=p.relative_to(d).as_posix()
        if rel in skip:continue
        assert not rel.endswith(('.pyc','.part','.tmp'))
        result[rel]=[p.stat().st_size,digest(p)]
    return result
def jobs():
    j=[get(p)for p in sorted((OUT/'jobs').glob('*.json'))]
    assert all(z['active']==0 and z['free']>100e9 and z['peak']<z['limit']for z in j)
    timeline=sorted((z['at']+k*z['elapsed'],(-1)**k*z['peak'])for z in j for k in (0,1))
    n=high=0
    for _,v in timeline:
        n+=v;high=max(n,high)
    assert n==0 and high<8e9
    for x in j:
        if x['result']:assert any(v['at']>x['at'] and v['args'][0]==x['args'][0]and v['result']==0 for v in j)
    return dict(count=len(j),failed=[z['args']for z in j if z['result']],active=n,peak_job=max(z['peak']for z in j),sum_peak_bound=high,
        min_free=min(z['free']for z in j),job_cap=max(z['limit']for z in j))
def validate():
    z=lock();assert OUT.name=='run01'and z['level']=='L+' and digest(OUT/'lock.json')==LOCK==get('checks/numeric.json')['lock']
    for p in HOME.glob('*.py'):ast.parse(p.read_text('utf8'))
    for p in DOC.glob('*.md'):
        for s in re.findall(r'\]\(([^)]*)\)',p.read_text('utf8')):
            if s!='RECEIPT.json':assert (p.parent/s).is_file(),s
    for f in ['REPORT','METHOD','CASES','AUDIT','RUNBOOK']:assert (DOC/(f+'.md')).stat().st_size>1000
    for n,c in [('FLOW',3),('TIGHT',14),('DECOMPOSE',44),('PAIR',20),('EQUAL',4),('NATIVE',3),('REAL',96),('PILOT',87),
                ('keysE',512),('keysY',512),('keysS',1024),('BUDGET',4),('SLOW',8),('METER',6)]:
        assert len(tab(n+'.csv'))==c,n
    for folder,n in [('math',512),('offline',512),('native',32),('pilot/dev',12),('checks/y',14),('deeper',4)]:
        assert len(list((OUT/folder).glob('*.gz')))==n,folder
    assert all(get(f'checks/mixed-231-{a}.gz')['missing_win']==48 for a in ('E-X','E-Y','J51-X','J173-X'))
    assert get('checks/full.json')==dict(moves=1352,games=96,take=27)
    v=get('checks/math.json');assert [v[k]for k in ['games','historical','equal_time','reject','take']]==[3584,1536,32,1140,1797]
    assert get('checks/prices.json')['gap_degraded']==5
    assert len(get('checks/negative.json'))==11 and get('checks/pilot.json')['roots']==38
    a=get('checks/numeric.json')
    assert a['count']==dict(pairs=2048,independent_offline_keys=1049)
    assert [a['room'][k]['means']['saved_hp']for k in ('E','S','Y')]==[0.,0.,-1/512]
    assert [int(h['complete'])for h in tab('FLOW.csv')]==[443,891,463]
    assert all(int(h['won'])==32 and float(h['max_ratio'])<=20 for h in tab('NATIVE.csv'))
    return dict(population=a['count'],replay=v,native=get('checks/full.json'),proof=get('checks/pilot.json'),regression=get('checks/negative.json'),
         prices=get('checks/prices.json'),room=a['room'])
def keep(n):
    return not n.startswith('hosts/')and (not n.startswith('build/')or n=='build/proto/meta.json')
def packet(a,b,c):
    return {**{'experiments/combat-tree-5/'+n:HOME/n for n in a},**{'docs/combat-tree-5/'+n:DOC/n for n in b},
            **{'evidence/'+n:OUT/n for n in c if keep(n)}}
def readzip(items):
    with zipfile.ZipFile(ZIP)as q:
        assert q.testzip()is None and len(set(q.namelist()))==len(q.namelist())
        idx=json.loads(q.read('files.json'))
        assert set(items)==set(idx)==set(q.namelist())-{'files.json'}
        for n,p in items.items():assert sha(q.read(n))==idx[n]==digest(p),n
        assert json.loads(q.read('evidence/lock.json'))['level']=='L+'
        assert json.loads(gzip.decompress(q.read('evidence/demo/reveal.gz')))['info']['value']=='0'
        assert json.loads(gzip.decompress(q.read('evidence/demo/cut.gz')))['proof']['O'][0][2]==2**64-1
    return dict(name=ZIP.name,files=len(idx),bytes=ZIP.stat().st_size,sha256=digest(ZIP))
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode().strip()
def review():
    print('measured',validate()['population'],jobs())
    print('light',len(scan(HOME)),len(scan(DOC)),len(scan(OUT)))
def create():
    guard()
    assert not ZIP.exists() and not (DOC/'RECEIPT.json').exists()
    assert git('rev-parse','HEAD')==BASE and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--cached','--name-only')
    checked=validate();a=scan(HOME);c=scan(OUT)
    assert all(k.endswith(('.rs','.py','.gitattributes'))for k in a)
    start=get('start.json');at=now();began=start['began']
    receipt=dict(task='COMBAT-TREE-5',tier='L+',base=BASE,branch=start['branch'],lock=LOCK,launch=began,pre_bundle=at,
        wall_s=(datetime.fromisoformat(at)-datetime.fromisoformat(began)).total_seconds(),input=start,
        scope='Historical development migration only. Frozen E58, S51, S173. No promotion or training.',jobs=jobs(),audit=checked,
        run='sts2-assets/experiment-logs/combat-tree-5/run01',bundle=ZIP.name,private_count=len(c),private_bytes=sum(q[0]for q in c.values()),
        code_sha=sha(raw(a)),private_sha=sha(raw(c)))
    save(DOC/'RECEIPT.json',receipt)
    b=scan(DOC);items=packet(a,b,c);idx={}
    with zipfile.ZipFile(ZIP,'x')as z:
        for n,p in items.items():
            data=p.read_bytes();idx[n]=sha(data)
            z.writestr(n,data,compress_type=zipfile.ZIP_STORED if n.endswith('.gz')else zipfile.ZIP_DEFLATED)
        z.writestr('files.json',raw(idx))
    q=readzip(items)
    assert scan(OUT)==c and scan(HOME)==a and scan(DOC)==b
    closed=now()
    proof=dict(receipt=receipt,code=a,docs=b,private=c,package=q,closed=closed,free=watch(),
        seconds=(datetime.fromisoformat(closed)-datetime.fromisoformat(began)).total_seconds())
    print('sealed',save('closed.json',proof),q,proof['seconds'],proof['free'])
def verify():
    v=get('closed.json');r=v['receipt']
    assert r==get(DOC/'RECEIPT.json') and validate()==r['audit'] and jobs()==r['jobs']
    assert scan(HOME)==v['code']and scan(DOC)==v['docs']and scan(OUT,['closed.json'])==v['private']
    assert sha(raw(v['code']))==r['code_sha']and sha(raw(v['private']))==r['private_sha']
    assert readzip(packet(v['code'],v['docs'],v['private']))==v['package']
    print('verified',v['package'],v['seconds'],v['closed'],r['private_bytes'],digest(OUT/'closed.json'))
def index():
    v=get('closed.json')
    assert git('rev-parse','HEAD')==BASE and git('branch','--show-current')==v['receipt']['branch']
    scope=set()
    for d,tree in [(HOME,v['code']),(DOC,v['docs'])]:
        name=d.relative_to(ROOT).as_posix()
        rows=git('ls-files','-s','--',name).splitlines()
        actual={s.split('\t',1)[1]:s.split()[1]for s in rows}
        assert set(actual)=={name+'/'+n for n in tree}
        scope.update(actual)
        for n,(size,h)in tree.items():
            data=(d/n).read_bytes()
            assert len(data)==size and sha(data)==h
            assert hashlib.sha1(('blob '+str(size)+'\0').encode()+data).hexdigest()==actual[name+'/'+n],n
        print('index verified',name,len(tree),sum(a[0]for a in tree.values()))
    assert set(git('diff','--cached','--name-only').splitlines())==scope
if __name__=='__main__':{'create':create,'verify':verify,'index':index,'review':review}[sys.argv[1]]()
