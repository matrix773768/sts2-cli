from native2 import *
def matches(a,g,b):
    i,x,y,v,l,m,s,w,q,r,f=g
    pw={}
    if i==3 and m:pw['Shrink']=-1
    if w:pw['Weak'if i==4 else 'Frail']=w
    if a==11 and f:pw['Strength']=2
    if pw!=dict(b['powers']):return False
    for j,t in enumerate(b['enemies']):
        if t['hp']!=g[1+j]:return False
        if not g[1+j]:continue
        u=g[6]
        if i==7 and m==1 and j:u+=3
        if i==6 and not x*y:u=5
        p={}
        if u:p['Strength']=u
        if i==6:p['Ravenous']=5
        if g[j+3]:p['Vulnerable']=g[j+3]
        if thorn(g,j):p['Thorns']=2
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
    assert used[4]==(a==12 and g[-1])
    rem=plus(plus(h,b),counts(v['discard']));want=active(a,g[-1])
    assert rem==change(want,3,1-used[3]),(a,g,h,b,rem,want,used)
def snap(a,f):
    x=f['deck'];assert [kind(z)for z in x]==sorted([kind(z)for z in x])or a in (1,2,3)
    for j,z in enumerate(x):
        if kind(z)!=4:assert z['level']==0;continue
        assert z['level']==int(a<=3)
        assert z['kind']==(NAMES2[a-1]if a<=3 else DECKS[a])
        assert j==({1:0,2:5,3:9}.get(a,11))
        assert (z['base_cost'],z['damage'],z['block'])==card(a,4)[:3]
def replay(seed,z,ctr):
    i=seed%8;a=seed//8%13;f=z[0];snap(a,f)
    root=origin(i,a,f);g,h,b=see(a,f,[root],deck(a))
    hp=64;e=3;d=0;total=0
    history=[];s=0;path=[];start=(g,h,b,e,d)
    check(a,f,g,h,b,e,d,hp)
    for j,y in enumerate(z[1:]):
        k=f['menu'][y['index']];path.append(k);ctr['step']+=1;ctr[k[0]]+=1;cut=False
        if k=='E':
            paid,ns=end(g,d);cut=True
            if sum(b)<5:ctr['shuffle']+=1
            if len(ns)>1:ctr['intent']+=1
            if 'board'in y:g,h,b=see(a,y,ns,b);e=3;d=0
        else:
            if len(k)==2 and thorn(g,int(k[1])):ctr['thorn']+=1
            g,h,e,d,paid=step(a,g,h,e,d,k)
            if g[0]==6 and g[1]*g[2]==0 and not dead(g)and not g[6]:ctr['stun']+=1
            if k[0]=='A'and a in (9,10)and not dead(g):
                cut=True;ctr['reveal']+=1;ctr['empty']+=b==Z
                if b==Z and len(path)>1:ctr['recycle_after_play']+=1
                v=y['board'];r=counts(v['bag'],True);nowh=counts(v['hand'])
                assert any((hh,rr)==(nowh,r)for hh,rr,n in extra(a,h,b)[0]),(a,g,h,b,nowh,r)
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
def test(path,n):
    lab=Lab();c=Counter();st=time.perf_counter()
    for i,a in cases():
        for k in range(n if i!=0 else n*3):
            s=seed(90+k,i,a);f=lab.start(s);z=[f];tape=[];rng=random.Random(s)
            while 'board'in f:
                x=f['menu']
                act=next((j for j,v in enumerate(x)if v.startswith('A')and k%2),rng.randrange(len(x)))
                tape.append(act);f,=lab(actions=[act]);z.append(f)
            try:replay(s,z,c)
            except Exception:put(path/f'err-{s}.gz',z);print(s,tape,flush=True);raise
    lab.close();print(c,flush=True);put(path/'random.json',dict(counts=c,seconds=time.perf_counter()-st))
if __name__=='__main__':test(K/'pilot'/sys.argv[1],int(sys.argv[2]))
