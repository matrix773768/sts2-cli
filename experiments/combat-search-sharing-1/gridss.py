"""Collect experimental observations. Forecasting is a separate process."""
from panelss import *
def abases(group):
    for r in panel(group):
        p=OUT/'base'/(r['id']+'.gz')
        if p.is_file():yield r,read(p)
def positions(group,limit=0,all_turns=False):
    out=[]
    for r,a in abases(group):
        if a['status']!='complete':continue
        u=a['result'];h=u['arm']=='H'
        if all_turns and not h:continue
        raw=[dict(at=j,turn=row['t'])for j,row in enumerate(u.get('rows',[]))if row['s']]
        if all_turns:
            for idx,m in enumerate(raw):
                out.append(dict(r,key=r['id']+'-'+str(idx),arm='H',idx=idx,wire='',**m))
        else:
            for t in a['roots']:
                out.append(dict(r,key=r['id']+'-'+str(t['idx']),arm=u['arm'],**t))
    return out[:limit]if limit else out
def query(r):
    x=req(r)
    x['prefix']+=get('base/'+r['id']+'.gz')['result']['tape'][:r['at']]
    return x
def collect(tag,series,group,width,fuel,limit,inspect,lane,total):
    check()
    extra={'SS1_SMALL':2}if series.startswith('small')else {}
    batch=[r for r in positions(group,all_turns=bool(extra))if r['arm']=='H']
    if int(limit):batch=batch[:int(limit)]
    count=Counter()
    with conf(6415,SS1_GRID=width,SS1_REF=fuel,**extra),closing(Client(tag))as host:
        for i,r in enumerate(batch):
            if i%int(total)!=int(lane):continue
            k=f"grid/{series}/{r['key']}.gz"
            if (OUT/k).exists():continue
            guard()
            q=query(r)
            t=time.perf_counter()
            a=host.wide(q,once=True,step_d=r['idx'],inspect=bool(int(inspect)))
            if 's'not in a:raise RuntimeError(str(a)[-400:])
            y=a['s']
            if int(inspect):
                z=host.wide(q,once=True,step_d=r['idx'],audit_salt=543126)['s']
                assert len(z['arms'])==len(y['arms'])
                def clean(b):
                    return [[arm['j'],arm['path'],arm['price'],[[*v[:4],{k:r for k,r in v[4].items()if k not in ('times','work')}]for v in arm['rows']]]for arm in b['arms']]
                assert clean(y)==clean(z),r
            for arm in y['arms']:
                rows=arm['rows']
                assert abs(sum(v[2]for v in rows)-1.)<1e-9
                for l,h,p,x,b in rows:
                    assert -1e-10<=l<=x+1e-10 and x<=h+1e-10 and h<1+1e-10 and p>0
                    if arm['full']:assert abs(h-l-p)<1e-10
                    if not b['end']:
                        # Node2::select switches only when the difference exceeds
                        # 1e-8 in the internal milli-HP unit. Preserve index tests.
                        for v,j,xs in [(b['deep'],b['chosen'],b['bills']),
                                      (b['base'],b['first'],[m[2]for m in b['menu']])]:
                            assert v==xs[j] and abs(v-min(xs))<=1.01e-11,(r['key'],v,j,xs)
                            if v!=min(xs):count['ties']+=1
                count['all'if arm['full']else'strata']+=1
                count['rows']+=len(rows)
            count['pairs'if len(y['arms'])==2 else'single']+=1
            count['done']+=1
            save(k,orjson.dumps(dict(r=r,key=r['key'],tag=tag,mode=series,group=group,inspect=int(inspect),
               n=int(width),ns=a['ns'],public=a['entry']['first']['board'],data=y)))
            if count['done'] in (1,5) or count['done']%15==0:info(lane,r['key'],count,round(time.perf_counter()-t,2))
    info('done',lane,count)
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='run':lanes(int(a[-1]),'grid',*a[:-1])
    elif cmd=='grid':collect(*a)
    else:raise ValueError(cmd)
