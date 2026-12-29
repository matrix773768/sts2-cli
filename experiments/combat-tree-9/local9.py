"""Trusted data, process and preallocation boundary for TREE-9. Run from sts2-rep."""
import sys,os,hashlib,subprocess,shutil,time,json,traceback,math,csv,io,zipfile,gzip,orjson
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import closing,ExitStack
from statistics import mean,median
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
assert __debug__ and Path.cwd()==ROOT
sys.path.insert(1,str(HERE.parent/'combat-tree-8-night'))
import night8 as old
from night8 import watch,write,read,sha,digest,raw,table,csvbytes,git,now,LOG,H2,SIM,PANEL,BRANCH
OUT=LOG/HERE.name/'run01'
DOC=ROOT/'docs'/HERE.name
HEAD='a15638c046d447866abdb8d203ad01077affba30'
MANIFEST='204bfdae9956c1ef58c75c436dfcccb9b276bd5f6cba6460efe8d85162393a5e'
CELLS=[str(i)+x for i in (1,2) for x in ('Weak','Normal','Elite','Boss')]
def guard(start=False):
    z=watch()
    assert z['free']>(75 if start else 72)*10**9 and z['ac']==1 and z['ram']>=4*10**9,z
    assert not (OUT/'hold').exists() and not (OUT/'closed.json').exists()
    return z
def save(k,o):
    guard()
    p=OUT/k
    assert OUT in p.parents and p.resolve()==p
    write(p,o)
    return digest(p)
def get(k):return read(OUT/k)
def pins():return {f.name:digest(f) for f in sorted(HERE.iterdir()) if f.is_file()}
def verify():
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')==BRANCH
    assert digest(PANEL/'closed.json')=='2e3713b9e88d284a491deff75b368dc6526b3f9ec22d4b0397f5be3808b3dc2b'
    assert read(ROOT/'docs/combat-a1-eb-panel-1/PANEL.json')['manifest']==MANIFEST
def info(*args):print(now(),*args,flush=True)
def plan():
    import register8 as reg
    assert digest(old.OUT/'registry.json')=='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
    assert digest(old.OUT/'closed.json')==get('start.json')['old']
    oldreg=old.get('registry.json')
    # Recompute prior reservations (including unused identities), never open their test records.
    assert digest(reg.hist.BITS)==read(reg.hist.GATE)['file']['hash']
    bits=reg.hist.BITS.read_bytes()
    p=read(PANEL/'registry.json')
    assert digest(PANEL/'registry.json')==read(PANEL/'closed.json')['private']['registry.json'][1]
    deny,_=reg.ids.audit_deny(p,LOG/'combat-night-20261224/run01/roles.gz')
    for z in p['plan']+[z for v in oldreg['worlds'].values() for z in v]:deny.update(reg.ids.four(z))
    seen=set(); worlds={}; j=0
    for group,count in [('dev',48),('fixed',576),('extension',256),('natural',128)]:
        w=worlds[group]=[]
        while len(w)<count:
            key=sha(f'tree9/one/{j}'.encode());j+=1
            z=reg.ids.remap(3640000000+int(key[:16],16)%12000000); a=reg.ids.four(z)
            if len(a)!=4 or a&deny or a&seen:continue
            if any(v<2**21 or reg.hist.occupied(bits,v) for v in (z['seed'],z['low32'])):continue
            seen|=a;w.append(z)
    return dict(worlds=worlds,tested=j,used=len(seen)//4,deny=len(deny),panel=MANIFEST,
      protocol='Dev unrestricted including old TREE8 dev. Fixed P2 prefix only, include losses in original within-donor occurrence then donor order, first 256 per non-EB cell. If short add extension in blocks of 64 in order, only for cells that are short. A1 Elite/Boss PANEL1 all q64. No evaluation input before controller freeze. Natural first 32 independent paired P2 starts. Each revised freeze repeats all slots. Interleave P,U,E58, supported old E58 on A1 ordinary. First 12 per cell for shallow arms.')
def init():
    guard(True);verify()
    assert not git('diff','--cached','--name-only')
    kit=Path('C:/Users/31830/Downloads/COMBAT-TREE-9.zip')
    with zipfile.ZipFile(kit) as z:
        for line in z.read('COMBAT-TREE-9/SHA256SUMS').decode().splitlines():
            h,k=line.split();v=z.read('COMBAT-TREE-9/'+k)
            assert Path(k).name==k and sha(v)==h
            if not (OUT/'kit'/k).exists():save('kit/'+k,v)
            assert digest(OUT/'kit'/k)==h
    subprocess.run([sys.executable,'-B',OUT/'kit/check_coverage.py','--self-test'],check=True)
    cfg=ROOT/'configs/rep-outer-official.json'
    sys.path.insert(1,str(ROOT/'engine'))
    from OuterRoute.session import validate
    rule=validate(read(cfg));assert rule==old.get('start.json')['official']
    for k in ('actor','collector','value'):assert digest(LOG.parent/rule[k]['path'])==rule[k]['sha256']
    from make8 import network
    args=old.get('native/dune1/build.json')['args']
    rust=subprocess.check_output([Path(args[0]).with_name('rustc.exe'),'-Vv'],text=True)
    if not (OUT/'start.json').exists():
        info('start',save('start.json',dict(head=HEAD,branch=BRANCH,initial=git('status','--short'),kit=digest(kit),start=now(),watch=guard(),
         estimateGB=dict(build=3,records=7,review=3),config=digest(cfg),official=rule,h2=digest(H2/'meta.json'),model=digest(network()),old=digest(old.OUT/'closed.json'),args=args,rust=rust,python=sys.version)))
    r=plan()
    if not (OUT/'registry.json').exists():save('registry.json',r)
    assert r==get('registry.json')
    h=digest(OUT/'registry.json')
    if not (OUT.parent/'reserved.json').exists():write(OUT.parent/'reserved.json',dict(sha=h,worlds=r['worlds'],plan=r['protocol']))
    info('plan',h,r['used'],r['tested'],guard())
if __name__=='__main__':init()
