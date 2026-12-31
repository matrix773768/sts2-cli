"""Full public action menus on actual trajectories. Score with original unlimited-health convention."""
from resume import *
from complete import path,validate
from duolive import op,word4,menu4,Script,vector
from op4cache import Packed,location,peak
from fresh import unpack
import math
ST= W/'op4'
def depth(a):
    if a in (0,1,2,4,7,10,22):
        t=next(int(r['t'])for r in rows(R/'docs/combat-optimal-4/MATRIX.csv')if r['i']=='19'and int(r['a'])==a)
    else:
        t=next(int(r['depth'])for r in rows(OLD/'SEA-ROOTS.csv')if int(r['a'])==a)
    return t
def plan():
    pl=validate()
    ST.mkdir(exist_ok=True)
    cfg=read(OLD/'LOCK-PRICE.json')['plan']
    tab=[]
    for a in range(28):
        if a in pl['new']:
            c=read(A/f'seapunk/exact-{a}-{depth(a)}.json')
            assert c['closed']
            tab.append((c['elapsed'],a))
        else:
            row=read(A/f'a1/price-8-{a:02}.ok')
            tab.append((row['elapsed'],a))
    queue=[[],[]];cost=[0.,0.]
    for t,a in sorted(tab,reverse=True):
        lane=int(cost[1]<cost[0])
        cost[lane]+=t;queue[lane].append(a)
    print(cost,queue)
    stamp('LOCK-ORDER',dict(n=360,arms=['T','P','D21','M21','A21'],q=queue,depth=[depth(a)for a in range(28)],
        pairs=cfg['common']+cfg['additional7'],method='ORDER.md. Full frozen assignment after independent physical verification. No candidate filtering. Use up to +4 on open intervals. Raw values retained and any remaining uncertainty explicit. 9999 common master bootstrap. No reporting incomplete groups as full.'),
        [DOC/'ORDER.md',OLD/'LOCK-PRICE.json',OLD/'LOCK-CACHE.json',P/'op4cache.py',P/'duolive.py',OLD/'SEA-ROOTS.csv',A/'seapunk/plan.json'])
def collect(a):
    events=[];positions={};states=[];inputs=[];shuffled=[]
    with closing(op.Lab())as lab,closing(Script(8,a,['D21']))as d:
        for z in range(6):
            done=path('pass',z,a)
            assert read(done.with_suffix('.ok'))['sources']==[digest(path(k,z,a))for k in 'PTD']
            inputs.append(digest(done.with_suffix('.ok')))
            streams=[unpack(path(t,z,a))for t in ('T','P','D','pass')]
            for (s,n,t),(r,v,p),(e,b,other),(ss,nn,ack)in zip(*streams,strict=True):
                assert s==r==ss==e and n==v==nn==b and n==op.seed(s,19,a)
                shuffled.append(s)
                for m,y in dict(T=t,**p,**other).items():
                    seq=lab(seed=n,init=True,actions=y['tape']);ctr=collections.Counter()
                    g,paid,hist=op.replay(n,seq,ctr)
                    assert paid==ack[m+'_loss']and len(hist)==ack[m+'_segments'] and ctr['win']==ack[m+'_win']
                    turn=0
                    for idx,(off,st,w,c) in enumerate(hist):
                        key=(turn,st)
                        if key not in positions:
                            positions[key]=len(states);states.append(key)
                        ix=positions[key]
                        opts=[];proposal=0
                        if m=='T':
                            q=y['quotes'][idx]
                            opts=[word4(x)for x in menu4(a,q)]
                            assert word4(w)==opts[q['j']]
                            proposal=word4(d.costs(vector(turn,st))['D21'][0])
                        events.append((s,m,idx,turn,off,ix,word4(w),c,ctr['death'],opts,proposal))
                        turn+=int(w[-1]=='E')
    assert len(shuffled)==len(set(shuffled))==360 and shuffled==validate()['seeds']
    return states,events,inputs
def table(a,out):
    safe()
    t=depth(a)
    start=time.perf_counter()
    states,events,checks=collect(a)
    print('prepared',a,t,len(states),len(events),round(time.perf_counter()-start,1),flush=True)
    # A query at the same remaining depth and state uses the same cache. No
    # cross-episode sampling-dependent actions are computed in these readers.
    active={};gaps=0;high=0;attempts=[];t0=time.perf_counter()
    pending=list(range(len(states)))
    with gzip.open(out,'xb',compresslevel=2)as f:
        f.write(orjson.dumps(dict(a=a,depth=t,inputs=checks,events=events,count=len(states)))+b'\n')
        for more in (0,4):
            if not pending:break
            version='k'+str(op.width(a,t+more));exe=location(version)
            assert read(OLD/'LOCK-CACHE.json')['sha256'][exe.relative_to(R.parent).as_posix()]==digest(exe)
            seen=0;dropped=0
            waiting=[]
            with closing(Packed(version))as oracle:
                for ix in pending:
                    z,st=states[ix];g,h,b,en,shield=st
                    if not seen%40:
                        safe(False)
                        assert peak(oracle.p)<5.5e9
                    horizon=max(1,t-z)+more
                    low,hi,res,opt,pay,counts,menu,bits=oracle.call(int(seen==0),a,horizon,g,b,h,en,shield,True)
                    seen+=1
                    assert set(menu)==set(op.segments(a,g,h,en,shield))and menu[opt][0]==pay
                    high=max(high,peak(oracle.p))
                    assert high<5.5e9
                    loose=low!=hi or any(lo!=up for fee,lo,up in menu.values())
                    if loose:waiting.append(ix)
                    if not loose or more:
                        for w in menu:assert word4(w)>0
                        f.write(orjson.dumps([ix,z,st,horizon,low,hi,res,word4(opt),[[word4(w),*q]for w,q in menu.items()]])+b'\n')
                    else:
                        f.write(orjson.dumps(['retry',ix,z,st,horizon,low,hi,res,word4(opt),[[word4(w),*q]for w,q in menu.items()]])+b'\n')
                    if peak(oracle.p)>4.35e9:
                        oracle.close();oracle.__init__(version);dropped+=1
            attempts.append(dict(n=seen,extra=more,gaps=len(waiting),dropped=dropped,version=version,hash=digest(exe)))
            pending=waiting
    dump(out.with_suffix('.ok'),dict(utc=now(),a=a,n=len(states),events=len(events),sha=digest(out),gaps=len(pending),peak=high,attempt=attempts,
        wall=time.perf_counter()-start,price=time.perf_counter()-t0))
    print('valued',a,len(pending),high,round(time.perf_counter()-start),flush=True)
def result(a):return ST/f'Q-{a:02}.gz'
def run(lane):
    safe();plan0=read(DOC/'LOCK-ORDER.json')['plan']
    todo=plan0['q'][lane].copy()
    while todo and now()<'2026-12-31T08:40:00':
        safe(False)
        for a in todo:
            out=result(a);ok=out.with_suffix('.ok')
            if ok.is_file():assert read(ok)['sha']==digest(out)
            elif ram()<8.e9 or not all(path('pass',z,a).with_suffix('.ok').exists()for z in range(6)):continue
            else:table(a,out)
            todo.remove(a)
            break
        else:time.sleep(100)
    print('left',todo)
if __name__=='__main__':
    if sys.argv[1]=='lock':plan()
    else:run(int(sys.argv[1]))
