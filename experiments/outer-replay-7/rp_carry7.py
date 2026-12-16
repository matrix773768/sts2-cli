"""Known RP4 case controls. The full-HP intervention runs only after an actual Queen victory."""
from rp_query7 import *
from rp_chain import execute,point,stream
from rp_batch5 import origin
from rp_marks import label
from rp_rearm7 import VERSION7 as CARRY
from rp_register7 import fast
from functools import lru_cache

HOME=JOB/'inherit'
IDS=[92,146,369,257,375]
LOCK=HOME/'plan.json.gz'
TEST='TEST_SUBJECT_BOSS'
TAG='rp7/queen-first'
CHAIN=None

def fixed():
    old=SIXTH/'design/retention.json.gz'
    rows=fast(old)['case']
    assert [v['source']['index'] for v in rows]==IDS
    controls=[]
    for row in rows:
        t=row['source']
        d=origin(t)
        seed=t['seed']
        assert seed==2042055839 and d['identity']==FIX and seed in read(PLAN)['old']['engineering']
        w=d['world']
        r=point(w)
        assert sig([seed,FIX,w['tape'][:r['step']],r['rp_rng'],r['ov_pre'],r['menu']])==row['before']
        u=source(seed,'diagnostic',t['ref'],w,r,origin='H',lineage=t['index'])
        assert not qualify(u)
        h=u['start']['max']
        assert h>=30
        values=sorted({30,*[max(1,(h*i+2)//4) for i in range(1,5)]})
        controls.append(dict(source=t,problem=u,hp=values,entry=row['before']))
    return put5(LOCK,dict(at=now().isoformat(),old=pin(old),controls=controls,
        rule='floor(cap * fraction + 0.5), unique levels plus 30 HP; no active potions; common keys',
        first=8,extend=16,chains=32,tag=TAG,full_after_queen='same inputs until next Move, no reseeding'))

class CarryLab(Lab2):
    restore=False
    def __init__(self,*args):
        super().__init__(*args)
        from act2_play import BoundaryReplay
        # Use the paired collector for the second replay as it also understands the HP intervention.
        self.audit_extra.close()
        self.audit_extra=BoundaryReplay(self.binary,True)
        self.audit_extra.check=self.bound(self.audit_extra.check)
        original=self.boundary_proof.check
        def boundary(jobs):
            rows=original(jobs)
            for row in rows:
                # The RP5 diagnostic trace is disabled here. All other fields must match verbatim.
                for name in ('rp5_map','rp5_opens','rp5_trace'):
                    assert row.pop(name)==[]
            return rows
        self.boundary_proof.check=boundary


    def changed(self,req):
        assert len(req['rp2_draw'])==2
        if not self.restore:
            return req
        return dict(req,rp2_draw=req['rp2_draw']+['post-queen-full-7'])
    def bound(self,original):
        def wrapped(jobs):
            return original([self.changed(q) for q in jobs])
        return super().bound(wrapped)
    def begin_exchange(self,*args,**kw):
        stream=super().begin_exchange(*args,**kw)
        q,score,extra,clock=next(stream)

        response=yield self.changed(q),score,extra,clock
        try:
            stream.send(response)
        except StopIteration as done:
            return done.value
        raise AssertionError('multiple exchange')

def chainlab():
    global CHAIN
    if CHAIN is None:
        CHAIN=CarryLab(JOB/'workers'/f'carry-{os.getpid()}-{time.time_ns()}',FIX,True,CARRY)
        Finalize(None,CHAIN.close,exitpriority=5)
    return CHAIN

def validate_chain(v):
    assert (int(v['key']),v['actor'])==stream(v['tag'],v['seed'],v['index'])
    d=fast(open_pin(v['ref']))
    assert d['verified'] and not d['result']['invalid'] and d['identity']==FIX
    accounted(d['search'],d)
    marks=label(d)
    assert sig(marks)==sig([x['mark'] for x in v['bouts']])
    assert d['policy_seed']==v['actor'] and d['draw'][2]==int(v['key']) and sig(d['world']['tape'])==v['trace']
    assert marks[0]['enemy']=='QUEEN_BOSS' and len(marks)==1+int(marks[0]['won'])
    if len(marks)>1:
        assert marks[1]['enemy']==TEST
    return d

def chain(c,k):
    lab=chainlab()
    t=c['source']
    d=origin(t)
    n=t['index']
    folder=HOME/'chains'/str(n)/str(k)
    def one(restore):
        lab.restore=restore
        name='filled' if restore else 'natural'
        path=folder/(name+'.json.gz')
        if not path.exists():
            gate(600000000)
            item=execute(lab,t['ref'],FIX,TAG,k,folder/(name+str(time.time_ns())),data=d)
            item['restore']=restore
            put5(path,item)
        x=fast(path)
        assert x['origin']==t['ref'] and x['restore']==restore
        return x,validate_chain(x)
    natural,a=one(False)
    if natural['bouts'][0]['mark']['won']:
        filled,b=one(True)
        pair(natural,filled,a,b)
    return pin(folder/'natural.json.gz')

def pair(x,y,a,b):
    assert (x['actor'],x['key'],x['index'])==(y['actor'],y['key'],y['index'])
    # Full raw equality up to second map transition. The intervention occurs inside Move.
    assert x['bouts'][0]==y['bouts'][0]
    first,second=x['bouts']
    other=y['bouts'][1]
    assert second['before']==other['before'] and x['moves']==y['moves']
    u=a['world']
    v=b['world']
    step=second['mark']['step']
    assert u['tape'][:step]==v['tape'][:step] and other['mark']['step']==step
    for key in ('rp_rng','ov_pre','menu'):
        assert next(t for t in u['rows'] if t['step']==step-1)[key]==next(t for t in v['rows'] if t['step']==step-1)[key]
    p,q=[next(t['entry'] for t in world['ov_fights'] if t['step']==step) for world in (u,v)]
    assert dict(p,hp=q['hp'])==q and q['hp']==q['max'],(p['hp'],q['hp'],q['max'])
    assert second['mark']['raw']==other['mark']['raw']

def hpblock(c,k):
    u=c['problem']
    dest=HOME/'single'/str(c['source']['index'])/f'{k}.json.gz'
    if dest.exists():return pin(dest)
    rows=[]
    for h in c['hp']:
        r=fight(u,[],TEST,h,'hp-only7',k)
        z=r['proof']['entry']
        assert z['source']['hp']==u['start']['hp'] and z['entry_hp']==h
        assert z['entered']['potions']==[p for p in u['start']['potions'] if p=='FairyInABottle']
        rows.append(r)
    assert len({r['label']['key'] for r in rows})==len({r['label']['actor'] for r in rows})==1
    for r in rows:
        e=r['proof']['entry']
        old=rows[0]['proof']['entry']
        assert dict(e['entered'],hp=old['entered']['hp'])==old['entered']
        assert e['rp7']==old['rp7']
    return put5(dest,dict(k=k,source=c['source'],rows=rows))

def job(args):
    mode,i,k=args
    gate(600000000)
    c=fast(LOCK)['controls'][i]
    return (chain if mode=='chain' else hpblock)(c,k)

def launch(n,mode,begin,end,first):
    if not LOCK.exists():
        print(fixed(),flush=True)
    assert mode in ('chain','single')
    assert 0<=begin<end<=(32 if mode=='chain' else 16) and first in (1,5)
    jobs=[(mode,i,k) for k in range(begin,end) for i in range(first)]
    with ProcessPoolExecutor(n) as pool:
        for j,result in enumerate(pool.map(job,jobs),1):
            if j%10==0 or j<3: print(mode,j,len(jobs),now(),flush=True)

if __name__=='__main__':
    n,mode,begin,end,s=sys.argv[1:]
    launch(int(n),mode,int(begin),int(end),int(s))
