"""Original Plan and replacement strictly at simulated public C leaves."""
from base13 import *
import deal13 as dl
from learn13 import load,torch,Frame
import numpy as np
from time import perf_counter as now
OLD=H.parents[1]/'combat-frontier-11/first'
PRE=ROOT/'combat-frontier-11/fixed'
TEST=ROOT/'combat-frontier-12/panels/pilot.gz'
ARMS=['Plan','H0','H16']
def mount():
    p=read(D/'plan.json');assert sig(p['contract'])==p['plan']==PLAN
    for n in ('input.json','f5.exe','pin.json'):
        path=H/'build/f8'/n;old=OLD/'build/f8'/n
        put(path,old.read_bytes())
        assert digest(path)==digest(old)
    assert digest(H/'build/f8/f5.exe')==p['contract']['driver']
    for group in ['model','code']:
        for k,v in p['contract'][group].items():assert digest(ROOT/k)==v,k
def boot():
    global src,a,contract,fields
    from library2 import FIELDS
    fields=FIELDS
    contract=read(D/'plan.json')['contract']
    os.chdir(R);sys.path.insert(0,str(E.with_name('combat-frontier-11')))
    import source11 as src,adapt11 as a
    for mod in (src.h,src.h.old,src.h.host5,src.h.host6,src.n,src.j,src.play7,src.matches7,src.h.clk):
        mod.H=mod.HOST=H;mod.W=W
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    a.engines.clear()
    return src,a
def connect():
    class Clock:
        def time_ns(self):return f'{time.time_ns()}-{os.getpid()}'
        def __getattr__(self,k):return getattr(time,k)
    mod=src.h.host5;before=mod.time;mod.time=Clock()
    try:host=a.connect()
    finally:mod.time=before
    assert a.replace_base[0] is None
    return host
def identity(host):
    info=host.identity()
    assert not info['denied'] and info['binary']['sha256']==contract['driver']
    return info
class Quotes:
    def __init__(self,name,model):
        self.name=name;self.m=model;self.k=int(name[1:]);self.reset()
    def reset(self):
        self.cache={};self.log=[];self.counts=Counter()
    @torch.inference_mode()
    def prices(self,bs,deck,depth):
        t=now()
        assert depth>0 and all(set(b)==fields and b['phase']=='PlayerTurnStart' and not b['terminal']for b in bs)
        keys=[dl.key(b) for b in bs]
        pending={k:b for k,b in zip(keys,bs) if k not in self.cache}
        t1=now();t2=t3=t4=t1;support=0;ids=None
        if pending:
            q=Frame(list(pending.values()),True)
            assert q.keys==list(pending)
            t2=now();x=q.args(list(range(q.size)),self.k,domain=13007);t3=now()
            z,y=self.m(x,marginal=self.name.startswith('M'))
            t4=now()
            support=int(x['valid'].sum())
            if self.k==0:assert x['hands']is None and torch.equal(z,y)
            else:
                assert torch.equal(y[~x['valid']],z[~x['valid']])
                ids=sha(x['hands'].numpy().tobytes())
            for (k,b),loss in zip(pending.items(),y.tolist(),strict=True):
                assert math.isfinite(loss)
                self.cache[k]=b['hp']-loss
            self.counts.update('law/'+r for r in q.reasons)
        ans=[self.cache[k]for k in keys]
        self.log.append([depth,keys,ans,ids,len(pending),support])
        self.counts.update(rows=len(bs),fresh=len(pending),batches=1,hits=len(bs)-len(pending),
            active=support if self.k else 0,hands=support*self.k,lookup=t1-t,prepare=t2-t1,
            sample=t3-t2,forward=t4-t3,total=now()-t)
        return ans
def load_net(names):
    h=load('H',1313)
    for name in names:
        if name.startswith(('H','M')):a.engines[name]=Quotes(name,h if name[0]=='H'else load('M',1313))
def one(host,b,name,off=None):
    import adaptive7
    ev=[];original=adaptive7.Exchange.end
    def watch(self,*args,**kw):
        out=original(self,*args,**kw);ev.append([self.q['step'],out['done']]);return out
    adaptive7.Exchange.end=watch
    ts=now()
    try:x=a.run(host,b,name,off,True)
    finally:adaptive7.Exchange.end=original
    dt=now()-ts
    assert not host.fence.denied and a.replace_base[0] is None
    w=x['world'];s,=w['settled']
    assert all(s[k]==b[k]for k in ('entry','enc','floor','room','boss'))
    assert all(host.opts[k]==v for k,v in contract['cfg'].items())
    q=a.engines.get(name)
    if q:
        expected=sum(v for k,v in x['f11'].items()if k.startswith('C') and k!='C0')
        seen=0;it=iter(q.log)
        for _,res in ev:
            for stage in res['steps']:
                if not stage['cCount']:continue
                links=stage['source']
                dep,keys,prices,*_=next(it)
                assert stage['job']['depth']==dep>0 and all(tag=='new' for tag,j in links)
                assert {j for tag,j in links}==set(range(len(prices)))
                issued=[r['score']for col in stage['evidence']for r in col if not r.get('error') and r['hp']is None]
                assert len(links)==stage['cCount'] and issued==[prices[j]for tag,j in links]
                seen+=len(links)
        assert expected==seen and next(it,None)is None
        q.counts.update(visits=seen,prior_dedup=seen-q.counts['rows'])
    return dict(result=x,b=b,mode=name,cfg=host.opts,offline=off,dt=dt,outbound=ev,
        prices=q.log if q else [],times=dict(q.counts) if q else {})
def fingerprint(z):
    w=z['result']['world'];s,=w['settled']
    def decision(l):
        u=l['f6'];v=u.get('result7',{})
        return [l['step'],l['actor'],l['pending_root'],u['commit'],u.get('pick'),u.get('offer',{}).get('words'),
            v.get('values'),v.get('focus'),[[s['job'],s['values']]for s in v.get('steps',[])],l.get('scores')]
    return dict(root=sig(w['audit_root_public']),picks=[sig(decision(l))for l in w['search_log']],
        tape=w['tape'],settled=sig(s),cs=sig(s['cs']),hp=s['hp'],potions=s['potions'],prices=sig(z['prices']))
def exercise(order='0'):
    mount();boot();load_net(ARMS)
    sample=[(r,b)for r,b in read(TEST)if r['cell']in CELLS]
    assert len(sample)==8 and all(r['split']=='dev' for r,b in sample)
    rev=int(order);start=now();items={};direc=1-2*rev
    if rev:first=read(W/'exercise0.gz')['items']
    with closing(connect()) as host:
        init=now()-start
        for j,(r,b)in enumerate(sample[::direc]):
            rec={}
            for name in ['Plan','Adapter','H0','H16'][::direc]:
                z=one(host,b,name);p=fingerprint(z)
                data=dict(base=p,dt=z['dt'],times=z['times'],size=len(gzip.compress(raw(z),2)))
                if not rev:
                    other=one(host,b,name,dict(resalt_at=0,resalt_key=13773000000000000+j))
                    alt=fingerprint(other)
                    assert p['root']==alt['root'] and p['picks'][0]==alt['picks'][0]
                    if z['prices'] and z['result']['trace11'][0]['step']==0:
                        st=z['result']['world']['search_log'][0]['f6']['result7']['steps']
                        n=sum(q['cCount']>0 for q in st)
                        assert z['prices'][:n]==other['prices'][:n]
                        data['hidden_batches']=n
                    data.update(alt=alt)
                rec[name]=data
            assert rec['Plan']['base']==rec['Adapter']['base']
            items[r['id']]=rec
            print(r['id'],[(k,round(v['dt'],3),v['times'].get('rows',0),v['size'])for k,v in rec.items()],flush=True)
        info=identity(host)
    if rev:
        assert all(v['base']==first[k][m]['base']for k,u in items.items()for m,v in u.items())
    save(W/f'exercise{order}.gz',dict(items=items,info=info,init=init,seconds=now()-start,code=digest(E/'arena13.py')))
