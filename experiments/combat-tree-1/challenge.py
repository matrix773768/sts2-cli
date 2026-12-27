"""Post hoc diagnostics only. No changes to the booked main trials.
Recover the first divergent public turn and the sole missed D1. Reuse
only the observed prefix. All suffixes generated from fresh streams.
"""
from physical import *
def fog():
    t,ids,arms=use('native')
    from scope8 import restored,edge8
    rows=t.get(ids)
    t.bind8();data=t.b.actual(rows)
    reader=t.b.Host()
    try:
        r=rows[3];assert r['rank']=='3714'
        v=get('native/3.gz')['results']['A']
        seq=t.b.replay(reader,r,data[r['entry']],v)
        g=t.b.Game8(restored(r,seq[0]))
        state=g.init
        with t.worker8('end8') as u:
            for step in range(len(v['quotes'][0]['path'])):
                state,c,w,d=edge8(g,state,v['codes'][step],u,seq[step]['board']['hp'],seq[step+1])
        return dict(state=g.init,code=g.code,rank='3714',key=t.key(r)),state,v['quotes'][1]['state']
    finally:reader.close()
def trap(h):
    r=next(x for x in roster() if x['rank']=='21138')
    v=group(r,1)['D1']
    s=trace(h,r,v)[2]
    f=v['steps'][2]
    assert f[28]==1 and f[30]==LIMIT
    for a in PANEL[1:9]:
        zs=[d for d in group(r,1)[a]['steps'] if d[28]==1]
        assert len(zs)==1 and zs[0][:10]==f[:10]
    return r,s,f[0]
def work():
    rows=[];prices=[];n=256
    with service('massF') as h,service('massW') as u,service(Z3/'v1') as c:
        for r,s,code in (trap(h),fog()):
            k=r['rank']
            save(f'explain/{k}.gz',dict(state=s,public=code))
            shift=number('tree-posthoc',r['key'],code)
            for a in ['D0','D1','W0','W15','C640','U640','R640']:
                if a[0]=='W':
                    args=[a[0],50000,0,3,1,int(a[1:])]
                    z=send(u,'branch',r,*args,0,shift,n,*s)
                else:z=branch(h,r,a,shift,n,current=s,limit=50000)
                d=z['D'][0];assert d[0]==code and not d[22] and d[28]!=1
                if k=='3714' and a in ['W0','W15','D1','C640']:
                    v=get('native/3.gz')['results'][{'W0':'M','W15':'W','D1':'A','C640':'C'}[a]]['quotes'][1]
                    assert v['j']==d[2] and v['quote']==d[9]
                check=send(c,'value',r,*s,'price',1,n,shift,1<<d[2])
                assert check['Q'][0][5:]==[x[1] for x in z['Y']]
                assert len(z['Y'])==n and min(min(v[1:3]) for v in z['Y'])>=0 and not sum(v[4] for v in z['Y'])
                save(f'explain/{k}-{a}.gz',z)
                rows.append(dict(rank=k,a=a,state=code,ix=d[2],path=pathof(d),spent=d[5],quote=d[9]/1e9,
                    tickets=n,first=mean(v[1] for v in z['Y']),frozen=mean(v[2] for v in z['Y']),new=d[30],
                    level=d[32],rollback=d[28],calls=d[18],ms=d[10]/1e6))
                for f in z['F']:
                    prices.append(dict(rank=k,a=a,ix=f[1],path=pathof([0]+f),spent=f[4],direct=f[8]/1e9,quote=f[10]/1e9))
            print(k,rows[-1])
    table('EXPLAIN.csv',rows);table('EXPLAIN_MENU.csv',prices)
if __name__=='__main__':work()
