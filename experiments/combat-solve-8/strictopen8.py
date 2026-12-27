"""Strict arm for the identical primary openings. Adapts existing tier schedule.
Only its own earlier certificates eliminate work. Timed prices cannot guide calls."""
from band8 import TIERS
from ctx8 import *
from rival8 import duel,INF,worker8
from rivalread8 import value as readwitness8
from collections import Counter
from fractions import Fraction as F
from statistics import median
NS=time.perf_counter_ns
def rootinput():
    preflight();source=read(Z/'stops/primary.gz')
    assert len(source['rows'])==256 and source['tag']==read(Z/'freeze.json')['tag']
    return source['tag'],source['rows']
def packet(j,level):return Z/f'duel/primary/{level}/{j}.gz'
def run(level,seconds):
    level=int(level);seconds=float(seconds)
    tag,pool=rootinput()
    start=NS();worked=0;out=Counter()
    with worker8(tag)as u:
        for v in pool:
            if v['status']!='eligible':continue
            j=v['j']
            if packet(j,level).exists():continue
            # Even the operator here gets no live prefix, loss or action scores.
            target=dict(code=v['code'],state=v['state'])
            lo=0;hi=INF;elapsed=0
            for prior in range(level):
                if hi-lo<=2*10**9:break
                q=read(packet(j,prior))
                assert q['key']==v['key']and not q.get('failed')
                lo=max(lo,q['lo']);hi=min(hi,q['hi']);elapsed+=q['elapsed']
            if hi-lo<=2*10**9:continue
            if NS()-start>seconds*1e9:break
            x=duel(u,target,TIERS[level])
            assert x['unit']==10**9 and 0<=x['lo']<=x['hi']
            lo=max(lo,x['lo']);hi=min(hi,x['hi']);elapsed+=x['elapsed']
            assert lo<=hi
            x.update(j=j,i=j,key=v['key'],tag=tag,level=level,total=elapsed,best=[lo,hi])
            save(packet(j,level),x)
            out['within'if hi-lo<=2*10**9 else'wide'if hi!=INF else'no upper']+=1
            worked+=1
            if worked%24==0:print(level,j,worked,out,round((NS()-start)*1e-9,2),timestamp(),flush=True)
    print(level,worked,out,round((NS()-start)*1e-9,2),timestamp(),flush=True)
def readall(levels):
    levels=int(levels)
    tag,pool=rootinput();data=[];progress=[]
    with worker8(tag)as u:
        for v in pool:
            j=v['j']
            t=dict(j=j,rank=v['rank'],old=v['old'],room=v['room'],status=v['status'],tiers=0,lo='',ev='',width='',
                   first_ns='',target_ns='',time_ns=0,check_ns=0,source='',nodes=0,visited=0,edges=0,outcomes=0,seen_cycles=0,skipped=0)
            if v['status']!='eligible':
                data.append(t);continue
            t['status']='unmeasured'
            high=None;cap=INF;low=F()
            for k in range(levels):
                p=packet(j,k)
                if cap-low*10**9<=2*10**9:
                    assert not p.exists();continue
                if not p.exists():t['status']='unfinished';break
                x=read(p)
                assert x['j']==x['i']==j and x['key']==v['key'] and x['tag']==tag
                assert x['level']==k and x['cfg']==TIERS[k]and x['unit']==10**9
                low=max(low,F(x['lo'],10**9));cap=min(cap,x['hi'])
                assert x['best']==[low*10**9,cap]and low*10**9<=cap
                t['tiers']+=1;t['time_ns']+=x['elapsed'];assert t['time_ns']==x['total']
                t['visited']+=x['visited'];t['edges']+=x['checked'];t['outcomes']+=x['outcomes']
                t['seen_cycles']+=x['cycles'];t['skipped']+=x['cuts']+x['cutoff']
                audit=None
                if x['hi']!=INF:
                    s=NS();audit=readwitness8(u,dict(v,q=0),x)
                    elapsed=NS()-s
                    audit.update(read_ns=elapsed)
                    t['check_ns']+=elapsed
                    assert x['count']==audit['n'] and x['lo']<=F(audit['ev'])*10**9<=x['hi']
                    if high is None or F(audit['ev'])<high:
                        high=F(audit['ev'])
                        t.update(source=k,nodes=x['count'],ev=str(high))
                    if not t['first_ns']:t['first_ns']=t['time_ns']
                else:assert not x['pi'] and not x['count']
                progress.append(dict(j=j,level=k,run=hashfile(p),lower=str(low),upper=None if high is None else str(high),
                              time_ns=t['time_ns'],audit=audit))
                if cap-low*10**9<=2*10**9:
                    assert high is not None and high-low<=2
                    t['target_ns']=t['time_ns']
                t['lo']=str(low)
                if high is None:t['status']='unbound'
                else:
                    assert high>=low
                    t.update(width=str(high-low),status='equal'if high==low else'within'if high-low<=2 else'wide')
            data.append(t)
    save(f'proof/strict-primary-{levels}.gz',dict(levels=levels,steps=progress,rows=data))
    print(Counter(row['status']for row in data),sum(r['time_ns']for r in data)/1e9,sum(r['check_ns']for r in data)/1e9,timestamp())
def combine(levels):
    preflight()
    with (D/'OPENINGS.csv').open(encoding='utf8')as f:prior=list(csv.DictReader(f))
    data=read(Z/f'proof/strict-primary-{levels}.gz')['rows']
    for t,x in zip(data,prior,strict=True):
        assert x['rank']==t['rank'] and t['j']==int(x['j'])
        ramp=x['price'];other=t['ev']
        lo=max(F(x['lower']or 0),F(t['lo']or 0))
        row=dict(joint_lower=str(lo),online_status=x['status'],online_price=ramp,online_gap_max='',online_excess_min='',delta='',either=0)
        if ramp:
            a=F(ramp);assert lo<=a
            row['online_gap_max']=str(a-lo)
            row['online_status']='equal'if a==lo else'within'if a-lo<=2 else'wide'
            if a-lo<=2:row['either']=1
            if other:
                gap=a-F(other);row.update(delta=str(gap),online_excess_min=str(max(F(),gap)))
                if gap>2:
                    assert row['online_status']=='wide';row['online_status']='refuted'
        if other:
            assert F(other)>=lo
            if F(other)-lo<=2:row['either']=1
        t.update(row)
    for room in ('Normal','Weak','Both'):
        take=[x for x in data if x['room']==room or room=='Both']
        print(room,len(take),Counter(x['status']for x in take),Counter(x['online_status']for x in take),
              sum(x['either']for x in take),sum(bool(x['delta'])for x in take))
    csv8(D/'STRICT-OPEN.csv',data)
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='run':run(*args)
    elif op=='verify':readall(*args)
    elif op=='combine':combine(*args)
    else:raise ValueError(op)
