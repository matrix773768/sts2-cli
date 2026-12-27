"""Prefix ledger. Inputs are public observations up to the current opening."""
from observer8 import *
NEED={'Wuppy','Pendulum','JossPaper','TuningFork'}
def derive(rel,history,pet):
    facts={};gaps=[];groups=[]
    # Prefix actions separated by non-combat screens.
    for battle,steps in itertools.groupby(history,key=lambda h:h is not None):
        if battle:groups.append(list(steps))
    if 'Wuppy'in rel:
        if type(pet)!=int or not 0<=pet<=60:gaps.append('pet.display')
        else:facts['wuppy']=pet
    if 'Pendulum'in rel:
        n=0
        for seq in groups:
            if seq[0][1]:
                assert seq[0][0]==1 and all(k[1]for k in seq)
                if seq[-1][-1]==['end','end']:gaps.append('pendulum.final-end')
                n+=seq[-1][0]
        facts['prior_turns']=n
    if 'TuningFork'in rel:
        skills=0
        for seq in groups:
            if not seq[0][3]:continue
            assert all(y[3]for y in seq)
            for *_,act in seq:
                if act:
                    name,kind=act
                    if name in ('Havoc','Cascade','MayhemCard','Omniscience','DoubleTap','Burst','Amplify','EchoFormCard'):gaps.append('tuning.history')
                    skills+=int(kind=='Skill')
        facts['prior_skills']=skills
    if 'JossPaper'in rel:
        count=0
        for seq in groups:
            if not seq[0][2]:continue
            assert all(y[2]for y in seq)
            act=seq[-1][-1]
            if not act or act[0]not in ('StrikeIronclad','Anger','Unrelenting','Bash','Bludgeon','PommelStrike','IronWave','MoltenFist','TwinStrike','PerfectedStrike','Rampage','Peck','Thunderclap','Uppercut','Dismantle','SetupStrikeCard','Clash','BodySlam','FightMe','Hemokinesis','Breakthrough','Stomp','GiantRock','UltimateStrike','SwordBoomerang'):
                gaps.append('paper.last')
            if any(a[-1] and a[-1][0]in ('Havoc','Cascade','MayhemCard','HellraiserCard','HowlFromBeyond','Exhume')for a in seq):gaps.append('paper.history')
            count+=seq[-1][4]
        facts['prior_exhaust']=count
    return facts,sorted(set(gaps))
def run(mode):
    rows=preflight();scope=read(Z/'parent.gz')
    sub=[r for r in rows if NEED.intersection(r['rels'])]
    if mode=='pilot':
        used={a['rank']for a in scope if a['hold']}
        sub=[next(r for r in sub if name in r['rels'] and r['rank']not in used and r['room']==room)for name in sorted(NEED)for room in ('Normal','Weak')]
    lab=Visible();native=Probe('g3')
    output={};cnt=Counter()
    try:
        for i in range(0,len(sub),320):
            xx=sub[i:i+320];data=actual(xx)
            for r in xx:
                x=data[r['entry']];f,=lab(**x['request'],history=True)
                pet=f.pop('pet');history=f.pop('history')
                check.history(f,x['request'])
                if f!=x['f']:
                    delta=sorted(k for k in f.keys()|x['f'].keys() if f.get(k)!=x['f'].get(k))
                    print('diff',r['rank'],delta,[k for k in f['board'] if f['board'][k]!=x['f']['board'][k]])
                    same=native(**x['request'])[0]==f
                    assert False,(r['rank'],same)
                assert sha(raw(f))==r['public']
                if mode=='pilot':
                    assert native(**x['request'])[0]==f
                    print(r['rank'],pet,len(history),dict(f['board']['relics']),flush=True)
                facts,gaps=derive(set(r['rels']),history,pet)
                output[r['rank']]=dict(key=key(r),history=history,pet=pet,gaps=gaps,facts=facts)
                cnt.update(gaps);cnt.update(facts.keys())
            print(i+len(xx),cnt,timestamp())
    finally:lab.close();native.close()
    save('memory-'+mode+'.gz',output)
if __name__=='__main__':run(sys.argv[1])
