"""Whitelist projection only. No job, donor, stream, action history or label accepted."""
import numpy as np, orjson,zlib,functools
from collections import Counter
CAP=64
DIM=20
SIZE=2048
THRESH=((6,5,0),(9,5,0),(6,8,0),(6,5,1),(12,0,0),(0,10,1))
def questions(b):
    e=b['enemies'][0]if b['enemies']else {}
    atk=sum(u[0]*u[1]for t in b['enemies']if t['hp']>0 and (u:=t.get('attack')))
    return (*THRESH,(min(max(1,e.get('hp',10)-1),9),min(max(1,atk),9),0))
@functools.lru_cache(16384)
def token(name):return 1+zlib.crc32(name.encode())%(SIZE-1)
def identity(c):
    return token('card'+c['kind'])
@functools.lru_cache(8192)
def card(kind,t,target,level,cost,base,dmg,blk,replay,alter):
    return (token('card'+kind),cost*.4,base*.4,dmg*.05,blk*.05,level,t=='Attack',t=='Skill',t=='Power',
            target=='AllEnemies',replay*.5,token(target),token(t),alter)
def cp(c):
    return card(c['kind'],c['card_type'],c['target'],c['level'],c['cost'],c['base_cost'],c['damage'],c['block'],c['replay'],
        token(str((c['cost_modifiers'],c['variables'],c['keywords'],c['enchantments'],c['affliction'],c['tags']))))
def project(b):
    es=b['enemies'];active=[e for e in es if 0<e['hp']<1000000]
    hp=lambda e:min(max(e['hp'],0),500)
    attack=lambda e:(e['attack'][0]*e['attack'][1]if e.get('attack') and e['hp']>0 else 0)
    inc=sum(map(attack,active))
    pw=dict(b['powers'])
    z=[b['hp']/80,b['max_hp']/80,b['energy']/4,b['max_energy']/4,b['block']/20,
       b['round']/10,b['turn']/10,b['stars']/5,b['gold']/300,len(active)/3,inc/30,
       sum(hp(x)+x['block']for x in active)/150,max([hp(e)for e in active]+[0])/150,
       len(b['potions'])/3,len(b['relics'])/10,b['choice']is not None,
       b['phase']=='PlayerTurnStart',sum(n for _,n in b['bag'])/15,
       *[len(b[k])/10 for k in ('top','bottom','hand','discard','exhaust','play')],
       *[pw.get(t,0)/5 for t in ('Strength','Dexterity','Vulnerable','Frail','Weak','Rage','Barricade','Vigor')]]
    rows=[]
    for i,e in enumerate(es):
        p=dict(e['powers'])
        rows.append((token(e['kind']),1,1,i/5,hp(e)/120,e['block']/20,e['max_hp']/160,attack(e)/25,
            e['hp']>=1000000,e['hp']<=0,p.get('Strength',0)/5,p.get('Vulnerable',0)/3,p.get('Weak',0)/3,
            e['consecutive']/4,e['attack'][1]if e['attack']else 0,token(str(e['intent'])),
            token(str(e['previous_intent'])),token(str(e['powers'])),token(str(e['visible_intents'])),i==0))
    for k,zone in enumerate(('hand','top','bottom','bag','discard','exhaust','play'),2):
        for i,item in enumerate(b[zone]):
            c,n=item if k==5 else (item,1)
            v=cp(c)
            rows.append((v[0],k,n,i/10 if k in (2,3,4,8)else 0,*v[1:11],0,*v[11:],0,0))
    for k,zone in enumerate(('powers','relics','potions'),9):
        for j,item in enumerate(b[zone]):
            a,x=(item,b['potion_slots'][j])if k==11 else item
            rows.append((token(zone+a),k,1,0,(x or 0)/5,x is None,*([0]*14)))
    if not rows:rows=[(1,1,1)+tuple([0]*17)]
    return rows,z,questions(b)
def pack(bs,stats=None):
    n=len(bs)
    grid=np.zeros((n,CAP,DIM),np.float32)
    extra=[];q=[]
    for i,b in enumerate(bs):
        rows,z,k=project(b)
        if stats is not None:stats['truncated']+=int(len(rows)>CAP)
        grid[i,:min(CAP,len(rows))]=rows[:CAP]
        extra.append(z);q.append(k)
    return grid,np.array(extra,np.float32),np.array(q,np.float32)


