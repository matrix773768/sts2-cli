"""Adapter for the original 163-field wire. Only the verifier reads physical observations."""
from select6 import *
from functools import lru_cache
ATT='AttackPotion'
BL='InfernalBlade'
math5.POT_CODE[ATT]=28;math5.SINGLE[28]=ATT
OLD_PROJECT,OLD_MENU,OLD_AUDIT=check.project,check.menu,check.audit_edge
@lru_cache(None)
def catalog():
    # These are printed definitions only, never the diagnostic menu stream.
    m=read(J/'build/catalogB/meta.json')
    a=read(J/'generated/offers/AttackPotion.gz')['cards']
    return {k:math5.val(a[k])for key,t,k,*_ in m['rows']if key=='red'and t=='Attack'}
def ids(names):
    order=list(catalog())
    return [order.index(n)+1 for n in names]
class Game6(BoundGame):
    def __init__(self,f):
        b=f['board'];pots=b['potions']
        self.gen=ATT in pots or any(c['kind']==BL for c in f['deck'])
        if not self.gen:return super().__init__(f)
        if ATT in pots and len(pots)==2:
            Extended.__init__(self,dict(f,board=dict(b,potions=pots[:1])))
            assert self.x[26]==math5.POT_CODE[pots[0]]
            self.x[158]=math5.POT_CODE[pots[1]]
        else:super().__init__(f)
        assert len(self.data)<16 and not self.razor and not any(self.x[136:139])
        for i in [37,75,80,132]:self.x[i]=1
        self.init=(*self.init[:3],*self.x)
        self.start=(*self.start[:3],*self.x)
        self.views={}
    def slot(self,c):
        if getattr(self,'overflow',False) and [0,13]in c['cost_modifiers']:
            assert math5.tag(c)==self.tags[-1]
            return len(self.tags)-1
        return super().slot(c)
    def label(self,a):
        if a>=98:return 'skip'if a==101 else 'offer-'+str(a-98)
        if 1<=a<=64 and (a-1)//4>=len(self.data):return 'generated:'+str((a-1)%4)
        if 65<=a<=80 and a-65>=len(self.data):return 'pick generated'
        return super().label(a)
def view(g,s):
    if not getattr(g,'gen',False) or s[27]==18 or not s[139]:return g
    i=s[139]
    key=i,s[140]
    if key not in g.views:
        name=list(catalog())[i-1];v=catalog()[name]
        b=copy.copy(g);b.count=Counter(g.count);b.count[v[0]]+=1
        b.overflow=bool(s[140])
        if b.overflow or v[:2]not in g.tags:
            b.tags=g.tags+[v[:2]];b.names=g.names+[name];b.data=g.data+[v]
        else:assert v in g.data
        g.views[key]=b
    return g.views[key]
def offered(b):
    c=b['choice']
    assert c['kind']=='AddGeneratedFreeToHand'and c['skip']and not c['picked']
    names=[o[0]for o in c['options']]
    assert len(names)==len(set(names))==3 and all(n in catalog()for n in names)
    return ids(names)
def zero_view(b,s):
    # Parent codec routes grants by displayed zero. Validate the actual
    # payable amount first, then route the marked physical instance by tag.
    if not s[52] or not s[41]:return b
    hand=[]
    for card in b['hand']:
        if [0,13]in card['cost_modifiers']:
            expect=0 if s[74] else max(0,s[52]-(s[40]-1 if card['kind']=='Stomp'else 0))
            assert card['cost']==expect,(card,expect)
            card=dict(card,cost=0)
        hand.append(card)
    return dict(b,hand=hand)
def project(g,s,b):
    if not getattr(g,'gen',False):return OLD_PROJECT(g,s,b)
    if s[27]==18:
        assert b['choice']and offered(b)==list(s[139:142])
        v=list(s);v[27]=0;v[139:142]=[0]*3
        return OLD_PROJECT(g,tuple(v),dict(b,choice=None))
    child=view(g,s)
    if s[139]:
        # Reject a different result before projecting the inventory.
        name=list(catalog())[s[139]-1]
        assert any(c['kind']==name for c in math5.keys(b)+b['play']+b['top']+b['exhaust'])
        for c in math5.keys(b)+b['top']:
            if c['kind']=='Thrash':
                assert c['damage']==4+(s[136]+256*s[137])//100
    try:OLD_PROJECT(child,s,zero_view(b,s))
    except (ValueError,KeyError,IndexError)as exc:raise AssertionError(str(exc))from exc
def menu(g,f):
    if not getattr(g,'gen',False):return OLD_MENU(g,f)
    b=f['board']
    if b['choice'] and b['choice']['kind']=='AddGeneratedFreeToHand':
        offered(b)
        assert f['detail']==['CombatResolveChoice { option: Some('+str(j)+') }'for j in range(3)]+['CombatResolveChoice { option: None }']
        return {98+i:i for i in range(4)}
    v=OLD_MENU(g,f)
    for idx,text in enumerate(f['detail']):
        if text.startswith('PlayCard'):
            card=b['hand'][int(re.findall(r'\d+',text)[0])]
            if card['kind']==BL:v.setdefault(1+4*g.slot(card),idx)
    return v
def compare(g,s,m,f):
    project(g,s,f['board']);v=menu(view(g,s),dict(f,board=zero_view(f['board'],s))if getattr(g,'gen',False)else f)
    mat=m.menu(g,s)
    assert sorted(v)==mat,(v,mat,f['detail'])
    return v
def isdrink(s,a):return (a==82 and s[29]==28) or (a==87 and s[161]==28)
def edge(g,s,a,m,hp,nf):
    if isdrink(s,a):
        b=nf['board'];o=offered(b)
        assert hp==b['hp'] and not any(x!=y for x,y in nf['paid'])
        ticket,den,*state=map(int,m.call(g,'offer',s,a,*o))
        assert den==32736
        # Rank the physical ordered triple by deleting the two prior indices.
        remain=list(range(1,34));k=0
        for i in o:
            k=k*len(remain)+remain.index(i);remain.remove(i)
        assert k==ticket
        project(g,state,b)
        return tuple(state),0,1,den
    return OLD_AUDIT(g,s,a,m,hp,nf)
check.menu=menu;check.project=project;check.audit_edge=edge;check.compare=compare
EXTRA='generated menus expanded support options reused roots sources'.split()
class Unit6(Logged):
    def __init__(self,tag,offset=0):
        self.ir=setup('prod');self.shift=offset
        root=Z/'build'/tag
        assert hashfile(root/'service.exe')==read(root/'meta.json')['binary']
        self.p=subprocess.Popen([root/'service.exe'],stdin=-1,stdout=-1)
        self.width=163;self.legacy=False;self.events=[]
    def call(self,g,cmd,s,*args):
        if cmd=='plan':
            v=super().call(g,cmd,s,*args,self.shift)
            self.extra=dict(zip(EXTRA,map(int,v[:8]),strict=True))
            return v[8:]
        return super().call(g,cmd,s,*args)
    def plan(self,g,s,mode,width=4,picks=3):
        q,m=super().plan(g,s,mode,width,picks)
        q.update(self.extra)
        return q,m
@contextmanager
def worker(tag,offset=0):
    u=New('b1')if tag=='old'else Unit6(tag,offset)
    try:yield u
    finally:
        if u.p.poll()is None:u.close()
def fullpool(u,g):
    rows=list(map(int,u.call(g,'pool',g.init)))
    assert rows==[x for t in catalog().values()for x in t]
def final_barriers(r,f):
    # The initial risk survey selected development examples only. The final
    # decision uses the repaired counters and the actual physical dependencies.
    z=set(barriers(r,f))
    z-={'injury.aura','damage.fork','injury.raid','skill.trigger'}
    cards=set(r['extra']);rel=set(r['rels'])
    if 'MiniatureCannon'not in rel:z.discard('fold.additive')
    if 'SecondWind'in cards and not cards&{'TrueGrit','Brand','Cinder','BurningPact','FiendFire','DaggerThrow'}and 'Ashwater'not in r['pots']:z.discard('exhaust.howl')
    if 'Pillage'not in cards and 'NeowsFury'in cards:
        # Initial hand and recall alone cannot overflow; mixed recall plus
        # extra draws can return a redirected free instance from discard.
        if len(f['board']['hand'])<=5 and not cards&{'BattleTrance','Offering','Finesse','FlashOfSteel'}and not set(r['pots'])&{'SwiftPotion','Clarity','DropletOfPrecognition'}:
            z.discard('recall.surplus')
    if 'HowlFromBeyond'in cards and not z&{'exhaust.howl'}:z.add('fiend.howl')
    return sorted(z)
def newgame(r,f,u):
    errors=final_barriers(r,f)
    if errors:return errors,None
    try:
        g=Game6(f);assert g.gen
        fullpool(u,g);compare(g,g.init,u,f)
        return [],g
    except Exception:
        raise
