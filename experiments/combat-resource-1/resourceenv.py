"""Local research archive. Only historical unrestricted development data."""
from pathlib import Path
import sys
MYDIR=Path(__file__).resolve().parent
sys.path.insert(1,str(MYDIR.parent/'combat-context-2'))
from activeenv import *
import activeenv as prev
import re,statistics,hashlib,zipfile
HOME=MYDIR
OUT=LOG/HOME.name/'run01'
DOC=ROOT/'docs'/HOME.name
HEAD='9eaf7f5f12faba1ed791b201bebec1b69821964a'
C2='51992d384683f76c9d03cda18cf3a1ef70a9754b1395e4d6418d9ed430b3c3a9'
SOLVE=ROOT/'docs/combat-solve-9/INDEPENDENT.json'
TASK='3a8fc9ce81780af35734221b4e3c489915059f5f77afdc1642d9d41d75866696'
def bindr(f,**kw):return types.FunctionType(f.__code__,dict(**globals())|kw,f.__name__,f.__defaults__)
guard=bindr(d2.guard)
for fn in [d2.save,d2.get,d2.export,d2.code,d2.rustenv]:globals()[fn.__name__]=bindr(fn)
def bind(f):return types.FunctionType(f.__code__,globals(),f.__name__,f.__defaults__)
def verify():
    bind(prev.verify)()
    assert digest(prev.OUT/'closed.json')==C2
    assert digest(prev.OUT/'inventory.gz')==prev.get('closed.json')['manifest']['sha256']
    assert digest(ten.OUT/'build/confirm1/rep22_act2_1.exe')==ten.get('freeze.json')['binds']['exe']['sha256']
    assert all(digest(ten.HOME/k)==v for k,v in ten.get('freeze.json')['binds']['files'].items())
def rolebook_r():
    assert digest(prev.OUT/'roles.json')==prev.get('freeze.json')['roles']
    assert prev.rolebook()==prev.get('roles.json')
    orig=prev.get('roles.json')
    examples={int(i)for doc in [prev.DOC,cx.DOC,d2.DOC,ss.DOC,ro.DOC]for p in doc.glob('*.md')
              for i in re.findall(r'w(\d{3})[12](?:Boss|Weak|Normal|Elite)',p.read_text('utf8'))}
    groups={g:{k:v for k,v in d.items()if v['i']not in examples}for g,d in orig['groups'].items()}
    roles={g:{x['i']for x in d.values()}for g,d in groups.items()}
    assert not roles['t']&roles['h'] and not roles['e']&roles['h']
    return dict(groups=groups,examples=sorted(examples),counts={k:len(v)for k,v in roles.items()},
       excluded=orig['blocked'],aliases=orig['aliases'],reserved=NATR,base=C2,
       terms='TREE8 DEV. Historical only. No training. t for development, h for retest. No displayed worlds.')
def initialize():
    verify();guard(True)
    assert git('branch','--show-current')=='research/m1-rep-9d2a' and git('rev-parse','HEAD')==HEAD
    assert not git('diff','--cached','--name-only')
    assert not (OUT/'start.json').exists()
    p=Path.home()/'Downloads/COMBAT-RESOURCE-1.zip'
    assert digest(p)==TASK
    with zipfile.ZipFile(p)as z:
        for ln in z.read('SHA256SUMS').decode().splitlines():
            h,n=ln.split();v=z.read(n);assert sha(v)==h and Path(n).name==n
            f=OUT/'kit'/n
            if not f.exists():write(f,v)
            assert digest(f)==h
    check=subprocess.check_output([sys.executable,'-B','-X','utf8',OUT/'kit/check_resource.py','--solve9',SOLVE],encoding='utf8')
    assert check.strip()==(OUT/'kit/CHECKS.txt').read_text('utf8').strip()
    roles=rolebook_r()
    if not (OUT/'roles.json').exists():save('roles.json',roles)
    assert get('roles.json')==roles
    info(roles['counts'],{k:Counter(v['cell']for v in g.values())for k,g in roles['groups'].items()})
    f=ten.get('freeze.json')
    info(now(),watch(),save('start.json',dict(at=now(),head=HEAD,branch=BRANCH,previous=C2,kit=TASK,initial=git('status','--short'),
        checker=check,table=digest(SOLVE),roles=digest(OUT/'roles.json'),machine=watch(),T=f['binds']['exe'],configuration=f['cfg'],
        lock=digest(ten.OUT/'freeze.json'),code=code(),assets=prev.get('start.json')['deps'])))
if __name__=='__main__':initialize()
