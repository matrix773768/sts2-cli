"""Unlabelled additive deck process. No outcome fields, rollout engine or combat policy."""
from diversity import *
import mmap,random,math
def rng(group,stream):
    return random.Random((SEED<<40)+(group<<8)+stream)
class Bank:
    def __init__(self):
        self.meta=read(Z/'bank.json')
        self.cards=self.meta['cards']
        self.tokens={c['token']:j for j,c in enumerate(self.cards)}
        self.start=[self.tokens[k+'|0|'] for k in INIT]
        self.settings=self.meta['rules'];self.families=self.settings['families']
        with open_pin(self.meta['data']).open('rb') as f:self.mem=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
        self.pos={k:np.array(v,dtype='int64') for k,v in load(self.meta['lists']).items()}
        self.canonical=[(c['name'],c['level'],c['ench'],c['cost'],c['base'],int(c['x'])) for c in self.cards]
    def get(self,offset):
        end=self.mem.find(b'\n',offset)
        assert end>offset
        return orjson.loads(self.mem[offset:end])
    def hashes(self,deck):
        rows=[self.canonical[x] for x in deck]
        return [hashlib.sha256(packed(r)).hexdigest() for r in (sorted(rows),rows)]
    def schedule(self,i):
        # Fix the calendar before sampling any menu contents. Floors are synthetic coordinates.
        ticks=[];r=rng(i,1);s=rng(i,2);ex=rng(i,3)
        for a in (1,2):
            first,last,treasure=(1,15,9) if a==1 else (17,30,24)
            count=r.randint(7,10)
            shops=[r.randint(first+1,first+3)]
            if r.random()<.38:shops.append(r.randint(last-4,last-1))
            camps=[r.randint(first+4,first+6),last]
            pool=[f for f in range(first+1,last) if f!=treasure and f not in shops+camps]
            rewards=[first,16] if a==1 else [first]
            rewards+=r.sample(pool,min(count-len(rewards),len(pool)))
            for f in sorted(shops+camps+rewards):
                kind=1 if f in shops else 2 if f in camps else 0
                at=self.pos[str(f)+'/'+str(kind)]
                offset=int(at[s.randrange(len(at))])
                income=ex.randint(11,19) if kind==0 else 0
                pause=(ex.random()<(.10 if a==1 else .24) if kind==0 else ex.random()>=.55 if kind==2 else False)
                ticks.append([offset,income,int(pause)])
        return ticks
    def replay(self,i,arm,events):
        state=Player(self,i,arm)
        for t,(offset,gold,pause) in enumerate(events):
            state.step(t,self.get(offset),gold,pause)
        return state.record()
class Player:
    def __init__(self,bank,i,arm):
        self.bank=bank;self.arm=arm;self.i=i
        self.deck=list(bank.start);self.gold=99;self.used=Counter()
        self.bought=self.skips=self.smith=self.spent=0
        self.pref=rng(i,4);self.fixed=self.pref.choice(bank.families)
        self.ops=[];self.snaps=[]
    def step(self,t,menu,income,pause):
        uid,j,a,f,kind,options,may_skip,_,_=menu
        before=self.gold;self.gold+=income
        c=self.bank.cards;deck=self.deck
        theme=self.fixed if self.arm=='persistent' else self.pref.choice(self.bank.families) if self.arm=='iid' else None
        # One fresh keyed noise stream per step means different deck lengths cannot shift later noise.
        noise=rng(self.i,16+t)
        if kind==2:
            options=[[[k],0,c[k]['up']!=None,0] for k in deck]
        mask=0;best=-math.inf;chosen=-1
        for slot,(ids,cost,on,_) in enumerate(options):
            z=noise.random()
            if not on or cost>self.gold:continue
            mask|=1<<slot
            if pause and may_skip:continue
            score=0
            for code in ids:
                card=c[code];n=self.used[card['name']]
                score+=-.14*n if self.arm=='open' else 2.4*card['prior'][a-1]-.28*n+1.7*(theme in card['tags'])
            score=score/len(ids)-(0 if self.arm=='open' else .002*cost)-.53*math.log(-math.log(max(1e-15,z)))
            if score>best:chosen=slot;best=score
        cost=0;updated=[]
        if chosen>=0:
            pack,cost,_,_=options[chosen]
            if kind==2:
                target=c[deck[chosen]]['up'];assert target!=None
                deck[chosen]=target;self.smith+=1;updated=[[chosen+1,target]]
            else:
                for code in pack:
                    deck.append(code);self.used[c[code]['name']]+=1
                    updated.append([len(deck),code])
                self.gold-=cost;self.spent+=cost;self.bought+=int(kind==1)
        else:
            assert may_skip
            if kind==0:self.skips+=1
        self.ops.append([chosen,mask,before,cost,self.gold,updated])
        if (a,f) in ((1,15),(1,16),(2,30)):
            self.snaps.append([a,f,t,self.gold,self.spent,self.bought,self.skips,self.smith,list(deck),*self.bank.hashes(deck)])
    def record(self):
        return dict(arm=self.arm,theme=self.fixed if self.arm=='persistent' else None,ops=self.ops,snaps=self.snaps)
def draw(bank,i,arm):
    seq=bank.schedule(i);agents=[Player(bank,i,a) for a in ARMS]
    for t,(offset,income,pause) in enumerate(seq):
        v=bank.get(offset)
        for p in agents:p.step(t,v,income,pause)
    return dict(group=i,main=arm,events=seq,proposals=[v.record() for v in agents])
def assignment(n):
    assert n%4==0
    values=list(ARMS)*(n//4);rng(n,5).shuffle(values);return values
