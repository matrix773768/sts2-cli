"""Bind a typed public action to native entities, verify after every physical step."""
from math5 import *
from trial import Probe
import re
def prefix(rank,domain='dev'):return prior(read(J/f'coverage/{domain}-prefix/{rank}.gz'),rank,domain)
def history(frame,inp):
    for key in ['prior_skills','prior_exhaust','prior_turns']:
        if key in inp:frame[key]=inp[key]
    return frame
def menu(g,f):
    b=f['board'];h=b['hand'];idx={}
    for i,a in enumerate(f['detail']):
        if a=='EndTurn':k=0
        elif a.startswith('PlayCard'):
            m=list(map(int,re.findall(r'[0-9]+',a)));c=h[m[0]];j=m[1]if len(m)>1 else 0
            assert len(m)==1+int(c['target']=='Enemy')
            if len(m)>1 and g.enemy==128 and len(b['enemies'])==5:
                assert j>0
                j-=1
            if len(m)>1 and g.enemy==118:j=int(ids(b)[j]=='EyeWithTeeth')
            if len(m)>1 and g.enemy==111:j=int(ids(b)[j]=='GasBomb')
            # Restricted blade experiment leaves Infernal Blade in the hand.
            if c['kind']=='InfernalBlade':continue
            k=1+4*g.slot(c)+j
            if any(mode!=8 for _,mode in c['cost_modifiers']) and (c['kind']!='Stomp'or [0,13]in c['cost_modifiers']) and c['cost']==0 and (not g.triple or c['card_type']=='Attack'and g.slot(c)+1!=g.x[141]):k=93 if j==3 else 88+j
        elif a.startswith('CombatResolveChoice'):
            if 'None'in a:k=81
            else:
                j=int(re.search(r'[0-9]+',a).group())
                c=b['choice']['options'][j][2]
                k=65+g.slot(c)
        elif a.startswith('DrinkPotion'):
            assert b['potions'][0]in POT_CODE
            k=82 if 'target: None'in a else 84+int(re.findall(r'[0-9]+',a)[-1])
            if k==87:k=92
            if len(b['potions'])==2 and 'potion_slot: 1'in a:k=87
        elif a.startswith('DiscardPotion'):k=91 if len(b['potions'])==2 and 'potion_slot: 1'in a else 83
        else:raise ValueError(a)
        idx.setdefault(k,i)
    return idx
def without_zero(x):return {k:v for k,v in x.items()if v}
def project(g,s,b):
    # Translate pending multi-select to its committed equivalent. A selected
    # entity stays in the original pile in the engine until the final click.
    h,u,r,*x=s;c=b['choice'];taken=0
    if c:
        assert c['kind']in ('PutBack','AddFromDiscardToHand','AddFromDiscardFree','ExhaustFromHand','DiscardFromHand','AddFromDrawByType','ApplyEtherealInHand','UpgradeInHand')
        taken=g.bin([c['options'][j][2]for j in c['picked']])
        assert bool(c['skip'])==(x[24]not in (9,10,12,13,14,15,16,17))
    ash=bool(c and x[24]==11)
    if ash:h+=taken;taken=0
    assert bool(c)==bool(x[24])
    assert h==g.bin(b['hand'])+taken and r==g.bin(b['discard'])-taken
    assert u==sum(g.bit(v)*n for v,n in b['bag'])+g.bin(b['top'])
    assert [g.slot(v)for v in b['top']]==[j-1 for j in (x[23],*x[53:57])if j]and not b['bottom']
    assert (x[18],x[19],int(x[26]!=0)+int(x[26]in (12,13,20,22)))==(b['energy'],b['block']-256*x[157],len(b['potions']))
    assert len(b['play'])==int(bool(x[24])and x[24]not in (10,11,14))
    assert sorted(tag(v)for v in b['hand']if any(mode!=8 for d,mode in v['cost_modifiers']) and (v['kind']!='Stomp'or [0,13]in v['cost_modifiers'])and not v['cost'])==sorted(g.tags[j-1]for j in (x[38],x[141],x[142])if j)
    for v in b['hand']:
        if v['kind']=='Stomp'and [0,13]not in v['cost_modifiers']:assert v['cost']==(0 if x[71]else max(0,v['base_cost']-x[37]+1)+x[49])
    pots=['Duplicator','DexterityPotion']if x[26]==22 else ['DropletOfPrecognition','RadiantTincture']if x[26]==20 else ['BlockPotion','SwiftPotion']if x[26]==13 else ['BlockPotion','ExplosiveAmpoule']if x[26]==12 else [SINGLE[x[26]]]if x[26]else []
    assert b['potions']==pots
    if x[78]:assert x[78]==1+dict(b['relics'])['HappyFlower']%3
    if g.enemy==113:
        assert len(b['enemies'])==(1 if x[0]else 3)
        assert b['gold']==x[30],(b['gold'],x[30],x[29])
    elif g.enemy==128:assert len(b['enemies'])==(1 if x[12]<2 else 5)
    elif g.enemy==118:assert len(b['enemies'])==1+int(bool(x[12]))
    elif g.enemy!=111:assert len(b['enemies'])==len(g.hp)
    powers=dict(Strength=x[17],Weak=x[15],Vulnerable=x[16],RetainHand=x[21],NoDraw=x[22])
    powers.update(Thorns=x[31],Dexterity=x[32],SpeedPotion=x[33],Ritual=x[34],Rage=x[35],SetupStrike=x[36],Vigor=x[39])
    if x[75]:assert len(b['exhaust'])==x[75]-1
    if g.count[60]:
        for card in keys(b)+b['top']:
            j=g.tags.index(tag(card))
            assert (card['keywords']=='Some(KeywordOverride(2))')==bool((x[117+j//8]>>(j%8))&1 or 61<=g.tags[j][0]<=63)
    if g.razor:
        for c0 in keys(b)+b['top']:
            j=g.slot(c0)
            want=g.alt[j]if x[136+j//8]&(1<<(j%8))else g.data[j]
            if c0['kind']=='Thrash':
                want=(*want[:3],want[3]+(x[133]+256*x[134])//100,*want[4:])
            assert val(c0)==want,(c0['kind'],val(c0),want)
    if x[121]:
        assert b['hp']==x[120] and b['max_hp']==x[121],(b['hp'],x[120])
        if x[122]:assert ('RedSkull' in dict(b['relics']) and x[122]-1==int(b['hp']<=b['max_hp']//2))
    if x[124]:powers.update(Vicious=x[124])
    if x[110]:powers.update(Duplication=x[110])
    if x[104]:powers.update(CrimsonMantle=x[104])
    if x[106]:powers.update(BlockNextTurn=x[106])
    if x[109]:powers.update(Radiance=x[109])
    if x[83]:powers.update(Plating=x[83])
    if g.count[51]:
        for card in keys(b)+b['top']:
            j=g.slot(card)
            reduction=-sum(d for d,mode in card['cost_modifiers']if mode==8)
            if g.data[j][0]==52:assert reduction>=1
            else:assert x[88+j]==min(g.data[j][2],reduction)
    if x[79]:powers.update(Clarity=x[79])
    if x[76]:powers.update(Stampede=1)
    for idx,power in enumerate(['FlameBarrier','DemonForm','Pyre','Cruelty','Rupture','Fasten'],144):
        if x[idx]:powers[power]=x[idx]*(25 if idx==147 else 1)
    if x[153]:powers['Barricade']=x[153]
    if x[154]:powers['Unmovable']=x[154]
    if x[156]:powers['Juggernaut']=x[156]
    if x[150]:powers['Colossus']=x[150]
    if x[151]:powers['OneTwoPunch']=x[151]
    if x[143]:powers.update(FeelNoPain=x[143])
    if x[71]:powers.update(FreeAttack=x[71])
    if x[70]:powers.update(Constrict=x[70])
    if x[49]:powers.update(Tangled=x[49])
    if x[50]:powers.update(Inferno=x[50])
    if x[45]:powers.update(Frail=x[45])
    if g.enemy==18 and x[12]==2:powers.update(Frail=1)
    if g.enemy==111 and x[12]:powers.update(Smoggy=1)
    if g.enemy==103 and x[12] or g.enemy==110 and x[28]:powers.update(Shrink=-1)
    assert without_zero(powers)==dict(b['powers']),(powers,b['powers'])
    if g.x[26]==14:
        for card in keys(b)+b['top']+b['play']+b['exhaust']:
            assert card['replay']==(x[62] & int(card['tags'][9:-1]))
    if g.count[17]:
        cs=keys(b)+b['top']+b['play']+b['exhaust']
        [ram]=[v for v in cs if v['kind']=='Rampage']
        assert dict(ram['variables']).get('RampageDamage',0)==x[25]
    roster=list(enumerate(b['enemies']))
    if g.enemy==128 and x[12]>=2:
        assert not b['enemies'][0]['hp']
        roster=list(enumerate(b['enemies'][1:]))
    if g.enemy==118 and x[12]:
        assert ids(b)==('EyeWithTeeth','Fogmog')
        roster.reverse();roster=[(1-j,v)for j,v in roster]
        assert roster[1][1]['intent']==('StatusCard'if x[1]else 'Heal')
    if g.enemy==111:
        roster=[(int(ids(b)[j]=='GasBomb'),v)for j,v in roster if v['hp']]
        assert sorted(j for j,v in roster)==([0,1]if x[1]else [0])
    for j,v in roster:
        lane=(lambda base:base+j if j<3 else {0:57,3:58,6:59,9:60,28:61}[base])
        assert x[lane(0)]==v['hp']
        if x[lane(0)]==0:continue
        assert x[lane(3)]==v['block']
        m=x[12];i=g.enemy
        boost=x[13]+3*(i==7 and m==1 and j==1)
        if i in (114,116,118)and j==1 or i==110 and j==0 or i==109 and x[28+j]!=4:boost=0
        if i==128 and m>2:boost=2*((m-3+j%2)//2)
        if i==127:boost=3*((m+[2,0,1,3][j])//4)
        if i==124:boost=(2 if not j else 6)*max(0,m-1)
        if i==19:boost=2*(m//3 if j else max(m-1,0))
        p=dict(Vulnerable=x[lane(6)],Weak=x[lane(9)],Strength=boost+x[111+j],Artifact=(x[14]if i in (0,18) else 0),Ritual=2*int(i==19 and not j and m>0))
        if x[128+j]:p['ManglePower']=x[128+j];p['Strength']-=x[128+j]
        if i==113 and not j:p.update(Surprise=1,Thievery=20)
        if i==113 and j==2:p['Heist']=x[29]
        if i==118 and j:p.update(Illusion=1,Minion=1)
        if i==111 and j:p['Minion']=1
        if i==119 and x[82]&(1<<j):p['Slippery']=1
        if i==128 and m<2:p['Infested']=4
        if i==125:p['Suck']=3
        if i==126:p['Plating']=min(x[126],9)
        if i==127:p['Skittish']=7
        if i==124:p['Ritual']=(6 if j else 2)*int(m>0)
        if i==120:p['Slow']=1
        if i==121:p['Territorial']=1
        if i==122:p['HardenedShell']=20
        if i==123:p.update(Shriek=x[66],Vigor=x[67])
        if i==107:p['Ravenous']=5
        if i==105 and (m+2*j)%3==1:p['Thorns']=2
        assert without_zero(p)==dict(v['powers']),(without_zero(p),v)
        if i in ORDER or i==18:
            y=(i,x[0],x[1],x[6],x[7],m,x[13],x[16]if i==4 else x[14],x[3],x[4],0)
            hit,n=attack(y,j)
        elif i==105:hit,n=[(0,0),(4,3),(8,1)][(m+2*j)%3]
        elif i==106:hit,n=[0,5,4*(m%2),9*(x[63]if x[61]else int(m>=2)),12*int(m>=2)][x[lane(28)]],1
        elif i==107:hit,n=(0,0)if x[44]else [(9+boost,1),(0,0),(3+boost,2)][(m+j+x[28+j])%3]
        elif i==108:hit,n=[(0,0),(14,1),(5,3)][m]
        elif i==110:
            hit,n=([0,8,14,8,14,8,14][m]if j==0 else 0 if m in [1,4]else 6+boost),1
        elif i==120:hit,n=(15+boost if m==2 else 0),1
        elif i==121:hit,n=(4+boost,3)if m else (19+boost,1)
        elif i==122:hit,n=[16,16,11,8][m]+boost,2 if m==3 else 1
        elif i==123:hit,n=[(18+x[67],1),(4,3),(0,0),(0,0)][m]
        elif i==128:hit,n=(5,4)if m==1 else (7+boost,1)if m>=3 and (m+j)%2==1 else (0,0)
        elif i==125:hit,n=[(14+boost,1),(11+boost,1),(4+boost,2)][m]
        elif i==126:hit,n=((11+boost)if m==0 else 0),1
        elif i==127:hit,n=[(5+boost,1),(7+boost,1),(1+boost,3),(0,0)][(m+[2,0,1,3][j])%4]
        elif i==124:hit,n=(0 if m==0 else (3 if j else 11)+boost),1
        elif i==119:hit,n=(4,1)if (j==1)==bool(x[85])else (3,3)if m&(1<<j)else (11,1)
        elif i==118:hit,n=(0 if j or not m else (16 if m==3 else 9)+boost),1
        elif i in (117,129):hit,n=((9 if i==129 else 12)*(m//3) if j==0 else (0,9,12)[m%3]),1
        elif i==116:hit,n=(4+boost if j==0 else (0,8,13)[m]),1
        elif i==115:hit,n=(5 if j<2 else (0,8,13)[m]),1
        elif i==114:hit,n=(4+boost if j==0 else (0,9,12)[m]),1
        elif i==113:
            if j==0:hit,n=[(8+boost,2),(7+boost,2),(9+boost,1)][m]
            else:hit,n=(10,1)if m==4 and j==1 else (0,0)
        elif i==112:hit,n=[(7,2),(9,1),(18,1)][m]
        elif i==111:hit,n=(9 if j else [9,6,9][m]),1
        elif i==109:hit,n=[(0,0),(16*(m%2),1),(11,1),(13 if m%3==2 else 6,1),((8+boost)if m%2==0 else 0,1),(x[123],9)][x[28+j]]
        else:
            hit,n={100:[(6,1),(0,0),(6,1)],101:[(13,1),(7,1),(0,0)],102:[(13,1),(2,4),(0,0)],103:[(0,0),(8,1),(14,1)],104:[(9,1),(12,1),(7,1)]}[i][m]
            if hit:hit+=boost
        if i==4:hit,n=[(5,2),(16,1),(0,0)][m]
        if hit:hit=max(0,hit+x[111+j]-x[128+j]);intended=True
        else:intended=False
        if i in (4,114,117,123,129):hit=hit*(3 if x[lane(9)]else 4)*(3 if x[16]else 2)//8
        elif x[lane(9)]:hit=3*hit//4
        if x[150]and x[lane(6)]:hit//=2
        assert v['attack']==([hit,n]if intended else None),(v,hit,n)
def compare(g,s,m,f):
    project(g,s,f['board'])
    menus=menu(g,f);mm=m.menu(g,s)
    assert sorted(menus)==mm,(menus,mm)
    return menus
def post_step(g,s,m,hp,nf,d,rows):
    # The native EndTurn resolves the automatic play, any random discard
    # and the enemy phase in one step. Preserve their joint probabilities.
    paid=sum(max(0,p-t)for p,t in nf['paid'])
    matches=Counter();mass=Fraction()
    for v,y in rows:
        assert y[3+76]==2
        if any(y[3:6])or y[60]or y[3+86]:
            assert m.menu(g,y)==[0]
            cost,_,_,r,opts=m.step(g,y,0)
        else:cost,r,opts=0,1,[(1,y)]
        for n,z in opts:
            w=Fraction(v*n,d*r)
            mass+=w
            if paid!=min(hp,cost):continue
            if 'board'not in nf:
                if hp<=paid or not (any(z[3:6])or z[60]):matches[None]+=w
            else:
                b=nf['board'];assert b['hp']==hp-paid
                try:project(g,z,b)
                except AssertionError:continue
                matches[z]+=w
    assert mass==1 and len(matches)==1,(paid,hp,len(matches),s,nf.get('settled'))
    if 'board'not in nf:assert nf['settled']==(0 if hp==paid else min(g.maxhp,hp-paid+6))
    (z,mass),=matches.items()
    return z,paid,mass.numerator,mass.denominator
def audit_edge(g,s,a,m,hp,nf):
    cost,draw,turn,d,rows=m.step(g,s,a)
    if a==0 and rows[0][1][3+76]==2:return post_step(g,s,m,hp,nf,d,rows)
    paid=sum(max(0,p-t)for p,t in nf['paid'])
    if g.enemy==105 and g.count[43] and any(y[138]for w,y in rows):
        good=Counter()
        for weight,y in rows:
            expected=cost+y[138]
            if y[138]:
                assert m.menu(g,y)==[0]
                bill,_,_,den,[(n,y)]=m.step(g,y,0)
                assert den==n==1 and expected==cost+bill
            if min(expected,hp)!=paid:continue
            if 'board'in nf:
                assert nf['board']['hp']==hp-paid
                try:project(g,y,nf['board'])
                except AssertionError:continue
                good[y]+=weight
            elif paid==hp or not any(y[3:6]):
                assert nf['settled']==(0 if hp==paid else min(g.maxhp,hp-paid+6))
                good[None]+=weight
        assert len(good)==1,(good,cost,paid)
        y,w=next(iter(good.items()))
        return y,paid,w,d
    if g.x[121]:
        life=rows[0][1][123]
        assert paid==cost-128*int(life==0),(paid,cost,hp,life,nf['paid'])
        if 'board'not in nf:
            assert nf['settled']==(0 if not life else min(g.maxhp,life+6))
            assert not life or not any(rows[0][1][3:6])
            return None,paid,d,d
        assert life==nf['board']['hp'] and life>0
    else:assert paid==min(hp,cost),(paid,cost,hp)
    if 'board'not in nf:
        mass=d if hp<=paid else sum(w for w,x in rows if not any(x[3:6])and not x[60])
        assert mass>0
        assert nf['settled']==(0 if hp<=paid else min(g.maxhp,hp-paid+6)),nf
        return None,paid,mass,d
    b=nf['board'];assert g.x[121] or b['hp']==hp-paid
    matches=[];exc=None
    for w,y in rows:
        try:project(g,y,b)
        except AssertionError as e:exc=e;continue
        matches.append((w,y))
    if len(matches)!=1:
        raise ValueError((g.label(a),len(matches),str(exc)[:170],s,rows[0],b['hp'],b['energy'],b['block'],[(v['hp'],v['attack'],v['powers'])for v in b['enemies']],b['powers'],g.bin(b['hand']),g.bin(b['discard']),sum(g.bit(c)*n for c,n in b['bag']),len(b['play']),str(b['choice'])[:90]))
    w,y=matches[0]
    return y,paid,w,d
def play(lab,m,inp,send,cap=180):
    f=history(lab(**inp)[0],inp);g=Game(f);s=g.init;g.maxhp=f['board']['max_hp']
    hp=f['board']['hp'];tape=[];states=[];loss=0
    while s is not None:
        acts=compare(g,s,m,f)
        assert len(tape)<cap
        a,detail=send(g,s,m,sorted(acts),len(tape))
        assert a in acts
        t=acts[a];tape.append(t)
        nf,=lab(actions=[t])
        y,paid,w,d=audit_edge(g,s,a,m,hp,nf)
        states.append(dict(public=sha(raw(f)),state=[str(v)for v in s],idx=t,action=a,label=g.label(a),price=paid,weight=w,den=d,quote=detail))
        loss+=paid;hp=(y[123] if y else nf['settled']) if g.x[121]else hp-paid
        f=nf;s=y
    return dict(states=states,tape=tape,loss=loss,dead=int(hp==0),settled=f['settled'],terminal=sha(raw(f)),key=g.code)
def probe(ver,rs,reps=2):
    p=Probe();m=Machine(ver)
    for k in rs:
        rng=random.Random(k)
        def send(g,s,m,v,j):
            return (rng.choice(v)if j%6!=0 or len(v)==1 else rng.choice(v[1:])),{}
        for i in range(reps):
            try:w=play(p,m,prefix(k),send)
            except Exception as e:
                import traceback
                q=traceback.extract_tb(e.__traceback__)[-1]
                print('error',k,i,q.lineno,q.line,str(e)[:500]);break
        else:print('ok',k)
    p.close();m.close()
if __name__=='__main__':probe(sys.argv[1],list(map(int,sys.argv[2:]))or[113,20313,25289,10073,20297,11345,23281,27457,18650,25281],10)
