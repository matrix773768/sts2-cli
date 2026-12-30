"""Read-only bindings to the archived DRAW-2 and TREE-12 engines."""
from pathlib import Path
import sys
HERE_SS=Path(__file__).resolve().parent
sys.path.insert(1,str(HERE_SS.parent/'combat-draw-2'))
import labd as d2
from labd import *
import time
from datetime import datetime
HOME=HERE_SS
DOC=ROOT/'docs'/HOME.name
OUT=LOG/HOME.name/'run01'
D2=d2.OUT
E2=D2/'bin/e2'
HEAD='6fa0e2a50ae782911455fe9bf4f51c618f5a4f7c'
START='2026-12-30T00:17:32+08:00'
END='2026-12-30T10:17:32+08:00'
PIN2='583464afc641868a3439dbf79ad30e3251643dff269f06efd54a25d8332d05c1'
CLOSED2='c18c42447f16d45cf77be8a82149a8018172a0abacf803470b0b01740f287a6f'
FR2='fb066430b4f9acc4a2d625036d33e97618bf8f60b6dee5555300d26de8c34db5'
KIT='278a75a25458ed8a5a84555ce1cc7e606b8836da743d814a44e3d5229cb96956'
def bind(fn):
    return types.FunctionType(fn.__code__,globals(),fn.__name__,fn.__defaults__)
for f in [d2.guard,d2.save,d2.get,d2.export,d2.code,d2.rustenv]:
    globals()[f.__name__]=bind(f)
def remaining():
    return datetime.fromisoformat(END).timestamp()-time.time()
def verify():
    bind(d2.verify)()
    assert digest(D2/'closed.json')==CLOSED2 and digest(D2/'freeze.json')==FR2
    assert digest(E2/'pin.json')==PIN2 and digest(E2/'tree9.exe')==read(E2/'pin.json')['exe']
    assert not any(k.startswith(('SS1_','D2_')) or k=='D2' for k in os.environ)
def launch():
    verify()
    assert not git('diff','--cached','--name-only')
    assert digest(H/'b7/pin.json')==BIND['build']
    for k,h in BIND['code'].items():assert digest(parent.HOME/k)==h
    for k,h in read(E2/'pin.json')['generated'].items():assert digest(E2/k)==h
    for k,h in d2.get('freeze.json')['code'].items():assert digest(d2.HOME/k)==h
    prev=d2.get('start.json')
    for key,section in [('rules','rules'),('src','source')]:
        for k,h in read(H/'b7/inputs.json')[key].items():assert digest(H/section/k)==h,k
    for k,h in prev['deps'].items():assert digest(H/k)==h
    assert subprocess.check_output([TOOL/'rustc.exe','-Vv'],text=True)==prev['rustc']
    info('launch',now(),remaining(),guard(True),save('start.json',dict(at=now(),start=START,end=END,
        input=KIT,head=HEAD,initial=git('status','--short'),b7=PIN,e2=PIN2,draw2=CLOSED2,registry=REG,
        deps=prev['deps'],rustc=prev['rustc'],code=code(),resources=guard(True),
        scope='TREE-8 unrestricted DEV. NoSL. No promotion, no protected or fixed worlds. Independent process audit.')))
if __name__=='__main__':launch()
