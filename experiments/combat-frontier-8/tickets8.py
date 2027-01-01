from teacher8 import *
def arm(o,family):return W/'paired'/family/(str(o['n'])+'.gz')
def seal():
    verify('COHORT');verify('EXTEND')
    pin('RANK',dict(cfg=dict(samples=2,horizon=4,limit=40000),
       rule='force to next reveal only. Compare all priced offers with ties at 7 decimal then index. If any model has a gap on any comparable candidate, report gap, stay Fast for every resource method. Confirm union with Fast and Plan.',
       estimate='equal mean across terminal or player-start columns logged in first request. Preheal HP minus remaining paid or settled for terminal. No historical result enters. Shift 1/2, two physical strata per deal, future stress recurrence. 16 unselected lab roots 13 common, 6 full switches.',
       intervals='root mean difference, resample donors together, 10000 draws; raw rescue/reversal counts by arm. All roots including abstentions.'),
       [E/f for f in ('select8.py','public8.py','rank8.py','teacher8.py','tickets8.py')]+[D/'COHORT.json',W/'roots-reserve.json',H/'pilotG.json',W/'bin/proto.exe'])
def freeze():
    verify('RANK');roster=get(W/'roots-reserve.json')['rows']
    ms=[];counter=Counter();files=[]
    for o in roster:
        n=o['n'];p=W/'fixed'/(str(n)+'.gz');z=get(p);assert z['o']==o
        files.append(p);c=o['cell']
        families=['T'];counter[c]+=1
        if counter[c]<=4:families.append('F')
        if z['best']['full']!=z['best']['old']:
            counter[c+'x']+=1
            if counter[c+'x']<=3:families.append('T48')
        ms.append(dict(o=o,test=z['test'],groups=families,best=z['best'],ok=z['supported']))
    log(W/'nominations.json',ms)
    pin('PAIRS',dict(counter=counter),files+[W/'nominations.json',D/'RANK.json'])
    print(counter,Counter((f,len(m['test']))for m in ms for f in m['groups']))
def run(family,part='0',parts='1'):
    verify('PAIRS');start=tick('prices',True)
    bank={r['id']:b for r,b in subset('reserve')}
    roster=[m for m in get(W/'nominations.json')if family in m['groups']][int(part)::int(parts)]
    off={'T':75181,'T48':75182,'F':75183}[family]*10**10
    cfg=f7.version('Fast')
    with closing(teacher()if family!='F'else start_fast())as e:
        for k,m in enumerate(roster):
            o=m['o'];i=o['n'];j=o['step'];b=bank[o['id']]
            path=arm(o,family)
            if path.exists():assert get(path)['plan']==m;continue
            trials=[];seen=None;ts=time.perf_counter()
            for u in range(48 if family=='T48'else 16):
                key=off+i*1000000+u*7919
                for a in m['test'][::(-1 if u%2 else 1)]:
                    seq=o['prefix']+o['words'][a]
                    t=time.perf_counter()
                    if family=='F':
                        y=e.run(b,cfg,dict(audit_force=seq,resalt_at=j,resalt_key=key))
                        w=y['world'];x=dict(settled=w['settled'][0]['hp'],tape=w['tape'],won=w['settled'][0]['win'])
                        assert not w['search_log']or w['search_log'][0]['step']==len(seq)
                        root=h.sig(w['depth']['root'])
                        assert seen in (None,root)
                        seen=root
                    else:x=continuation(e,b,seq,j,key)
                    assert x['tape'][:len(seq)]==seq and x['won']==(x['settled']>0)
                    trials.append(dict(a=a,u=u,key=key,hp=x['settled'],tape=x['tape'][j:],s=time.perf_counter()-t))
                if u%8==7:guard(False)
            log(path,dict(plan=m,trials=trials,spent=time.perf_counter()-ts))
            if k%4==0:print(family,k,len(roster),i,len(trials),round(time.perf_counter()-ts,2),flush=True)
            tick('prices')
        if family=='F':assert not e.identity()['denied']
    log(H/f'paid{family}{part}.json',dict(start=start,finish=tick('prices'),count=len(roster),part=part,parts=parts))
start_fast=start
if __name__=='__main__':
    if sys.argv[1]=='lock':seal()
    elif sys.argv[1]=='freeze':freeze()
    else:run(*sys.argv[1:])
