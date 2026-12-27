"""DEV-only native trials. Exclude the entire Tail Lab donor set from transfer."""
import os,sys,subprocess,traceback
from contextlib import contextmanager
from collections import Counter,defaultdict
from common9 import *
from roll8 import actual,quote,Life,drive,receipt,Probe,stamp,duration,NS,Game8
from battles import verify_physical
from pw8 import Pair,packages,check_sources
from scope8 import sources
from ctx8 import L,R
from cold8 import replay,audit,variation,Host

# screen = candidate count, trial cap, greedy capacity, sequence offset, mode
# edit = policy method, finalists, training draws, alternatives, inner samples,
#        comparison draws, minimum improvement in centi-HP, restrict to same phase
R8=[56,256,180,107,212]
QUICK=[40,96,160,107,142]
def edit(p,mode,k=3,n=8,b=3,c=5,w=48,g=35,s=1):return p+[mode,k,n,b,c,w,g,s]
CONFIG=dict(
    J=edit(QUICK,0),A=edit(QUICK,1),B=edit(QUICK,2),C=edit(QUICK,3),D=edit(QUICK,4),
    E=edit(R8,2,4,16,4,8,96,25),F=edit(R8,3,4,16,4,8,96,25),
    G=edit(R8,4,4,16,4,8,96,25),H=edit([56,768,180,107,212],0),
    U=edit(R8,3,4,16,4,8,96,25,0),T=edit(R8,0),
    L=edit([56,512,180,107,212],8,n=48),
    M=edit(R8,5,3,0,4,5,40,40,0),N=edit(R8,6,3,0,4,5,40,40,0),
    O=edit(QUICK,5,3,0,3,4,24,50,0),Q=edit(R8,5,4,0,5,8,72,35,0))
QFIELDS='word size roots anchor winner base base_len nodes edges trials unfinished more_nodes more_edges segments cut observed tested edits train visits hit later joint k before after phase chosen_phase key'.split()
def policy(host,g,s,config):
    at=NS()
    ask=' '.join(map(str,['online',*g.code,*s,*config]))
    host.stdin.write(ask+'\n');host.stdin.flush()
    bag=[];picks=[]
    while True:
        line=host.stdout.readline()
        if not line:raise RuntimeError('solver process exited')
        if line.strip()=='end':break
        name,*a=line.split()
        v=list(map(int,a))
        if name=='Q':q=dict(zip(QFIELDS,v,strict=True))
        elif name=='C':bag.append(v)
        else:assert name=='M';picks.append(v)
    assert len(picks)==q['edits'] and len(bag)==q['k']
    assert [q['word'],q['size']]==next(a[1:3]for a in bag if a[0]==q['winner'])
    q.update(path=list(q['word'].to_bytes(q['size'],'little')),options=bag,map=sorted(picks),ns=NS()-at)
    return q
@contextmanager
def engine():
    with subprocess.Popen([EXE],stdin=-1,stdout=-1,text=True,bufsize=1)as p:
        try:yield p
        finally:
            try:p.stdin.close()
            except OSError:
                if p.poll()is None:raise
            p.wait()
def method(host):
    def choose(g,s,u,arm,index):
        if arm=='r':return quote(g,s,u,arm,index)
        return policy(host,g,s,CONFIG[arm]),[]
    return choose

class Price(Pair):
    """Frozen P host in a fresh run directory. The earlier receipts remain read-only."""
    def __init__(self):
        c,bb,cfg,binary=packages()
        self.c=c;self.cfg=cfg
        src=read(Z/'contracts.json')
        assert src['configs']==cfg and src['bin']==binary and src['build']==hashfile(c.U/'build.json')
        assert hashfile(L/'combat-optimal-4/run01/lock.json')==src['lock']
        for n,h in src['host'].items():assert hashfile(R/n)==h,n
        assert check_sources()==read(Z/'verified-base.json')
        c.K=c.DL=bb.K=OUT
        path=OUT/f'hosts/probe-{time.time_ns()}'
        c.prep(path,binary,dict(adapter='combat-solve-9',process=os.getpid()))
        c.boot(path,mask=0)
        pool=c.B/'map.gz'
        assert hashfile(pool)==read(c.B/'done.json')['donors']
        self.pool=read(pool);self.host=path;self.dev=access.load_dev()
        self.engine=c.lab.live.nv.LAB
        real=self.engine.run
        def measure(q,*args,**kw):
            if not q.get('por_entry'):return real(q,*args,**kw)
            assert self.end is None
            w,r=real(q,*args,**kw)
            self.end=stamp()
            return w,r
        self.engine.run=measure
    def baseline(self,b):
        cfg=self.cfg[0];self.end=None
        go=stamp()
        z=self.c.battle(b,cfg)
        finish=stamp()
        assert self.end and z['verified']and z['verification']=='FULL'
        tm=duration(go,self.end)
        assert 0<z['wall']<=tm['wall']*1e-9+.0001
        w=z['world']
        assert w['por']['cap']==192 and w['por']['counts'][0]==0
        assert w['status']in ['BattleVictory','Death']and all(v['stats']['steps']<=192 for v in w['search_log'])
        return dict(arm='P',clock=tm,proof_wall=finish[0]-self.end[0],engine_wall=z['wall'],
            steps=w['steps'],search=sum(v['stats']['steps']for v in w['search_log']),tape=w['tape'],
            settled=w['settled'][0]['hp'],death=w['status']=='Death',proof=sha(raw(z['proof'])),
            host=self.host.relative_to(OUT).as_posix())
def development(ids):
    by=eligible()
    return [by[j]['rank'] for j in ids]
def roster(name):
    if name=='dev':
        return development([1,6,8,10,11,15,17,20,31,36,46,54,60,63,184,199,241,244,249,30,48,51,169,94])
    if name=='smoke':return development([1,30,51,63,199])
    if name=='hard':return [v['rank']for v in eligible().values()if v['group']=='hard']
    if name=='cross':
        # Unpriced r openings and a hash-selected ordinary DEV supplement.
        by=eligible()
        hard=[v['rank']for v in by.values()if v['group']=='hard']
        debug=set(roster('dev')+hard)
        left=[v['rank']for v in by.values()if v['rank']not in debug and v['room']=='Normal']
        return hard+sorted(left,key=lambda r:sha(('cycle-two/'+r).encode()))[:16]
    if name=='transfer':
        rows=authorized()
        old=set(r['rank']for r in csvread(LAB/'PANEL.csv'))
        taken={r['donor']for r in rows if r['rank']in old}
        rel=read(D/'DOMAIN.json')
        assert hashfile(D/'SCOPE.csv')==rel['data']
        ok={v['rank']for v in csvread(D/'SCOPE.csv')if v['menu']=='1'}-{'5786','24978','24986'}
        pools=defaultdict(list)
        for r in rows:
            if r['rank'] in ok and r['donor'] not in taken:pools[r['room'],r['enc']].append(r)
        selected=[]
        for j in range(4):
            for (room,area),cell in sorted(pools.items()):
                if room=='Weak'and j>=2:continue
                pool=[r for r in cell if r['donor']not in taken]
                if not pool:continue
                r=min(pool,key=lambda v:sha(raw(['S9-cycle1',j,key(v)])))
                selected.append(r['rank']);taken.add(r['donor'])
        return selected
    raise ValueError(name)
def pin(label,group,arms):
    assert label.isalnum()and len(set(arms))==len(arms)
    pool={r['rank']:r for r in authorized()}
    ids=roster(group)
    assert len(set(ids))==len(ids)
    warm=development([2])[0]
    assert warm not in ids
    data=[pool[t]for t in [warm,*ids]]
    code={p.relative_to(HERE).as_posix():hashfile(p)for p in
        [HERE/'build.rs',HERE/'common9.py',HERE/'battle9.py',*sorted((HERE/'src').glob('*.rs'))]}
    lock=dict(group=group,arms=arms,configs={a:CONFIG[a]for a in arms if a not in 'Pr'},
        code=code,binary=hashfile(EXE),frozen=read(D/'DOMAIN.json')['binary'],
        sample=[dict(rank=r['rank'],donor=sha(r['donor'].encode())[:16],room=r['room'],enemy=r['enc'],key=key(r))
            for r in data],rules='DEV only. First row warmup. Independent of outcomes. No replacement.',
        stats='r loss minus candidate. Room means. Cluster percentile 10000 seed 9677. Max wall ratio vs P. All repeats count.')
    print('lock',group,arms,Counter(r['room']for r in data[1:]),store(label+'/lock.json',lock))
    return data
def admits(rows,data,u):
    gates={q['key']:q for q in sources()[0]}
    dev=access.load_dev()
    for r in rows:
        access.require_dev(dev,r['entry'],r['donor'])
        assert r['rank']not in ('5786','24978','24986')
        f=data[r['entry']]['f']
        bad,g=final_admit8(r,f,gates[key(r)],u)
        assert not bad and g is not None,(r['rank'],bad)
def paired(label,group,arms):
    bind8()
    rows=pin(label,group,arms)
    data=actual(rows)
    cold=Probe('g3');p=Life()
    base=Price()if 'P'in arms else None
    try:
        with worker8('end8')as u,engine()as h:
            admits(rows,data,u)
            choose=method(h)
            for i,r in enumerate(rows):
                path=f'{label}/{i}.gz'
                if i and (OUT/path).is_file():continue
                x=data[r['entry']]
                b=base.entry(x)if base else None
                def trial(order):
                    out={}
                    for arm in order:
                        rec=dict(arm=arm)
                        try:
                            if arm=='P':rec=base.baseline(b)
                            else:rec=drive(p,x['request'],u,arm,choose)
                            if not rec.get('error'):
                                receipt(cold,x,rec)
                                assert rec['hashes'][0]==r['public']
                                if arm!='P':
                                    assert rec['paid']==rec['bills']and rec['off']==0
                                    rec['full']=verify_physical(cold,x['request'],dict(tape=rec['tape']))
                                    assert rec['full']['loss']==rec['loss'] and rec['full']['settled']==rec['settled']
                                    assert rec['full']['dead']==int(rec['death'])
                        except Exception:rec['error']=traceback.format_exc()[-1500:]
                        if rec.get('error'):print('fault',arm,rec['error'][-470:])
                        out[arm]=rec
                    return out
                off=i%len(arms);order=arms[off:]+arms[:off]
                res=trial(order)
                obj=dict(key=key(r),order=order,results=res)
                if i and base and group=='transfer' and not any(v.get('error')for v in res.values()):
                    a=res['P']['clock']['wall']
                    if a<20000000 or any(v['clock']['wall']>=15*a or v['clock']['wall']>100000000 and
                      v['clock']['wall']-v['clock']['cpu']>max(80000000,.40*v['clock']['wall'])for v in res.values()):
                        obj.update(repeat=trial(order[::-1]))
                if i or not(OUT/path).exists():store(path,obj)
                print(i,r['rank'],[(k,z.get('loss'),round(z.get('clock',{}).get('wall',0)/1e6,1))for k,z in res.items()])
                if i==0:assert not any(v.get('error')for v in res.values())
                assert h.poll()is None and u.p.poll()is None
    finally:p.close();cold.close()
if __name__=='__main__':paired(*sys.argv[1:])
