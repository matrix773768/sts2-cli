"""Development only. Intervene by restoring *only* the measured state before the same next action."""
from tabletop import *
HOME=D/'latent'
FACES=('Bash Thunderclap Tremble Uppercut Taunt Blind Dominate Dismantle Bully StoneArmor CrueltyCard RageCard SetupStrikeCard BodySlam Anger PerfectedStrike SwordBoomerang IronWave Inflame Prowess Feed TwinStrike DefendIronclad Shockwave LegSweep Neutralize SuckerPunch BeamCell Claw PoisonedStab Slice Shatter Backstab Pounce JuggernautCard FeelNoPainCard Deflect StrikeSilent DefendSilent FightMe CorruptionCard BarricadeCard Bludgeon').split()
def roster():
    cat=call(0,'catalog',[])
    assert cat==call(1,'catalog',[])
    activations={}
    for row in cat:
        if row['id'] not in FACES+TRAIN+OTHER+BUFF:continue
        if not row['on']:continue
        for i,c in enumerate(row['forms']):
            if not c or c['actual']!=row['id']or c['up']!=bool(i)or c['unplayable']or c['cost']<0:continue
            activations[row['id']+'+'*i]=[row['idx']*2+i,c['cost'],c['attack'],c['block'],int(c['exhaust']),c['kind']]
    print('missing',set(FACES)-set(activations))
    put(HOME/'catalog.json',activations)
    return activations
def profile(tag,cmds,mode):
    f=HOME/'screen'/tag;put(f/'commands.gz',cmds)
    pair=[]
    for k in (0,1):
        dest=f/f'raw{k}.gz'
        if not dest.exists():
            try:u=call(k,mode,cmds)
            except (RuntimeError,subprocess.TimeoutExpired) as e:u={'problem':str(e)[:200]}
            put(dest,u)
        pair.append(unpack(dest))
    if type(pair[0])!=list or pair[0]!=pair[1]:return None
    return pair[0]
def go():
    cat=roster()
    witnesses='StrikeIronclad TwinStrike DefendIronclad'.split()
    trials=[];failed=[]
    for a,name in enumerate(FACES):
        if name not in cat:continue
        members=[(name+'+'*i,k) for i in (0,1)for k in witnesses if name+'+'*i in cat]
        prefixes=[]
        for j,(x,z) in enumerate(members):
            prefixes.append(cmd(36079001+a*100+j,[cat[x],cat[z]],[7,80,15,5,1,1,0,0,0]))
        traces=profile(str(a)+'-a',prefixes,'tree')
        if traces is None:
            failed.append(dict(name=name,issue='bridge',n=len(prefixes)));continue
        eligible=[];post=[]
        for j,seq in enumerate(traces):
            states={r[0]:r for r in seq}
            if not {1,12}<=states.keys():
                failed.append(dict(name=members[j][0],issue='no12',n=1));continue
            v=states[1]
            x=readings(v)+[0]
            u=cmd(prefixes[j][0],[cat[members[j][1]]],x)
            u[2]=v[1]
            post.append(u);eligible.append((j,states))
        if not post:continue
        fresh=profile(str(a)+'-b',post,'single')
        if fresh is None:failed.append(dict(name=name,issue='second_bridge',n=len(post)));continue
        for (j,states),seq in zip(eligible,fresh):
            if len(seq)!=2:failed.append(dict(name=members[j][0],issue='noB',n=1));continue
            base,one,two=states[0],states[1],states[12]
            assert readings(seq[0])==readings(one)and seq[0][1]==one[1]
            x,y=members[j]
            p,q=two,seq[1]
            diff=[q[4]+q[5]-p[4]-p[5],p[2]-q[2],p[3]-q[3],p[1]-q[1]]+[p[h]-q[h]for h in range(6,10)]
            trials.append(dict(actor=x,after=y,file=a,line=j,before_damage=(base[4]+base[5])-(one[4]+one[5]),spent=base[3]-one[3],given=one[2]-base[2],actors=one[6:10],attack=diff[0],block=diff[1],energy=diff[2],player_hp=diff[3],extra=diff[4:],different=int(any(diff))))
        safety()
    table('latent-alias',trials)
    put('latent-coverage.json',dict(attempt=sum(len([x for x in (n,n+'+')if x in cat])*3 for n in FACES),eligible=len(trials),failed=failed,faces=FACES,missing=list(sorted(set(FACES)-set(cat))),different=sum(q['different']for q in trials)))
    print('eligible',len(trials),'failed',failed)
    for name in FACES:
        data=[(r['actor'],r['after'],r['attack'],r['block'],r['energy'])for r in trials if r['actor'].rstrip('+')==name and r['different']]
        if data:print(name,len(data),data[:3])
if __name__=='__main__':
    with job('alias-screen'):go()
