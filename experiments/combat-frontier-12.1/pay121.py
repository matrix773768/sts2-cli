"""Finite local native decision space ending only at C or actual victory."""
from observe121 import *
def living(e):return 0<e['hp']<10**6
def entity(e):return sig(e)
def distinct(b,j):
    return 0<=j<len(b['enemies']) and living(b['enemies'][j]) and list(map(entity,b['enemies'])).count(entity(b['enemies'][j]))==1
def initial(q):
    return next((i for i,e in enumerate(q['enemies'])if distinct(q,i)),None)
def branch(n,i):
    path=[]
    while i:path.append(n[i]);i=n[i]['p']
    return path[::-1]
def issue(n,i):
    # Unknown draws and random player actions lie outside this pre-reveal policy.
    # A random settlement after an eligible prefix is not silently discarded.
    if i.get('pass')or i.get('stop')=='hive':return True
    while 'p'in i:
        i=n[i['p']]
        if i.get('pass'):return True
    return False
def compact(z,uid):
    n=z['nodes'];start=n[0];b=start['b'];uidpos=start['ids'].index(uid)
    hp=b['enemies'][uidpos]['hp']
    leaves=[];inter=[];exclude=Counter();unresolved=[]
    for j,y in enumerate(n):
        path=branch(n,j);tape=[u['a']for u in path]
        events=[e for u in path for e in u['events']]
        if 'stop'in y or 'error'in y:
            exclude[y.get('stop','error')]+=1
            if issue(n,y) or 'error'in y:unresolved.append(tape)
            continue
        paid,heal=flow(events)
        if 'b'in y:
            if not y['b']['choice'] and not any(v['pass']for v in path):
                q=y['b'];pos=y['ids'].index(uid)if uid in y['ids']else None
                if pos is None or not living(q['enemies'][pos]):continue
                e=q['enemies'][pos]
                inter.append([hp-e['hp'],q['block'],q['energy'],tape,paid,q['powers']])
            continue
        end=y.get('end');win=end is not None
        if win and end<=0:
            exclude['death']+=1;continue
        hp1=end if win else y['c']['hp']
        assert b['hp']-paid+heal==hp1,(events,hp1,b['hp'])
        # Reach the checkpoint by the end of the player's action segment.
        # Terminal victory cannot substitute for damage to the named instance.
        before=next((u['p'] for u in path if u['pass']),None)
        if before is not None:
            obs=n[before];board=obs['b'];prior=branch(n,before)
            if uid in obs['ids']:
                left=board['enemies'][obs['ids'].index(uid)]['hp']
            else:left=None
        else:
            board=n[y['p']]['b'];prior=path;left=None
        struck=[e for u in prior for e in u['events'] if e[5]==uid and e[0]==b['enemies'][uidpos]['kind'][11:-2]]
        if left is None or left>=10**6:
            left=0 if any(e[1]>0 and e[2]<=0 for e in struck) else hp
        damage=max(0,hp-max(0,left))
        hits=[e for e in events if e[0]=='player'and e[4].startswith('enemy:')]
        leaves.append(dict(tape=tape,paid=paid,heal=heal,net=paid-heal,damage=damage,block=board['block'],
            energy=board['energy'],end=end,to=hp1,events=events,attack=sum(e[6]for e in hits),absorbed=sum(e[7]for e in hits),
            selfpay=sum(max(0,e[1]-e[2])for e in events if e[0]=='rep9d_hp'and e[3].startswith('card:')),
            c=sig(y['c'])if not win else None))
    return dict(leaves=leaves,live=inter,unknown=unresolved,trunc=z['unresolved'],exclude=exclude,n=len(n),tree=sig(n))
def minimum(tab,d):
    feas=[r for r in tab['leaves']if r['damage']>=d]
    best=min(feas,key=lambda v:(v['paid'],len(v['tape']),v['tape']),default=None)
    status='truncated'if tab['trunc']else 'uncertain'if tab['unknown']and(not best or best['paid']>0)else 'infeasible'if best is None else 'proved'
    return [status,best]
def parts(a,b,c):
    aa,ab,ba,bb=c
    ds=[ba-bb,aa-ba,aa-ab,ab-bb]
    assert sum(ds[:2])==sum(ds[2:])==aa-bb
    return ds,a-b+aa-bb
def four(sides,off):
    a,b=sides
    hp=[s['hp']for s in sides];cap=max(1,min(hp)-off);d=[max(0,n-cap)for n in hp]
    result=[minimum(s['supply'],threshold)for s in sides for threshold in d]
    out=dict(d=d,cap=cap,result=result,offset=off)
    ok=[1 if v=='proved'else 0 if v=='infeasible'else None for v,r in result]
    if all(ok):
        out['status']='complete';cost=[r['paid']for v,r in result];out['cost']=cost
        out['parts'],out['total']=parts(a['pre'][0],b['pre'][0],cost)
    elif any({ok[i],ok[2+i]}=={0,1}for i in [0,1]):out['status']='flip'
    elif None in ok:out['status']='unknown'
    else:out['status']='infeasible'
    return out
def side(pr,r,act,key,depth=2,target=None):
    k=r['id'];pre=r['prefix'];step=len(pre);fork=[step,key]
    z=pr(k,pre+act,depth=depth,pay=True,trace=True,fork=fork)
    if 'error'in z:return dict(reason=z['error'])
    cut=[c for u in z['trail'][step:]for c in u['cuts']]
    root=z['trail'][step];end=z['trail'][-1]
    assert sig(root['b'])==r['root']
    if target is None:target=initial(root['b'])
    if target is None or not distinct(root['b'],target):return dict(reason='unbound')
    uid=root['ids'][target]
    if end['m'][end['a']]!='EndTurn':return dict(reason='commitment changed')
    events=list(flatten(z['trail'][step:]))
    obj=dict(id=k,side=act,uid=uid,target=target,root=r['root'],key=key,at=step,
        pre=flow(events),events=events,terminal=z['end'],m=end['b'],mids=end['ids'],cuts=cut)
    if z['end']is not None:return dict(obj,reason='T')
    if len(cut)!=1:return dict(obj,reason='wrong clock')
    d=z['nodes'][0]
    if uid not in d['ids']or not living(d['b']['enemies'][d['ids'].index(uid)]):return dict(obj,reason='A retired')
    assert root['b']['hp']-obj['pre'][0]+obj['pre'][1]==d['b']['hp']
    foe=d['b']['enemies'][d['ids'].index(uid)]
    return dict(obj,d=d,hp=foe['hp'],supply=compact(z,uid))
def replay(pr,r,key,side,wit):
    seq=r['prefix']+side['side']
    x=pr(r['id'],seq+wit['tape'],trace=True,fork=[r['step'],key])
    assert 'error'not in x
    entries=x['trail'][len(seq):]
    ev=[];cut=None
    for y in entries:
        if y['cuts']:
            cut=y['cuts'][0];ev.extend(cut[1]);break
        ev.extend(y['events'])
    assert (sig(cut[0])if cut else None)==wit['c']
    assert x['end']==wit['end']if not cut else True
    assert wit['events']==ev,(r['root'],wit,ev)
    return sig([seq,wit['tape'],ev])
def rectangle(pr,r,key,offset):
    sides=[side(pr,r,word,key,target=r.get('target_index'))for word in r['actions']]
    if any('reason'in x for x in sides):return dict(sides=sides,status='absent')
    result=four(sides,offset)
    result['replay']=[replay(pr,r,key,sides[i//2],x) if x else None for i,(_,x) in enumerate(result['result'])]
    return dict(result,sides=sides)
def run(limit='52'):
    guard()
    assert parts(5,0,[6,10,3,9])[1]==2
    jobs=read(F/'pairs/dev.json')[:int(limit)]
    start=time.monotonic()
    with closing(Probe())as pr:
        for i,r in enumerate(jobs):
            dest=W/f"paid/base/{r['root']}.gz"
            if dest.exists():continue
            key=1300000000000000+1000*i
            res=rectangle(pr,r,key,3)
            save(dest,dict(r=r,key=key,**res))
            if not i%10:guard(False)
    print(len(jobs),time.monotonic()-start)
    count('base')
def count(pool):
    a=[read(p)for p in (W/'paid'/pool).glob('*.gz')]
    good=[x for x in a if x['status']=='complete']
    print(pool,Counter(x['status']for x in a),len(good),sum(any(x['parts'])for x in good),[sum(x['parts'][i]!=0 for x in good)for i in range(4)])
if __name__=='__main__':run(*sys.argv[1:])
