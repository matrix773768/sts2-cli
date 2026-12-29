from lock import *
from calibrate import observe,timed,check,core,trace9,totals
import random
def run():
    seal=locked();full=[];proof=Counter()
    with closing(Host('a4'))as a,closing(Host('next'))as h:
        jobs=list(roots('confirm'));n=0
        pilot=next(roots('pilot'))[1]
        for k,(mode,cap)in ARMS.items():timed(a if k=='archive'else h,pilot,mode,cap)
        for i,(r,q)in enumerate(jobs):
            key=r['key'];dest=f'held/{key}.gz'
            if (OUT/dest).exists():
                d=get(dest);assert d['lock']==seal
                proof.update(d['proof']);full+=d['rows'];continue
            order=list(ARMS);random.Random(5015+i).shuffle(order)
            observed={};records=[]
            for t in range(2):
                if t:order.reverse()
                for j,arm in enumerate(order):
                    mode,cap=ARMS[arm]
                    y,timing=timed(a if arm=='archive'else h,q,mode,cap)
                    if t:check(y,observed[arm],key)
                    else:observed[arm]=y
                    records.append(observe(r,y,arm,mode,t,j,timing))
            b=observed['archive']
            f=get('base/'+r['id']+'.gz')['fight']['rows'][r['at']]
            assert f['a']==b['a'] and core(f['s'])==core(b['s'])
            for name in ['shared','plain','direct']:check(observed[name],b,key)
            log={};metrics=Counter()
            for name in ('archive','shared','fast','deep','suffix'):
                mode,cap=ARMS[name]
                args=dict(q,once=True,fuel=cap,trace=True)
                if name=='archive':x=a.ask(**args)
                else:
                    # full price, prefix, transition and order witness. Optional probe only in shared.
                    code=(835|16 if name=='shared'else mode)
                    x=h.ask(**args,draw=code|32,inspect=True,audit_salt=9843217)
                    w=x['s']['work'];assert w['checks']==w['m']+w['g']
                    metrics['native']+=w['checks']
                    if name in ('deep','shared','suffix'):assert x['s']['reuse'][0][16]==w['net']
                check(observed[name],x,key)
                s=x['s']
                metrics.update(trace9.treeproof(s))
                if name=='archive':assert all(px[:2]==py[:2] for px,py in zip(s['prices'],observed['deep']['s']['prices'],strict=True))
                if name=='shared':check(x,log['archive'],key)
                if name=='deep':
                    original=a.ask(**args)
                    check(x,original,key)
                    metrics['deep_shadow']+=1
                log[name]=x
            save(dest,orjson.dumps(dict(lock=seal,proof=metrics,rows=records,arms=log,work={k:v['s']['work']for k,v in observed.items()})))
            proof.update(metrics);full+=records;n+=1
            if n==1 or n%12==0:info(n,key,totals(full))
    export('HELD_CLOCK.csv',full)
    info('root',len(jobs),proof,totals(full))
if __name__=='__main__':run()
