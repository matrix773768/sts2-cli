"""Bind the sealed artifacts read-only. Never run the old experiment's writers."""
from pathlib import Path
import sys
RO=Path(__file__).resolve().parent
sys.path.insert(1,str(RO.parent/'combat-search-sharing-1'))
import envss as ss
from envss import *
HOME=RO
OUT=LOG/HOME.name/'run01'
DOC=ROOT/'docs'/HOME.name
HEAD='92fd5d78bb86899d192d8c4293dee01582066898'
KIT='602d6583f36f4191d92a53462506b1d22728b310c546243eacbfabafa1f88817'
HISTORY={'closed.json':'c27dbfd141f81568e2a552afb5fe5654a4841ac4d04630ad40d1e36eaa8a1e0a',
'freeze.json':'dd33684ca303461c6381e4798bf1863a2a0705dcaa1bd672066f7065f1270761',
'sample.json':'cb45eec53c54edd8ee89c3a1d73e91519b691328b25e84e5cc31771053af96cc',
'bin/release1/pin.json':'d9fd5095828807e48f184ab7520b2b103739f481a3fb4d70e52267253fe9dc35',
'bin/judge1/pin.json':'4d7204ba629dac0026f944708648ec515ef112884d37cf0c204fa4cc0b31d935'}
def bind(f):return types.FunctionType(f.__code__,globals(),f.__name__,f.__defaults__)
for f in [d2.guard,d2.save,d2.get,d2.export,d2.code,d2.rustenv]:
    globals()[f.__name__]=bind(f)
def verify():
    bind(ss.verify)()
    for k,v in HISTORY.items():assert digest(ss.OUT/k)==v
    assert not any(k.startswith('RO1_') for k in os.environ)
def launch():
    verify()
    assert not git('diff','--cached','--name-only')
    assert digest(H/'b7/pin.json')==BIND['build']
    prev=d2.get('start.json')
    for key,section in [('rules','rules'),('src','source')]:
        for k,h in read(H/'b7/inputs.json')[key].items():assert digest(H/section/k)==h,k
    for k,h in prev['deps'].items():assert digest(H/k)==h
    assert subprocess.check_output([TOOL/'rustc.exe','-Vv'],text=True)==prev['rustc']
    for d in [E2,ss.OUT/'bin/release1',ss.OUT/'bin/judge1']:
        x=read(d/'pin.json')
        assert digest(d/'tree9.exe')==x['exe']
        for k,h in x['generated'].items():assert digest(d/k)==h,k
    for home,table in [(parent.HOME,BIND['code']),(d2.HOME,d2.get('freeze.json')['code']),(ss.HOME,ss.get('freeze.json')['code'])]:
        for k,h in table.items():
            if digest(home/k)==h:continue
            assert home==ss.HOME and k in ['buildonline.py','compactss.py']
            archived=ss.get('frozen-source.gz')[k]
            assert sha(archived.encode())==h
            assert (home/k).read_text('utf8')==archived.replace("win;', \n","win;',\n")
    import zipfile,hashlib
    p=Path.home()/'Downloads/COMBAT-ROLLOUT-1.zip'
    assert digest(p)==KIT
    with zipfile.ZipFile(p)as z:
        assert not z.testzip()
        docs={k:hashlib.sha256(z.read(k)).hexdigest()for k in z.namelist()}
    info('start',guard(True),now(),save('start.json',dict(at=now(),kit=KIT,docs=docs,head=HEAD,initial=git('status','--short'),
        history=HISTORY,b7=PIN,e2=PIN2,draw2=CLOSED2,registry=REG,model=BIND['model'],g1=BIND['weights'],
        deps=prev['deps'],rustc=prev['rustc'],code=code(),resources=guard(True),scope='TREE8 unrestricted DEV only, NoSL, no training or promotion.')))
if __name__=='__main__':launch()
