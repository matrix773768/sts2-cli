"""Assembler, public protocol and reveal-bounded real controller."""
from ctx3 import *
LANES=(0,1,2,3,28,12,None,7,10,8)
CODES=(1,5,3,None,7,9,None,13,14,15)
WORDS=['','S0','S1','B0','B1','D','E','A','','T0','T1','','','R','L','I']
FIELDS={0:(1,6,0,1),1:(1,0,5,0),2:(2,8,0,1),3:(0,0,0,0),7:(1,0,8,0),8:(1,0,0,0),10:(0,0,0,0),28:(0,0,0,0),12:(1,5,0,1)}
def assemble(f):
    g=Game(f);g.maxhp=f['board']['max_hp']
    assert g.enemy in ORDER and not f['board']['potions']
    assert all(k in FIELDS and u==0 and tuple(spec)==FIELDS[k] for k,u,*spec in g.data)
    assert list(g.count[k] for k in range(4))==[5,4,1,1] and all(g.count[k]<=1 for k in FIELDS if k>3)
    assert set(dict(f['board']['relics']))<={'BurningBlood'}
    g.slots=[LANES.index(k)for k,_ in g.tags]
    g.mask=sum(g.count[k]<<j for j,k in enumerate((28,12,7,10,8)))
    return g
def pack(g,s):
    h,b,_,*x=s
    assert not x[24]and x[17]in (0,2)and x[35]in (0,3) and x[18]<=5
    def unpack(n):
        r=[0]*10
        for j,k in enumerate(g.slots):r[k]=n>>(8*j)&255
        assert sum(r)==sum(n.to_bytes(16,'little'))
        return tuple(r)
    i=g.enemy
    st=(i,x[0],x[1],x[6],x[7],x[12],x[14]if i==4 else x[13],x[16]if i==4 else x[14],x[3],x[4],x[17]+x[35]//3)
    return st,unpack(h),unpack(b),x[18],x[19]
def encode(g,a):
    assert 0<=a<=64
    return CODES[g.slots[(a-1)//4]]+(a-1)%4 if a else 6
class X(Engine):
    def __init__(self,tag):
        super().__init__(tag)
        self.large=Unit('w')
    def close(self):super().close();self.large.close()
    def request(self,z,mask,t,hp,budget,model,reset,tail=()):
        g,h,b,e,d=z
        assert 0<hp<=64 and 1<=t<=6 and sum(h)<=5 and e<=5
        data=[budget,int(reset),mask,t,*g,*b,*h,e,d,model,hp,*tail]
        return self.ask(' '.join(map(str,data)).encode()).split()
    def plan(self,z,mask,t,hp,budget,model,reset=False):
        path,val,*stats=self.request(z,mask,t,hp,budget,model,reset)
        codes=[int(a,16)for a in format(int(path),'x')]if int(path)else []
        assert all(WORDS[a]for a in codes)and len(codes)<=6
        return dict(path=codes,v=float(val),t=t,work=budget,**dict(zip(('visits','edges','hits','states','menus','ns'),map(int,stats),strict=True)))
    def expand(self,z,mask,hp,code):
        cost,den,n,*rows=map(int,self.request(z,mask,1,hp,1,2,True,[code]))
        assert len(rows)==34*n
        support=Counter()
        for j in range(0,len(rows),34):
            w,*y=rows[j:j+34];support[(tuple(y[:11]),tuple(y[11:21]),tuple(y[21:31]),*y[31:])]+=F(w,den)
        assert sum(support.values())==int(bool(n))
        return cost,support
def depth3(g,cfg):
    return cfg['depthB'if g.count[10]else 'depthR'][ORDER.index(g.enemy)]
def policy(u,z,g,hp,cfg,first):
    goal=depth3(g,cfg);trials=[]
    for t in range(goal,0,-1):
        q=u.plan(z,g.mask,t,hp,cfg['work'],cfg['model'],first and t==goal)
        trials.append(q)
        if q['path']:return q,trials
    raise ValueError('incomplete')
def play(p,u,inp,cfg):
    a=clock2(u,p);row=dict(tape=[],parts=[],edges=[])
    try:
        f,=p(**inp);g=assemble(f);s=g.init;hp=f['board']['hp'];assert hp==64
        row.update(mask=g.mask,key=g.code)
        while 'board'in f:
            z=pack(g,s);idx=len(row['tape'])
            q,tries=policy(u,z,g,hp,cfg,idx==0)
            part=dict(at=idx,root=z,hp=hp,tries=tries);row['parts'].append(part)
            for j,k in enumerate(q['path']):
                assert len(row['tape'])<180 and (k!=14 or hp>3)
                menus=check.compare(g,s,u.large,f)
                [(act,physical)]=[(x,y)for x,y in menus.items()if encode(g,x)==k]
                nf,=p(actions=[physical]);row['tape'].append(physical)
                y,paid,w,d=check.audit_edge(g,s,act,u.large,hp,nf)
                row['edges'].append(dict(act=act,code=k,public=sha(raw(f)),support=[w,d],paid=paid))
                hp-=paid;f=nf;s=y
                if y is None or k in (6,13):
                    assert j+1==len(q['path']) or hp==0
                    break
            else:raise ValueError('incomplete segment')
        u.clear();b=clock2(u,p)
        info=battles.verify_physical(p,inp,row)
        assert info['loss']==64-hp
        return dict(row=row,arm='X',peak=meter(u.p)[1],**info,**cost2(a,b))
    except Exception:
        return dict(row=row,arm='X',error=battles.traceback.format_exc()[-1600:],**cost2(a,clock2(u,p)))
