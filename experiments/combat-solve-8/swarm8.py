"""Public, ordered roster bindings. The old Python oracle is used only in tests."""
import re
from collections import Counter
SWARM=140
ORDER=[4,3,0,1,2]
def lane(off,j):return off+j if j<3 else (57 if j==3 else 233)+off//3
def open_board(x,b):
    assert len(b['enemies'])==3
    x[241]=3
    for j,e in enumerate(b['enemies']):
        x[267+j]=j
        x[272+j]=x[247+j]=e['max_hp']
        attack=e['attack']
        weak=dict(e['powers']).get('Weak')
        x[242+j]=({6:0,5:1}if weak else {9:0,7:1})[attack[0]]if attack else {'Debuff':2,'Summon':3}[e['intent']]
        assert 18<=e['max_hp']<=22
def active(s):
    x=s[3:]
    return {x[267+j]:j for j in ORDER if x[lane(0,j)]}
def check_pack(s,b):
    x=s[3:];assert not x[240]
    es=b['enemies'];n=len(es)
    assert 3<=n==x[241]<=6
    assert list(x[272:272+n])==[e['max_hp']for e in es]
    by=active(s)
    assert list(by)==[i for i,e in enumerate(es)if e['hp']>0]
    for i,j in by.items():
        e=es[i]
        assert e['hp']==x[lane(0,j)] and e['max_hp']==x[247+j] and e['block']==x[lane(3,j)]
        strength=x[111+j if j<4 else 237]
        drain=x[128+j if j<4 else 238]
        weak=x[lane(9,j)]
        po=dict(Weak=weak,Vulnerable=x[lane(6,j)],Strength=strength-drain,ManglePower=drain)
        assert {k:v for k,v in po.items()if v}==dict(e['powers']),(i,po,e['powers'])
        motion=x[242+j]
        if motion<2:
            hit=max(0,(9-2*motion)+strength-drain)
            if weak:hit=hit*3//4
            assert e['attack']==[hit,1],(j,e['attack'],hit)
        else:
            assert not e['attack']and e['intent']==('Debuff'if motion==2 else 'Summon'),(motion,e)
def translate(g,s,f,base):
    b=f['board'];by=active(s);dest={};rest=[]
    for i,a in enumerate(f['detail']):
        if a.startswith('PlayCard'):
            idx,*target=map(int,re.findall(r'[0-9]+',a))
            if not target:rest.append(i);continue
            c=b['hand'][idx];j=by[target[0]];k=g.slot(c)
            key=102+k if j==4 else 1+4*k+j
            if c['cost']==0 and any(mode!=8 for _,mode in c['cost_modifiers'])and (c['kind']!='Stomp'or [0,13]in c['cost_modifiers']):
                key=120 if j==4 else 93 if j==3 else 88+j
        elif a.startswith('DrinkPotion')and 'target: None'not in a:
            j=by[int(re.findall(r'[0-9]+',a)[-1])]
            if 'potion_slot: 1'in a:key=119 if j==4 else 94+j
            else:key=118 if j==4 else 92 if j==3 else 84+j
        else:rest.append(i);continue
        dest.setdefault(key,i)
    for key,idx in base(g,dict(f,detail=[f['detail'][i]for i in rest])).items():
        assert key not in dest
        dest[key]=rest[idx]
    return dest
def joint(g,s,a,u,hp,nf,project):
    cost,draw,turn,d,rows=u.step(g,s,a)
    paid=sum(max(0,p-t)for p,t in nf['paid'])
    assert sum(n for n,y in rows)==d
    if g.x[121]:assert all(cost-128*int(not y[123])==paid for n,y in rows)
    else:assert min(hp,cost)==paid
    if 'board'not in nf:
        lives={y[123]if g.x[121]else hp-paid for n,y in rows}
        life,=lives
        assert nf['settled']==(min(g.maxhp,life+6)if life else 0)
        if life and turn and rows[0][1][243]:
            _,_,_,d,rows=u.step(g,rows[0][1],0)
        width=d if life==0 else sum(n for n,y in rows if not active(y))
        assert width>0
        return None,paid,width,d
    b=nf['board']
    assert all((y[123]if g.x[121]else hp-paid)==b['hp']for n,y in rows)
    if turn:
        # All disclosed draws are possible before the independent move roll.
        # Match all three piles exactly. No join selects a menu or an action.
        h=g.bin(b['hand']);r=g.bin(b['discard'])
        bag=g.bin(b['top'])+sum(n*g.bit(c)for c,n in b['bag'])
        (n,y),=[(n,y)for n,y in rows if y[:3]==(h,bag,r)]
        assert y[243]==1 and u.menu(g,y)==[0]
        c,_,t,q,group=u.step(g,y,0)
        assert not c and not t and sum(w for w,z in group)==q
        d*=q;rows=[(n*w,z)for w,z in group]
    ok=Counter();reason=None
    for w,z in rows:
        try:project(g,z,b)
        except AssertionError as e:reason=e;continue
        ok[z]+=w
    assert len(ok)==1,(len(ok),len(rows),str(reason)[:160])
    z,w=next(iter(ok.items()))
    return z,paid,w,d
