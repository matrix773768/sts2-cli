from rules import *
from nativeio import Lab
import random
CODES={'StrikeIronclad':0,'DefendIronclad':1,'Bash':2,'AscendersBane':3,'Slimed':4}
def counts(cards,bag=False):
    v=[0]*5
    for a,n in (cards if bag else ((x,1)for x in cards)):
        v[CODES[a['kind']]]+=n
        assert a['level']==0
    return tuple(v)
def opening(f):
    b=f['board'];i=IDS.index(f['enc'][0])
    assert b['hp']==64 and b['max_hp']==80 and b['relics']==[['BurningBlood',None]] and not b['potions']and counts(f['deck'])==BASE
    enemies=b['enemies'];h=tuple(a['hp']for a in enemies)
    m=0
    if i==6:m=['MultiAttack','Attack','Debuff'].index(enemies[0]['intent'])
    if i==7:
        i+=2*('Twig'in enemies[0]['kind'])+('Twig'in enemies[1]['kind'])
        m=int(not enemies[0 if i<9 else 2]['attack'])
    return state(i,h,m)
def matches(g,b):
    i,h,v,m,s,w,q=g
    if dict(b['powers'])!=({'Shrink':-1}if i==3 and m else {'Weak'if i==4 else 'Frail':w}if w else {}):return False
    for t,a in enumerate(b['enemies']):
        if a['hp']!=h[t]:return False
        if not h[t]:continue
        p={}
        if s:p['Strength']=max(s,5 if i==6 else 0)
        if i==6:p['Ravenous']=5
        if v[t]:p['Vulnerable']=v[t]
        if spikes(g,t):p['Thorns']=2
        if a['block']!=q or dict(a['powers'])!=p:return False
        if i==0:d=0 if m==1 else 6+s
        elif i==1:d=[13+s,7+s,0][m]
        elif i==2:d=[13+s,(2+s,4),0][m]
        elif i==3:d=[0,8,14][m]
        elif i==4:d=[9,12,7][m]+s
        elif i==5:d=[0,(4,3),8][(m-t)%3]
        elif i==6:d=0 if s==-1 else [(3+s,2),9+s,0][(m+t)%3]
        else:d=[4*(1-m%2),(9 if i%2 else 12)*bool(m//2),5][t if i<9 else 2-t]
        if (list(d)if type(d)==tuple else [d,1]if d else None)!=a['attack']:return False
    return True
def deal(gset,f,bag,x):
    b=f['board']
    h=counts(b['hand']);remaining=counts(b['bag'],True)
    assert (h,remaining)in [(a,r)for a,r,_ in draws(bag,x)[0]],(bag,x,h,remaining)
    ok=[g for g in gset if matches(g,b)]
    assert len(ok)==1,(gset,b['enemies'],b['powers'])
    return ok[0],h,remaining,x
def check(f,g,h,b,x,e,d,hp):
    board=f['board'];assert matches(g,board),(g,board['powers'],board['enemies'])
    assert (board['hp'],board['energy'],board['block'],counts(board['hand']),counts(board['bag'],True))==(hp,e,d,h,b)
    assert set(legal(g,h,e))==set(f['menu']),(g,h,e,f['menu'])
    assert not board['bottom']and not board['top']and not board['play']and not board['choice']
    y=add(add(h,b),counts(board['discard']))
    assert y==(5,4,1,1-counts(board['exhaust'])[3],x),y
def replay(z,c):
    f=z[0];g,h,b,x=deal([opening(f)],f,BASE,0);hp=64;e=3;d=0
    check(f,g,h,b,x,e,d,hp)
    history=[];turn=[]
    for v in z[1:]:
        a=f['menu'][v['index']];turn.append(a);c['action']+=1;c[a[0]]+=1
        if a=='E':
            paid,y,ns=finish(g,d);x+=y
            if sum(b)<5:c['shuffle']+=1
            if len(ns)>1:c['random']+=1
            if 'board'in v:
                g,h,b,x=deal(ns,v,b,x)
                d=0;e=3
            history.append(turn);turn=[]
        else:
            if a[0]in 'BS' and spikes(g,int(a[1])):c['thorns']+=1
            g,e,d,paid=hit(g,e,d,a);h=remove(h,a);x-=a=='X'
            if a=='X':
                p=b if sum(b)else sub((5,4,1,0,x),h)
                if not sum(b):c['X_recycle']+=1
                given=counts(v['board']['hand'])
                delta=sub(given,h)
                assert min(delta)==0 and sum(delta)==1 and min(sub(p,delta))>=0
                b=sub(p,delta);h=given
            if g[4]==-1:c['stun']+=1
        obs=sum(max(0,l-r)for l,r in v['paid'])
        assert obs==min(paid,hp),(obs,paid,g,a,v['paid'])
        hp-=paid;f=v
        if 'board'not in f:
            assert v is z[-1]
            if hp<=0:c['death']+=1
            else:
                assert not any(g[1])and f['settled']==hp+6,f
                c['win']+=1
            if turn:history.append(turn)
        else:check(f,g,h,b,x,e,d,hp)
    return 64-hp,history
def trial(path,idx,steps):
    lab=Lab();rng=random.Random(42)
    by=[]
    for i in idx:
        c=Counter()
        for k in range(steps):
            seed=8*k+i;f=lab.start(seed);z=[f];acts=[]
            while 'board'in f and len(acts)<52:
                a=rng.choice(f['menu']);acts.append(a)
                f,=lab(actions=[a]);z.append(f)
            try:replay(z,c)
            except Exception:
                print(seed,acts,flush=True);put(path/f'error-{seed}.gz',z);raise
        by.append(c);print(i,c,flush=True)
    lab.close();put(path/'test.json',by)
if __name__=='__main__':trial(K/'pilot'/sys.argv[1],map(int,sys.argv[2]),int(sys.argv[3]))
