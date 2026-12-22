"""Confront previously separate, already learned card transitions. One retrospective observation per identity."""
from lab import *
from latent_rules import LIB,select
from itertools import product
from functools import lru_cache
J=D/'junction'
B=D/'turn';L=D/'latent'
# Bits of the interaction hypothesis. No card name enters the dynamics.
BITS='scale_grants scale_exhaust stack_scale stack_guard guard_late guard_dex guard_chain pay_late enemy_zero'.split()
HYP=list(product([0,1],repeat=len(BITS)))
@lru_cache(None)
def base():return js(B/'learned4.json')['chosen']
def decode():
    cards=js(L/'actions.json')
    info=js(L/'classes.json')
    obs=unpack(L/'source.gz')+unpack(L/'witness.gz')
    known={};items=[]
    for i,obj in enumerate(obs):
        name=obj['name']
        if not obj['seen']:continue
        seen=[obj['seen'][str(k)]for k in info['order']]
        choice=info['prior'][i]if i<len(info['prior'])else select([seen[0]['q']],info['prior'])[0]
        # Same first paid command for the new form. Do not ask for any new labels.
        j=info['order'][0]if i<len(info['prior'])else 0
        f=L/'screen'/obj['file']
        assert fh(f/'raw0.gz')==fh(f/'raw1.gz')
        z=unpack(f/'raw0.gz')[j]
        x,y=[next(r for r in z if r[0]==k)for k in (0,1)]
        a=cards[name]
        assert x[3]-y[3]==a[1]
        damage=a[6]*(a[2]+x[6])
        residual=max(x[5]-damage,0)-y[5]
        assert residual>=0 and x[1]>=y[1]
        kind,n,den,method=LIB[choice]
        assert kind in ('guard','per','id')
        if kind=='per':assert method=='floor'and (n,den)==(3,2)
        delta=[v-u for u,v in zip(x[6:10],y[6:10])]
        known[name]=dict(ratio=int(kind=='per'),block=n*int(kind=='guard'),delta=delta,hp=x[1]-y[1],strip=residual)
        items.append(dict(entity=name,known=i<len(info['prior']),file=obj['file'],command=j,rule=choice,**known[name]))
    for name,a in js(B/'deck.json').items():
        if name in cards or name.rstrip('+')in ('Pounce','Feed'):continue
        kind='Attack'if a[2]else'Skill'
        cards[name]=[*a[:5],kind,a[-1]]
    deck={}
    for name,a in cards.items():
        if name.startswith('HighFive'):continue
        meta=known.get(name,dict(ratio=0,block=0,delta=base()['buff'].get(str(a[0]),[0]*4),hp=0,strip=0))
        deck[name]=a+[meta['ratio'],meta['block'],meta['delta'],meta['hp'],meta['strip']]
    return deck,items
def one(x,a,r):
    ag,ae,ss,sg,late,dex,chain,pay,clear=r
    en,hp,armor,block,strength,d,f,j,z,life,v,g=x
    _,cost,hit,guard,burn,kind,hits,ratio,more,delta,selfcost,removal=a
    assert en>=cost and hp>0
    if not pay:life-=selfcost
    if removal:armor=0 if clear else max(0,armor-removal)
    # Event 0 attack; 1 block; 2 exhaust; 3 end action; 4 block at attack play.
    trigger=kind=='Attack' and g>0
    events=([0]*hits,[1]*int(guard>0),[2]*burn)
    seq=[q for t in base()['order']for q in events[t]]
    if trigger:seq.insert(len(seq)if late else 0,4)
    stack=[(k,0)for k in reversed(seq)]
    while hp>0 and stack:
        p,n=stack.pop()
        if p==4:
            block+=g+d*dex
            if chain and j:stack.append((0,1))
            continue
        if p==0:
            val=hit+strength if not n else j if n==1 else z
            if n==0 or (ag if n==1 else ae):
                for _ in range(v):val=(val*3)//2
            hp=max(0,hp-max(0,val-armor))
            armor=max(0,armor-val)
        elif p==1:
            block+=f if n else guard+d
            if j:stack.append((0,1))
        elif p==2:
            if z:stack.append((0,2))
            if f:stack.append((1,2))
    if pay and hp>0:life-=selfcost
    # Both types persist inside this turn. Repeated effects may accumulate or share a single scale.
    v=v+ratio if ss else max(ratio,v)
    g=g+more if sg else max(g,more)
    strength+=delta[0];d+=delta[1];f+=delta[2];j+=delta[3]
    return en-cost,hp,armor,block,strength,d,f,j,z,life,v,g
def run(x,hand,r):
    t=(*x,70,0,0)
    for a in hand:
        if t[1]==0:break
        t=one(t,a,r)
    return t[:8]+t[9:10]
def tree(x,hand,r):
    out={}
    def walk(t,path):
        out[path]=t[:8]+t[9:10]
        if not t[1]:return
        for i,a in enumerate(hand,1):
            if str(i)not in path and a[1]<=t[0]:
                walk(one(t,a,r),path+str(i))
    walk((*x,70,0,0),'')
    return out
def read(z):return tuple(z[u]for u in (3,4,5,2,6,7,8,9,1))
def reward(t,h,p):
    return h-t[1]-2*(70-t[8])-int(t[1]>0)*2*max(0,p-t[3])
def decision(trees,h,p):
    plan=[];values=[]
    for u in trees:
        key=min(u,key=lambda k:(-reward(u[k],h,p),len(k),k))
        plan.append(key);values.append(reward(u[key],h,p))
    return int(np.argmax(values)),plan,values
if __name__=='__main__':
    with job('junction-start'):
        deck,items=decode()
        print(len(deck),len(items),len(HYP),[(w['entity'],w['hp'],w['strip'])for w in items if w['hp']or w['strip']])
        # Positive and negative controls, distinguishing exact endpoints.
        q=[3,32,0,3,0,0,1,4,0]
        hand=[deck[k]for k in ('Bash','Shiv')]
        results=Counter(run(q,hand,m)for m in HYP)
        assert len(results)>1 and q[1]==32
        assert len({run(q,hand[:1],m)for m in HYP})==1
        print(results.most_common(3))
        print(put(J/'attributes.json',deck),table('junction-entity',items))
