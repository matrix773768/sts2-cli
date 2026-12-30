"""A world, all rooms and every counterfactual stay in one partition."""
from envss import *
import driver2 as old
from driver2 import hp,api,register8,closing,ExitStack,setting,req
import collections,random,json,os
api.pv.ac.OUT=api.pv.h.OUT=hp.live.OUT=OUT
api.p.guard=guard
class Stems:
    def time_ns(self):return str(time.time_ns())+'-'+str(os.getpid())
    def __getattr__(self,k):return getattr(time,k)
hp.live.time=Stems()
# Windows returns identical timestamp values to simultaneous verifier boots.
# Separate the output trees at creation. The imported source stays unchanged.
api.pv.ac.time=Stems()
def check():
    verify()
    assert digest(hp.ft.G1)==BIND['weights']and digest(hp.live.b9.network())==BIND['model']
    assert '77 passed; 0 failed'in (parent.OUT/'hive3/tests.txt').read_text()
class Client(old.Client):
    def __init__(self,tag='b7'):
        super().__init__('b7')
        self.tag=tag
        if tag!='b7':
            d=E2 if tag=='e2' else OUT/'bin'/tag
            self.path=d/'tree9.exe'
            assert digest(self.path)==read(d/'pin.json')['exe']
def conf(flags=0,**kw):
    return setting(D2=flags,D2_FUEL=100,D2_K=4,D2_TRACE=0,D2_PRICE=0,D2_OUT='',**kw)
def schedule():
    check()
    book=nine.old.get('registry.json')
    assert book['use'].startswith('dev unrestricted research')
    v=book['worlds'];dev=v['dev']
    co=api.cohort('dev',192)
    aliases=set()
    cases=['c1Boss-10','c1Boss-9','c1Elite-5']
    prior={r['i']:r for role in old.get('sample.json')['roles'].values() for r in role}
    assert len(prior)==96
    hist={x['id']:x for x in prior.values()if x['id']in cases}
    assert len(hist)==3
    explore={x['i']for x in hist.values()}
    pool=sorted(set(prior)-explore,key=lambda i:sha(raw(['sharing1',i])))
    explore.update(pool[:61])
    roles={};keymap={}
    for i,w in enumerate(dev):
        names=register8.ids.four(w)
        assert len(names)==4 and not aliases&names
        aliases.update(names)
        group='explore'if i in explore else 'tune'if i in prior else 'held'
        f=nine.old.OUT/f'p2/dev/{i:04}.gz'
        a=read(f)
        assert a['master']==w['master'] and a['verified']in ('FULL','FULL-prefix')
        ident=sha(raw(w))[:16];prefix=digest(f)
        chosen=[]
        for kind in ['Boss','Elite','Normal','Weak']:
            available=[(c,next(j for u,j in co[c]if u==i))for c in CELLS
                    if c.endswith(kind) and any(u==i for u,j in co[c])]
            if not available:continue
            if kind!='Boss':available=[available[int(sha(raw([i,kind,189]))[:8],16)%len(available)]]
            for c,j in available:
                k=f'w{i:03}{c}'
                r=dict(cell=c,i=i,j=j,donor=ident,prefix=prefix,id=k,group=group)
                keymap[k]=r;chosen.append(k)
        roles.setdefault(group,[]).extend(chosen)
    for k in v:
        if k!='dev':assert not any(register8.ids.four(w)&aliases for w in v[k])
    for g,n in [('explore',64),('tune',32),('held',96)]:
        roles[g].sort(key=lambda k:sha(raw([3398,k])))
        assert n==len({keymap[k]['donor']for k in roles[g]})
        info(g,n,len(roles[g]),Counter(keymap[k]['cell']for k in roles[g]))
    info('sample',save('sample.json',dict(roles=roles,cases=hist,keys=keymap,at=now(),registry=REG,
             old=digest(D2/'sample.json'),aliases=len(aliases),selection='DEV worlds disjoint by 4 aliases. DRAW2 for exploration incl cases and tune only. Both Boss rooms where available. One earliest fight by class Elite, Normal and Weak in a hash-picked observed act. No outcome filters.')))
def panel(group):
    s=get('sample.json')
    if group=='held':assert (OUT/'freeze.json').is_file()
    if group=='cases':return list(s['cases'].values())
    return [s['keys'][k]for k in s['roles'][group]]
def replicate():
    check()
    a=panel('cases')
    for name,tag,bits,ratio in [('b','b7',0,100),('test','e2',6415,140)]:
        with conf(bits),closing(Client(tag))as lab:
            for r in a:
                path=f"history/{r['id']}-{name}.gz"
                if (OUT/path).exists():continue
                x=lab.fight(req(r),True,fuel=580*ratio)
                expect=old.get('series/'+r['id']+'.gz')['runs'][name]
                if x['status']!='complete':raise RuntimeError(str(x)[-900:])
                u=x['result'];b=expect['result']
                assert all(u[k]==b[k]for k in ('tape','won','paid','settled','drinks'))
                for m,n in zip(u['rows'],b['rows'],strict=True):
                    assert m['a']==n['a']
                    if m['s']:assert all(m['s'][k]==n['s'][k]for k in ('menu','j','risk','nodes','columns','fuel'))
                save(path,orjson.dumps(x))
                info(r['id'],name,u['settled'],sum(bool(t['s'])for t in u['rows']),round(x['ns']/1e9,2))
def lanes(n,*args):
    assert 1<=n<=3
    procs=[subprocess.Popen([sys.executable,'-B','-u','-X','utf8',str(Path(sys.argv[0]).resolve()),*args,str(i),str(n)])for i in range(n)]
    assert [p.wait()for p in procs]==[0]*n
def base(group,limit,lane,total):
    check()
    entries=panel(group)
    if int(limit):entries=entries[:int(limit)]
    counts=Counter()
    with conf(),closing(Client())as lab:
        for i,r in enumerate(entries):
            if i%int(total)!=int(lane):continue
            k='base/'+r['id']+'.gz'
            if (OUT/k).exists():continue
            guard()
            x=lab.fight(req(r),True)
            if x['status']!='complete':info('gap',r['id'],str(x.get('trace',x.get('failed')))[-340:])
            save(k,orjson.dumps(x))
            counts[x.get('result',{}).get('arm','gap')]+=1
            if sum(counts.values())in(1,4) or sum(counts.values())%10==0:
                info(lane,r['id'],counts,round(x['ns']/1e9,2))
    info('done',lane,counts)
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='plan':schedule()
    elif cmd=='history':replicate()
    elif cmd=='base':lanes(int(args[2]),'part',*args[:2])
    elif cmd=='part':base(*args)
    else:raise ValueError(cmd)
