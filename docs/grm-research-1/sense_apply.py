"""Prospective query setup and frozen controller for the multiple-effect development study."""
from sense_learn import *
ARMS='independent nearest single clear drop0 drop1 drop2 zero first second'.split()
KEYS=both('Bash Uppercut Taunt Thunderclap Squash Tremble Anger StrikeIronclad')
GROUPS=['guard','credit','three','stack']
def public():
    deck=js(V/'face.json');rng=np.random.default_rng(247993)
    def rn(a,b):return int(rng.integers(a,b+1))
    def draw(labels):return str(rng.choice(labels.split()))+'+'*rn(0,1)
    cases=[];seen=set()
    for panel,entries in [('old',KEYS),('new',NEW)]:
        for name in entries:
            for field in GROUPS:
                for j in range(9):
                    a=draw('RageCard');b=draw('Pounce')
                    c=draw('Bully Dominate MoltenFist Dismantle')
                    h=draw('Dash IronWave DefendIronclad Impervious')
                    e=draw('Bully Dominate TwinStrike IronWave')
                    if field=='guard':pool=[a,name,c,h,e]
                    if field=='credit':pool=[b,name,draw('Dominate'),h,e]
                    if field=='three':pool=[a,b,name,c,h]
                    if field=='stack':pool=[a,draw('RageCard')if j%2 else b,name,draw('Bully MoltenFist IronWave'),draw('Dominate TwinStrike Impervious')]
                    if j%3==0:rng.shuffle(pool)
                    elif j%3==1:pool[1],pool[3]=pool[3],pool[1]
                    else:pool[2],pool[4]=pool[4],pool[2]
                    x=[rn(3,6),rn(27,80),rn(0,27),rn(0,5),rn(0,4),rn(0,4),0,0,0]
                    p=[rn(3,7),rn(11,22)]
                    seed=97551000+len(cases)
                    h=[deck[k]for k in pool]
                    commands=[bridge.cmd(seed,w,x)for w in (h[:3],h[:4],h[:3]+[h[4]])]
                    spec=raw([sorted(pool),x])
                    assert spec not in seen
                    seen.add(spec)
                    cases.append(dict(panel=panel,field=field,form=name,trial=j,names=pool,x=x,pressure=p,commands=commands))
    return cases
def identity():
    assert not (V/'new.gz').exists()
    cases=public()
    assert len(cases)==1152 and all(len(c['commands'])==3 for c in cases)
    names='sense_multi.py sense_data.py sense_learn.py sense_apply.py sense_grade.py MULTIPLE.md native-lock.json tabletop.py'.split()
    h=put('multiple-plan.json',dict(inputs={k:fh(V/k)for k in ['face.json','coordinate.json','data.json','old.json']},sources={k:fh(k)for k in names},arms=ARMS,public=put(V/'public.gz',cases),n=len(cases),time=now()))
    print(h)
def receipt():
    m=js('multiple-plan.json')
    assert all(fh(V/k)==v for k,v in m['inputs'].items())
    assert all(fh(k)==v for k,v in m['sources'].items())
    assert m['public']==fh(V/'public.gz')
    return m
def incoming():
    receipt()
    fields,_=anchors()
    probes=list(dict.fromkeys(f['probe']for f in fields))
    rows=capture('new',[([k,q],0,0)for k in NEW for q in probes],97489000)
    result={}
    for k in NEW:
        obtained=[];new=js(V/'face.json')[k][1:]
        for r in rows:
            if r[0][0]!=k:continue
            _,_,_,states=r
            neutral=difference(*states[:2])
            assert neutral==new+[0,0,0],(k,neutral,new)
            obtained.append(read_one(r,fields))
        assert len(obtained)==2
        result[k]=obtained
    print(put(V/'adapt.json',result))
def library(arm):
    face=js(V/'face.json')
    old=js(V/'old.json')
    engine=old['model']
    data=js(V/'adapt.json')
    for symbol in NEW:
        c=face[symbol][1:]
        m=[0]*3
        for i,row in enumerate(data[symbol]):
            if arm=='zero'or (arm=='first'and i==1)or (arm=='second'and i==0):continue
            for j,v in row:m[j]=v
        op=[[voters(c,old['partial'],j,i)for i in range(5)]for j in range(3)]
        engine[symbol]=dict(face=c,start=m,base=[int(c[1]>0),0],rules=op)
    return {face[k][0]:v for k,v in engine.items()}
def shrink(y,arm,basis):
    if arm=='clear':return [0,0,0]
    if arm=='nearest':
        return min(basis,key=lambda z:(sum(i!=j for i,j in zip(y,z)),penalty(y,z)))
    if arm=='single'and np.count_nonzero(y)>=2:
        j=int(np.argmax(y))
        return [v if i==j else 0 for i,v in enumerate(y)]
    if arm.startswith('drop'):return [0 if i==int(arm[-1])else v for i,v in enumerate(y)]
    return y
def generate_tree(x,acts,arm,basis):
    tracks={};trackinfo={};trans=0
    def walk(t,y,p):
        nonlocal trans
        tracks[p]=t;trackinfo[p]=y
        e,h,a,b,s,d,life=t
        if not h:return
        for i,m in enumerate(acts,1):
            if str(i)in p:continue
            (cost,damage,shield,buff),z=predict(y,m,t)
            trans+=1
            assert min(cost,damage,shield)>=0
            if cost>e:continue
            after=[e-cost,max(0,h-max(0,damage-a)),max(0,a-damage),b+shield,s+buff,d,life]
            walk(after,shrink(z,arm,basis),p+str(i))
    walk(x[:6]+[70],[0,0,0],'')
    return tracks,trackinfo,trans
def choose(trees,p,h):
    def reward(t):return h-t[1]-2*max(0,p-t[3])*int(t[1]>0)
    actions=[min(t,key=lambda seq:(-reward(t[seq]),len(seq),seq))for t in trees]
    values=[reward(t[seq])for seq,t in zip(actions,trees)]
    return [int(np.argmax(values)),actions,values]
def deliver():
    m=receipt()
    assert not (D/'turn/multiple/test').exists()
    states=js(V/'data.json')['witness'];basis=[list(z)for _,z in states]
    cases=unpack(V/'public.gz')
    meta={}
    for arm in ARMS:
        start=time.perf_counter()
        bank=library(arm)
        envelopes=[];count=0;nodes=0
        for j,row in enumerate(cases):
            if row['panel']=='old'and arm in ('zero','first','second'):continue
            paths=[];store=[]
            for cmd in row['commands']:
                x,y,ops=generate_tree(row['x'],[bank[k]for k in cmd[14:]],arm,basis)
                paths.append(x);store.append(y);count+=ops;nodes+=len(x)
            moves=[choose(paths,p,row['x'][1])for p in row['pressure']]
            envelopes.append([j,paths,store,moves])
        dest=V/'pred'/(arm+'.gz')
        meta[arm]=dict(n=len(envelopes),calls=count,nodes=nodes,weights=put(V/'pred'/(arm+'.json'),bank),digest=put(dest,envelopes),duration=time.perf_counter()-start)
        print(now(),arm,nodes,flush=True)
        safety()
    print(put('multiple-lock.json',dict(plan=fh('multiple-plan.json'),new=fh(V/'new.gz'),adapt=fh(V/'adapt.json'),predictions=meta,at=now())))
if __name__=='__main__':
    method=sys.argv[1]
    with job('multi-'+method):{'lock':identity,'new':incoming,'deliver':deliver}[method]()
