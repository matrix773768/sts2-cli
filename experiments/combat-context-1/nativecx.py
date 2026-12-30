"""Frozen native bindings, deterministic real menus and planning lanes."""
from envcx import *
import panelss as pn
from panelss import hp,api,register8,closing,ExitStack,setting,req,conf,lanes
api.pv.ac.OUT=api.pv.h.OUT=hp.live.OUT=OUT
api.p.guard=guard
CFG=ss.get('freeze.json')['configs']
def query(r):
    q=req(r)
    if r['at']:
        old=historical('base/'+r['id']+'.gz')
        q['prefix']+=old['result']['tape'][:r['at']]
    return q
class Client(pn.old.Client):
    def __init__(self,tag='local'):
        super().__init__('b7')
        self.tag=tag
        if tag!='b7':
            d=(ss.OUT if tag in ['judge1','release1','grid1','grid2']else OUT)/'bin'/tag
            self.path=d/'tree9.exe'
            assert digest(self.path)==read(d/'pin.json')['exe']
def settingcx(method,detail=False):
    a=CFG['rank0'if method=='rank0'else 'same']
    opts=dict(a['settings'])
    if method=='more':opts['SS1_K']=4
    return conf(a['flags'],**opts,CX1_KIND={'mean':1,'fit':2,'V4':3}.get(method,0),
        CX1_DETAIL=int(detail),CX1_NAME='V4',CX1_WEIGHTS=OUT/'model/group.json')
def pos(g,key):
    e=eligible(g)[key.split('-')[0]]
    i=int(key.rsplit('-',1)[-1])
    p=historical('base/'+e['id']+'.gz')
    assert p['status']=='complete'and p['result']['arm']=='H'
    r=next(z for z in p['roots']if z['idx']==i)
    return dict(e,key=key,idx=i,at=r['at'],turn=r['turn'])
def plan():
    ok=get('roles.json')
    records=[]
    for k,e in ok['groups']['h'].items():
        if e['i']in ok['online_exclude']:continue
        if 'run01/grid/h48/'+k+'-0.gz'not in manifest():continue
        keys=[Path(z).stem for z in manifest()if z.startswith('run01/grid/h48/'+k+'-')]
        if len(keys)==2:records.append(dict(e,keys=sorted(keys)))
    cells=['1Weak','1Normal','1Elite','2Elite','2Weak','2Normal','1Boss','2Boss']
    target=[1,2,4,4,2,3,8,8]
    chosen=[];used=set()
    for cell,n in zip(cells,target):
        options=sorted([x for x in records if x['cell']==cell and x['i']not in used],key=lambda e:sha(raw(['cx19',e['id']])))
        for r in options[:n]:
            used.add(r['i']);chosen.append(r)
    if len(chosen)<32:
        for e in sorted(records,key=lambda a:sha(raw(['cx19',a['id']]))):
            if e['i']not in used:used.add(e['i']);chosen.append(e)
            if len(chosen)==32:break
    chosen.sort(key=lambda r:sha(raw(['full',r['id']])))
    t=get('counts/t.gz')['rows']
    tune=[]
    for cell,n in zip(cells,[0,2,2,2,2,2,4,4]):
        opts=sorted([r for r in t if r['cell']==cell],key=lambda e:sha(raw(['ct',e['key']])))
        tune.extend(r['key']for r in opts[:n])
    assert len(chosen)==32 and len(set(x['donor']for x in chosen))==32
    info(len(tune),Counter(r['cell']for r in chosen),save('sample.json',dict(tune=tune,check=chosen,at=now(),
       criteria='DEV only. Two archived H cuts by manifest identity. Exclude ROLLOUT-1 and diagnostic worlds; no labels.')))
def roots(group):
    a=get('sample.json')
    if group=='t':order=a['tune']
    else:
        from fixedcx import locked
        locked()
        order=[key for q in a['check']for key in q['keys']]
    return [pos(group,key)for key in order]
def ask(host,r,**extra):
    q=query(r)
    t=time.perf_counter_ns()
    x=host.wide(q,once=True,step_d=r['idx'],**extra)
    span=time.perf_counter_ns()-t
    assert 's'in x,(r['key'],str(x)[:500])
    return dict(s=x['s'],wall=span,ns=x['ns'],action=x['a'])
def panel(g,label,lane,total):
    verify()
    rows=roots(g)
    methods=['same','fit','V4','more','rank0']
    if label=='tech':methods=['old','same','V4']
    if g=='h':
        methods=get('freeze.json')['methods']
    with ExitStack()as ctx:
        hosts={m:ctx.enter_context(closing(Client('release1'if m=='old'else 'local')))for m in methods}
        for i,r in enumerate(rows):
            if i%int(total)!=int(lane):continue
            key=r['key']
            path=f'live/{label}/{key}.gz'
            if (OUT/path).exists():continue
            guard()
            names=methods.copy();random.Random(int(sha(raw(['clock',key]))[:12],16)).shuffle(names)
            extra={}
            if label=='inverse':names.reverse()
            if label=='hidden':names.reverse();extra=dict(audit_salt=601491)
            out={}
            for m in names:
                with settingcx(m,label in ('tech','hidden')):
                    out[m]=ask(hosts[m],r,**dict(extra,**({'fuel':59160}if (g=='h'or label=='inverse')and m=='more'else {})))
            s=out['same']['s']
            for name,v in out.items():
                z=v['s']
                assert [a[0]for a in s['menu']]==[a[0]for a in z['menu']]
                if name in ('fit','V4'):
                    assert all(z[k]==s[k]for k in ('nodes','commits','fuel','depth','atoms','deferred','laws'))
                    assert z['ss']['before']==(s['risk'][0][0]if s['risk']else s['j'])
                if name=='old':
                    for k in ['menu','j','risk','columns','nodes','commits','fuel']:assert z[k]==s[k]
            save(path,orjson.dumps(dict(r=r,runs=out,order=names)))
            if i%6<3:info(label,key,[(m,z['s']['j'],round(z['wall']/1.e6))for m,z in out.items()])
def regrid(g,label,lane,total):
    allrows=roots(g)
    if g=='t':allrows=allrows[:4]
    with closing(Client('grid'))as host:
        for i,r in enumerate(allrows):
            if i%int(total)!=int(lane):continue
            key=r['key'];path=f'grid/{label}/{key}.gz'
            if (OUT/path).is_file():continue
            x=source(g,key)
            if len(x['data']['arms'])!=2:continue
            with conf(6415,SS1_GRID=96,SS1_REF=14500):
                a=ask(host,r)
            arms=a['s']['arms'];old=x['data']['arms']
            assert [v['path']for v in arms]==[v['path']for v in old]
            assert a['s']['ref']==x['data']['ref']
            for b in arms:
                assert abs(sum(w for l,h,w,z,u in b['rows'])-1.)<1e-8
                assert all(l-1e-9<=z<=h+1e-9 for l,h,w,z,u in b['rows'])
            save(path,orjson.dumps(a))
            info('grid',key,round(a['wall']/1.e6))
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='plan':plan()
    elif cmd in ('panel','grid'):lanes(3,cmd+'lane',*args)
    elif cmd=='panellane':panel(*args)
    elif cmd=='gridlane':regrid(*args)
    else:raise ValueError(cmd)
