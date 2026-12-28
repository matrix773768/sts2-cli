"""Create once. The independent check reads the archive, not the writer's arrays."""
from match7 import lock
from site7 import *
from fractions import Fraction as F
import ast,re
ZIP=ROOT.parent/'COMBAT-TREE-7-results.zip'
LOCK='c780eee9723152bb1dbfecd364d4bedc67a4670ef1f8aed8e0d7cf5dfd6b520c'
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
            if x['args']==['cap7','run','review']:
                assert all((OUT/f'cap/sim/{i}.gz').is_file()for i in range(1024))
                assert get('check/cap.json')['slack']==1
                assert any(v['at']>x['at']and v['args']==['cap_read7'] and v['result']==0 for v in j)
            else:
                assert x['args']==['core7','a','smoke','compare']
                assert any(v['at']>x['at'] and v['args']==x['args']and not v['result']for v in j)
    return dict(count=len(j),failed=[z['args']for z in j if z['result']],active=n,peak_job=max(z['peak']for z in j),sum_peak_bound=high,
        min_free=min(z['free']for z in j),job_cap=max(z['limit']for z in j))
def validate():
    z=lock();assert OUT.name=='run01'and z['tier']=='L+' and digest(OUT/'lock.json')==LOCK==get('check/numeric.json')['lock']
    for p in HOME.glob('*.py'):ast.parse(p.read_text('utf8'))
    for p in DOC.glob('*.md'):
        for s in re.findall(r'\]\(([^)]*)\)',p.read_text('utf8')):
            if s!='RECEIPT.json':assert (p.parent/s).is_file(),s
    for f in ['REPORT','METHOD','CASES','AUDIT','RUNBOOK']:assert (DOC/(f+'.md')).stat().st_size>1000
    numeric=get('check/numeric.json')
    c=numeric['count'];n=c['conditions'];g=c['games']
    w=get('check/witness.json');a=get('check/math.json');f=get('check/full.json')
    assert n in (512,2048,4096) and g==512*38+(n-512)*15
    assert a['n']==n and a['lock']==LOCK and a['count']['games']==g
    assert w['approved']==c['early']+c['strict'] and w['strict']==c['strict']==len(tab('STRICT.csv'))
    assert c['native']==f['games']==128 and c['moves_native']==f['moves']
    assert len(get('check/nativewitness.gz')['rows'])==f.get('take',0)
    expected=dict(COHORT=128,REAL=128,NATIVE=4,WORK=38,TIMING=38,SLOW=38,STRICT=c['strict'],
        CONDITIONAL=c['strict'],PAIR=numeric['tables']['bootstrap'],VALUE=numeric['tables']['values'],
        PATCHc=8,PARTIALc=165,BOUNDARY=785,LAYER=920,TARGET=85,DEVROOM=452)
    supplement={}
    if (OUT/'check/attribution.json').exists():
        supplement.update(get('check/attribution.json'))
        assert supplement['matched']==1024 and supplement['games']==3072
        expected['MODE42']=7
    if (DOC/'SIDE-NATIVE.csv').exists():
        expected['SIDE-NATIVE']=4;expected['SIDE-REAL']=128
        supplement.update(native=128,moves=sum(int(x['steps'])for x in tab('SIDE-NATIVE.csv')))
    costs=get('check/debit.json');extras=get('check/extras.json');post=get('check/post.json')
    prices=get('check/prices.json')
    assert extras['pairs']==19 and costs['games']==9216==extras['DEBIT'] and prices['closed']==60 and prices['roots']==61
    assert extras['MODE42']==supplement['games'] and extras['side_native']==supplement['native']
    assert digest(OUT/'debit/plan.json')=='0c53aa6ef64145175c3fc5b1a8353640a4b461b1f07fb4c0e08dec3afe144f3d'
    assert digest(OUT/'side/plan.json')=='b9ae3719f8b6b4aef9150c8f4a8e7e1fad00ea616273ead68459e5200fb8fc1d'
    assert digest(HOME/'debit7.py')==get('debit/plan.json')['program']
    assert digest(HOME/'attribution7.py')==get('side/plan.json')['locked']
    native3=get('check/native3.gz')
    assert native3['i']==3 and native3['witness']['worst']==1
    supplement.update(costs=costs,extras=extras,post=post,native3=native3['graph']['info'])
    assert len([x for x in tab('CONDITIONAL.csv')if not x['gain']])==2
    expected.update(DEBIT=12,GATE=post['gates'],ZERO=post['origins'])
    expected['EXTRA-ITEMS']=19
    tails=get('check/tails.json');risk=get('check/risk.json');cap=get('check/cap.json')
    assert tails['calls']==61 and tails['closed']==60 and all(tails[k]==risk[k]for k in ('dominates','worse_max','worse_95','closed','calls'))
    assert cap['games']==2048 and cap.get('accepted',0)==risk.get('cap_applied',0)
    assert digest(OUT/'cap/plan.json')=='6beeb9351501a66f1376d905120cfedabc7859fdf14f35f39f35dd0f6d94a381'
    assert digest(HOME/'cap7.py')==get('cap/plan.json')['script']
    assert len(list((OUT/'cap/sim').glob('*.gz')))==1024
    expected.update(TAIL=61,MASS=tails['atoms'],CEILING=61,CAP=2)
    if cap.get('strict',0):expected['CAP-SWITCH']=cap['strict']
    supplement.update(tails=tails,risk=risk,cap=cap)
    for name,count in expected.items():assert len(tab(name+'.csv'))==count,(name,count)
    for folder,count in [('transfer',n),('verified',n),('native',32),('scan',192),('reference',192),('holddev/g',384)]:
        assert len(list((OUT/folder).glob('*.gz')))==count,folder
    for folder,count in [('debit/games',1024),('debit/cold',1024),('side/games',512),('side/native',32),('value/independent',61)]:
        assert len(list((OUT/folder).glob('*.gz')))==count,folder
    for path in [DOC/'NATIVE.csv',DOC/'SIDE-NATIVE.csv']:
        if path.exists():assert all(float(u['max_ratio' if 'max_ratio'in u else 'ratio'])<=20 for u in tab(path))
    assert get('check/guard-g.gz')['c']['negative']==17
    assert digest(OUT/'build/g/serve.exe')==z['engine']['sha']
    assert all(digest(HOME/n)==h for n,h in z['engine']['new'].items())
    for path in (OUT/'build').glob('*/meta.json'):
        meta=get(path)
        assert digest(path.parent/'serve.exe')==meta['sha']and digest(path.parent/'serve.rs')==meta['source']
    return dict(population=c,tables=expected,cold=a['count'],witness=w,prices=get('check/prices.json'),full=f,
      guards=get('check/guard-g.gz')['c'],supplement=supplement,checks=numeric['tables'],
      phases=[get(p)for p in sorted((OUT/'wave').glob('*.json'))],controls=z['schedules'])
def keep(n):
    return not n.startswith('hosts/')and (not n.startswith('build/')or n.endswith(('.rs','/meta.json','.log')))
def packet(a,b,c):
    return {**{'experiments/combat-tree-7/'+n:HOME/n for n in a},**{'docs/combat-tree-7/'+n:DOC/n for n in b},
            **{'evidence/'+n:OUT/n for n in c if keep(n)}}
def readzip(items):
    with zipfile.ZipFile(ZIP)as q:
        assert q.testzip()is None and len(set(q.namelist()))==len(q.namelist())
        idx=json.loads(q.read('files.json'))
        assert set(items)==set(idx)==set(q.namelist())-{'files.json'}
        for n,p in items.items():assert sha(q.read(n))==idx[n]==digest(p),n
        assert json.loads(q.read('evidence/lock.json'))['tier']=='L+'
        n=json.loads(q.read('evidence/check/math.json'))['n']
        assert n in (512,2048,4096) and sha(q.read('evidence/lock.json'))==LOCK
        x=json.loads(gzip.decompress(q.read('evidence/transfer/0.gz')))
        assert len(x['games'])==38 and x['games']['E-D']['B'][0][1]
        y=json.loads(gzip.decompress(q.read('evidence/patch/c/278.gz')))
        assert y['idx']==1520 and y['records']['full']['strict']=='1'
        assert json.loads(q.read('evidence/check/extras.json'))['DEBIT']==9216
        assert json.loads(q.read('evidence/check/prices.json'))['closed']==60
        for name in ['transfer','verified','native']:
            assert len([a for a in idx if a.startswith('evidence/'+name+'/')])==(32 if name=='native'else n)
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
    receipt=dict(task='COMBAT-TREE-7',tier='L+',base=BASE,branch=start['branch'],lock=LOCK,launch=began,pre_bundle=at,
        wall_s=(datetime.fromisoformat(at)-datetime.fromisoformat(began)).total_seconds(),input=start,
        scope='Historical development migration only. Frozen E58, S51, S173. No promotion or training.',jobs=jobs(),audit=checked,
        run='sts2-assets/experiment-logs/combat-tree-7/run01',bundle=ZIP.name,private_count=len(c),private_bytes=sum(q[0]for q in c.values()),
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
