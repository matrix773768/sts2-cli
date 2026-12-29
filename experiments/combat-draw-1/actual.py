"""Fresh process and full same-work cost. No retuning and no new worlds."""
from lock import *
from probe import check
def run():
    seal=locked()
    v=[];cold=[]
    for i,(r,q) in enumerate(list(roots('pilot'))[::2]):
        ref=get('probe/'+r['key']+'.gz')
        for a in (['shared','archive']if i%2==0 else ['archive','shared']):
            start=time.perf_counter_ns()
            with closing(Host('a4'if a=='archive'else'next'))as h:
                y=h.ask(**q,once=True,draw=ARMS[a][0])
                elapsed=time.perf_counter_ns()-start;cpu=h.cpu()
                check(y,ref,r['key'])
            cold.append(dict(key=r['key'],arm=a,ns=elapsed,cpu=cpu,inside=y['ns']))
    export('FRESH.csv',cold)
    with closing(Host('a4'))as a,closing(Host('next'))as h:
        for i,r in enumerate(row for row in panel('confirm')if row['cell'][1:]in ('Elite','Boss')):
            x=get('full/'+r['id']+'.gz')
            assert x['lock']==seal
            b=x['arms']['archive'];q=request(r)
            for arm in (['archive','shared']if i%2==0 else ['shared','archive']):
                host=a if arm=='archive'else h
                cpu=host.cpu();start=time.perf_counter_ns()
                y=host.ask(**q,draw=ARMS[arm][0])
                elapsed=time.perf_counter_ns()-start;cpu=host.cpu()-cpu
                assert y['tape']==b['tape']and y['hp']==b['settled']and y['paid']==b['paid']
                metrics=Counter()
                for z,s in zip(y['rows'],b['rows'],strict=True):
                    assert z['k']==s['k'] and z['paid']==s['paid'] and z['op']==s['op']
                    if not s['s']:assert not z['s'];continue
                    check(dict(z,entry=None),dict(s,entry=None),r['id'])
                    m=z['s']['work']
                    n=z['s']['reuse'][0]if arm=='shared'else [0]*32
                    metrics.update(dict(roots=1,net=m['net'],menus=m['menus'],any=int(n[1]+n[14]>0),prefix=n[14],
                        atoms=n[0],hits=n[1],copies=n[23],card_hits=n[24],refresh=n[25]))
                v.append(dict(id=r['id'],arm=arm,ns=elapsed,cpu=cpu,battle=y['wall'],restore=y['restore_ns'],**metrics))
    export('FULL_SAME.csv',v)
    for a in ('archive','shared'):
        for g in (cold,v):
            ls=[x for x in g if x['arm']==a]
            info(a,len(ls),{k:mean(q[k]for q in ls)for k in ls[0]if k not in ('key','arm','id')})
if __name__=='__main__':run()
