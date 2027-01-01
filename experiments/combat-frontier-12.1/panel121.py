"""Real histories. One observation may have many queries but counts only once."""
from time121 import *
from labels121 import outcome
def alive_targets(b):
    return [j for j in range(len(b['enemies']))if distinct(b,j)]
def q5(i,j,h,op='afterDown'):
    return dict(task='Q5',target=i,other=j,window=h,op=op,phase='D',unit='pressure' if op=='afterDown'else 'binary',policy='Plan')
def q6(name,h,op='stock',phase='D'):
    return dict(task='Q6',target=None,other=None,window=h,op=op,subject=name,phase=phase,
        unit='power' if op in ('growth','stock')else 'binary',policy='Plan')
def livequery(name,h):
    return dict(q6(name,h,'joint'),limit=2,block=5,reserve=1,policy='Plan then open')
def at_phase(line,q,local=None):
    name=q.get('subject');h=q['window'];phase=q['phase'];op=q['op']
    if q['task']=='Q5':
        r=target(line,h,q['target'],q['other'],phase)
        if r['status']!='observed':return outcome(None,status=r['status'])
        event=dict(afterDown=r['success'],defeated=r['first']is not None,returning=r['revival'],entry=bool(r['new']),
            stillReady=r['other'] and r['ability'] is not None,launch=r['hits']>0)[op]
        return outcome(event,r['amount']if op=='afterDown'else 1)
    r=power(line,h,name,phase)
    if r['status']!='observed':return outcome(None,status=r['status'])
    if op=='joint':
        if not local:return outcome(None,status='unresolved')
        v=joint(local,name,q['block'],q['reserve'])
        if v is None:return outcome(None,status='unknown')
        return outcome(bool(v),1,witness=v[0]if v else None)
    if op=='growth':return outcome(r['increment']>0,r['increment'])
    if op=='stock':return outcome(r['stock']>0,r['stock'])
    event=dict(used=r['reason']=='consumed',expiry=r['reason']=='expired',available=r['exposed'],trigger=r['trigger']>0)[op]
    return outcome(event,1)
def public_tasks(b,phase='M'):
    ids=alive_targets(b);qs=[]
    if ids:
        a=ids[0]
        if len(ids)>1:
            for h in (1,2,4):qs.append(q5(a,ids[1],h))
            qs.extend([q5(a,ids[1],2,'stillReady'),q5(a,ids[1],2,'launch')])
        qs.extend(q5(a,None,2,x)for x in ('defeated','returning','entry'))
    for h in (1,2,4):
        for name in ('Strength','Frail','Weak','Vigor'):
            qs.append(q6(name,h))
    qs.extend([q6('Strength',1,'stock','C'),q6('Strength',2,'growth'),q6('Strength',2,'trigger'),
            q6('Vigor',1,'used'),q6('Vigor',1,'available'),q6('Frail',2,'expiry'),q6('Weak',2,'expiry'),
            livequery('Strength',1)])
    if ids and len(ids)>1:qs.append(q5(ids[1],a,2))
    return qs
def case(line,phase,b,loc,mechanism=False,dev=False):
    qs=public_tasks(b)
    ids=alive_targets(b)
    if dev and len(ids)>=2:qs.append(q5(ids[1],ids[0],4))
    if dev:qs.append(livequery('Strength',2))
    if mechanism:
        for q in qs:q['policy']='forced wait'
    views={}
    labels=[]
    for q in qs:
        i=q['target'];h=q['window'];bound=q['other']
        x=at_phase(line,q,loc.get(h))
        if x['hit']is None:continue
        if q['task']=='Q5':
            tag=(i,bound,h)
            if tag not in views:views[tag]=target(line,h,i,bound)
        labels.append([q,x])
    return labels
def panel(g):
    guard();t=time.monotonic()
    stats=Counter()
    files=sorted((W/f'v4/events/{g}').glob('*'))
    seen=set();used=Counter()
    with closing(Probe('pr4'))as pr:
        for no,p in enumerate(files):
            v=read(p);k=v['id'];trace=v['full'];seq=v['tape'];tr=trace['trail']
            targetfile=W/f'v4/panel/{g}/{p.name}'
            if targetfile.exists():continue
            rows=[];joint_table={};extra=[]
            for j,r in enumerate(tr):
                b=r['b'];pre=seq[:j]
                if not b or sig(b)in seen:continue
                seen.add(sig(b))
                line=datebook(trace,j)
                if not line['marks']:continue
                phase='D'if j==0 or tr[j-1]['cuts']else 'M'
                multi=len(alive_targets(b))>=2
                rare=any(x in dict(b['powers'])for x in ('Vigor','DemonForm','Frail','Weak'))or any('Reattach'in dict(e['powers'])or 'Infested'in dict(e['powers'])for e in b['enemies'])
                if g=='train'and not rare and not multi and phase=='M'and int(sig(b)[:5],16)%12:continue
                local={}
                for h in ((1,2)if g=='dev'else(1,)):
                    z=window(line,h)
                    if z:
                        at=z['step']
                        if at not in joint_table:
                            joint_table[at]=conditional(pr,k,seq[:at])
                        local[h]=joint_table[at]
                def record(mode,u):
                    out=case(line,mode,u,local,dev=g=='dev')
                    if not out:return
                    rows.append(dict(i=j,phase=mode,key=sig(u),labels=out))
                    stats['states']+=1;stats['questions']+=len(out)
                    for q,y in out:
                        if q['window']==2 and(q['op']=='afterDown'or q['op']=='stock'and q['subject']=='Strength'):
                            stats[q['task']+str(y['hit'])]+=1
                record(phase,b)
                if phase=='D'and j:
                    c,_,uid=tr[j-1]['cuts'][-1]
                    if uid==r['ids'] and alive_targets(c)==alive_targets(b):record('C',c)
                # Controlled reveal intervention. First action is always EndTurn.
                if ('Vigor'in dict(b['powers'])or any('Reattach'in dict(x['powers']) and x['hp']==0 for x in b['enemies']))and 'EndTurn'in r['m']:
                    x=wait_turn(pr,k,pre,4)
                    if not x:continue
                    alt=datebook(x,j)
                    if not alt['marks']:continue
                    ys=case(alt,phase,b,{},mechanism=True,dev=g=='dev')
                    # Include the observed return as a query even if nobody else is presently live.
                    for h in (1,2,4):
                        z=window(alt,h)
                        if not z:continue
                        for ix,e in enumerate(b['enemies']):
                            if e['hp']==0 and 'Reattach'in dict(e['powers']):
                                unit=r['ids'][ix]
                                later=roster(dict(ids=z['Dids'],b=z['D'])).get(unit)
                                ys.append([dict(q5(ix,None,h,'returning'),policy='forced wait'),outcome(bool(later and living(later)),1)])
                    if ys:extra.append(dict(i=j,phase=phase,key=sig(b),labels=ys,trace=x))
            save(targetfile,dict(rows=rows,id=k,donor=v['donor'],local=joint_table,extra=extra))
            if no%50==0:guard(False);print(g,no,stats,time.monotonic()-t,flush=True)
    print(g,stats,time.monotonic()-t)
if __name__=='__main__':panel(sys.argv[1])
