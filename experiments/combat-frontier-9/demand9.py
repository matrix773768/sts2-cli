"""Forecast at a public player boundary, independent of any ticket or reference."""
from public8 import attack
# (base per hit, hits, strength granted at enemy move, shield next hand)
def m(x=0,n=1,s=0,g=0):return x,n,s,g
loops={
 'PhantasmalGardener':[m(5),m(7),m(1,3),m(s=3)],
 'PhrogParasite':[m(),m(5,4)],'Wriggler':[m(7),m(s=2)],
 'Vantom':[m(8),m(7,2),m(30),m(s=2)],
 'KnowledgeDemon':[m(),m(18),m(9,3),m(13,s=3)],
 'BygoneEffigy':[m(),m(s=10),m(15)],
 'TheInsatiable':[m(),m(9,2),m(31),m(s=3),m(9,2)],
 'WaterfallGiant':[m(),m(16),m(11),m(),m(23),m(14)],
 'SoulFysh':[m(),m(17),m(8),m(),m(15)],
 'LagavulinMatriarch':[m(21),m(10,2),m(14,g=14),m(s=2)],
 'TerrorEel':[m(18),m(4,3)],
 'InfestedPrism':[m(17),m(15),m(6,3),m(10)],
 'SkulkingColony':[m(16),m(16),m(11,s=4),m(8,2)],
 'Rocket':[m(4),m(20),m(s=3),m(35),m()],
 'Crusher':[m(14),m(4),m(7,2),m(s=3),m(14,g=18)],
 'Entomancer':[m(3,8),m(20),m(s=1)]}
def kind(e):return e['kind'].split('"')[1]
def move_index(k,b,e):
    r=b['round'];i=e['intent'];p=dict(e['powers']);v=e['visible_intents']
    if k=='LagavulinMatriarch':
        if i=='Sleep':return -p.get('Asleep',1)
        if i=='Stun':return -1
        if i=='MultiAttack':return 1
        if i=='Debuff':return 3
        if i=='Attack':return 2 if 'Defend'in v or e['previous_intent']=='MultiAttack' else 0
        return None
    if k=='PhantasmalGardener':
        if i=='MultiAttack':return 2
        if i=='Buff':return 3
        if i=='Attack':return int(e['previous_intent']=='Attack')
        return None
    if k=='BygoneEffigy':return min(2,r-1)
    if k=='TheInsatiable':return 0 if r==1 else 1+(r-2)%4
    if k=='WaterfallGiant':
        if i in ('DeathBlow','Stun'):return None
        return 0 if r==1 else 1+(r-2)%5
    if k=='TerrorEel':return {'Attack':0,'MultiAttack':1,'Debuff':-1,'Stun':-2}.get(i)
    if k=='Wriggler':return {'Stun':-1,'Attack':0,'Buff':1}.get(i)
    if k=='KnowledgeDemon' and r>12:return 1+(r-13)%3
    return (r-1)%len(loops[k])
def path(b,e):
    k=kind(e);p=dict(e['powers']);user=dict(b['powers'])
    if k not in loops:return None,'unsupported cycle'
    j=move_index(k,b,e)
    if j is None:return None,'unsupported phase'
    cycle=loops[k];r=b['round']
    if (j>=0 and bool(cycle[j][0])!=bool(e['attack'])):return None,'intent mismatch'
    strength=p.get('Strength',0);weak=p.get('Weak',0);vul=user.get('Vulnerable',0)
    shield=e['block'];out=[]
    for t in range(4):
        hit,hits,gain,block=cycle[j] if j>=0 else m()
        if k=='WaterfallGiant' and j==4:hit+=5*((r+t-1)//5)
        if k=='Entomancer' and j==2:gain=1 if p.get('PersonalHive',0)in (1,2)else 2
        if k=='TerrorEel' and j==0:hit+=6 if t>0 and out[-1][2]==1 else (p.get('Vigor',0)if not t else 0)
        a=0 if hit==0 else max(0,hit+strength)
        a=(a*(3 if weak>0 else 4)*(3 if vul>0 else 2)//8)*hits
        out.append((attack(e) if t==0 else a,shield,j))
        strength+=gain;weak-=1;vul-=1;shield=block
        if k=='LagavulinMatriarch' and j< -1:shield=p.get('Plating',0)
        if k=='SoulFysh' and j==4:vul=3
        if k=='InfestedPrism' and j==3:vul=1
        if k=='TerrorEel' and j==-1:vul=99
        j+=1
        if j==len(cycle):
            j={'BygoneEffigy':2,'TheInsatiable':1,'WaterfallGiant':1,'KnowledgeDemon':int(r+t>=12)}.get(k,0)
    return out,'cycle'
def threshold(b,e):
    k=kind(e);p=dict(e['powers']);strength=p.get('Strength',0)
    if k=='LagavulinMatriarch' and e['intent']=='Sleep' and p.get('Asleep',0)>1:
        return e['hp'],21+strength,0,2*(10+strength),0,14+strength,0
    if k=='TerrorEel' and p.get('Shriek',0)>0 and e['hp']>p['Shriek']:
        return 5000+p['Shriek'],0,0,3*(18+strength)//2,0,3*(3*(4+strength)//2),0
    return (0,)
def forecast(b,old,mode):
    assert mode in ('attack','shield','both')
    plan=[list(x)for x in old];tag=[]
    enemies=[e for e in b['enemies']if e['hp']>0]
    wake=(0,)
    for i,e in enumerate(enemies):
        p,reason=path(b,e)
        if any('Reattach'in dict(s['powers']) for s in b['enemies']):p=None;reason='revival'
        tag.append(reason)
        if p is None:continue
        if len(enemies)==1 and mode!='shield':
            wake=threshold(b,e)
            if len(wake)>1:tag[-1]='threshold'
        for t,(a,g,_)in enumerate(p):
            if mode!='shield':plan[t][i]=a
            if mode!='attack':plan[t][i+2]=g
    assert tuple(plan[0])==tuple(old[0])
    return list(map(tuple,plan)),wake,tag
