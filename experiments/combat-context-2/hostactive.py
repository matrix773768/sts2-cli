from activeenv import *
import nativecx as nc
from nativecx import CFG,pn,api,hp,req,closing,ExitStack,conf,lanes
pn.old.OUT=api.pv.ac.OUT=api.pv.h.OUT=hp.live.OUT=OUT
api.p.guard=guard
from collections import defaultdict
from functools import lru_cache
def ids(g):
    if g=='h':assert (OUT/'freeze.json').exists()
    return get('roles.json')['groups'][g]
def panel(g):
    ok=ids(g)
    keys=defaultdict(list)
    for k in sorted(manifest()):
        if k.startswith('run01/grid/'+g+'48/')and k.endswith('.gz'):
            z=Path(k).stem;name=z.split('-')[0]
            if name in ok:keys[name].append(z)
    return [dict(ok[k],keys=sorted(v))for k,v in keys.items()]
def points(group):
    assert group=='t'
    cells=['2Elite','1Elite','2Boss','1Boss','2Normal','2Weak','1Weak','1Normal']
    roots=[]
    for c,n in zip(cells,[2,2,2,2,2,2,1,1]):
        cases=sorted([r for r in panel('t')if r['cell']==c],key=lambda r:(len(r['keys'])==1,sha(raw([2403,r['id']]))))
        for i,r in enumerate(cases[:n]):roots.append(r['keys'][i%len(r['keys'])])
    assert len(roots)>=8
    info('pilot',roots,save('pilot.json',dict(keys=roots,at=now(),cell=cells)))
def position(g,key):
    e=ids(g)[key.split('-')[0]]
    base=historical('base/'+e['id']+'.gz')
    assert base['status']=='complete'and base['result']['arm']=='H'
    ix=int(key.rsplit('-',1)[-1])
    root=next(v for v in base['roots']if v['idx']==ix)
    return dict(e,key=key,idx=ix,at=root['at'],turn=root['turn'])
def message(r):
    a=req(r)
    if r['at']:
        a['prefix']+=historical('base/'+r['id']+'.gz')['result']['tape'][:r['at']]
    return a
def group_points(g):
    if g=='t':return [position(g,k)for k in get('pilot.json')['keys']]
    from lockactive import locked
    locked()
    return [position(g,k)for r in get('plan.json')['roots']for k in r['keys']]
def options(method,detail=False,cut=48,budget=None):
    fixed=0
    mode,_,suffix=method.partition(':')
    if mode=='fork':fixed=int(suffix)+1;mode='joint'
    times=4 if mode.endswith('4')else 1
    if times==4:mode=mode[:-1]
    x=CFG['rank0'if mode=='rank'else'same']
    cfg=dict(x['settings'])
    if mode=='rank'and suffix:cfg['SS1_N']=int(suffix)
    if mode=='width':cfg['SS1_K']=4
    m={'same':0,'ref':0,'restore':1,'stop':2,'mass':3,'fit':4,'state':5,'action':6,'joint':7,
       'shuffle':8,'mask':9,'open':10,'rank':0,'width':0,'more':0}[mode]
    return conf(x['flags'],**cfg,CTX2_MODE=m,CTX2_CUT=cut,CTX2_NUMBER=times,
                CTX2_DETAIL=int(detail),CTX2_FIX=fixed,CTX2_WEIGHTS=WEIGHTS)
@lru_cache(None)
def exe(tag):
    folder=(ss.OUT if tag in ('release1','judge1')else OUT)/'bin'/tag
    path=folder/'tree9.exe'
    assert digest(path)==read(folder/'pin.json')['exe']
    return path
class Wide:
    def __init__(self,tag):
        self.path=exe(tag)
        self.large=None
    wide=pn.old.Client.wide
    def close(self):
        if self.large:
            self.large.stdin.close()
            assert self.large.wait()==0
def runq(host,q,r,**kw):
    begin=time.perf_counter_ns()
    x=host.wide(q,once=True,step_d=r['idx'],**kw)
    elapsed=time.perf_counter_ns()-begin
    assert 's'in x,(r['key'],str(x)[:320])
    return dict(s=x['s'],wall=elapsed,ns=x['ns'],action=x['a'])
def pre(s):
    if isinstance(s.get('ss'),dict)and 'anchor'in s['ss']:return s['ss']['before']
    return s['risk'][0][0]if s['risk']else s['j']
def tokens(s):
    return [tuple(a[0])for a in s['menu']]
def orders(s):
    return (s['ss']or {}).get('orders',[])
def order(s):
    return next(iter(orders(s)),None)
def project(s):
    return {k:s[k]for k in ('j','menu','columns','risk','steps','fuel','nodes','commits','depth','swaps','atoms','exact','approx')}
def compare(result):
    base=result['same']['s']
    for m,x in result.items():
        s=x['s']
        assert tokens(s)==tokens(base)
        if m in ('ref','restore'):assert project(s)==project(base),[k for k in project(s)if s[k]!=base[k]]
        if m not in ('ref','more','rank','width')and order(s)and 'restore'in result:
            assert all(order(s)[k]==order(result['restore']['s'])[k]for k in ('snap','before','size'))
        for x in orders(s):
            if x.get('paid')and not x['paid'][0]:assert x['before']==x['after']
def trial(tag,group,label,methods,cut,lane,total):
    rows=group_points(group)
    if label=='smoke':rows=rows[:2]
    methods=methods.split(',')
    with ExitStack()as stack:
        hosts={m:stack.enter_context(closing(Wide('release1' if m=='ref'else tag)))for m in methods}
        for i,r in enumerate(rows):
            if i%int(total)!=int(lane):continue
            key=r['key'];dest=f'{label}/{key}.gz'
            if (OUT/dest).exists():continue
            guard()
            q=message(r);names=methods.copy();random.Random(50102+i).shuffle(names);runs={}
            for m in names:
                with options(m,True,int(cut)):
                    runs[m]=runq(hosts[m],q,r)
            compare(runs)
            save(dest,orjson.dumps(dict(r=r,tag=tag,order=names,cut=cut,runs=runs)))
            info(key,[(m,pre(t['s']),t['s']['j'],(order(t['s'])or {}).get('order'),round(t['wall']/1.e6))for m,t in runs.items()])
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='points':points(*args)
    elif cmd=='trial':lanes(2,'child',*args)
    elif cmd=='child':trial(*args)
