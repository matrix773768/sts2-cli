"""Prefix-sharing native B1. Fully expand a branch before changing its value."""
from host3 import *
import math
from fractions import Fraction
from time import perf_counter_ns as tick
from dataclasses import dataclass

class Block(Exception):pass
@dataclass
class State:
    cur:int
    f:dict
    s:tuple
    mapping:dict=None
def loss(frame):return sum(max(0,x-y)for x,y in frame['paid'])
def ranking(v):
    return sorted(range(len(v)),key=lambda j:-v[j])
def decide(values):
    i=ranking(values)[0];return i,values[i]
def stamp(q):
    return sha(orjson.dumps(q,option=orjson.OPT_SORT_KEYS))[:24]
def inside(node):
    k=node['kind']
    if k=='decision':return [z for _,z in node['actions']]
    if k=='chance':return [z for n,d,obs,z in node['outcomes']]
    return []
def walk(node):
    yield node
    for z in inside(node):yield from walk(z)
def masses(node,model=0):
    k=node['kind']
    if k=='decision':return masses(node['actions'][node['take'][model]][1],model)
    if k=='chance':
        w=[(a/b,masses(z,model))for a,b,_,z in node['outcomes']]
        return [math.fsum(p*v[j]for p,v in w) for j in (0,1)]
    return [int(k=='c'),int(k=='terminal')]
def back(node,leaves):
    # Three independent columns. J-B maximizes settled HP. The two NNUE
    # controls maximize -(cumulative actual payments + 128 * death probability).
    k=node['kind']
    if k=='c':
        y=leaves[node['idx']]
        assert y['hp']==node['hp']
        node['delta']=y['delta']
        return [y['hp']-y['delta']]+[-node['fee']-p-128*r for p,r in node['m']]
    if k=='terminal':
        return [node['settled']]+[-node['fee']-128*(not node['win'])]*2
    if k=='chance':
        a=[(n/d,back(t,leaves)) for n,d,_,t in node['outcomes']]
        return [math.fsum(p*v[j]for p,v in a)for j in range(3)]
    assert k=='decision'
    q=[back(t,leaves)for _,t in node['actions']]
    cols=list(map(list,zip(*q,strict=True)))
    node['cols']=cols
    ids,v=zip(*(decide(x)for x in cols))
    node['take']=list(ids)
    return list(v)
class Planner:
    def __init__(self,svc,g,room,limit=256,audit=False,shallow=False):
        import roll8
        self.rule=roll8
        self.h,self.u,self.p,self.c=svc
        self.g=g;self.room=room;self.lim=limit;self.audit=audit;self.shallow=shallow
        self.count=Counter();self.cache={};self.cards=[];self.indices={};self.tree=None
        self.menus={};self.chosen=[];self.prev=[];self.log=[]
    def getmenu(self,state,root):
        if state.cur not in self.menus:
            if state.cur!=0 and self.shallow:raise Block('interruption')
            z=book(self.p,self.g,state.s,root)
            if not z:raise Block('no-por')
            self.count['menus']+=1;self.count['offers']+=len(z)
            self.menus[state.cur]=z
        return self.menus[state.cur]
    def legal(self,state):
        if state.mapping is None:
            state.mapping=self.rule.compare8(self.g,state.s,self.u,state.f)
        return state.mapping
    def query(self,state,a,i,script):
        if self.count['steps']>=self.lim:raise Block('capacity')
        self.count['steps']+=1
        v=self.h(fork=state.cur,i=i,script=script,audit=self.audit)
        if self.audit:self.log.append([state.cur,a,i,script,v])
        if 'err'in v:raise Block(v['err'])
        if 'law'in v:
            k=v['kind']
            if self.shallow:raise Block('chance-'+k)
            self.count[k]+=1
            law=v['law']
            assert len({w[1]for w in law})==1 and sum(w[0]for w in law)==law[0][1] and min(w[0]for w in law)>0
            if len(law)>self.lim-self.count['steps']:raise Block('support')
            out=[]
            for n,d,j,obs in law:
                for prob,record,t in self.query(state,a,i,script+[j]):
                    out.append((Fraction(n,d)*prob,[(k,obs),*record],t))
            return out
        return [(Fraction(1),[],v)]
    def edge(self,state,a):
        key=state.cur,a
        if key in self.cache:
            self.count['reuse']+=1;return self.cache[key]
        menu=self.legal(state)
        if a not in menu:raise Block('action-map')
        i=menu[a]
        raw=self.query(state,a,i,[])
        # Non-observable RNG never defines decision keys. A repeated live
        # observation with possibly different latent continuations is refused.
        out=[];seen=set();support=defaultdict(Fraction);check={}
        for p,record,t in raw:
            if 'marker'in t or 'settled'in t:
                z=t
            else:
                f={k:v for k,v in t.items()if k!='cursor'}
                if len(raw)>1:
                    keyv=stamp(f)
                    if keyv in seen:raise Block('indistinguishable')
                    seen.add(keyv)
                y,fee,w,d=self.rule.advance(self.g,state.s,a,self.u,state.f['board']['hp'],f,[0]*3)
                if y is None or fee!=loss(t):raise Block('bad-transition')
                if len(raw)>1:
                    support[y]+=p;check[y]=Fraction(w,d)
                z=State(t['cursor'],f,y)
            out.append((p,record,z,loss(t)))
        if any(p!=check[y]for y,p in support.items()):raise Block('different-public-mass')
        assert sum(x[0]for x in out)==1
        self.cache[key]=out
        return out
    def fork(self,state,path,paid,depth):
        if depth>48:raise Block('loop')
        a,*tail=path
        acts=self.edge(state,a)
        kids=[]
        for j,(p,obs,end,fee)in enumerate(acts):
            cost=paid+fee
            if isinstance(end,State):
                if tail:
                    if len(acts)>1:raise Block('commit-after-reveal')
                    t=self.fork(end,tail,cost,depth+1)
                else:
                    t=self.choice(end,cost,depth+1)
            elif tail:raise Block('early-stop')
            elif 'settled'in end:
                v=end['settled'];assert v>=0
                self.count['terminal']+=1
                t=dict(kind='terminal',settled=v,win=v>0,fee=cost)
            else:
                assert end['marker']==-12
                b=end['board'];assert b['phase']=='PlayerTurnStart' and b['hp']>0
                self.count['C']+=1
                import bridge3
                try:bridge3.guard(dict(marker=-12,act=1,room=self.room,board=b,deck=self.deck))
                except ValueError:
                    raise Block(f"JB-guard:hp={b['hp']}/{b['max_hp']},foes={len(b['enemies'])},belt={len(b['potions'])}")
                sig=orjson.dumps(b)
                if sig not in self.indices:
                    self.indices[sig]=len(self.cards)
                    self.cards.append(dict(act=1,room=self.room,marker=-12,board=b,deck=self.deck))
                t=dict(kind='c',idx=self.indices[sig],phase=b['phase'],marker=-12,hp=b['hp'],m=end['m'],fee=cost)
            if not obs and len(acts)==1:return t
            label=str(j)+'/'+stamp(obs)
            kids.append([p.numerator,p.denominator,label,t])
        return dict(kind='chance',outcomes=kids)
    def choice(self,state,paid=0,depth=0):
        z=self.getmenu(state,depth==0)
        if depth:self.count['reselect']+=1
        children=[]
        for i,f in enumerate(z):
            leaf=self.fork(state,f['path'],paid,depth)
            children.append([str(i),leaf])
            if not depth:self.prev.append(leaf)
        return dict(kind='decision',actions=children,menu=z,cur=state.cur)
    def run(self,f,s):
        start=tick()
        self.deck=f['deck']
        v=self.h(fork='begin',audit=self.audit)
        if self.audit:assert v['board']==f['board'] and v['deck']==self.deck and v['detail']==f['detail']
        try:
            tree=self.choice(State(0,f,s))
        except (Block,AssertionError,ValueError,KeyError,IndexError)as e:
            reason=str(e)[:90]if isinstance(e,Block)else type(e).__name__
            import traceback
            return dict(complete=False,reason=reason,detail=traceback.format_exc()[-650:]if not isinstance(e,Block)else None,
                n=len(self.menus.get(0,[])),done=len(self.prev),count=dict(self.count),ns=tick()-start)
        gen=tick()
        leaf=self.c.send(self.cards)if self.cards else dict(leaves=[],elapsed_internal_ns=0)
        quoted=tick()
        back(tree,leaf['leaves']);self.tree=tree
        root=tree['menu']
        probs=[masses(z)for _,z in tree['actions']]
        assert all(abs(sum(m)-1)<1e-11 for m in probs)
        score=tree['cols'];ids=tree['take']
        return dict(complete=True,n=len(root),done=len(root),menu=root,mass=probs,score=score,ix=ids,
            order=[ranking(v)for v in score],count=dict(self.count),ns=tick()-start,gen=gen-start,quote=quoted-gen,
            negative=sum(x['delta']<0 for x in leaf['leaves']),rows=len(self.cards),internal=leaf['elapsed_internal_ns'])
def pilot(tag,name):
    import backup3
    a=get('tune.gz')['rows']
    with batch(tag)as svc:
        h,u,p,c=svc
        for j,r in enumerate(a):
            f,g=h.start(r)
            z=Planner(svc,g,r['room'],420,True)
            result=z.run(f,g.init)
            if result['complete']:
                check=backup3.solve(z.tree,'B')
                assert int(check['action'])==result['ix'][0]
            print(j,result.get('reason',result.get('ix')),result.get('count'),round(result['ns']/1e6),str(result.get('detail',''))[-120:])
            save(f'{name}/{j}.gz',dict(f=f,log=z.log,tree=z.tree,cards=z.cards,result=result))
if __name__=='__main__':pilot(*sys.argv[1:])
