"""Only TREE-8 unrestricted two-act development worlds. No historical policy outcomes."""
from labd import *
import hivepanel12 as hp
from hivepanel12 import api
from contextlib import contextmanager,ExitStack,closing
import register8,json
api.pv.ac.OUT=api.pv.h.OUT=hp.live.OUT=OUT
api.p.guard=guard
def verify_sources():
    verify()
    assert digest(hp.ft.G1)==BIND['weights']and digest(hp.live.b9.network())==BIND['model']
    assert '77 passed; 0 failed'in (parent.OUT/'hive3/tests.txt').read_text()
def schedule():
    verify_sources()
    book=nine.old.get('registry.json');assert book['use'].startswith('dev unrestricted research')
    v=book['worlds'];dev=v['dev'];roles={}
    assert digest(D1/'sample.json')==read(D1/'freeze.json')['assets']['worlds']
    used=set().union(*(register8.ids.four(dev[x['i']])for t in read(D1/'sample.json')['roles'].values()for x in t))
    assert len(used)==320
    co=api.cohort('dev',192)
    picked=[]
    for c in sorted(CELLS,key=lambda c:len(set(i for i,j in co[c]))):
        z=[]
        for i,j in co[c]:
            w=dev[i];names=register8.ids.four(w)
            if names&used:continue
            assert len(names)==4
            used.update(names)
            f=nine.old.OUT/f'p2/dev/{i:04}.gz'
            a=read(f);assert a['master']==w['master'] and a['verified']in ('FULL','FULL-prefix')
            z.append(dict(cell=c,i=i,j=j,donor=sha(raw(w))[:16],prefix=digest(f)))
            if len(z)==12:break
        assert len(z)==12,(c,len(z))
        picked.append(z)
    for role,subset in [('pilot',range(4)),('confirm',range(4,12))]:
        roles[role]=[dict(x,id=role[0]+x['cell']+'-'+str(k),group=role)for k in subset
            for x in sorted([p[k]for p in picked],key=lambda x:CELLS.index(x['cell']))]
    for name in v:
        if name!='dev':assert not any(register8.ids.four(w)&used for w in v[name])
    info('registered',len(used),save('sample.json',dict(at=now(),roles=roles,registry=REG,aliases=len(used),
       select='reserve rare cells first, take in TREE8 DEV order, exclude DRAW1 across four aliases. Opening, plus first new decision turn >=2 on b7 trajectory if any, no replacement. FULL from opening.')))
def panel(group):
    assert group=='pilot'or (group=='confirm'and (OUT/'freeze.json').exists())
    return get('sample.json')['roles'][group]
def req(r):
    assert digest(nine.old.OUT/f"p2/dev/{r['i']:04}.gz")==r['prefix']
    q,_=hp.oldmath.sample('dev',r['i'],r['j'])
    return q
def exe(tag):
    if tag=='b7':return H/'b7/tree9.exe'
    d=OUT/'bin'/tag
    assert digest(d/'tree9.exe')==read(d/'pin.json')['exe']
    return d/'tree9.exe'
@contextmanager
def setting(**cfg):
    prior={k:os.environ.get(k)for k in cfg}
    try:
        for k,v in cfg.items():os.environ[k]=str(v)
        yield
    finally:
        for k,v in prior.items():
            if v is None:os.environ.pop(k,None)
            else:os.environ[k]=v
class Client(hp.Unified):
    def __init__(self,tag='b7'):
        super().__init__('b7')
        self.path=exe(tag);self.tag=tag
        self.capture=False
    def decide(self,g,s,index):
        if self.capture:self.seen.append(json.dumps([g.code,g.init,s],separators=(',',':')))
        return super().decide(g,s,index)
    def replay(self,wire,index):
        from types import SimpleNamespace
        a,b,s=json.loads(wire)
        return self.decide(SimpleNamespace(code=a,init=b),s,index)
    def fight(self,q,take=False,**kw):
        self.seen=[];self.capture=take
        start=time.perf_counter_ns()
        z=self.run(q,**kw)
        z['ns']=time.perf_counter_ns()-start;self.capture=False
        if take and z['status']=='complete':
            u=z['result']
            if u['arm']=='M':
                a=u['math'];ids=[];pos=0
                for i,x in enumerate(a['quotes']):
                    ids.append((pos,i,a['turns'][pos]));pos+=len(x['path'])
                assert pos==len(u['tape'])and len(ids)==len(self.seen)
            else:
                ids=[(j,0,x['t'])for j,x in enumerate(u['rows'])if x['s']]
            z['roots']=[]
            for i,(at,_,turn) in enumerate(ids):
                if i==0 or turn>=2:
                    z['roots'].append(dict(at=at,idx=i,turn=turn,wire=self.seen[i]if self.seen else ''))
                    if i>0:break
        return z
def baseline(group):
    verify_sources();rows=[]
    with closing(Client())as host:
        for r in panel(group):
            k='base/'+r['id']+'.gz'
            if (OUT/k).exists():a=get(k)
            else:
                a=host.fight(req(r),True)
                if a['status']!='complete':info('failure',r['id'],a.get('trace',a.get('failed')))
                save(k,orjson.dumps(a))
            u=a.get('result',{})
            rows.append(dict(id=r['id'],cell=r['cell'],donor=r['donor'],arm=u.get('arm','gap'),
                status=a['status'],hp=u.get('settled',''),ns=a['ns'],points=len(a.get('roots',[])),sha=digest(OUT/k)))
            if len(rows)<=2 or len(rows)%8==0:info(len(rows),Counter(x['arm']for x in rows),rows[-1]['ns']/1e6)
    export(group.upper()+'_BASE.csv',rows)
def roots(group):
    for r in panel(group):
        a=get('base/'+r['id']+'.gz')
        if 'result'not in a:continue
        u=a['result']
        for j,p in enumerate(a['roots']):
            q=req(r);q['prefix']+=u['tape'][:p['at']]
            stage='mid' if j else 'open'
            yield dict(r,key=r['id']+'-'+stage,stage=stage,arm=u['arm'],idx=p['idx'],at=p['at']),q,p['wire']
if __name__=='__main__':
    if sys.argv[1]=='plan':schedule()
    else:baseline(sys.argv[1])
