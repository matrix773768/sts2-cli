"""Create once. The independent check reads the archive, not the writer's arrays."""
from match6 import lock
from site6 import *
from fractions import Fraction as F
import ast,re
ZIP=ROOT.parent/'COMBAT-TREE-6-results.zip'
LOCK='36a157d3f703a2865f7cd77220ad3bb4df9bae16bf5e4c9ebb01041b8a0a48e3'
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
    z=lock();assert OUT.name=='run01'and z['tier']=='L+' and digest(OUT/'lock.json')==LOCK==get('checks/numeric.json')['lock']
    for p in HOME.glob('*.py'):ast.parse(p.read_text('utf8'))
    for p in DOC.glob('*.md'):
        for s in re.findall(r'\]\(([^)]*)\)',p.read_text('utf8')):
            if s!='RECEIPT.json':assert (p.parent/s).is_file(),s
    for f in ['REPORT','METHOD','CASES','AUDIT','RUNBOOK']:assert (DOC/(f+'.md')).stat().st_size>1000
    expected=dict(KEYS=512,PILOT=30,TIMING=10,PAIR=34,FLOW=5,WORK=5,STAGES=24,SWITCH=24,LEDGER=2816,
            REAL=96,NATIVE=3,PHYSICAL=2,PROOFS=16,REPRICE=24,POLICY=24,COMPLETE=24,FOCUS=3,CONDITIONAL=24,SLOW=10,METER=5,VALUE=12)
    for name,n in expected.items():assert len(tab(name+'.csv'))==n,name
    for folder,n in [('math',512),('extra',512),('screen',16),('trial',24),('scale',16),('controls',10),
                     ('price',24),('policy',24),('tails',12),('native',32),('focused',3),('large',4)]:
        assert len(list((OUT/folder).glob('*.gz')))==n,folder
    a=get('checks/numeric.json')['count'];v=get('checks/math.json')
    assert a['games']==v['games']==4352 and a['comparisons']==2816 and a['bootstrap_rows']==34
    assert v['proofs']==a['witnesses']==a['proof_better']==10 and v['heuristic']==14
    assert v['segments']==21366 and v['redecision']==136 and v['queries']==4773
    assert get('checks/full.json')==dict(moves=1350,games=96)
    assert all(int(h['won'])==32 and float(h['max_ratio'])<=20 for h in tab('NATIVE.csv'))
    assert len(get('checks/negative.json'))==9
    assert len(get('checks/live.json'))==10 and len(get('checks/known.json'))==6
    assert [int(x['take'])for x in tab('TIMING.csv')if x['arm'].endswith('-P')]==[2,5,2]
    assert all(F(x['U'])==F(x['policy'])<F(x['L'])for x in tab('PROOFS.csv'))
    p=tab('CONDITIONAL.csv');ext=get('checks/extended.json');f=get('checks/focus.json')
    assert ext['counts']['pairs']==18 and len([r for r in p if r['saved']])==18+f['counts'].get('pairs',0)
    assert ext['saved']['E-P']=='43/77' and f['counts']['read']>0
    m=get('checks/extra.gz');assert not m['differences'] and m['counts']==dict(replayed=2560,tripped=102,reproduced=9)
    assert digest(OUT/'build/c/serve.exe')==get('build/c/meta.json')['sha']
    assert digest(HOME/'meter6.py')==get('build/c/meta.json')['patch']
    assert all(get('build/'+k+'/meta.json')['source']==digest(OUT/f'build/{k}/serve.rs')for k in 'abcd')
    assert digest(HOME/'reinject6.py')==get('build/d/meta.json')['script']
    full=get('checks/reinject.gz')['stats']
    assert full['changed']==14 and full['roots']==234 and full['error']==0
    assert all(r['saved'] and F(r['saved'])>0 for r in p if r['source']=='proof')
    assert sum(bool(r['saved']) for r in p)==19
    values={r['arm']:r['exact']for r in tab('VALUE.csv')if r['metric']=='conditional'}
    assert F(values['E'])==F(43,77*512)and F(values['S'])==(F(values['J51'])+F(values['J173']))/2
    return dict(population=a,replay=v,native=get('checks/full.json'),regression=get('checks/negative.json'),
        exercise=m['counts'],policies=ext,focused=f,root_check=full,conditional_hp=values,tables=expected,closed_pairs=sum(bool(r['saved'])for r in p))
def keep(n):
    return not n.startswith('hosts/')and (not n.startswith('build/')or n.endswith(('/meta.json','/serve.rs')))
def packet(a,b,c):
    return {**{'experiments/combat-tree-6/'+n:HOME/n for n in a},**{'docs/combat-tree-6/'+n:DOC/n for n in b},
            **{'evidence/'+n:OUT/n for n in c if keep(n)}}
def readzip(items):
    with zipfile.ZipFile(ZIP)as q:
        assert q.testzip()is None and len(set(q.namelist()))==len(q.namelist())
        idx=json.loads(q.read('files.json'))
        assert set(items)==set(idx)==set(q.namelist())-{'files.json'}
        for n,p in items.items():assert sha(q.read(n))==idx[n]==digest(p),n
        assert json.loads(q.read('evidence/lock.json'))['tier']=='L+'
        assert json.loads(q.read('evidence/checks/math.json'))['games']==4352
        x=json.loads(gzip.decompress(q.read('evidence/math/475.gz')))['games']['E-P']
        b=next(j for j in x['J']if j[4]==1)
        assert F(b[5]-b[8],Q)==F(2,7)
        for name in ['math','extra','native']:
            assert len([n for n in idx if n.startswith('evidence/'+name+'/')])==(32 if name=='native'else 512)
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
    receipt=dict(task='COMBAT-TREE-6',tier='L+',base=BASE,branch=start['branch'],lock=LOCK,launch=began,pre_bundle=at,
        wall_s=(datetime.fromisoformat(at)-datetime.fromisoformat(began)).total_seconds(),input=start,
        scope='Historical development migration only. Frozen E58, S51, S173. No promotion or training.',jobs=jobs(),audit=checked,
        run='sts2-assets/experiment-logs/combat-tree-6/run01',bundle=ZIP.name,private_count=len(c),private_bytes=sum(q[0]for q in c.values()),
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
