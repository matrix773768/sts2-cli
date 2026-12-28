"""The two orders each exercise status renewal, exhaustion and independent redraw."""
from outpost import *
def cases(n):
    seeds=disjoint(n,20900)
    for key in ('relay-end','duet','wash','lottery'):
        assert set(seeds).isdisjoint(x['seed']for x in get(key+'/lock.json')['items'])
    return [dict(seed=k,init=True,control=dict(enc='LAGAVULIN_MATRIARCH_BOSS',remove=[0]*8,
           add=[[v,0]for v in ['AshenStrike','MoltenFist','Pillage','Thunderclap']]+[['InfernalBlade',1],['ExpectAFight',1]]))
           for k in seeds]
def check(dst='cut-test',n='640',tag='v51',label='CUT'):
    w=ready57();zs=cases(int(n))
    keep(dst+'/lock.json',dict(items=zs,code=pin(HOME/'cuttest.py'),tag=tag,
        rule='On two-card opening alternate order. On even pair index play the granted duplicate after the combo if legal. Then end turn.'))
    rows=[]
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(zs):
            guard()
            path=OUT/dst/(str(i)+'.gz')
            if not path.exists():
                f,=pr(**r)
                g=begin(f)
                s=g.init;steps=[]
                row=dict(i=i,order=i%2,active=0,steps=0,ticket=0,duplicate=0,shared=0,played=0,redrew=0)
                v=dict(init=f,steps=steps,ok=False,row=row)
                def use(a):
                    nonlocal f,s
                    m=w.compare8(g,s,u,f);act=m[a]
                    q=dict(a=a,s=s,index=act);steps.append(q)
                    nf,=pr(actions=[act]);q['frame']=nf
                    s,fee,b,d=w.edge8(g,s,a,u,s[123],nf)
                    assert s and 0<b<=d
                    q.update(num=b,den=d,paid=fee)
                    f=nf
                    if a==blade:assert (b,d)==(1,33)
                    row['steps']+=1
                try:
                    blade,plan=[1+4*g.names.index(j)for j in ['InfernalBlade+','ExpectAFight+']]
                    m=w.compare8(g,s,u,f)
                    if blade in m and plan in m:
                        row['active']=1
                        for a in ([blade,plan]if i%2==0 else[plan,blade]):use(a)
                        m=w.compare8(g,s,u,f)
                        row['ticket']=s[139]
                        if s[139]in(2,17,20,29):
                            row['duplicate']=1
                            c=list(w.wire6.catalog().values())[s[139]-1]
                            j=g.data.index(c)
                            row['shared']=int(sum((s[0]>>(8*k))%256 for k in [j,len(g.data)])==2)
                            if i//2%2==0 and 88 in m:
                                row['played']=1
                                use(88)
                            if not s[27]:
                                use(0)
                                row['redrew']=1
                                w.compare8(g,s,u,f)
                    v['ok']=True
                except Exception:
                    v['error']=traceback.format_exc()[-1360:];print(i,v['error'],flush=True)
                save(path,v)
            v=get(path)
            assert v['ok'],i
            rows.append(v['row'])
    print({j:sum(x[j]for x in rows)for j in rows[0]})
    table(label+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
