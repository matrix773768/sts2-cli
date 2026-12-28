"""H. The Toolbox policy observes only the three face-up choices. A separate replay checks turn-zero."""
from scatplay import *
from hello2 import POS,WIDTH
import types
COMMON=[67,30,42,19,5,29,13,6,26,43,23,12,14,98,79,32,40,7,41,84]
def normal():
    w=readyh()
    book={c[0]:c for c in list(w.wire6.catalog().values())+[v for name,v in market.cards().values()if v]}
    return [book[k]for k in COMMON]
def bit(self,c):return 1<<POS[self.slot(c)]
def place(self,c):
    if c['card_type']=='Attack':
        k=self.lookup[(c['kind'],c['level'])]
        cut=-sum(q for q,t in c['cost_modifiers']if t==8)
        if cut>0 and k<14:
            assert self.enemy in (123,203)
            if cut>=2 and k in (2,6):return 45+int(k==6)
            return k+31
        return k
    return self.lookup[c['kind'],c['level']]
def attach(g):
    w=readyh();g.lookup={(w.math5.KINDS[c[0]],c[1]):j for j,c in enumerate(g.data[:31])}
    g.bit=types.MethodType(bit,g);g.slot=types.MethodType(place,g)
    return g
def make(f):
    w=readyh();w.wire7.bind7()
    b=f['board'];rel=set(dict(b['relics']))
    assert rel<={'BurningBlood','GoldenPearl','RedSkull','CaptainsWheel','Toolbox','PaperPhrog'}
    assert not b['choice']and b['turn']==1
    took='Toolbox'in rel;cards=f['deck'][:]
    if took:
        extra,=[c for c in b['hand']if c['kind']in ('Bolas','Impatience')]
        cards.append(extra)
    plain=lambda c:c['kind']not in {'Cinder','MoltenFist','Anger'}
    part=dict(f,deck=list(filter(plain,cards)),board=dict(b,bag=[[c,n]for c,n in b['bag']if plain(c)],
        hand=list(filter(plain,b['hand'])),relics=[v for v in b['relics']if v[0]!='Toolbox']))
    g=begin(part,w.Game8 if took or not b['potions']else market.binding)
    assert g.enemy in (123,127,203)and took==(g.enemy!=127)
    assert not (g.pp or g.gen or g.sale or g.marks or g.tangled or g.razor or g.touch or g.variants)
    assert not any(c['enchantments']or c['cost_modifiers']for c in cards)
    assert not any(g.x[88:104])and not any(g.x[371:374])
    g.greet=True;g.n=len(cards);g.rel=dict(b['relics'])
    base={w.math5.tag(c):w.math5.val(c)for c in cards}
    g.count=Counter(w.math5.tag(c)[0]for c in cards)
    assert g.count[251]==1 and g.count[40]==g.count[98]==0
    assert g.count[51]==int(took)
    prints=normal()
    first=prints[:12]+[base[k]for k in [(0,0),(0,1),(2,0),(56,int(took))]]
    first+=prints[12:]+[base[k]for k in [(1,0),(3,0),(251,0),(50,0)]]
    if took:
        first.extend([base[51,0],w.math5.val(extra),(213,0,1,0,0,0)])
    assert len(first)==(31 if took else 28)and set(base.values())<=set(first)
    assert len(set(q[:2]for q in first))==len(first)
    g.strikes=sum(int(c['tags'][9:-1])&1 for c in cards)
    g.x[42:44]=[192,57]
    code=first[:];g.data=first[:]
    if took:
        for j in list(range(14))+[2,6]:
            assert first[j][2]==1+int(j in(2,6))
            g.data.append(first[j]);code.append((220+j,*first[j][1:]))
    g.tags=[c[:2]for c in g.data];g.names=[w.math5.KINDS[i]+'+'*u for i,u in g.tags]
    g.code=[g.enemy,len(code),g.strikes,*sum(map(list,code),[])]
    attach(g)
    h=g.bin(b['hand']);bag=sum(g.bit(c)*n for c,n in b['bag'])
    counts=Counter(map(g.slot,cards));assert all(n<1<<WIDTH[k]for k,n in counts.items())
    assert h+bag==g.bin(cards)
    g.init=(h,bag,0,*g.x)
    return g
def toolbox(f):
    b=f['board'];choice=b['choice']
    if not choice:return None
    assert 'Toolbox'in dict(b['relics'])and b['phase']=='PlayerTurnStart'and not b['hand']
    assert choice['kind']=='AddGeneratedToHand'and choice['min']==choice['max']==1
    offers=[v[0]for v in choice['options']]
    assert f['detail']==[f'CombatResolveChoice {{ option: Some({i}) }}'for i in range(3)]
    for t in ['Impatience','Bolas']:
        if t in offers:return offers.index(t)
    raise ValueError('no admitted tool')
def expanded_h(g,s):
    if g.enemy==127 and s[139]and s[27]!=18:return attach(market.grant(g,s))
    return g
def map_h(g,s,b):
    w=readyh()
    if g.enemy==127 and s[27]==18:return {98+i:i for i in range(4)}
    return expanded_h(g,s)
def fee(g,s,c):
    k=g.slot(c);assert c['kind'] in g.names or c['kind']+'+' in g.names
    if c['card_type']=='Attack':
        cut=-sum(p for p,t in c['cost_modifiers']if t==8)
        if k in (14,15):assert s[91+k]==min(c['base_cost'],cut)
        elif k>=31:assert min(c['base_cost'],cut)==1+int(k>=45)
        else:assert not cut or c['base_cost']==0
def allowed(g,s,f):
    b=f['board'];v={}
    if s[27]==18:
        assert g.enemy==127 and len(f['detail'])==4
        return {98+i:i for i in range(4)}
    for j,line in enumerate(f['detail']):
        if line=='EndTurn':a=0
        elif line.startswith('PlayCard'):
            i,*rest=map(int,re.findall(r'\d+',line))
            c=b['hand'][i];k=g.slot(c)
            if k in (17,20):continue
            if k==28 and g.enemy!=127 and not permitted(s):continue
            assert rest==([]if c['target']!='Enemy'else [rest[0]])
            t=rest[0]if rest else 0
            assert t<4 and (k<29 or t==0)
            if [0,13]in c['cost_modifiers']:a=88+t if t<3 else 93
            elif k<16:a=1+4*k+t
            elif k<29:a=65+4*k+t
            else:a=152+k
        elif line.startswith('DrinkPotion'):
            slot=int(re.findall(r'\d+',line)[0]);assert 'target: None'in line
            a=82 if not slot else 87
        elif line.startswith('DiscardPotion'):a=83 if 'slot: 0'in line else 91
        else:
            assert line.startswith('CombatResolveChoice')
            if 'None'in line:a=81
            else:
                i=int(re.search(r'\d+',line).group())
                k=g.slot(b['choice']['options'][i][2]);a=k+(65 if k<16 else 184)
        v.setdefault(a,j)
    return v
def permitted(s):
    def num(i,j):return (s[i]>>POS[j])% (1<<WIDTH[j])
    def dest(j):return (j+31 if j<14 else 45+(j==37)if j in (33,37)else j)
    h=Counter()
    for k in range(47):h[dest(k)]+=num(0,k)
    return all(h[j]+num(1,j)+num(2,j)<1<<WIDTH[j] for j in range(31,47))
@lru_cache(1)
def readyh():
    w=ready60();orig=w.wire7.bind7
    def bind():
        orig();w.math5.KINDS[251]='HelloWorldCard'
    w.wire7.bind7=bind;w.bind8()
    view0=w.project8;old=w.compare8;prev=ferryhard.visible
    def view(g,s,b):
        if not getattr(g,'greet',False):return view0(g,s,b)
        t=expanded_h(g,s)
        assert s[375]==dict(b['powers']).get('HelloWorld',0)
        for c in w.math5.keys(b)+b['top']:fee(t,s,c)
        if g.count[51]:
            # All coupon bins have just been checked by fee(). Do not ask
            # the byte ABI to read x[88+high_slot] as a price.
            for c in b['hand']:
                if c['card_type']=='Attack':
                    reduction=-sum(q for q,k in c['cost_modifiers']if k==8)
                    assert c['cost']==max(0,c['base_cost']-reduction)
            g=copy.copy(g);g.count=g.count.copy();g.count[51]=0
        b=dict(b,powers=[v for v in b['powers']if v[0]!='HelloWorld'])
        if g.enemy==127 and s[139]and s[27]!=18:
            t.market=False
            name=market.cards()[s[139]][0]
            assert name=='Prowess'or any(c['kind']==name for c in w.math5.keys(b)+b['top']+b['play']+b['exhaust'])
            return view0(t,s,b)
        return view0(g,s,b)
    def legal(g,s,u,f):
        if not getattr(g,'greet',False):return old(g,s,u,f)
        view(g,s,f['board']);m=allowed(expanded_h(g,s),s,f)
        mat=u.menu(g,s)
        assert sorted(m)==mat,(m,mat,s[139],f['detail'][:6])
        return m
    def visible(g,s,a,u,hp,nf):
        if not getattr(g,'greet',False):return prev(g,s,a,u,hp,nf)
        if g.enemy==127 and a==82 and s[29]==52:return w.edge8(g,s,a,u,hp,nf)
        return after(w,g,s,a,u,hp,nf)
    w.project8=w.check.project=w.wire7.project7=view
    w.compare8=legal;ferryhard.visible=visible
    return w
def after(w,g,s,a,u,hp,nf):
    b=nf.get('board');paid=sum(max(0,x-y)for x,y in nf['paid'])
    hand=None;seq=None
    if b and not b['choice']and s[27]!=18:
        t=expanded_h(g,s);hand=t.bin(b['hand'])
        if a==0:
            bag=t.bin(b['top'])+sum(t.bit(c)*n for c,n in b['bag'])
            q=u.call(g,'observed',s,a,hand,bag,t.bin(b['discard']))
            if q!=['full']:
                cost,d,n,*rest=map(int,q)
                assert len(rest)==n*388 and n
                seq=[(rest[i],tuple(rest[i+1:i+388]))for i in range(0,len(rest),388)]
    if seq is None:
        cost,_,_,d,seq=u.step(g,s,a)
        assert sum(n for n,_ in seq)==d
    opts=Counter();issues=[]
    for n,z in seq:
        if cost-128*int(not z[123])!=paid:continue
        if not b:
            if any(z[j]for j in (3,4,5,60))and z[123]:continue
            if (min(g.maxhp,z[123]+6)if z[123]else 0)==nf['settled']:opts[None]+=n
            continue
        if z[123]!=b['hp']or hand is not None and z[0]!=hand:continue
        try:w.project8(g,z,b)
        except (AssertionError,IndexError,ValueError,KeyError):
            if not issues:issues.append(traceback.format_exc()[-520:])
            continue
        opts[z]+=n
    if len(opts)!=1:
        print('failed',a,len(opts),cost,d,paid,s[139],issues[:1],flush=True)
        raise AssertionError((a,len(opts),cost,d,paid))
    (z,n),=opts.items()
    return z,paid,n,d
def preview(tag='h1'):
    w=readyh()
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for k in KEYS:
            r=fresh(AREA)[k];f=r['frame'];j=toolbox(f)
            if j is not None:f=pr(seed=r['prefix']['seed'],prefix=r['prefix']['prefix'],init=True,actions=[j])[-1]
            try:
                g=make(f)
                print(k,g.names[24:31],w.compare8(g,g.init,u,f),flush=True)
            except Exception:print(traceback.format_exc()[-680:])
KEYS=['53_2','53_5','53_6']
if __name__=='__main__':preview(*sys.argv[1:])
