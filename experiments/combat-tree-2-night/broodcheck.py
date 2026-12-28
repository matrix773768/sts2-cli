"""Two small conditional samples. Host split in a draw, and reuse with no arrow."""
from flightfix import *
def cases(n):
    v=[]
    for j,offset in enumerate((24200,26300)):
        extra=[['HellraiserCard',1],['Bludgeon',1]]if j==0 else[['TrickShot',0],['Bolas',0]]
        for seed in disjoint(n,offset):
            v.append(dict(seed=seed,init=True,control=dict(enc='PHROG_PARASITE_ELITE',remove=[0]*8,add=extra+[['StrikeIronclad',1]]*4)))
    keys={x['seed']for x in v};assert len(keys)==2*n
    for f in sorted(OUT.glob('*/lock.json')):
        if f.parent.name.startswith('bundle-'):continue
        assert keys.isdisjoint(q.get('seed')for q in get(f).get('items',[]) if type(q)==dict),f
    return v
def run(dst='bundle-54',label='BUNDLE',n='96'):
    w=ready60();n=int(n);zs=cases(n)
    keep(dst+'/lock.json',dict(items=zs,tag='v54',code=pin(HOME/'broodcheck.py'),
         rule='If possible Bludgeon end then power, up to two Strikes, end. If Trick and Bolas play Trick twice, Bolas, end.'))
    rows=[]
    with closing(gates8.Probe('g3'))as pr,observe('v54')as u:
        for i,r in enumerate(zs):
            guard();path=OUT/dst/(str(i)+'.gz')
            if not path.exists():
                f,=pr(**r);g=begin(f);s=g.init
                row=dict(i=i,arm=i//n,active=0,steps=0,spawn=0,again=0,hit=-1,den=0,num=0)
                steps=[];v=dict(init=f,steps=steps,ok=False,row=row)
                def use(a):
                    nonlocal f,s
                    m=w.compare8(g,s,u,f);act=m[a]
                    q=dict(a=a,s=s,index=act);steps.append(q)
                    nf,=pr(actions=[act]);q['frame']=nf
                    s,fee,b,d=w.edge8(g,s,a,u,s[123],nf);assert s and 0<b<=d
                    q.update(num=b,den=d,paid=fee);f=nf
                    row['steps']+=1
                try:
                    m=w.compare8(g,s,u,f)
                    if i<n:
                        assert g.names[4:6]==['Bludgeon+','HellraiserCard+']
                        if 17 in m:
                            use(17);use(0)
                            if 21 in w.compare8(g,s,u,f):
                                use(21);row['active']=1
                                for _ in range(2):
                                    if 1 in w.compare8(g,s,u,f):use(1)
                                assert s[165]and s[15]==1
                                use(0)
                                row.update(den=steps[-1]['den'],num=steps[-1]['num'])
                                if s[15]>=2:
                                    h=[*s[3:6],s[60]]
                                    row.update(spawn=1,again=int(min(h)<18),hit=h.index(min(h)) if min(h)<18 else -1)
                    else:
                        assert g.names[4:6]==['TrickShot','Bolas']
                        if 17 in m and 21 in m:
                            row['active']=1
                            hp=s[3];use(17)
                            assert s[3]==hp-12 and 17 in w.compare8(g,s,u,f)and s[371:373]==(1,3)
                            use(17);assert s[3]==hp-12 and 17 not in w.compare8(g,s,u,f)
                            use(21);assert s[3]==hp-15 and s[372]==2
                            use(0);assert 21 in w.compare8(g,s,u,f)
                            row['again']=1
                    w.compare8(g,s,u,f)
                    v['ok']=True
                except Exception:
                    v['error']=traceback.format_exc()[-1240:];print(i,v['error'],flush=True)
                save(path,v)
            v=get(path);assert v['ok'],i
            rows.append(v['row'])
    for arm in range(2):
        group=[x for x in rows if x['arm']==arm]
        print(arm,[sum(x[k]for x in group)for k in ['active','steps','spawn','again']],Counter(q['hit']for q in group))
    assert sum(r['again']for r in rows[:n])>0 and sum(r['again']for r in rows[n:])>0
    table(label+'.csv',rows)
if __name__=='__main__':run(*sys.argv[1:])
