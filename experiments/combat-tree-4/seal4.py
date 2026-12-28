"""Create once; verification and Git index checks are read-only."""
from env4 import *
import ast,zipfile,re,xml.etree.ElementTree as ET
BUNDLE=ROOT.parent/'COMBAT-TREE-4-results.zip'
LOCK='5596b48fa86304a87d88b0fde21bdbbec1fd3e524bc7fbba8c9a4418cf2fc651'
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
    j=[get(p)for p in (OUT/'jobs').glob('*.json')]
    assert all(z['active']==0 and z['free']>100e9 and z['peak']<z['limit']for z in j)
    timeline=sorted((z['at']+k*z['elapsed'],(-1)**k*z['peak'])for z in j for k in (0,1))
    n=high=0
    for _,v in timeline:
        n+=v;high=max(n,high)
    assert n==0 and high<8e9
    return dict(count=len(j),failed=[z['args']for z in j if z['result']],active=n,peak_job=max(z['peak']for z in j),sum_peak_bound=high,
        min_free=min(z['free']for z in j),job_cap=max(z['limit']for z in j))
def validate():
    from match4 import lock
    x=lock()
    assert OUT.name=='run01' and LOCK==digest(OUT/'lock.json')==get('checks/cross.json')['lock']
    assert x['models'][:6]==[51,173,'aJ51','aJ173','aF51','aF173']
    for k,v in [('selection','selection.json'),('diag','diag01/plan.json'),('design','design.json'),('training','before-training.json')]:
        assert digest(OUT/v)==x[k]
    for k,h in get('design.json')['input'].items():assert digest(OUT/f'groups/{k}.gz')==h
    for p in HOME.glob('*.py'):ast.parse(p.read_text('utf8'))
    for p in DOC.glob('*.md'):
        for s in re.findall(r'\]\(([^)]*)\)',p.read_text('utf8')):
            if s!='RECEIPT.json':assert (p.parent/s).is_file(),s
    ET.parse(DOC/'INTERVALS.svg')
    for file in ['REPORT.md','METHOD.md','AUDIT.md','RUNBOOK.md','CASES.md']:assert (DOC/file).stat().st_size>1000
    for n,c in [('TEST',27),('TEST-PAIRS',27),('NATIVE',15),('NATIVE-PAIRS',12),('WEAK',27),('WEAK-PAIRS',27),('COLD',14),('GAP-path',36),
         ('GAP-first',18),('TRANSFER45',104),('RISK',12),('LATER',116),('DEV-RANK',26),('TEST-GRID',256),('WEAK-GRID',48),('TEACHER',26)]:
        assert len(tab(n+'.csv'))==c,n
    for folder,count in [('fit01',513),('test',512),('weak',96),('native',32),('later',29),('journey/test',128),('journey/weak',24)]:
        assert len(list((OUT/folder).glob('*.gz')))==count,folder
    c=get('checks/labels.json');assert c['counts']['live']==29888 and c['counts']['negative']==1061 and c['counts']['pairs']==43904
    assert c['reference']['checked']==1877
    assert get('checks/g3.json')['native']==224 and get('checks/g3.json')['later']==116
    assert get('checks/population.json')['fit']==8192 and get('checks/replay.json')['games']==9120
    assert get('checks/cold.json')['wrong']!=0
    weights={}
    for row in tab('COLD.csv'):
        m=row['model'];d=OUT/'weights'/m
        assert float(row['paid_max'])<.002 and float(row['risk_max'])<2e-5
        assert get(d/'meta.json')['sha']==digest(d/'model.bin')==row['sha']
        for k,w in enumerate(get(d/'meta.json')['history'],1):
            assert digest(d/('model.bin'if k==4 else f'ep{k}.bin'))==w['sha']
        weights[m]=row['sha']
    for g,n in [('test',128),('weak',24),('native',32)]:
        y=get(f'score/{g}.json')
        assert not y['unresolved'] and not y['missing']and y['worlds']==n
        assert x['csv'][g]==digest(OUT/f'lock/{g}.csv')
    main=get('score/test.json')['E58:S']
    assert main['paid_saved']['mean']==.0947265625 and .90<=main['mean_time_ratio']<=1.1
    return dict(models=weights,primary=main,cv=c['reference'],cross=get('checks/cross.json'),replay=get('checks/replay.json'),physical=get('checks/g3.json'))
def keep(n):
    if n.startswith('weights/'):return n.startswith('weights/a')and n.endswith(('model.bin','meta.json'))
    if n.startswith(('hosts/','benchdata/'))or n.endswith(('.exe','.bin','.rs','.rlib','.dll','.txt')):return False
    if n.startswith('build/'):return n=='build/v1/meta.json'
    if n.endswith(('-raw.gz','retired-overlapping-flag.csv')):return False
    return True
def packet(a,b,c):
    return {**{'experiments/combat-tree-4/'+n:HOME/n for n in a},**{'docs/combat-tree-4/'+n:DOC/n for n in b},
            **{'evidence/'+n:OUT/n for n in c if keep(n)}}
def readzip(items):
    with zipfile.ZipFile(BUNDLE)as q:
        assert q.testzip()is None and len(set(q.namelist()))==len(q.namelist())
        idx=json.loads(q.read('files.json'))
        assert set(items)==set(idx)==set(q.namelist())-{'files.json'}
        for n,p in items.items():assert sha(q.read(n))==idx[n]==digest(p),n
    return dict(name=BUNDLE.name,files=len(idx),bytes=BUNDLE.stat().st_size,sha256=digest(BUNDLE))
def review():
    print('measured',validate()['primary'],jobs())
    print('light',len(scan(HOME)),len(scan(DOC)),len(scan(OUT)))
def create():
    guard()
    assert not BUNDLE.exists()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==BASE
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip()=='research/m1-rep-9d2a'
    checked=validate()
    a=scan(HOME);c=scan(OUT)
    assert all(k.endswith(('.rs','.py','.gitattributes'))for k in a)
    at=now();began='2026-12-28T14:37:38+08:00'
    receipt=dict(task='COMBAT-TREE-4',tier='L+',target_met=False,teacher='E58',student='NNUE-5 J51/J173 + work 50',base=BASE,
        launch=began,pre_bundle=at,wall_s=(datetime.fromisoformat(at)-datetime.fromisoformat(began)).total_seconds(),
        input=get('start.json'),scope='historical development migration only',jobs=jobs(),audit=checked,
        run='sts2-assets/experiment-logs/combat-tree-4/run01',bundle=BUNDLE.name,private_count=len(c),private_bytes=sum(q[0]for q in c.values()),
        code_sha=sha(raw(a)),private_sha=sha(raw(c)))
    save(DOC/'RECEIPT.json',(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode())
    b=scan(DOC)
    assert all(n.endswith(('.md','.json','.csv','.gitattributes','.svg'))for n in b)
    items=packet(a,b,c)
    idx={}
    with zipfile.ZipFile(BUNDLE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4)as z:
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
    for d,tree in [(HOME,v['code']),(DOC,v['docs'])]:
        name=d.relative_to(ROOT).as_posix()
        rows=subprocess.check_output(['git','ls-files','-s','--',name],cwd=ROOT).decode().splitlines()
        actual={s.split('\t',1)[1]:s.split()[1]for s in rows}
        assert set(actual)=={name+'/'+n for n in tree}
        for n,(size,h)in tree.items():
            data=(d/n).read_bytes()
            assert len(data)==size and sha(data)==h
            assert hashlib.sha1(('blob '+str(size)+'\0').encode()+data).hexdigest()==actual[name+'/'+n],n
        print('index verified',name,len(tree),sum(a[0]for a in tree.values()))
if __name__=='__main__':{'create':create,'verify':verify,'index':index,'review':review}[sys.argv[1]]()
