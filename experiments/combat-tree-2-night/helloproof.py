"""After-action auditor. Toll-free pre-hand choice, all menus and joint draws."""
from greet import *
from coldframe import audit,receipt,prior
from northproof import request,mandatory
def law(u,g,s,row,target):
    a=row['a'];assert target and a==0 and s[375]
    # Expand the ordinary hand distribution using both math readers. In
    # the independent recomposition erase the actual common grant first,
    # then sum every matching origin. No conditioning on hidden positions.
    v=list(s);v[375]=0
    c,draw,turn,d,opts=u.step(g,v,0)
    assert c==row['paid'] and draw<=9 and turn and sum(n for n,t in opts)==d
    common=('BodySlam Breakthrough Cinder Headbutt IronWave MoltenFist PerfectedStrike PommelStrike SetupStrikeCard SwordBoomerang Thunderclap TwinStrike Anger Armaments BloodWall Taunt Havoc ShrugItOff Tremble TrueGrit').split()
    pre={}
    for name in common:
        k=g.names.index(name)
        if not ((target[0]>>POS[k])%(1<<WIDTH[k])):continue
        w=list(target);w[0]-=1<<POS[k];w[375]=0
        if name in ('PerfectedStrike','PommelStrike','SetupStrikeCard','TwinStrike'):w[170]-=1
        pre[tuple(w)]=name
    q=sum(n for n,t in opts if t in pre)
    assert q>0 and q*row['den']==row['num']*d*20
    return len(opts)*20
def inspect(w,h,u,r,v,pr,obs):
    first=v['facts'];opening=r['frame'];index=toolbox(opening)
    setup=[]if index is None else [index]
    assert setup==[q['index']for q in v['tool']]
    tape=setup+[q['index']for q in v['steps']]
    cmd=receipt(r,v)
    fram=pr(**cmd,actions=tape,history=True);prior(fram[0])
    other=obs(**cmd,actions=tape)
    for x,y in zip(other,fram,strict=True):
        assert x=={k:y[k]for k in x}and set(y)-set(x)<={'pet'}
    if setup:
        assert fram[0]==v['tool'][0]['opening']and not fram[1]['paid']
        assert fram[0]['board']['hp']==fram[1]['board']['hp']
        assert other[0]==opening
        assert opening['board']['choice']['options'][index][0]in [c['kind']for c in first['board']['hand']]
        fram=fram[1:]
    else:assert other[0]==opening
    res=audit(v,first,fram)
    g=make(first);assert v['initial']==json.loads(raw(dict(state=g.init,code=g.code)))
    total=active=lawcount=discount=high=0
    for j,t in enumerate(v['steps']):
        s=tuple(t['s']);a=t['a'];nf=fram[j+1]
        m=w.compare8(g,s,u,fram[j])
        assert sorted(m)==t['choices']and t['index']==m[a]
        target=tuple(v['steps'][j+1]['s'])if j+1<len(v['steps'])else None
        if s[375]and target and not a:
            total+=law(u,g,s,t,target);active+=1
        elif a==82 and s[29]==52:
            z,c,n,d=w.edge8(g,s,a,u,s[123],nf)
            assert z==target and c==t['paid']and n*t['den']==d*t['num']
            assert list(map(int,u.call(g,'compress',s,a)))==t['law']
            lawcount+=1
        else:
            c,_,_,d,seq=u.step(g,s,a);assert sum(n for n,x in seq)==d
            assert c==t['paid']+128*int(not target and not v['won'])
            q=sum(n for n,x in seq if x==target or (not target and (not x[123] or not any(x[k]for k in [3,4,5,60]))))
            assert q>0 and q*t['den']==d*t['num'],(j,a,q,d)
        discount+=int(183<=a<=198)
        high+=int(a>=129)
    head,_,z=request(h,v,r,r['key'],v['arm'])
    return dict(**res,toolbox=len(setup),commands_including_toolbox=len(tape),high=high,discount=discount,offers=lawcount,
                generated=active,atoms=total,D2=head[0]['D2'],D3=head[0]['D3'],trials=z['probes'],raw=z['raw'],ms=v['whole']/1e6)
def check(dst='hello4',label='HELLO'):
    w=readyh();info=get(dst+'/plan.json');tag=info['tag'];rows=[]
    assert info['proof']==pin(executable(tag))
    with service(tag)as h,observe(tag)as u,closing(Life())as pr,closing(gates8.Probe('g3'))as obs:
        for k in info['keys'].split(','):
            r=fresh(AREA)[k]
            for a in info['arms'].split(','):
                guard();v=get(dst+'/'+k+'-'+a+'.gz');assert v['ok']
                q=inspect(w,h,u,r,v,pr,obs)
                print(k,a,q['paid'],q['commands'],q['atoms'],flush=True)
                rows.append(dict(key=k,arm=a,**q))
    print({k:sum(q[k]for q in rows)for k in ['commands','toolbox','decisions','high','discount','offers','generated','atoms']})
    table(label+'.csv',rows)
if __name__=='__main__':check(*sys.argv[1:])
