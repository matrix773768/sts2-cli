"""Independent product expansion and versioned native card-set survey."""
from greet import *
def cases(n):
    seeds=disjoint(n,32700)
    for f in ['rush2-test','control55','bundle-54','cut2','relay-end','duet','wash','lottery']:
        assert set(seeds).isdisjoint(q['seed']for q in get(f+'/lock.json')['items'])
    deck=[[v,0]for v in ('StrikeIronclad','DefendIronclad','Bash','Spite','FightMe','HelloWorldCard')]+[['StrikeIronclad',1]]
    return [dict(seed=k,init=True,control=dict(enc='PHANTASMAL_GARDENERS_ELITE',remove=[0]*10,add=deck))for k in seeds]
def inventory():
    root=LOG/'combat-por-2/run01/build/guarded/simulation/crates/sts2-content/src/cards'
    src=root/'ironclad';files=[src/'specs.rs',root/'v0111.rs',root/'colorless/helpers.rs']
    rawsrc=files[0].read_text('utf8').split('fn ironclad_combat_generatable_specs()')[1].split('\n}')[0]
    thelist=re.findall(r'super::(\w+)::spec\(\)',rawsrc);assert len(thelist)==78
    printed=set()
    for x in thelist:
        f=src/(x+'.rs');files.append(f)
        if 'rarity: CardRarity::Common,'in f.read_text('utf8'):printed.add(x.replace('_',''))
    assert len(printed)==20 and 'bloodletting'in printed and 'taunt'not in printed
    version=(root/'v0111.rs').read_text('utf8')
    assert 'CardId::Bloodletting => s.rarity = R::Uncommon'in version
    assert 's.rarity = R::Common;'in version.split('CardId::Taunt => {')[1].split('}')[0]
    exact=printed-{'bloodletting'}|{'taunt'}
    return dict(members=sorted(exact),sources={str(f.relative_to(root)):pin(f)for f in files})
def cross(g,s,u):
    assert s[375]==1
    base=list(s);base[375]=0
    c,draw,turn,d,opts=u.step(g,base,0)
    actual,_,_,e,ys=u.step(g,s,0)
    assert actual==c and e==20*d and turn
    ref=Counter();got=Counter()
    for n,x in opts:
        for k in list(range(12))+list(range(16,24)):
            v=list(x);v[375]=1;v[0]+=1<<POS[k]
            if g.names[k]in ('TwinStrike','PerfectedStrike','SetupStrikeCard','PommelStrike'):v[170]+=1
            ref[tuple(v)]+=n
    for n,t in ys:got[t]+=n
    assert sum(got.values())==e and ref==got
    return len(ys)
def run(dst='hello-test',tag='h2',n='640'):
    w=readyh();zs=cases(int(n))
    keep(dst+'/lock.json',dict(items=zs,tag=tag,src=pin(HOME/'hellotest.py'),**inventory(),
        rule='Activate whenever dealt, end, try the printed public grant on first legal target. Check the full distribution every 20th active case.'))
    bad=0;active=0
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(zs):
            guard();file=OUT/dst/(str(i)+'.gz')
            if not file.exists():
                f,=pr(**r);g=make(f);s=g.init
                steps=[];row=dict(i=i,active=0,card='',used=0,atoms=0,den=0,num=0)
                v=dict(init=f,steps=steps,row=row,ok=False)
                def use(a):
                    nonlocal s,f
                    m=w.compare8(g,s,u,f);idx=m[a]
                    q=dict(a=a,s=s,index=idx);steps.append(q)
                    nf,=pr(actions=[idx]);q['frame']=nf
                    s,fee,b,d=after(w,g,s,a,u,s[123],nf)
                    assert s and 0<b<=d
                    q.update(num=b,den=d,paid=fee);f=nf
                try:
                    if 169 in w.compare8(g,s,u,f):
                        row['active']=1
                        use(169);assert s[375]==1
                        if active%20==0:row['atoms']=cross(g,s,u)
                        use(0)
                        row.update(num=steps[-1]['num'],den=steps[-1]['den'])
                        h=f['board']['hand'];assert len(h)==6
                        row['card']=h[0]['kind']
                        k=g.slot(h[0]);assert k in list(range(12))+list(range(16,24))
                        assert w.math5.val(h[0])==g.data[k]
                        m=w.compare8(g,s,u,f)
                        if k not in [17,20]:
                            a=next(j for j,i in m.items()if f['detail'][i].startswith('PlayCard { hand_idx: 0,'))
                            use(a);row['used']=1
                            w.compare8(g,s,u,f)
                            if s[27]:use(min(w.compare8(g,s,u,f)))
                    v['ok']=True
                except Exception:
                    v['error']=traceback.format_exc()[-720:]
                    if bad<2:print(i,v['error'],flush=True)
                save(file,v)
            q=get(file);bad+=int(not q['ok']);active+=q['row']['active']
            if u.p.poll()is not None:break
            if i%160==159:print(i+1,active,bad,flush=True)
    assert not bad and i==len(zs)-1
def check(dst='hello-test',title='HELLO-POOL'):
    w=readyh();zs=get(dst+'/lock.json');rows=[]
    with closing(gates8.Probe('g3'))as pr:
        for i,r in enumerate(zs['items']):
            v=get(f'{dst}/{i}.gz');assert v['ok']
            frames=pr(**r,actions=[q['index']for q in v['steps']])
            assert frames==[v['init']]+[q['frame']for q in v['steps']]
            rows.append(dict(v['row'],steps=len(v['steps'])))
    cards={r['card'].lower().removesuffix('card')for r in rows if r['active']}
    print(Counter(r['card']for r in rows))
    print([sum(r[k]for r in rows)for k in ['steps','used','active','atoms']])
    assert sorted(cards)==zs['members']
    table(title+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
