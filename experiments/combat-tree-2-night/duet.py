"""Controlled generation receipts on public offers, balanced by the preassigned order."""
from crossgift import *
def series(n):
    start=disjoint(n,13800)
    assert set(start).isdisjoint(r['seed']for r in get('relay-end/lock.json')['items'])
    return [dict(seed=k,init=True,control=dict(enc='LAGAVULIN_MATRIARCH_BOSS',remove=[],add=[['StrikeIronclad',1],
         ['DefendIronclad',1],['Uppercut',0],['Stomp',0],['Taunt',0],['Taunt',1],['InfernoCard',0],['Bully',0],
         ['CrimsonMantle',0],['InfernalBlade',1]],potions=['ColorlessPotion']))for k in start]
def check(tag='v49',dst='duet',n='192'):
    ready51();w=register()
    group=series(int(n));rows=[]
    keep(dst+'/lock.json',dict(items=group,tag=tag,hash=pin(HOME/'duet.py'),role='controlled Monster flag',
          act='When Blade in hand, alternate order with drink, then execute free cards if allowed. Choose by visible policy only.'))
    with closing(gates8.Probe('g3'))as p,observe(tag)as u:
        for i,r in enumerate(group):
            path=dst+'/'+str(i)+'.gz'
            if not (OUT/path).exists():
                guard()
                f,=p(**r);g=enter51(f);s=g.init
                steps=[];row=dict(i=i,first=i%2,blade=0,offered=0,accepted=0,both=0,extra=0,commands=0)
                v=dict(initial=f,steps=steps,row=row,ok=False)
                def act(a):
                    nonlocal s,f
                    m=w.compare8(g,s,u,f);t=m[a]
                    q=dict(a=a,s=s,choices=sorted(m),index=t,detail=f['detail'][t]);steps.append(q)
                    prev=f
                    f,=p(actions=[t]);q['frame']=f
                    if a==82:
                        den,n,*law=map(int,u.call(g,'compress',s,a))
                        assert len(law)==2*n and len(set(law[::2]))==n and sum(law[1::2])==den==124950
                        q['law']=law
                    s,c,num,d=ferryhard.visible(g,s,a,u,prev['board']['hp'],f)
                    assert s and 0<num<=d
                    q.update(paid=c,num=num,den=d)
                    if a==82:assert num==1 and d==124950
                    if a==blade:assert num==1 and d==33
                    if a==93:row['extra']+=1
                    row['commands']+=1
                try:
                    m=w.compare8(g,s,u,f)
                    blade=1+4*g.names.index('InfernalBlade+')
                    if blade in m:
                        row['blade']=1
                        for a in ([82,blade]if i%2 else[blade,82]):
                            act(a)
                            if a==82:
                                row['offered']=1
                                response=int(u.call(g,'resolve',s)[0])
                                row['accepted']=int(response!=101);act(response)
                        row['both']=int(s[386]!=0)
                        for _ in range(6):
                            m=w.compare8(g,s,u,f)
                            if s[27]:
                                act(min(x for x in m if 65<=x<=81))
                                continue
                            todo=[q for q in ([93,88]if (i//2)%2 else[88,93])if q in m]
                            if not todo:break
                            act(todo[0])
                        w.compare8(g,s,u,f)
                    v['ok']=True
                except Exception:
                    v['error']=traceback.format_exc()[-1250:];print(i,v['error'],flush=True)
                save(path,v)
            v=get(path)
            assert v['ok'],i
            rows.append(v['row'])
    print(Counter({k:sum(q[k]for q in rows)for k in rows[0]}))
    table('DUET.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
