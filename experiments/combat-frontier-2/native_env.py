"""New outputs and launchers. Permitted TREE8 development donors only."""
from lab import *
import types,orjson,inspect
from contextlib import closing,ExitStack
os.chdir(R)
sys.path[:]=[p for p in sys.path if Path(p).resolve()!=E]
sys.path.insert(0,str(E.parent/'combat-resource-2'))
import budgetenv as be
import budgetport as port
import build10 as build
import host10 as live
sys.path.insert(0,str(E))
LOG=be.LOG
OUT=LOG/E.name/'run01'
BASE=OUT/'build'
SOURCE=BASE/'src'
ASSET=LOG/'combat-resource-2/run01/roles.json'
def guard(start=False):
    ready(start)
    x=be.watch()
    assert x['ac']==1 and x['ram']>=4e9 and not any((OUT/k).exists()for k in ('hold','closed.json')),x
    return x
def save_native(k,obj):
    guard()
    p=OUT/k
    assert OUT in p.resolve().parents and not p.exists(),p
    be.write(p,obj)
    return digest(p)
def get(k):return be.read(OUT/k)
def verify():
    guard(True)
    assert digest(be.ten.OUT/'freeze.json')=='56055f7644a8a32886d0d5b9e8bbd4e02275de570f98e051787f29df85cb1dfd'
    f=be.ten.get('freeze.json')
    assert f['binds']['exe']==live.binary('confirm1') and f['binds']['assets']==live.math8.inputs()
    assert all(digest(be.ten.HOME/k)==v for k,v in f['binds']['files'].items())
    assert digest(ASSET)==be.get('freeze.json')['files']['roles.json']=='3d21542d694f796bd852c6ac5e4adb55fd6506c85678d4fe458e20f1f9859e2a'
    return f['cfg']
def roster(group):
    g=be.get('roles.json')['groups'][group]
    return [g[k]for k in sorted(g,key=lambda x:hashlib.sha256(('frontier2-native:'+x).encode()).hexdigest())if g[k]['cell'] in ('1Elite','1Boss','2Elite','2Boss','2Normal')]
def select(n=8):
    z=roster('dev')
    groups=collections.defaultdict(list)
    for r in z:groups[r['cell']].append(r)
    v=[groups[c].pop()for c in ['1Elite','1Boss','2Elite','2Boss','2Normal','1Elite','1Boss','2Boss']]
    return (v+[r for r in z if r not in v])[:n]
def setup():
    port.OUT=port.api.pv.ac.OUT=port.api.pv.h.OUT=port.hp.live.OUT=port.pn.old.OUT=port.live.OUT=OUT
    port.api.p.guard=port.guard=guard
    port.pn.old.time=port.pn.Stems()
    port.instrument()
def intake():
    cfg=verify()
    assert be.roster()==be.get('roles.json')
    groups={k:roster(k) for k in ('dev','test')}
    for f in ('donor','prefix','i'):assert not set(x[f]for x in groups['dev'])&set(x[f]for x in groups['test'])
    print(guard(),{k:(len(v),len(set(x['i']for x in v)))for k,v in groups.items()})
    save_native('intake.json',dict(base=HEAD,start=now(),groups=groups,roles=digest(ASSET),reference=cfg,dev=select()))
    print([x['id']for x in select()])
def run_control(n,arm):
    verify()
    setup()
    assert arm in ('P','T')
    with closing(port.api.pv.Verify() if arm=='P' else live.Host('confirm1'))as host:
        for r in select(n):
            key='dev/anchor/'+arm+'-'+r['id']+'.gz'
            if (OUT/key).exists():continue
            guard()
            root=port.base(r,host.probe)
            t=host.original(root) if arm=='P' else host.play(root,be.ten.get('freeze.json')['cfg'])
            print(r['id'],r['cell'],arm,t['settled'],round(t['whole']/1e6,2),t.get('backend'),flush=True)
            assert arm=='P' or t['backend']=='native'
            board=root['frame']['board']
            save_native(key,dict(id=r['id'],result=t,entry=board['hp'],enc=root['frame']['enc'],cards=[x['kind']for x in root['frame']['deck']],powers=board['powers']))
if __name__=='__main__':
    if sys.argv[1]=='start':intake()
    else:run_control(int(sys.argv[1]),sys.argv[2])
