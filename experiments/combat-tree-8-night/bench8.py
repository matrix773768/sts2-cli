"""Local paired engineering series. All model and scenario caches are per decision."""
import math8 as me
from verifyfight8 import *
from dev8 import SCOUT
from time import perf_counter_ns as ns
STUDY={
    'P':None,
    'S':SCOUT,
    'U':SCOUT|dict(turns=3),
    'E':SCOUT|dict(event=1,short=3,extend=5),
    'F':SCOUT|dict(turns=3,samples=9,reopen=0),
    'H':SCOUT|dict(math=True)}
def choose(host,e58,r,cfg,mode='fresh'):
    b=r['prefix'];req=hdr(b)
    x=None
    if h.protected(r):
        assert r.get('new_origin')in ('dev','fixed')
        x=dict(pass_to_native=['unsuitable-strike-codec'])
    elif cfg.get('math')and b['act']==1 and b['room']in ('Weak','Normal'):
        x=e58.quote(req,mode)
        if not x.get('pass_to_native'):
            if x.get('error') or x['off']:return dict(gap='e58-validation',math=x)
            return dict(tape=x['tape'],math=x,won=not x['death'],settled=x['settled'],paid=sum(x['paid']))
    v=host.ask(**req,cfg=cfg)
    if 'gap'in v:return v
    assert v['entry']['act']==b['act']and v['entry']['enc'][:2]==[b['enc'],b['room']]
    return dict(v,tape=[s['a']for s in v['rows']],settled=v['hp'],scope=x)
def one(v,host,mech,r,arm,cfg):
    if h.protected(r)and r.get('new_origin')not in ('dev','fixed'):return dict(gap='native-hold',arm=arm)
    if arm=='P':
        assert cfg is None
        return v.original(r)
    start=stamp()
    result=choose(host,mech,r,cfg)
    cost=duration(start,stamp())
    result.update(whole=cost['wall'],cpu=cost['cpu'],arm=arm)
    if 'gap'not in result:
        v.independent(r,result)
    return result
def test(label_name,tag,count,arms=STUDY,skip=0,rooms=CELLS,full=True,subset=None):
    verify()
    order=cohort('dev',192)
    targets=[[k,i,*order[k][i]]for i in range(skip,skip+count)for k in rooms if i<len(order[k])]if subset is None else subset
    assert len({(k,j)for k,j,_,_ in targets})==len(targets)
    assert all(order[k][j]==[i,u]for k,j,i,u in targets)
    key=f'study/{label_name}'
    ar=list(arms)
    data=dict(access='DEV',at=now(),tag=tag,binary=digest(binary(tag)),source=pins(),arms=arms,order=ar,targets=targets,full=full)
    if not (OUT/key/'study.json').exists():save(key+'/study.json',data)
    assert all(get(key+'/study.json')[k]==data[k]for k in ('arms','binary','order','targets'))
    c=Counter();time_spent=Counter();jumps=Counter();t0=ns()
    with ExitStack()as stack:
        v=stack.enter_context(closing(Verify()))
        host=stack.enter_context(closing(Host(tag)))
        mech=stack.enter_context(closing(me.E58()))if any((u or{}).get('math')for u in arms.values())else None
        for slot,(kind,j,i,u)in enumerate(targets):
            name=f'{key}/{kind}/{j:04}.gz'
            if (OUT/name).exists():continue
            guard()
            try:
                r=from_p2(v.probe,'dev',[i,u])
                results={}
                start=(CELLS.index(kind)+j)%len(ar)
                play=ar[start:]+ar[:start]
                if (j//len(ar))%2:play=play[::-1]
                for a in play:
                    if full:z=one(v,host,mech,r,a,arms[a])
                    else:
                        assert a!='P'and not h.protected(r)
                        t=stamp();z=choose(host,mech,r,arms[a]);q=duration(t,stamp())
                        z.update(arm=a,whole=q['wall'],cpu=q['cpu'])
                    results[a]=z
                    if 'gap'in z:jumps[a,z['gap']]+=1
                    else:
                        c[a]+=z['settled']
                        time_spent[a]+=z['whole']
                save(name,orjson.dumps(dict(donor=r['donor'],pos=[i,u],enc=r['prefix']['enc'],hash=r['public'],arms=results,order=play)))
                if (slot+1)%32==0:info(label_name,slot+1,round((ns()-t0)/1e9),[(a,round(c[a]/(slot+1),1),int(time_spent[a]/(slot+1)/1e6))for a in ar],jumps)
            except Exception:
                save(f'incidents/{time.time_ns()}.json',dict(phase=label_name,slot=slot,kind=kind,j=j,err=traceback.format_exc()))
                raise
    info('done',label_name,len(targets),jumps)
if __name__=='__main__':test(sys.argv[1],sys.argv[2],int(sys.argv[3]))
