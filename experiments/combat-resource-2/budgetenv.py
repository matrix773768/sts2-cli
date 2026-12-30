"""Historical DEV only. Separate lock, output tree and hash chain."""
import sys
from pathlib import Path
MINE=Path(__file__).resolve().parent
sys.path.insert(1,str(MINE.parent/'combat-resource-1'))
from resourceenv import *
import resourceenv as r1
HOME=MINE
DOC=ROOT/'docs'/HOME.name
OUT=LOG/HOME.name/'run01'
HEAD='01a793749883869f3e938f5ced2f87047189972b'
BASELINE='f07996bec6e088b17519f1f3c8fd5c1d2846cea137cca50e017bab57c91614a9'
PACK='5e380debb43c22786a09fd38824ab6937a4b7a7598055eaeec372d4b454add11'
def bind(f):return types.FunctionType(f.__code__,globals(),f.__name__,f.__defaults__)
guard=bind(d2.guard)
for fn in [d2.save,d2.get,d2.export,d2.code,d2.rustenv]:globals()[fn.__name__]=bind(fn)
def verify():
    bind(r1.verify)()
    assert digest(r1.OUT/'closed.json')==BASELINE
    assert digest(r1.OUT/'inventory.gz')==r1.get('closed.json')['manifest']['sha256']
    assert all(digest(r1.HOME/k)==h for k,h in r1.get('review.json')['code'].items())
    assert digest(r1.OUT/'roles.json')==r1.get('freeze.json')['files']['roles.json']
def roster():
    orig=r1.rolebook_r();assert orig==r1.get('roles.json')
    groups={k:orig['groups'][g]for k,g in [('dev','t'),('test','e')]}
    for attr in ['donor','prefix','i']:
        a,b=[{x[attr]for x in g.values()}for g in groups.values()]
        assert not a&b and (len(a),len(b))==(17,32)
        assert not b&{x[attr]for x in orig['groups']['h'].values()}
    return dict(groups=groups,reserved=NATR,aliases=orig['aliases'],source=BASELINE,
        note='Historical unrestricted TREE8 DEV. No R1 main panel. DEV t for development, e for frozen comparison.')
def start():
    verify();guard(True)
    assert not git('diff','--cached','--name-only')
    kit=Path.home()/'Downloads/COMBAT-RESOURCE-2.zip'
    assert digest(kit)==PACK
    with zipfile.ZipFile(kit)as z:
        assert not z.testzip()
        for line in z.read('COMBAT-RESOURCE-2/SHA256SUMS').decode().splitlines():
            h,k=line.split();data=z.read('COMBAT-RESOURCE-2/'+k)
            assert sha(data)==h and Path(k).name==k
            write(OUT/'kit'/k,data)
    checks=[]
    for stem,args in [('planner',[]),('history',[str(ROOT)])]:
        value=subprocess.check_output([sys.executable,'-B','-X','utf8',OUT/'kit'/(stem+'.py'),*args],encoding='utf8')
        assert value.strip()==(OUT/'kit'/(stem.upper()+'.txt')).read_text('utf8').strip()
        checks.append(value)
    roles=roster()
    write(OUT/'roles.json',roles)
    info([Counter(x['cell']for x in g.values())for g in roles['groups'].values()])
    info(save('start.json',dict(at=now(),kit=PACK,checks=checks,clock=watch(),head=HEAD,branch=BRANCH,
        initial=git('status','--short'),files=code(),T=ten.get('freeze.json')['cfg'],roles=digest(OUT/'roles.json'))))
if __name__=='__main__':start()
