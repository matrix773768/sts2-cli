from freeze_ss import *
from machine2 import domain,case,Probe
def checked(u,w,g,s,a):
    assert u.menu(g,s)==w.menu(g,s)
    assert a in w.menu(g,s)
    out=u.step(g,s,a)
    assert w.step(g,s,a)==out
    return out
def basic(u,w,lab):
    v=read(Z2/'qa/negative.gz')['ten']
    f,=lab(**v['inp']);g=Extended(f);st=tuple(map(int,v['state']))
    guards=[]
    for j,(k,lv)in enumerate(g.tags):
        if k!=7:continue
        a=1+4*j
        fee,n,turn,d,fan=checked(u,w,g,st,a)
        assert n==1 and all(sum(y[0].to_bytes(16,'little'))==10 for _,y in fan)
        guards.append(fan[0][1][22])
    assert guards==[8,11]
    allm=[]
    # Every legal first class and every hand after either draw.
    for a in u.menu(g,st):
        fee,n,turn,d,fan=checked(u,w,g,st,a)
        allm.append((a,d,len(fan)))
        if n and not turn:
            for _,y in fan:
                for b in u.menu(g,y):checked(u,w,g,y,b)
    for trigger in (35,47,52,110,159):
        altered=list(st);altered[3+trigger]=1
        for act in u.menu(g,altered):assert u.call(g,'route',altered,act)==['0']
    assert u.plan(g,st,0)[0]['path']==u.plan(g,st,2)[0]['path']
    return dict(guards=guards,root=allm,disabled=[35,47,52,110,159])
def rage(u,w,lab):
    v=read(Z3/'supported-counter.json')
    seq=lab(**v['inp'],actions=v['tape']);g=Extended(seq[0]);s=g.init
    for f,nf in zip(seq,seq[1:]):
        a=next(k for k,i in check.compare(g,s,u,f).items()if i==nf['index'])
        checked(u,w,g,s,a)
        s=check.audit_edge(g,s,a,u,f['board']['hp'],nf)[0]
    assert sha(raw(seq[-1]))==v['public']and s[1]==0 and s[38]==3
    r=next(a for a in u.menu(g,s)if g.label(a)=='ShrugItOff')
    a=1+4*g.tags.index((28,0))
    _,_,_,d,fan=checked(u,w,g,s,r)
    [(n,y)]=[(n,y)for n,y in fan if a in u.menu(g,y)]
    _,_,_,_,[(_,z)]=checked(u,w,g,y,a)
    assert z[38]==6 and [n,d]==v['chance']==[1,10]
    assert all(u.call(g,'route',z,t)==['0'] for t in u.menu(g,z))
    assert all(y1[38]==0 for _,y1 in checked(u,w,g,z,0)[4])
    return dict(prefix=v['tape'],weight=[n,d],block_rate=z[38],prior_compact=v['compact'],origin=v['public'])
def pending(u,w,lab):
    for m in domain('diagnostic')[:60]:
        inp=case(m,0,['RageCard','NeowsFury'])
        seq=lab(**inp);f=seq[0];g=Extended(f);s=g.init
        menu=check.compare(g,s,u,f);idx=menu[0];nf,=lab(actions=[idx])
        s=check.audit_edge(g,s,0,u,64,nf)[0];f=nf
        acts=check.compare(g,s,u,f)
        if not all(any(g.label(a).startswith(k) for a in acts)for k in ('RageCard','NeowsFury')):continue
        tape=[idx];log=[]
        for name in ('RageCard','NeowsFury','done'):
            menu=check.compare(g,s,u,f);a=next(a for a in menu if g.label(a).startswith(name))
            idx=menu[a];tape.append(idx);nf,=lab(actions=[idx])
            checked(u,w,g,s,a);s=check.audit_edge(g,s,a,u,f['board']['hp'],nf)[0];f=nf
            log.append([s[22],s[27],s[38],sha(raw(nf))])
        assert [r[0]for r in log]==[0,0,3]and log[1][1]==2
        return dict(inp=inp,tape=tape,log=log)
    raise ValueError('not reached')
def edge(u,w,lab):
    for m in domain('diagnostic')[:40]:
        inp=case(m,0,['PommelStrike','ShrugItOff','Headbutt'])
        f,=lab(**inp);g=Extended(f);s=list(g.init)
        if not any(g.label(a).startswith('PommelStrike')for a in u.menu(g,s)):continue
        a=next(a for a in u.menu(g,s)if g.label(a).startswith('PommelStrike'))
        s[3]=1;fee,n,t,d,[(weight,after)]=checked(u,w,g,s,a)
        assert after[3]==n==0 and d==weight==1
        # Two bag states differing solely by a known top. Respect that top.
        s[3]=g.init[3];i=next(i for i in range(16)if (s[1]>>(8*i))&255)
        normal=checked(u,w,g,s,a)
        s[26]=1+i;expected=checked(u,w,g,s,a)
        assert len(expected[-1])==1<len(normal[-1])and expected[-1][0][1][1]==s[1]-(1<<(8*i))
        return dict(inp=inp,action=a,kill_draw=n,unseen=len(normal[-1]),known=len(expected[-1]))
def main():
    rows=locked();x=actual(rows[:1])[rows[0]['entry']]
    f=x['f'];b=dict(f['board'],potions=['UnsupportedPotion'])
    z=classify(dict(f,board=b))[0]
    assert 'potion.UnsupportedPotion'in z
    u=Dual('final');w=Unit('w');lab=Probe('g3')
    try:
        out=dict(refusal=z)
        for fn in (basic,rage,pending,edge):
            v=fn(u,w,lab);out[fn.__name__]=v;print(fn.__name__,str(v)[:220])
        putss('bounds.gz',out)
    finally:lab.close();w.close();u.close()
if __name__=='__main__':main()
