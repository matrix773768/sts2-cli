"""Physical admission and sequential replanning. Researchers see post-run logs only."""
from planner3 import *
import traceback
def plan(svc,g,s,f,room,arm,limit,at,audit=False):
    h,u,p,c=svc
    if arm=='r':
        import roll8
        v=roll8.quote(g,s,u,arm,at)[0]
        return dict(path=v['path'],ix=v['best'],n=v['roots'],steps=v['trials'])
    if arm in ('E','M','m'):return vine(p,g,s,arm)
    a=Planner(svc,g,room,limit,audit,arm=='A')
    z=a.run(f,s)
    if z['complete']:
        col={'B':0,'U':1,'u':2,'A':0,'T':0}[arm]
        k=z['ix'][col]
        z['path']=z['menu'][k]['commit'];z['chosen']=k
        if audit:z['proof']=dict(tree=a.tree,log=a.log,cards=a.cards)
    else:
        t=tick()
        backup=vine(p,g,s,'M')
        z.update(path=backup['path'],backup=backup,fallback=tick()-t)
    return z
def fight(svc,r,key,arm,limit=180,force=None,audit=False):
    import roll8
    h,u,p,c=svc
    entry=coords(r);room=r['room']
    choices=[];tape=[];moves=[];events=[];codes=[];frames=[];steps=[];rem=[];probes=[0]*3
    start=roll8.stamp()
    try:
        f,g=h.start(r,key,entry)
        s=g.init;hp=f['board']['hp']
        while len(tape)<175:
            actions=roll8.compare8(g,s,u,f)
            if not rem:
                before=tick()
                if not choices and force:z=dict(path=force,forced=True)
                else:z=plan(svc,g,s,f,room,arm,limit,len(choices),audit)
                z.update(at=len(tape),life=f['board']['hp'],turn=f['board']['turn'],pick=tick()-before)
                if audit:z['s']=s
                choices.append(z);rem=list(z['path'])
                assert rem
            a=rem.pop(0);i=actions[a];moves.append(f['detail'][i]);tape.append(i);codes.append(a)
            nf,=h(actions=[i],observe=audit)
            events.append(nf['paid'])
            if audit:frames.append(nf.copy())
            if 'board'not in nf:
                end=roll8.stamp()
                assert not rem or nf['settled']==0
                assert nf['settled']>=0
                return dict(arm=arm,entry=hp,settled=nf['settled'],death=nf['settled']==0,
                    loss=sum(max(0,x-y)for t in events for x,y in t),drink=sum(m.startswith('DrinkPotion')for m in moves),
                    decisions=choices,tape=tape,moves=moves,events=events,codes=codes,clock=roll8.duration(start,end),laws=steps,frames=frames)
            s0,fee,w,d=roll8.advance(g,s,a,u,f['board']['hp'],nf,probes)
            assert fee==loss(nf) and 0<w<=d and s0 is not None
            if rem:assert w==d
            steps.append([w,d])
            f=nf;s=s0
        raise OverflowError('decision-cap')
    except Exception:
        return dict(arm=arm,error=traceback.format_exc()[-900:],decisions=choices,tape=tape,moves=moves,events=events,codes=codes,frames=frames)
def preview(a):
    return {k:('error'if 'error'in z else (z['loss'],z['settled'],round(z['clock']['wall']/1e6),sum(q.get('complete',False)for q in z.get('decisions',[])),len(z.get('decisions',[]))))for k,z in a.items()}
def dev(name,ids,arms,limit):
    a=get('tune.gz')['rows']
    with batch()as svc:
        for j in map(int,ids.split(',')):
            r=a[j]
            results={}
            for arm in arms:
                z=fight(svc,r,0,arm,int(limit),audit=arm=='B' and name.startswith('inspect'))
                results[arm]=z
                if 'error'in z:print(j,arm,z['error'][-330:])
            print(j,preview(results))
            save(f'{name}/{j}.gz',dict(r=r,results=results,limit=limit))
if __name__=='__main__':dev(*sys.argv[1:])
