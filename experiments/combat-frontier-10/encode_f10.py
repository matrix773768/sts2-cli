"""Pure public encoding. This module has no filesystem, old score or receipt inputs."""
import math,re,zlib,json
import numpy as np
VERSION='F10/B/public-pair-v1'
TARGET='native-settled-hp-difference/defeat-zero/tree10'
def token(v,key,amount=.25):
    h=zlib.crc32(str(key).encode('utf8'))
    v[(h>>1)%len(v)]+=amount if h%2 else -amount
def num(v):return float(v) if isinstance(v,(int,float))else 0.
def incoming(e):
    a=e.get('attack')or (0,0)
    return max(a[0],0)*a[1] if 0<e['hp']<1000000 else 0
def power(b,k):return dict(b['powers']).get(k,0)
def life(e):return max(0,min(e['hp'],600))
def raw(b):
    e=[x for x in b.get('enemies',[])if x['hp']>0]
    return [b['hp'],sum(life(x)for x in e),sum(incoming(x)for x in e),len(e),len(b.get('potions',[]))]
def board(b):
    # Ordered live target slots, then public zones. No unknown order information.
    hp,enemy,hit,n,p=raw(b)
    a=[hp/60,b['max_hp']/90,b['block']/20,b['energy']/3,b['max_energy']/3,enemy/150,hit/25,n/2,p/2,
       max(0,hit-b['block'])/25,min(1,hp/(1+hit)),b['turn']/8,b['round']/8,b['stars']/5,
       b['gold']/250,len(b['relics'])/12,int(bool(b['play'])),int(bool(b['choice']))]
    a.extend(power(b,k)/v for k,v in [('Strength',5),('Dexterity',3),('Weak',2),('Frail',2),('Vulnerable',3),('Intangible',1),('Plating',6)])
    h=[0.]*64
    for label in ('relics','powers'):
        for k,v in b[label]:token(h,(label,k),.16+.035*num(v))
    for v in b['potions']:token(h,('item',v))
    for i,e in enumerate(b['enemies']):
        token(h,('kind',e['kind']));token(h,(i,e['intent']))
        for k,v in e['powers']:token(h,(i,k),.08+.03*num(v))
    for i in range(4):
        if i>=len(b['enemies']):a.extend([0.]*11);continue
        e=b['enemies'][i];t=incoming(e)
        a.extend([life(e)/90,life(e)/max(1,e['max_hp']),e['block']/12,t/20,int(t>0),int(e['hp']>=1000000),
          power(e,'Strength')/6,power(e,'Vulnerable')/2,power(e,'Weak')/2,e['consecutive']/4,
          min(2,life(e)/max(t,5))/2])
    for name in ('hand','bag','top','bottom','discard','exhaust'):
        counts=[0.]*9
        for j,item in enumerate(b[name]):
            c,n=item if name=='bag' else (item,1)
            cost=c['cost'];hit=max(0,c['damage']);shield=max(0,c['block'])
            for k,v in enumerate([1,c['level'],max(0,cost),hit,shield,c['card_type']=='Power',
                    cost==0,c['card_type']in ('Curse','Status'),c['card_type']=='Attack']):counts[k]+=v*n
            slot=j if name in ('top','bottom')else -1
            token(h,(name,slot,c['kind'],c['level'],cost),n*.20)
            if c.get('replay')or c.get('cost_modifiers')or c.get('enchantments'):
                token(h,('special',c['kind']),.2*n)
        a.extend(x/y for x,y in zip(counts,(10,5,12,80,40,3,5,4,7)))
    return a+h
def payment(b,t):
    # Native boundary, observed or independent conditional. Pay only through the final label.
    hp,enemy,due,_,pot=raw(b)
    if t is None:return [0.]*14
    end=bool(t.get('terminal'));nh,ne,nd,n,m=raw(t)
    return [1,int(end),int(end and nh>0),int(end and nh<=0),nh/60,(nh-hp)/10,ne/120,(enemy-ne)/25,nd/20,
          (due-nd)/20,n/2,(m-pot)/2,nh/max(1,ne+nh),min(25,max(0,nd-nh))/20]
def state_vec(b):
    return [0.]*187 if not b or b.get('terminal') else board(b)
def observable(pub,word):
    act=pub['actions'][word[0]]
    tail=next((e for e in pub['events']if e['prefix']+[e['reveal_action']]==word),None)
    h=[0.]*40
    token(h,('first',act['kind'],act['card']))
    token(h,('operation',act['action']))
    if tail:
        t=tail.get('binding')or{}
        token(h,('last',tail['event'],t.get('card'),t.get('action')))
    target=re.search(r'target: Some\((\d+)\)',act['action'])
    dst=int(target[1])if target else -1
    a=[len(word)/5,int(bool(tail)),int(bool(tail and tail['event']=='unknown_draw')),
       int(act['kind']=='card'),int(act['kind']=='end_turn'),int('Potion'in act['action']),int(dst<0)]
    a.extend(int(dst==j)for j in range(4))
    for i,v in enumerate(word):token(h,('instruction',i,v),.09)
    return a+h
def mean2(x,y):return [(a+b)*.5 for a,b in zip(x,y,strict=True)]
def common(pub,word,known,c0,c1,root):
    b=pub['board']
    def get(c):
        if 'error'in c:return None
        return c['bound']if c['hp']==None else dict(terminal=True,hp=c['hp'])
    x,y=get(c0),get(c1)
    a,c=payment(b,x),payment(b,y)
    f,g=state_vec(x),state_vec(y)
    k=state_vec(known)
    assert len(root)==len(k)==len(f)==len(g)
    # A candidate is scored on its own. Position in the menu is never encoded.
    return mean2(a,c)+[abs(u-v)/2 for u,v in zip(a,c)]+payment(b,known)+observable(pub,word)+root+k+mean2(f,g)
def detailed(v,hp):
    side=[];steps=[]
    for r in v:
        score=r.get('score');ok=score!=None
        trace=r.get('series');gap=r.get('gap',{})
        terminal=bool(r.get('terminal'))
        cause=r.get('reason','')
        # Shared slots 0..3 carry only scalar, availability and real terminal.
        scalar=[int(ok),int(terminal),score/60 if ok else 0,(score-hp)/30 if ok else 0]
        detail=[int(bool(trace)),int(cause=='limit'),int(cause=='crowd'),int(cause=='types'),int(bool(cause)and cause not in ('limit','crowd','types')),
             math.log1p(r.get('states',0))/9,math.log1p(r.get('plans',0))/12,
             len(gap.get('cards',[]))/8,len(gap.get('powers',[]))/5,sum(map(len,gap.get('enemy',[])))/5,
             r.get('exact',0)/max(1,r.get('laws',1)),r.get('reduced',0)/max(1,r.get('laws',1)),
             int(any(x not in ('cycle','threshold')for x in r.get('method',[]))),int(len(r.get('wake',[]))>1)]
        side.append(scalar+detail)
        seq=[]
        for j in range(4):
            if not trace:seq.append([0.]*23);continue
            slot=trace[5+j*15:20+j*15]
            a,b,c,d,e=r['calendar'][j]
            seq.append([trace[j]/12,a/25,b/25,c/15,d/15,e/10,int(a+b==0),trace[4]/25 if j==3 else 0]+
                [x/y for x,y in zip(slot,(1,100,80,25,25,25,15,10,12,5,1,100,80,1,5),strict=True)])
        steps.append(seq)
    meta=mean2(*side)
    points=meta[:4]+[abs(side[0][k]-side[1][k])/2 for k in (0,2,3)]
    quality=meta[4:]
    seq=[mean2(x,y)for x,y in zip(*steps)]
    # Variation across two outer conditional worlds, distinct from internal probability mass.
    for j in range(4):seq[j].extend(abs(steps[0][j][k]-steps[1][j][k])/2 for k in (0,13,14,21))
    return points+quality+sum(seq,[])
def encode(obj):
    pub=obj['public'];root=board(pub['board']);hp=pub['board']['hp']
    left=[];right=[]
    for i,w in enumerate(obj['words']):
        left.append(common(pub,w,obj['known'][i],obj['columns'][0][i],obj['columns'][1][i],root))
        if obj.get('flows'):right.append(detailed([row[i]for row in obj['flows']],hp))
        else:right.append([0.]*129)
    a=np.asarray(left,dtype=np.float32);b=np.asarray(right,dtype=np.float32)
    assert a.shape==(len(left),654)and b.shape==(len(left),129),(a.shape,b.shape)
    assert np.isfinite(a).all()and np.isfinite(b).all()
    return np.clip(a,-4,4),np.clip(b,-4,4)
