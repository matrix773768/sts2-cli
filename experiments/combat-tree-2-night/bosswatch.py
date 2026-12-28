"""Decode extended lanes against a public G3 frame before checking shared state."""
import copy
def checked(w,g,s,b):
    x=s[3:]
    assert b['hp']==x[120] and b['max_hp']==x[121]
    if g.enemy==201:
        assert w.math5.ids(b)==('CeremonialBeast',)
        e,=b['enemies']
        assert (x[0]+x[374],x[3])==(e['hp'],e['block'])
        assert not x[374] or x[0]==255
        p=dict(Vulnerable=x[6],Weak=x[9],Strength=x[13]+x[111]-x[128],ManglePower=x[128],Plow=x[376])
        assert {k:n for k,n in p.items() if n}==dict(e['powers']),(p,e)
        m=x[12]
        assert e['intent']==['Buff','Attack','Stun','Debuff','Attack','Attack'][m],(m,e)
        base=[0,20,0,0,17,19][m]
        want=max(0,base+p['Strength'])*(3 if x[9] else 4)*(3 if x[16] else 2)//(16 if x[150] and x[6] else 8)
        assert e['attack']==([want,1] if base else None),(m,want,e)
        assert dict(b['powers']).get('Ringing',0)==int(x[375]!=0)
        b=dict(b,powers=[a for a in b['powers'] if a[0]!='Ringing'])
    elif g.enemy==202:
        assert x[377]==202 and w.math5.ids(b)==('KinFollower','KinFollower','KinPriest') and x[2]>0
        for j,e in enumerate(b['enemies']):
            assert x[j]==e['hp']
            if not x[j]:continue
            assert e['block']==x[3+j]
            p=dict(Minion=int(j<2),Strength=x[111+j]-x[128+j],ManglePower=x[128+j],
                   Vulnerable=x[6+j],Weak=x[9+j])
            assert {k:n for k,n in p.items() if n}==dict(e['powers']),(j,p,e)
            m=x[12]
            atk,count=([(9,1),(9,1),(3,3),(0,0)][m%4] if j==2 else [(0,0),(5,1),(2,2)][(m+j)%3])
            power=max(0,atk+p['Strength'])*(3 if p['Weak'] else 4)*(3 if x[16] else 2)//(16 if x[150] and p['Vulnerable'] else 8)
            assert e['attack']==([power,count] if atk else None),(j,m,power,count,e)
            if not atk:assert e['intent']=='Buff'
    elif g.enemy==206:
        assert w.math5.ids(b)==('WaterfallGiant',)
        e,=b['enemies']
        m=x[12]
        hp=999999999-x[382]-256*x[383] if m>=6 else x[0]
        assert (hp,x[3])==(e['hp'],e['block']),(hp,x[:5],e)
        p=dict(Vulnerable=x[6],Weak=x[9],Strength=x[111]-x[128],ManglePower=x[128],
               SteamEruption=x[381]*int(m!=7))
        assert {k:n for k,n in p.items() if n}==dict(e['powers']),(p,e)
        name,atk=[('Buff',0),('Attack',16),('Attack',11),('Heal',0),('Attack',23+x[13]),
                  ('Attack',14),('Stun',0),('DeathBlow',x[381])][m]
        want=max(0,atk+p['Strength'])*(3 if x[9] else 4)*(3 if x[16] else 2)//(16 if x[150] and x[6] else 8)
        assert e['intent']==name and e['attack']==([want,1] if atk else None),(m,want,e)
    elif g.enemy==204:
        assert w.math5.ids(b)==('LagavulinMatriarch',)
        e,=b['enemies']
        assert (x[0],x[3])==(e['hp'],e['block']),(x[:5],e)
        m=x[12]
        p=dict(Vulnerable=x[6],Weak=x[9],Strength=x[13]+x[111]-x[128],ManglePower=x[128],
               Plating=(12-int(m==2)) if m<3 else 0,Asleep=max(0,3-m))
        assert {k:n for k,n in p.items() if n}==dict(e['powers']),(p,e)
        name,atk,n=([('Sleep',0,0)]*3+[('Stun',0,0),('Attack',21,1),('MultiAttack',10,2),
                 ('Attack',14,1),('Debuff',0,0)])[m]
        want=max(0,atk+p['Strength'])*(3 if x[9] else 4)*(3 if x[16] else 2)//(16 if x[150] and x[6] else 8)
        assert e['intent']==name and e['attack']==([want,n] if atk else None),(m,want,e)
        if x[380]:
            powers=dict(b['powers'])
            for field,j in [('Strength',17),('Dexterity',32)]:
                assert powers.get(field,0)==x[j]-x[380],(powers,j,x[j],x[380])
                powers[field]=x[j]
            b=dict(b,powers=[[k,n] for k,n in powers.items() if n])
    elif g.enemy in (203,205):
        soul=g.enemy==203
        assert w.math5.ids(b)==(('SoulFysh',) if soul else ('Vantom',))
        e,=b['enemies']
        assert (x[0],x[3])==(e['hp'],e['block'])
        p=dict(Vulnerable=x[6],Weak=x[9],Strength=x[13]+x[111]-x[128],ManglePower=x[128],
               Slippery=x[378],Intangible=x[379])
        assert {k:n for k,n in p.items() if n}==dict(e['powers']),(p,e)
        m=x[12]
        name,atk,n=([('StatusCard',0,0),('Attack',18,1),('Attack',8,1),('Buff',0,0),('Attack',15,1)]
                     if soul else [('Attack',8,1),('MultiAttack',7,2),('Attack',30,1),('Buff',0,0)])[m]
        want=max(0,atk+p['Strength'])*(3 if x[9] else 4)*(3 if x[16] else 2)//(16 if x[150] and x[6] else 8)
        assert e['intent']==name and e['attack']==([want,n] if atk else None),(m,want,e)
    else:raise AssertionError('unbound roster')
    g=copy.copy(g)
    g.hp=[]
    return g,dict(b,enemies=[])
def install(w):
    old_hit=w.shrink_hit
    def shrink_hit(enemy,x,j):
        if enemy==127:
            p=x[12]+[2,0,1,3][j]
            return [5,7,1,0][p%4]+3*(p//4)
        return old_hit(enemy,x,j)
    w.shrink_hit=shrink_hit
    orig=w.project8
    def project(g,s,b):
        if g.enemy<201:return orig(g,s,b)
        child,view=checked(w,g,s,b)
        result=orig(child,s,view)
        if hasattr(child,'growth'):g.growth=child.growth
        return result
    w.project8=project
    w.check.project=project
    w.wire7.project7=project
