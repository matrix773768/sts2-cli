"""A single projected interpreter for all learned coordinates. No bridge invocation when forecasting."""
from state_fit import *
BASE_ARMS=both(SENSE)
TEST_ARMS=['binary','last','nodouble','nosum','cap4']
NAMES=BASE_ARMS+TEST_ARMS
def init(arm):
    m=js(V/'model.json')
    key=m['anchor']['action'] if arm in TEST_ARMS else arm
    deck=js(V/'face.json')
    learned=m['params']
    derived=js(V/'derived.json')[key]
    code={}
    for k,(i,c,h,b)in deck.items():
        if k in learned:state,dmg,gain=learned[k];mult=1;reset=0
        else:
            n,mult,reset,obs=derived[k]
            state=['linear',m['slope'],n]
            dmg=m['standard'];gain=['linear',0,0]
        # Each card now has an observed projection and a compiled operator. No label or name in the dynamics.
        code[i]=(c,h,b,state,dmg,gain,mult,reset)
    return code
def transition(x,c,arm):
    en,hp,armor,block,s,d,life,z=x
    cost,hit,guard,trans,dmg,buff,mult,reset=c
    assert hp>0 and en>=cost
    if reset:armor=0
    if guard:block+=guard+d
    if hit:
        v=mult*damage(dmg,(hit+s,z))
        hp=max(0,hp-max(v-armor,0));armor=max(0,armor-v)
    s+=update(buff,z)
    y=update(trans,z)
    if arm=='binary':y=min(1,y)
    if arm=='last'and trans[2]>0:y=trans[2]
    if arm=='nodouble'and trans[1]>1:y=z
    if arm=='nosum'and trans[2]>0:y=max(z,trans[2])
    if arm=='cap4':y=min(y,4)
    return en-cost,hp,armor,block,s,d,life,y
def play(cards,x,arm):
    out={};top=0
    def explore(t,k):
        nonlocal top
        out[k]=t[:7];top=max(top,t[7])
        if t[1]:
            for i,a in enumerate(cards,1):
                if a[0]<=t[0]and str(i)not in k:explore(transition(t,a,arm),k+str(i))
    explore((*x[:6],70,0),'')
    return out,top
def plan(states,pressure,hp):
    def value(t):return hp-t[1]-2*max(0,pressure-t[3])*int(t[1]>0)
    choices=[min(row,key=lambda k:(-value(row[k]),len(k),k))for row in states]
    v=[value(row[k])for row,k in zip(states,choices)]
    return int(np.argmax(v)),choices,v
def sample():
    p=js('response-plan.json');deck=js(V/'face.json')
    rng=np.random.default_rng(650917)
    rn=lambda a,b:int(rng.integers(a,b+1))
    unit=lambda pool:rng.choice(pool).item()
    episodes=[]
    for name in both(C):
        for j in range(p['n_per']):
            donor=unit(A)
            reader=unit(['Bully','Dominate'])
            double=unit(['MoltenFist','Dismantle'])
            defender=unit(['DefendIronclad','IronWave','Taunt'])
            roles=[['Bully','Dominate',double,defender],[reader,'MoltenFist',donor,defender],[donor,reader,'Dismantle',defender],['MoltenFist','Bully','Dominate',defender]][j%4]
            picks=[q+'+'*rn(0,1)for q in roles]
            rng.shuffle(picks)
            # Round-robin placement makes the new identity optional in half the cases.
            pos=3 if j%2 else rn(0,2)
            picks.insert(pos,name)
            x=[rn(3,5),rn(25,80),rn(0,29),rn(0,6),rn(0,5),rn(0,4),0,0,0]
            threat=[rn(2,7),rn(10,19)]
            cards=[deck[k]for k in picks];seed=96241300+len(episodes)
            menus=[cards[:3],cards[:4],cards[:3]+cards[4:]]
            queries=[e.cmd(seed,c,x)for c in menus]
            episodes.append(dict(entity=name,position=pos,example=j,topic=j%4,seed=seed,hand=picks,x=x,pressure=threat,commands=queries))
    return episodes
def lock():
    assert not (D/'turn/response/exam').exists()and left()>5700
    cases=sample()
    plan0=js('response-plan.json')
    assert all(fh(t)==h for t,h in plan0['code'].items())
    assert all(fh(V/t)==h for t,h in plan0['inputs'].items())
    meta=dict(plan=fh('response-plan.json'),public=put(V/'public.gz',cases),derived=fh(V/'derived.json'),answers={j:fh(V/'witness'/(j+'.gz'))for j in BASE_ARMS},sources={f:fh(f)for f in ('state_policy.py','state_score.py')},pred={},n=len(cases),keys=NAMES)
    assert len(cases)==672
    times={}
    for arm in NAMES:
        t=time.perf_counter()
        weights=init(arm)
        output=[];nodes=0
        for r in cases:
            plays=[play([weights[q]for q in cmd[14:]],r['x'],arm)for cmd in r['commands']]
            paths=[z for z,k in plays];maximum=max(k for z,k in plays)
            nodes+=sum(map(len,paths))
            choices=[plan(paths,p,r['x'][1])for p in r['pressure']]
            output.append(dict(paths=paths,peak=maximum,choices=choices))
        meta['pred'][arm]=put(V/'pred'/(arm+'.gz'),output)
        times[arm]=dict(nodes=nodes,seconds=time.perf_counter()-t)
        safety()
    put(V/'timing.json',times)
    meta.update(finished=now())
    print(put('response-lock.json',meta),len(output))
if __name__=='__main__':
    with job('response-forecast'):lock()
