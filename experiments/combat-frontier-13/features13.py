"""Only common public C fields. Both leaf and natural trajectories use this module."""
import math,time,functools,orjson,zlib
import numpy as np
from collections import Counter,defaultdict
import deal13 as dl
from deal13 import ZONES
@functools.lru_cache(16384)
def token(x):return (zlib.crc32(x.encode())%4093)+1
def tok(x):return token(orjson.dumps(x,option=orjson.OPT_SORT_KEYS).decode())
def tag(e):return e['kind'].split('"')[1] if '"'in e['kind']else e['kind']
def card(x):
    # No target probabilities, inferred combat effects or manually constructed combos.
    return [token('id:'+x['kind']),token(x['target']),token(x['card_type']),
        tok([x[n]for n in ('affliction','cost_modifiers','enchantments','keywords','tags','variables')]),
        x['cost']/3,x['base_cost']/3,x['level'],x['damage']/12,x['block']/12,x['replay']/3,
        len(x['cost_modifiers'])/3,len(x['enchantments'])/3]
def attack(e):
    return math.prod(e['attack']) if e['hp']>0 and e['attack'] else 0
def enemy(e,j):
    p=dict(e['powers']);atk=attack(e);live=e['hp']>0
    return [token(e['kind']),tok(e['intent']),tok(e['visible_intents']),tok(e['previous_intent']),tok(e['powers']),
        j/5,live,min(400,max(0,e['hp']))/100,min(e['max_hp'],400)/150,e['block']/20,
        atk/30,(e['attack']or [0,0])[1]/3,e['consecutive']/4,
        p.get('Strength',0)/5,p.get('Vulnerable',0)/3,p.get('Weak',0)/3,
        p.get('Sandpit',0)/5,p.get('Asleep',0)/3,p.get('Reattach',0)/25,p.get('HardenedShell',0)/20,
        p.get('Infested',0)/5,p.get('Intangible',0),p.get('SteamEruption',0)/30,e['hp']>=1000000]
NAMES=('T1','T2','T3','T4','long','attack','sandpit','sleep','vulnerable','reattach')
NW=len(NAMES)
def windows(e):
    # [valid, first, end, known duration, attack, hits, threshold, conditional,
    #  coverage T1..T4]. Durations are conditional on no intervening change.
    p=dict(e['powers']);live=e['hp']>0;a=attack(e)
    horizon=[0.]*4
    def row(i,j,amount=0,hits=0,value=0,condition=0,known=1):
        return [1,i/4,j/4,known,amount/30,hits/3,value,condition,*[int(i<=k<=j)for k in range(1,5)]]
    zero=[0.]*12
    w=[row(i,i,a if i==1 else 0,(e['attack']or [0,0])[1]if i==1 else 0,known=int(i==1 and e['intent']is not None))
       for i in range(1,5)]+[row(5,5,known=0)]
    w.append(row(1,1,a,e['attack'][1],int(a>=18),1)if live and a>0 else zero)
    # Enemy-side tick consumes one point at side start. Zero is fatal if not deferred.
    v=p.get('Sandpit',0);w.append(row(1,v,value=v/5,condition=1) if live and v>0 else zero)
    # Damage can cause early waking. No forecast of the next intent is exposed.
    v=p.get('Asleep',0);w.append(row(1,v,value=v/3,condition=1)if live and v>0 else zero)
    v=p.get('Vulnerable',0);w.append(row(1,v,value=v/3,condition=1) if live and v>0 else zero)
    v=p.get('Reattach',0);w.append(row(0,0,value=v/25,condition=1,known=0) if v and not live else zero)
    if not live:w[:5]=[zero]*5
    return w
def global_c(b,zones):
    p=dict(b['powers']);active=[e for e in b['enemies']if e['hp']>0]
    return [b['hp']/80,b['max_hp']/80,b['block']/20,b['energy']/4,b['max_energy']/4,
        b['turn']/10,b['round']/10,b['turn']!=b['round'],b['stars']/5,b['gold']/300,
        len(b['potions'])/3,len(b['relics'])/10,len(active)/3,sum(attack(e) for e in active)/35,
        sum(min(400,e['hp'])+e['block']for e in active)/150,max([attack(e) for e in active]+[0])/30,
        b['choice']is not None,*[len(q)/10 for q in zones],
        *[p.get(k,0)/5 for k in ('Strength','Dexterity','Weak','Frail','Vulnerable','Thorns','DemonForm',
        'Inferno','Plating','Stampede','MindRot','Disintegration','DrawCardsNextTurn','Pyre','Barricade','Vigor')]]
def assets(b):
    for field in ('relics','powers','potions'):
        for i,r in enumerate(b[field]):
            n,v=(r,b['potion_slots'][i])if field=='potions'else r
            yield [token(field+n),0 if v is None else v/5,float(v is None)]
def prepare(b):
    b=dl.canon(b)
    cards,z=dl.flatten(b)
    why,f,p,n=dl.law(b,cards,z)
    # Query/hand interfaces cannot see private enemy ids. Slot is the public roster position.
    return cards,z,why,f,p,n,global_c(b,z),[enemy(e,j)for j,e in enumerate(b['enemies'])],list(assets(b)),[windows(e)for e in b['enemies']]
class Frame:
    """Store compact integer entity references. Expand only one minibatch at a time."""
    def __init__(self,bs,online=False):
        self.reasons=[];self.keys=[];self.cover=Counter()
        card_ids={};cardtab=[[0.]*12]
        self.tab={};self.tick=Counter();start=time.perf_counter()
        def encode(c):
            x=orjson.dumps(c,option=orjson.OPT_SORT_KEYS)
            if x not in card_ids:
                card_ids[x]=len(cardtab);cardtab.append(card(c))
            return card_ids[x]
        data=[];cm=am=em=1
        for b in bs:
            cards,z,why,f,p,n,g,e,a,w=prepare(b)
            if online:self.keys.append(dl.key(b))
            self.reasons.append(why)
            ints=[encode(x) for x in cards]
            powers=dict(b['powers'])
            free=[j+1 for j,x in enumerate(cards) if dl.arrival(x,powers) is not x]
            data.append((ints,z,why,f,p,n,g,e,a,w,free))
            cm=max(cm,len(cards));am=max(am,len(a));em=max(em,len(e))
        self.tick['prepare']=time.perf_counter()-start
        start=time.perf_counter()
        self.size=len(data)
        def alloc(k,*shape,dt=np.float32):
            self.tab[k]=np.zeros((len(data),*shape),dt)
            return self.tab[k]
        ids=alloc('cid',cm+1,dt=np.int32);zone=alloc('zone',cm+1,dt=np.uint8)
        pos=alloc('pos',cm+1,dt=np.uint8)
        valid=alloc('valid',dt=np.bool_)
        fix=alloc('fix',10,dt=np.int32);pool=alloc('pop',cm,dt=np.int32)
        cnt=alloc('cnt',dt=np.int32);take=alloc('take',dt=np.int32)
        g=alloc('g',40);a=alloc('a',am,3);e=alloc('e',em,24);w=alloc('w',em,NW,12)
        free=alloc('free',cm+1,dt=np.bool_)
        for i,(cs,z,reason,f,p,n,gi,ei,ai,wi,discounts)in enumerate(data):
            free[i,discounts]=True
            ids[i,1:len(cs)+1]=cs
            j=1
            for k,s in enumerate(z):
                zone[i,j:j+len(s)]=1+k
                if k in (1,2):pos[i,j:j+len(s)]=range(1,len(s)+1)
                j+=len(s)
            valid[i]=reason=='ok'
            fix[i,:len(f)]=[j+1 for j in f]
            pool[i,:len(p)]=[j+1 for j in p];cnt[i]=len(p);take[i]=n
            g[i]=gi
            if ai:a[i,:len(ai)]=ai
            if ei:
                e[i,:len(ei)]=ei;w[i,:len(wi)]=wi
        self.cards=np.asarray(cardtab,np.float32)
        self.tick['pack']=time.perf_counter()-start
    def args(self,ix,k=0,rng=None,domain=None):
        import torch
        tick=time.perf_counter();t={name:x[ix] for name,x in self.tab.items()}
        hands=None
        if k:
            part=[t[q] for q in ('fix','pop','cnt','take')]
            if domain is None:hands=dl.deal(*part,rng,k)
            else:hands=dl.banks(*part,[self.keys[x]for x in ix],domain,k)
            hands=torch.from_numpy(hands).long()
        self.tick['sample'+str(k)]+=time.perf_counter()-tick
        out={q:torch.from_numpy(t[q])for q in ('g','a','e','w','zone','pos','valid','free')}
        out['cards']=torch.from_numpy(self.cards[t['cid']])
        out['hands']=hands
        return out
