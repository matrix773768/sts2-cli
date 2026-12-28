"""Create once. The independent check reads the archive, not the writer's arrays."""
from study import lock
from lab import *
from fractions import Fraction as F
import ast,re
ZIP=ROOT.parent/'COMBAT-REGRET-1-results.zip'
LOCK='1978d87c33787377c4c2f45a4db20d4fd6870adacc36a6646f521abddcf83349'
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
        if x['result']:
            key=x['args']
            assert key in (['bridge','historical'],['fog'])
            if key[0]=='bridge':key=['retry']
            assert any(v['at']>x['at']and v['args']==key and not v['result']for v in j)
    assert all(any(row['args'][0]==item and not row['result'] for row in j)for item in
        ['study','external','bridge','reconcile','giant','casework','deviate','countercheck','audit_cases','width','supplement'])
    return dict(count=len(j),failed=[z['args']for z in j if z['result']],active=n,peak_job=max(z['peak']for z in j),sum_peak_bound=high,
        min_free=min(z['free']for z in j),job_cap=max(z['limit']for z in j))
def validate():
    z=lock()
    assert OUT.name=='run01'and digest(OUT/'lock.json')==LOCK==get('qa/numeric.json')['lock']
    for p in HOME.glob('*.py'):ast.parse(p.read_text('utf8'))
    for p in DOC.glob('*.md'):
        for s in re.findall(r'\]\(([^)]*)\)',p.read_text('utf8')):
            if s!='RECEIPT.json':assert (p.parent/s).is_file(),s
    for f in ['REPORT','METHOD','CASES','AUDIT','RUNBOOK']:assert (DOC/(f+'.md')).stat().st_size>1000
    expected=dict(BOUTS=512,CHOICES=11,CREDIT=8,DUAL=4,ERRORS=13,FOCUS=13,HEAVY=88,HISTORICAL=17,INKLETS=10,
        INTERVALS=7,LEGACY=5,ONCE=12,PILOT=8,PLAY=3,QUOTES=3,RANK=13,SHARE=2,STAGES=14,SWINGS=274,
        TAILS=10,TIERS=24,WIDE=3,CERTIFIED=13)
    assert {f.stem:len(tab(f))for f in DOC.glob('*.csv')}==expected
    populations={'inputs/dev':48,'inputs/hist':4096,'inputs/panel':512,'first':48,'deeppilot':48,'directed':48,
      'main':2029,'more':644,'contrast':128,'ones/data':759,'heavy':12,'bridge/games':512,
      'bridge/confirmed':4,'bridge/old':17,'cases/extra':11,'cases/wide':3,'cases/full':2}
    for folder,count in populations.items():assert len(list((OUT/folder).glob('*.gz')))==count,folder
    for path in (OUT/'build').glob('*/meta.json'):
        meta=get(path)
        assert digest(path.parent/'serve.exe')==meta['sha']and digest(path.parent/'serve.rs')==meta['source']
        for n,h in meta.get('inputs',{}).items():assert digest(path.parent/n)==h
    plans={}
    for file,script in [('bridge/plan','bridge'),('ones/plan','deviate'),('cases/schedule','casework'),('cases/wide','width')]:
        plans[file]=digest(OUT/(file+'.json'));assert get(file+'.json')['code']==digest(HOME/(script+'.py'))
    assert plans['bridge/plan']=='117379aea03631b79426bf894c51583f1a57d7ee9c1455cbe41229868ad0d3fa'
    assert plans['ones/plan']=='71ec30cdd44973f525e7176b863ec5fc6dec5bd0e59c446cfd25fd6ee4ae0a7b'
    test={s:get('qa/'+s+'.json')for s in ['numeric','cases','once','history','control']}
    assert test['numeric']['points']==digest(OUT/'readout/points.gz')
    c=test['numeric']['counts']
    assert c['worlds']==128 and c['games']==512 and c['decisions']==2506 and c['candidates']==24413
    assert test['once']['counts']['plays']==6664 and test['once']['dual']['switch']==4 and test['cases']['counts']['errors']==13
    assert test['history']['games']==4096 and test['control']['counts']['games']==1536
    cross=get('qa/external.gz')['counters'];assert cross['negative']==10 and cross['closed']==cross['agree']==11
    ne=get('qa/negative.gz')
    assert ne['rejected']==24 and len(ne['roots'])==8
    assert all(ne['notices'].count(s)==8 for s in ('assertion failed: lower_sum','assertion failed: v.hi','assertion failed: ids[..n]'))
    test['mutation_rejections']=ne['rejected']
    assert all(digest(OUT/f'inputs/panel/{j}.gz')==h for j,h in enumerate(z['inputs']))
    return dict(population=c,cohorts=populations,checks=test,old_engine=cross,tables=expected,plan=plans)
def keep(n):
    return not n.startswith('hosts/')and (not n.startswith('build/')or n.endswith(('.rs','/meta.json','.log')))
def packet(a,b,c):
    return {**{'experiments/combat-regret-1/'+n:HOME/n for n in a},**{'docs/combat-regret-1/'+n:DOC/n for n in b},
            **{'evidence/'+n:OUT/n for n in c if keep(n)}}
def readzip(items):
    with zipfile.ZipFile(ZIP)as q:
        assert q.testzip()is None and len(set(q.namelist()))==len(q.namelist())
        idx=json.loads(q.read('files.json'))
        assert set(items)==set(idx)==set(q.namelist())-{'files.json'}
        for n,p in items.items():assert sha(q.read(n))==idx[n]==digest(p),n
        assert sha(q.read('evidence/lock.json'))==LOCK
        assert json.loads(q.read('evidence/qa/numeric.json'))['counts']['decisions']==2506
        assert json.loads(q.read('evidence/qa/once.json'))['counts']['plays']==6664
        assert json.loads(q.read('evidence/qa/cases.json'))['counts']['hit']==4
        assert json.loads(gzip.decompress(q.read('evidence/cases/full/189.gz')))['winners']==[[21,17]]
        assert len(json.loads(gzip.decompress(q.read('evidence/cases/fog.gz')))['attained'])==6
        for k,n in [('main',2029),('more',644),('ones/data',759)]:
            assert len([a for a in idx if a.startswith('evidence/'+k+'/')])==n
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
    start=get('start.json');at=now();began=START
    receipt=dict(task='COMBAT-REGRET-1',tier='160k census, 1M all key0, 10M selected, width sensitivity',base=BASE,branch=start['branch'],lock=LOCK,launch=began,pre_bundle=at,
        wall_s=(datetime.fromisoformat(at)-datetime.fromisoformat(began)).total_seconds(),input={k:v for k,v in start.items()if k!='grid'},
        scope='Development fixed cohort. E58 regret and intervention costs. Frozen math. No training, promotion or push.',jobs=jobs(),audit=checked,
        run='sts2-assets/experiment-logs/combat-regret-1/run01',bundle=ZIP.name,private_count=len(c),private_bytes=sum(q[0]for q in c.values()),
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
