"""Forward predictions for an exploratory challenge. All hypotheses run before any native generation."""
from junction import *
import tabletop as e
DEN=72
GROUPS=('exhaust','double','rage','break','armor','self','basic','open')
LEVEL=(0,1,2,4,5,8,16)
def repair(state,c,r):
    # Post-hoc possibility identified on cases 24, 34 and 64 only.
    t=one(state,c,r)
    if c[5]=='Attack' and c[3] and state[11]>0 and state[7]>=state[1]+state[2]:
        t=(*t[:3],t[3]+c[3]+state[5],*t[4:])
    return t
def variant(x,choices):
    out={}
    def walk(t,path):
        out[path]=t[:8]+t[9:10]
        if t[1]:
            for i,a in enumerate(choices,1):
                if str(i)not in path and a[1]<=t[0]:walk(repair(t,a,HYP[37]),path+str(i))
    walk((*x,70,0,0),'')
    return out
def testrepair(deck):
    ex=unpack(J/'support.gz');truth=unpack(J/'truth.gz')
    misses=[]
    for index,(q,w)in enumerate(zip(ex,truth)):
        s=(*q['x'],70,0,0)
        for nm in q['names']:
            if s[1]:s=repair(s,deck[nm],HYP[37])
        if list(s[:8]+s[9:10])!=w:misses.append(index)
    print('retro gaps',misses)
    return misses
def cases():
    rng=np.random.default_rng(506411)
    deck=js(J/'attributes.json')
    amp='Expose Assassinate Break Putrefy Fear Squash Thunderclap Uppercut Dominate'.split()
    swings='Peck Maul Exterminate TwinStrike'.split()
    trigger='Backstab Shiv Shatter TheHunt MinionDiveBomb MinionSacrifice Impervious'.split()
    defense='Deflect ShrugItOff IronWave Dash DefendDefect'.split()
    power='JuggernautCard Inflame FeelNoPainCard Prowess'.split()
    others='GoForTheEyes Predator Anger Slice StrikeDefect Hemokinesis Breakthrough'.split()
    total=sorted(set(amp+swings+trigger+defense+power+others+['RageCard']))
    pick=lambda z:rng.choice(z).item()
    choose=lambda z,m:rng.choice(z,m,False).tolist()
    integer=lambda i,j:int(rng.integers(i,j+1))
    saved=[]
    for group in GROUPS:
        for k in range(DEN):
            x=[integer(3,5),integer(24,80),integer(0,14),integer(0,5),integer(0,4),integer(0,3),integer(0,5),integer(0,7),3*integer(0,1)]
            if group=='exhaust':
                names=[pick(amp),pick(trigger),pick(defense),pick(swings),pick(power)]
                x[6:]=[integer(2,6),integer(2,8),3]
            if group=='double':
                names=[*choose(amp,2),pick(swings),pick(defense),pick(trigger)]
                x[0]=integer(4,6);x[1]=integer(56,80)
            if group=='rage':
                names=['RageCard','RageCard',pick(swings),pick(trigger),pick(defense)]
                x[7]=integer(2,7);x[1]=integer(50,80)
            if group=='break':
                names=['RageCard',pick(['IronWave','Dash']),pick(amp),pick(swings),pick(trigger)]
                x[7]=integer(5,10);x[1]=integer(2,14);x[2]=integer(0,6)
            if group=='armor':
                names=['Expose',pick(swings),pick(others),pick(power),pick(trigger)]
                x[2]=integer(25,52)
            if group=='self':
                names=['Hemokinesis','Breakthrough',pick(amp),pick(defense),pick(swings)]
                x[1]=integer(4,28);x[2]=integer(0,9)
            if group=='basic':names=choose(swings+trigger+defense+power,5)
            if group=='open':names=choose(total,5)
            rng.shuffle(names)
            hand=[z+'+'*integer(0,1)for z in names]
            cards=[deck[k]for k in hand]
            arms=[cards[:3],cards[:4],cards[:3]+cards[4:]]
            ps=[integer(2,8),integer(14,26)]
            seed=81343600+len(saved)
            commands=[e.cmd(seed,c,x)for c in arms]
            saved.append(dict(group=group,k=k,x=x,ps=ps,seed=seed,names=hand,commands=commands))
    return saved
def forecast():
    assert not (B/'junction/hold/commands.gz').exists()
    assert left()>6800
    deck=js(J/'attributes.json')
    questions=cases()
    diag=testrepair(deck)
    source='junction.py junction_fit.py junction_blind.py junction_score.py tabletop.py'.split()
    cfg=dict(file={k:fh(k)for k in source},inputs={k:fh(J/k)for k in ('attributes.json','fits.json','truth.gz','support.gz','support-pred.npz')},public=put(J/'public.gz',questions),parent=fh('junction-support.json'),n=len(questions),h=len(HYP),fix=diag,primary=['active','uniform',4,'uniform ties','both pressures optimal execution'],levels=LEVEL,parts=[])
    counts=0;unique=0
    for i,t in enumerate(questions):
        f=J/'prediction'/('%04d.gz'%i)
        if f.exists():
            old=unpack(f)
            assert old['question']==sha(raw(t)) and old['src']==fh('junction_blind.py')
            count=old['logical'];distinct=len(old['unique'])
        else:
            cards=[deck[nm]for nm in t['names']]
            hands=[cards[:3],cards[:4],cards[:3]+cards[4:]]
            ids=[];pool=[];compressed={};count=0
            for r in HYP+[None]:
                sets=[tree(t['x'],hand,r)if r is not None else variant(t['x'],hand)for hand in hands]
                count+=sum(map(len,sets))
                key=tuple(tuple(g.items())for g in sets)
                if key not in compressed:
                    compressed[key]=len(pool)
                    pool.append([sets,[decision(sets,t['x'][1],w)for w in t['ps']]])
                ids.append(compressed[key])
            distinct=len(pool)
            put(f,dict(src=fh('junction_blind.py'),question=sha(raw(t)),ids=ids,unique=pool,logical=count))
        counts+=count;unique+=distinct
        cfg['parts'].append(fh(f))
        if (i+1)%72==0:
            print(now(),i+1,counts,unique,flush=True)
            safety()
            assert not (X/'PAUSE').exists()and left()>6600
    cfg.update(logical=counts,different=unique,done=now())
    print(put('junction-lock.json',cfg))
if __name__=='__main__':
    with job('junction-forecast'):forecast()
