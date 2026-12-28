"""Immutable local evidence seal. The verify path performs no writes."""
from env3 import *
from repair3 import check
import ast,zipfile,hashlib
BUNDLE=ROOT.parent/'COMBAT-TREE-3-results.zip'
def inventory(base,skip=()):
    assert base.is_dir()
    out={}
    for p in sorted(base.rglob('*')):
        if not p.is_file():continue
        assert p.resolve()==p and base in p.resolve().parents
        n=p.relative_to(base).as_posix()
        if n in skip:continue
        assert not n.endswith(('.part','.pyc'))
        out[n]=[p.stat().st_size,digest(p)]
    return out
def ready():
    pins()
    lock=check()
    assert len(lock['plan'])==448 and get('retro.json')==get(KIT/'PILOT.json')
    assert digest(OUT/'lock.json')=='09a548960773a8ef712f83fd9f47d28824e087ba43a370097f3c0ee76d1f4ad3'
    for p in HOME.glob('*.py'):ast.parse(p.read_text('utf8'))
    for name in ['REPORT.md','AUDIT.md','CASES.md','TABLES.md','TREE.json.gz','MASS.json.gz']:
        assert (DOC/name).is_file()
    for name,n in [('PRIMARY',384),('PLAN',384),('SWITCH',448),('FROZEN',112),('DIVERGENCE',229),
                   ('OVERLAP',96),('SERIAL',128),('CASES',128),('RECOVERY',11)]:
        assert len(tab(name+'.csv'))==n
    assert len(list((OUT/'plays').glob('*/*.gz')))==448
    assert len(list((OUT/'fixed').glob('*/*.gz')))==112
    assert len(list((OUT/'correct').glob('*.gz')))==4 and len(list((OUT/'high').glob('*.gz')))==32
    c=get('audit/independent.json')
    assert c['lock']==digest(OUT/'lock.json') and not c['independent']['unresolved']
    assert sum(x[-1]for x in c['hidden'])==2970
    assert get('audit/servers.json')['counts']['v35p']==112
    a=get('audit/replay1.json')
    assert a['stats']['runs']==2644 and a['stats']['moves']==34621 and a['config']==c['lock']
    prices=get('audit/price1.json')
    assert len(prices)==37 and all(not r['changed']for r in prices)
    import backup3
    q=get(DOC/'TREE.json.gz')
    assert backup3.solve(q['tree'],'B')==q['expected']
    return dict(lock=c['lock'],independent=c['independent'],serial=c['serial'],replayed=a['stats'],
        price_checks=len(prices),errors=max(r['err']for r in prices),servers=get('audit/servers.json'))
def resources():
    jobs=[get(p)for p in (OUT/'jobs').glob('*.json')]
    assert all(v['active']==0 and v['free']>1.e11 and v['peak']<v['limit']for v in jobs)
    times=sorted((v['at']+j*v['elapsed'],(-1)**j*v['peak'])for v in jobs for j in (0,1))
    live=peak=0
    for t,x in times:
        live+=x;peak=max(live,peak)
    assert live==0
    return dict(jobs=len(jobs),failures=sum(x['result']!=0 for x in jobs),active=0,
        lowest_free=min(v['free']for v in jobs),peak_job=max(v['peak']for v in jobs),overlap_bound=peak,cap=max(v['limit']for v in jobs))
def exported(n):
    if n in ('start.json','retro.json','lock.json','roster.gz','tune.gz','menu/m1/meta.json',
             'native/setup.json','native/n1/meta.json','native/depth1/meta.json'):return True
    folder=n.split('/')[0]
    if folder=='kit':return True
    return folder in {'fixed','plays','audit','high','correct','repeat','case1','depthwide','depth',
        'smoke','jobs','fit1','fit2','p1','cp1','devbook1','inspect1','inspect2','pilot1'} and n.endswith(('.gz','.json'))
def packet(code,docs,evidence):
    return {**{'experiments/combat-tree-3/'+n:HOME/n for n in code},
            **{'docs/combat-tree-3/'+n:DOC/n for n in docs},
            **{'evidence/'+n:OUT/n for n in evidence if exported(n)}}
def readzip(listing):
    with zipfile.ZipFile(BUNDLE)as z:
        assert z.testzip()is None and len(set(z.namelist()))==len(z.namelist())
        index=json.loads(z.read('files.json'))
        assert set(index)==set(z.namelist())-{'files.json'}==set(listing)
        for n,p in listing.items():
            assert not n.endswith(('.exe','.pt','.bin','.rlib','.dll'))
            assert index[n]==sha(z.read(n))==digest(p),n
        return dict(name=BUNDLE.name,files=len(index),bytes=BUNDLE.stat().st_size,sha256=digest(BUNDLE))
def create():
    guard()
    assert OUT.name=='run01'and not BUNDLE.exists()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==BASE
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip()==get('start.json')['branch']
    audit=ready()
    code=inventory(HOME)
    evidence=inventory(OUT)
    assert all(n.endswith(('.py','.rs','.md','.gitattributes'))for n in code)
    data=dict(study='COMBAT-TREE-3',tier='L+',area='Act I A10 Normal, finite native, mixed B1 with M50 fallback',
              start=get('start.json'),audit=audit,resources=resources(),run='sts2-assets/experiment-logs/combat-tree-3/run01',
              evidence_files=len(evidence),evidence_bytes=sum(z[0]for z in evidence.values()),
              evidence_sha256=sha(raw(evidence)),source_sha256=sha(raw(code)),bundle=BUNDLE.name)
    save(DOC/'RECEIPT.json',(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
    docs=inventory(DOC)
    listing=packet(code,docs,evidence)
    index={}
    with zipfile.ZipFile(BUNDLE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for n,p in listing.items():
            b=p.read_bytes();index[n]=sha(b)
            z.writestr(n,b)
        z.writestr('files.json',raw(index))
    info=readzip(listing)
    assert inventory(OUT)==evidence and inventory(HOME)==code and inventory(DOC)==docs
    proof=dict(**data,code=code,docs=docs,private=evidence,package=info,closed_at=now(),free=watch())
    print(save('closed.json',proof),info,proof['free'])
def verify():
    x=get('closed.json')
    assert ready()==x['audit']and resources()==x['resources']
    assert inventory(HOME)==x['code'] and inventory(DOC)==x['docs']
    assert inventory(OUT,['closed.json'])==x['private']
    assert sha(raw(x['private']))==x['evidence_sha256'] and sha(raw(x['code']))==x['source_sha256']
    assert x['package']==readzip(packet(x['code'],x['docs'],x['private']))
    print('verified',x['package'],x['evidence_files'],x['evidence_bytes'],x['closed_at'],digest(OUT/'closed.json'))
def index_check():
    x=get('closed.json')
    for base,items in [(HOME,x['code']),(DOC,x['docs'])]:
        pref=base.relative_to(ROOT).as_posix()
        lines=subprocess.check_output(['git','ls-files','-s','--',pref],cwd=ROOT).decode().splitlines()
        indexed={k.split('\t',1)[1]:k.split()[1]for k in lines}
        assert set(indexed)=={pref+'/'+n for n in items}
        for n,(_,h)in items.items():
            b=(base/n).read_bytes()
            assert sha(b)==h
            key=('blob '+str(len(b))+'\0').encode()+b
            assert indexed[pref+'/'+n]==hashlib.sha1(key).hexdigest(),n
        print('index verified',pref,len(items))
if __name__=='__main__':{'create':create,'verify':verify,'index':index_check}[sys.argv[1]]()
