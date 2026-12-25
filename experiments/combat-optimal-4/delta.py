from native4 import *
from rules4 import *
def origin(i,a,f):
    b=f['board']
    assert f['enc']==[IDS[i],'Normal',0],f['enc']
    assert b['hp']==64 and b['max_hp']==80 and b['relics']==[['BurningBlood',None]] and not b['potions'] and counts(f['deck'])==deck(a)
    assert counts(b['discard'])==counts(b['exhaust'])==Z
    es=b['enemies']
    [g]=[u for u in roots(i)if list(u[1:1+len(es)])==[v['hp']for v in es]]
    return g
def matches(a,g,b):
    i,x,y,v,l,m,s,w,q,r,f=g
    pw={}
    if i==18 and m==2:pw['Frail']=1
    if i==4 and w:pw['Vulnerable']=w
    if f//3:pw['Strength']=2*(f//3)
    if pw!=dict(b['powers']):return False
    for j,t in enumerate(b['enemies']):
        if t['hp']!=g[1+j]:return False
        if not g[1+j]:continue
        u=s if i in (0,7)else 0
        if i==7 and m==1 and j:u+=3
        p={}
        if i in (0,18)and w:p['Artifact']=1
        if i==19 and m:
            if j:u=(m//3)*2
            else:p['Ritual']=2;u=2*(m-1)
        if u:p['Strength']=u
        if g[j+3]:p['Vulnerable']=g[j+3]
        if dict(t['powers'])!=p or t['block']!=g[8+j]:return False
        dmg,n=attack(g,j)
        if t['attack']!=([dmg,n]if dmg else None):return False
    return True
def see(a,f,gs,b):
    v=f['board'];h=counts(v['hand']);r=counts(v['bag'],True)
    choices=[g for g in gs if matches(a,g,v)]
    assert len(choices)==1,(gs,v['powers'],v['enemies'])
    g=choices[0]
    assert any(h==hh and r==rr for hh,rr,_ in draws(a,g[-1],b)[0]),(a,b,g,h,r)
    return g,h,r
def check(a,u,g,h,b,e,d,hp):
    v=u['board'];assert matches(a,g,v),(a,g,v['enemies'],v['powers'])
    assert (v['hp'],v['energy'],v['block'],counts(v['hand']),counts(v['bag'],True))==(hp,e,d,h,b),(v['hp'],v['energy'],v['block'],counts(v['hand']),counts(v['bag'],True),hp,e,d,h,b)
    assert not v['top'] and not v['bottom']and not v['play']and not v['choice']
    m=[k for k,j in encode(a,g,[kind(x)for x in v['hand']],e)]
    assert m==u['menu'],(m,u['menu'])
    used=counts(v['exhaust'])
    assert used[9]==g[-1]%3 and sum(used)==used[3]+used[9]
    rem=plus(plus(h,b),counts(v['discard']));want=active(a,g[-1])
    assert rem==change(want,3,1-used[3]),(a,g,h,b,rem,want,used)
def snap(a,f,rev):
    edits=COMB[a][::-1]if rev else COMB[a]
    assert [kind(z)for z in f['deck']]==[0]*5+[1]*4+[2]*(a!=28)+[3]+[j+4 for j in edits]
    for x in f['deck']:
        j=kind(x)
        if j!=3:assert (x['base_cost'],x['damage'],x['block'])==card(a,j)[:3]
def replay(seed,z,ctr):
    i=seed%32;a=seed//32%32;f=z[0];snap(a,f,0)
    root=origin(i,a,f);g,h,b=see(a,f,[root],deck(a))
    hp=64;e=3;d=0;total=0
    history=[];s=0;path=[];start=(g,h,b,e,d);hits=0
    check(a,f,g,h,b,e,d,hp)
    for j,y in enumerate(z[1:]):
        k=f['menu'][y['index']];path.append(k);ctr['step']+=1;ctr[k[0]]+=1;cut=False
        if k=='E':
            paid,ns=end(g,d);cut=True;hits=0
            if sum(b)<5:ctr['shuffle']+=1
            if len(ns)>1:ctr['intent']+=1
            if 'board'in y:g,h,b=see(a,y,ns,b);e=3;d=0
        else:

            g,h,e,d,paid=step(a,g,h,e,d,k)
            if g[0]==6 and g[1]*g[2]==0 and not dead(g)and not g[6]:ctr['stun']+=1
            if k[0]in 'PR'and dead(g):ctr['kill_before_draw']+=1
            if k[0]in 'PR'and not dead(g):
                hits+=1;ctr['draw'+str(hits)]+=1
                cut=True;ctr['reveal']+=1;ctr['empty']+=b==Z
                if b==Z and len(path)>1:ctr['recycle_after_play']+=1
                v=y['board'];r=counts(v['bag'],True);nowh=counts(v['hand'])
                assert any((hh,rr)==(nowh,r)for hh,rr,n in extra(a,h,b,g[-1],LET.index(k[0]))[0]),(a,g,h,b,nowh,r)
                if sub(nowh,h)[6:8]!=(0,0):ctr['draw_draw']+=1
                h,b=nowh,r
            if dead(g):cut=True
        obs=sum(max(0,l-r)for l,r in y['paid'])
        assert obs==min(paid,hp),(k,g,obs,paid,hp,y['paid'])
        total+=obs;hp-=paid
        if 'board'in y:check(a,y,g,h,b,e,d,hp)
        else:
            assert y is z[-1]
            if hp<=0:ctr['death']+=1
            else:assert dead(g)and y['settled']==hp+6,y;ctr['win']+=1
        if cut:
            c,ns2,n,l=boundary(a,*start,path)
            assert l==len(path)
            history.append((s,start,tuple(path),c));s=j+1;start=(g,h,b,e,d);path=[]
        f=y
    assert total==sum(max(0,l-r)for y in z[1:]for l,r in y['paid'])
    return root,total,history
