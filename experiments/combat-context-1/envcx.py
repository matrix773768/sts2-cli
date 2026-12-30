"""Bind read-only baselines. Historical timers and writers are never dispatched."""
from pathlib import Path
import sys,os
for var in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[var]='1'
CX=Path(__file__).resolve().parent
sys.path.insert(1,str(CX.parent/'combat-rollout-1'))
import envro as ro
from envro import *
from functools import lru_cache
import json,statistics,random,math,zipfile
HOME=CX
DOC=ROOT/'docs'/HOME.name
OUT=LOG/HOME.name/'run01'
HEAD='df802e10b1ede744875c7f0d0120a86fd7830ac9'
KIT='f07434d5bc9df4f415e034da76a0f0ba892e9fcadefd3c941b2b0cbbf6e11bd9'
RSEAL='f4ed05404784658d4eb704701307a3d3c8da0ddae8d8567869c6ea06834f1a4b'
RSPLIT='1640b71eb16bab36ea5a9c070ff1f1843cb31cba7c2f377b3b8e5f1db3bbf2ea'
def bind(f):return types.FunctionType(f.__code__,globals(),f.__name__,f.__defaults__)
for f in [d2.guard,d2.save,d2.get,d2.export,d2.code,d2.rustenv]:
    globals()[f.__name__]=bind(f)
def verify():
    bind(ro.verify)()
    assert digest(ro.OUT/'closed.json')==RSEAL
    assert digest(ro.OUT/'sample.json')==RSPLIT
    assert digest(ss.OUT/'inventory.gz')==ss.get('closed.json')['inventory']['sha256']
    assert not any(k.startswith('CX1_')for k in os.environ)
@lru_cache(None)
def manifest():return ss.get('inventory.gz')['heavy']
def historical(path):
    f=ss.OUT/path
    assert f.resolve()==f and digest(f)==manifest()['run01/'+path]['sha256']
    return read(f)
def eligible(g):
    assert g in ('e','t','h')
    if g=='h':assert (OUT/'freeze.json').is_file()
    return get('roles.json')['groups'][g]
def keys(g):
    ok=eligible(g)
    return sorted(Path(k).stem for k in manifest()if k.startswith(f'run01/grid/{g}48/') and k.endswith('.gz') and Path(k).stem.split('-')[0]in ok)
def source(g,key):
    e=eligible(g)[key.split('-')[0]]
    a=historical(f'grid/{g}48/{key}.gz')
    assert a['key']==key and a['mode']==g+'48' and a['group']==e['group']
    assert e.items()<=a['r'].items()
    return a
def start():
    verify()
    assert not git('diff','--cached','--name-only')
    prev=d2.get('start.json')
    for key,section in [('rules','rules'),('src','source')]:
        for k,h in read(H/'b7/inputs.json')[key].items():assert digest(H/section/k)==h
    for k,h in prev['deps'].items():assert digest(H/k)==h
    assert subprocess.check_output([TOOL/'rustc.exe','-Vv'],text=True)==prev['rustc']
    for d in [E2]+[ss.OUT/'bin'/t for t in ['release1','judge1','grid2']]:
        x=historical('bin/'+d.name+'/pin.json')if d!=E2 else read(d/'pin.json')
        assert digest(d/'tree9.exe')==x['exe']
        for k,h in x['generated'].items():assert digest(d/k)==h
    for home,table in [(parent.HOME,BIND['code']),(d2.HOME,d2.get('freeze.json')['code']),(ss.HOME,ss.get('freeze.json')['code'])]:
        for k,h in table.items():
            if digest(home/k)==h:continue
            assert home==ss.HOME and k in ['buildonline.py','compactss.py']
            archived=ss.get('frozen-source.gz')[k]
            assert sha(archived.encode())==h
            assert (home/k).read_text('utf8')==archived.replace("win;', \n","win;',\n")
    p=Path.home()/'Downloads/COMBAT-CONTEXT-1.zip'
    assert digest(p)==KIT
    with zipfile.ZipFile(p)as z:
        for line in z.read('COMBAT-CONTEXT-1/SHA256SUMS').decode().splitlines():
            h,k=line.split()
            buf=z.read('COMBAT-CONTEXT-1/'+k)
            assert sha(buf)==h
            if not (OUT/'kit'/k).exists():save('kit/'+k,buf)
    d=OUT/'kit/checks'
    fixtures={}
    for f,args in [('check_context',[]),('inspect_e48',['--self-test']),('check_history',[ss.DOC])]:
        x=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8',d/(f+'.py'),*args]))
        if f.startswith('check_'):assert x==read(d/(f[6:]+'_expected.json'))
        else:assert x['duplicate_grouped']and x['wrong_group_refused']
        fixtures[f]=x
    import panelss as panel
    assert digest(panel.hp.ft.G1)==BIND['weights']and digest(panel.hp.live.b9.network())==BIND['model']
    assert digest(H/'b7/pin.json')==BIND['build']
    book=nine.old.get('registry.json')
    assert book['use'].startswith('dev unrestricted research')
    alias=panel.register8.ids.four
    reg=book['worlds']
    allnames=set().union(*(alias(w)for w in reg['dev']))
    assert len(allnames)==768
    assert not any(alias(w)&allnames for k,v in reg.items()if k!='dev' for w in v)
    rs=ro.get('sample.json')['split']
    deny={r['i']for r in rs['retest']}
    reserved=deny|{r['i']for t in rs.values()for r in t}|{59,75}
    assert len(deny)==40
    sample=historical('sample.json')
    assert sample['registry']==REG
    groups={};prefixes={};seen=set()
    for group,name in [('e','explore'),('t','tune'),('h','held')]:
        take={};worlds=set()
        for k in sample['roles'][name]:
            r=sample['keys'][k];i=r['i']
            assert r['id']==k and r['group']==name and r['donor']==sha(raw(reg['dev'][i]))[:16]
            if i in deny:continue
            assert prefixes.setdefault(r['prefix'],i)==i
            take[k]=r;worlds.add(i)
        assert not seen&worlds
        seen.update(worlds)
        groups[group]=take
        info(group,len(take),len(worlds),'clear of prior cases & RO',len(worlds-reserved))
    assert len(seen)==152
    a=dict(groups=groups,excluded=sorted(deny),online_exclude=sorted(reserved),checked=len(allnames),
         history=HISTORY['sample.json'],registry=REG,rollout=RSPLIT,usage=book['use'])
    write(OUT/'roles.json',a)
    info('start',now(),guard(True),save('start.json',dict(at=now(),kit=KIT,head=HEAD,initial=git('status','--short'),
       history=HISTORY,b7=PIN,e2=PIN2,draw2=CLOSED2,registry=REG,model=BIND['model'],g1=BIND['weights'],
       roles=digest(OUT/'roles.json'),rollout=RSEAL,fixtures=fixtures,metadata=prev['deps'],rustc=prev['rustc'],
       source=code(),resources=guard(True),scope='DEV isolated correction only, NoSL. No protected or promoted data.')))
if __name__=='__main__':start()
