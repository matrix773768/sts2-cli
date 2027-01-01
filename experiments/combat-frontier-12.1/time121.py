"""Timeline of observed facts. Internal ids are used only by offline readers."""
from pay121 import *
def datebook(trace,at=0):
    rows=trace['trail'];last=trace.get('nodes',[])
    anchors=[*rows,*(last[:1]if last else [])]
    marks=[];log=[];ticks=0
    for i,r in enumerate(rows[at:],at):
        for c,ev,ids in r['cuts']:
            log.extend(ev)
            ticks+=1
            marks.append(dict(h=ticks,action=i,C=c,Cids=ids,Cpos=len(log),D=None,Dpos=None))
        log.extend(r['events'])
        if r['cuts']and i+1<len(anchors):
            d=anchors[i+1]
            if d['b']and d['m']and any(a!=d['masked']for a in range(len(d['m']))):
                marks[-1].update(D=d['b'],Dpos=len(log),Dids=d['ids'],step=i+1)
    return dict(clock=121,events=log,marks=marks,origin=anchors[at]if at<len(anchors)else None,
                end=trace.get('end'),path=anchors[at:])
def window(line,h,phase='D'):
    if h not in (1,2,4) or phase not in ('C','D'):raise ValueError('invalid clock')
    if line.get('clock')!=121 or 'marks'not in line:return None
    return next((z for z in line['marks']if z['h']==h and z[phase]),None)
def dealer(e):
    return int(e[4].rsplit('#',1)[1]) if e[0]=='player'and e[4].startswith('enemy:')and '#'in e[4]else None
def identity(e):
    return e['kind'][11:-2]
def down(e,who,kind):
    return e[0]==kind and e[5]==who and e[1]>0 and e[2]<=0
def roster(obs):
    return {k:x for k,x in zip(obs['ids'],obs['b']['enemies'],strict=True)}
def target(line,h,i,j=None,phase='D'):
    cut=window(line,h,phase)
    if cut is None:return dict(status='T'if line.get('end')is not None else 'missing',terminal=line.get('end'))
    base=line['origin'];en=base['b']['enemies']
    if not distinct(base['b'],i)or j is not None and (not distinct(base['b'],j)or i==j):return dict(status='ambiguous')
    a=base['ids'][i];b=base['ids'][j]if j is not None else None
    stop=cut[phase+'pos'];ev=line['events'][:stop]
    first=next((k for k,e in enumerate(ev)if down(e,a,identity(en[i]))),None)
    seen=roster(dict(ids=cut[phase+'ids'],b=cut[phase]))
    later=seen.get(a);other=seen.get(b)
    steps=line['path'][:cut['action']-base.get('i',0)+1]
    group=[roster(x) for x in steps]+[seen]
    birth=set(base['ids'])
    new=sorted(set().union(*(set(x)for x in group))-birth)
    history=[(x[a]['kind'],x[a]['hp'])if a in x else None for x in group]
    departure=next((k for k,x in enumerate(history)if x is None or x[1]>=1000000),None)
    dead=next((k for k,x in enumerate(history)if x and x[1]<=0),None)
    returned=dead is not None and any(x and 0<x[1]<10**6 for x in history[dead+1:])
    phasechange=any(x and x[0]!=en[i]['kind']for x in history)
    if first is None and (dead is not None or departure is not None):
        return dict(status='exit-uncertain',history=history,exit=departure,new=new)
    hits=[(k,e)for k,e in enumerate(ev)if dealer(e)is not None]
    subset=[(k,e)for k,e in hits if first is not None and k>first]
    chosen=[e for k,e in subset if dealer(e)==b and b is not None]
    launches=[e for k,e in enumerate(ev)if e[0]=='launch121'and e[5]==b and first is not None and k>first]
    success=first is not None and (b is None or living(other) if other else b is None)
    return dict(status='observed',a=a,b=b,first=first,exit=departure,revival=returned,phase=phasechange,
        live=bool(later and living(later)),other=bool(other and living(other)),new=new,history=history,
        intent=other['attack']if other else None,ability=other['intent']if other else None,
        attacks=sum('Attack'in e[4]for e in launches),moves=len(launches),hits=len(chosen),
        amount=sum(e[6]for e in chosen),blocked=sum(e[7]for e in chosen),all=sum(e[6]for k,e in hits),
        after=sum(e[6]for k,e in subset),absorb=sum(e[7]for k,e in hits),cost=flow(ev),success=bool(success))
def power(line,h,name,phase='D'):
    cut=window(line,h,phase)
    if cut is None:return dict(status='T'if line.get('end')is not None else 'missing',terminal=line.get('end'))
    v=cut[phase];ev=line['events'][:cut[phase+'pos']]
    prev=dict(line['origin']['b']['powers']).get(name,0)
    val=dict(v['powers']).get(name,0)
    changes=[[i,e[0],e[3],e[6]] for i,e in enumerate(ev)
             if e[0]in ('tick121','spend121','growth121','applied121')and (e[4]==name or e[0]=='growth121'and name=='Strength')]
    growth=[x for x in changes if x[1]=='growth121']
    reason='active'if val>0 else 'consumed'if any(e[1]=='spend121'for e in changes)else 'expired'if any(e[1]=='tick121'for e in changes)else 'absent'if not prev else 'removed'
    return dict(status='observed',name=name,phase=phase,h=h,start=prev,stock=val,reason=reason,
         source=changes,trigger=len(growth),increment=sum(x[-1]for x in growth),cost=flow(ev),
         exposed=val>0 and phase=='D' and can_use(line,cut,name),remaining=val if name in ('Frail','Weak')else 'next powered attack'if name=='Vigor'else 'persistent')
def can_use(line,cut,name):
    obs=line['path'][cut['step']-line['origin'].get('i',0)]
    b=obs['b']
    for a,op in enumerate(obs['m']):
        if obs['masked']==a or not op.startswith('PlayCard'):continue
        c=b['hand'][int(op.split('hand_idx: ')[1].split(',')[0])]
        if name in ('Vigor','Strength')and c['card_type']=='Attack'and c['damage']>0:return True
        if name not in ('Vigor','Strength'):return True
    return False
def joint(tab,power,block,reserve):
    if tab['trunc']:return None
    return [w for d,g,e,w,n,ps in tab['live'] if dict(ps).get(power,0)>0 and g>=block and e>=reserve]
def conditional(pr,k,tape,key=None,at=0):
    z=pr(k,tape,2,trace=False,fork=[at,key]if key else None)
    if not z.get('nodes')or z['unresolved']:return None
    out=[]
    for i,x in enumerate(z['nodes']):
        u=x.get('b')
        if not u or u['choice']:continue
        out.append([0,u['block'],u['energy'],moves(z['nodes'],i),0,u['powers']])
    return dict(live=out,trunc=0,tree=sig(z['nodes']))
def wait_turn(pr,k,seq,n):
    seq=seq[:]
    for j in range(n):
        x=pr(k,seq)
        if x.get('end')is not None:break
        if not x.get('nodes')or 'EndTurn'not in x['nodes'][0]['m']:return None
        seq.append(x['nodes'][0]['m'].index('EndTurn'))
    return pr(k,seq,trace=True)
def mechanism():
    guard()
    with closing(Probe())as pr:
        for k,i in [('w0742Elite',11),('w1111Elite',12),('w1111Boss',0),('w1112Boss',0),('w0081Boss',1)]:
            v=read(W/f'events/dev/{k}.gz')
            x=wait_turn(pr,k,v['tape'][:i],5)
            if not x:print(k,'pending');continue
            print(k,len(x['trail']),[([e['hp']for e in s['D']['enemies']],s['D']['powers'])for s in datebook(x,i)['marks']if s['D']],flush=True)
if __name__=='__main__':mechanism()
