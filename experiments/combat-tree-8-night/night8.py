"""Time, input and resource boundaries of the two-act isolated TREE-8 run."""
import os,sys,time,hashlib,ctypes,gzip,subprocess,shutil,zipfile,json,csv,io,traceback,math
from datetime import datetime
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import contextmanager,closing,ExitStack
from statistics import mean,median
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOG=ROOT.parent/'sts2-assets/experiment-logs'
OUT=LOG/HERE.name/'run01'
DOC=ROOT/'docs'/HERE.name
PANEL=LOG/'combat-a1-eb-panel-1/run01'
HEAD='1da28e7a8de7a51f492d1cf45f6a5abcb66caba9'
BRANCH='research/m1-rep-9d2a'
START='2026-12-28T23:56:39.108560+08:00'
T0=datetime.fromisoformat(START).timestamp()
END=T0+36000
H2=LOG/'combat-kernel-2/run01/build/h2'
SIM=LOG/'combat-por-2/run01/build/guarded/simulation'
KIT=Path('C:/Users/31830/Downloads/COMBAT-TREE-8-NIGHT.zip')
EB=HERE.parent/'combat-a1-eb-panel-1'
sys.path.insert(1,str(EB))
from siteeb import watch,write,read,sha,digest,raw,table,csvbytes,git,now
assert __debug__ and Path.cwd()==ROOT and os.name=='nt'and OUT.resolve()==OUT
def elapsed():return round(time.time()-T0,1)
def remain():return round(END-time.time(),1)
def guard():
    s=watch()
    assert s['ac']==1 and s['ram']>=4_000_000_000 and s['free']>100_000_000_000,s
    assert not (OUT/'hold').exists()and not (OUT/'closed.json').exists()
    assert remain()>0
    return s
def save(key,v):
    guard();p=OUT/key
    assert OUT in p.parents and p.resolve()==p
    write(p,v)
    return digest(p)
def get(key):return read(OUT/key)
def publish(key,v):
    guard();p=DOC/key;assert p.parent==DOC
    write(p,csvbytes(v)if type(v)==list else v if type(v)!=str else v.encode('utf8'))
def info(*msg):print(int(elapsed()),*msg,flush=True)
def pins():return {f.name:digest(f)for f in sorted(HERE.iterdir())if f.is_file()}
def verify():
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')==BRANCH
    assert digest(PANEL/'closed.json')=='2e3713b9e88d284a491deff75b368dc6526b3f9ec22d4b0397f5be3808b3dc2b'
    assert read(ROOT/'docs/combat-a1-eb-panel-1/PANEL.json')['manifest']=='204bfdae9956c1ef58c75c436dfcccb9b276bd5f6cba6460efe8d85162393a5e'
def state():
    guard();verify()
    assert not (OUT/'start.json').exists()and not git('diff','--cached','--name-only')
    assert digest(KIT)=='014de0c6711e6571b388caa7dedb8ace780eed8f8cb21c73176d08fd79f83ff4'
    with zipfile.ZipFile(KIT)as z:
        for line in z.read('SHA256SUMS').decode('utf8').splitlines():
            h,f=line.split();assert Path(f).name==f and sha(z.read(f))==h
            save('kit/'+f,z.read(f))
        save('kit/SHA256SUMS',z.read('SHA256SUMS'))
    results=subprocess.check_output([sys.executable,'-B',str(OUT/'kit/check_events.py')],text=True)
    print(results)
    cfg=ROOT/'configs/rep-outer-official.json'
    sys.path.insert(1,str(ROOT/'engine'))
    from OuterRoute.session import validate
    rule=validate(read(cfg));assert (rule['version'],rule['ascension'],rule['player'],rule['save_load'])==('0.113.0',10,'Ironclad',False)
    for k in ('actor','collector','value'):assert digest(LOG.parent/rule[k]['path'])==rule[k]['sha256']
    for key in ('h2','g3'):
        block=read(ROOT/'docs/combat-a1-eb-panel-1/PANEL.json')['inputs'][key]
        assert digest(LOG.parent/read(H2/'meta.json')['binary']['path'] if key=='h2' else LOG/'combat-optimal-5/run01/build/g3/lab.exe')==block
    assert all(digest(LOG.parent/f)==d for f,d in read(ROOT/'docs/combat-a1-eb-panel-1/PANEL.json')['inputs']['assets']['weights'].items())
    st=dict(branch=BRANCH,git=HEAD,kit=digest(KIT),start=START,end=datetime.fromtimestamp(END).astimezone().isoformat(),ac=guard(),
            untracked=git('status','--short'),official=rule,config=digest(cfg),h2=digest(H2/'meta.json'),checks=results,
            panel=digest(PANEL/'closed.json'),pilotCode=pins(),logged=now())
    info('start',START,st['end'],save('start.json',st))
if __name__=='__main__':state()
