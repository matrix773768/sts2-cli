"""Public bindings for the W ABI. Upgraded Jackpot and order-sensitive effects are excluded."""
from lottery import *
ZERO=(14,18,10,80,38,82,72,95,28,50)
def opt_in(g,f):
    w=register()
    assert set(g.rel)<={'BurningBlood','Gorget','GoldenPearl','Pocketwatch','AmethystAubergine','Pendulum'}
    assert set(f['board']['potions'])<={'StrengthPotion'}
    assert not(g.sale or g.tangled or g.razor or g.gen or g.pp or g.touch or g.marks or g.variants)
    assert (253,0,3,25,0,1)in g.data and g.count[253]==1 and g.count[17]<=1
    assert {k for k,_ in g.tags}<={0,1,2,3,5,6,11,14,17,23,36,43,47,115,213,253}
    assert g.enemy in (123,127,203)
    assert not any(g.x[88:104])and not any(g.x[196:212])and not g.x[336]
    assert len(g.tags)<=16 and not g.x[44]
    return g
def add_types(g,f,extra):
    w=register()
    for name,c in extra:
        if c[:2]in g.tags:
            assert c==g.data[g.tags.index(c[:2])]
            continue
        assert c[0]==w.math5.KINDS.index(name)
        g.tags.append(c[:2]);g.names.append(name);g.data.append(c)
        g.count[c[0]]+=1
    n=len(g.data)
    assert 15<=n<=26 and len(g.tags)==len(set(g.tags))==n
    if n==26:
        assert g.count[36]==1
        j=g.tags.index((36,0));assert j<16 and not (g.x[42+j//8]>>(j%8)&1)
        for seq in [g.tags,g.names,g.data]:seq[j],seq[-1]=seq[-1],seq[j]
    assert len(g.data)==n and (n<26 or g.tags[-1]==(36,0))
    g.code=[g.enemy,n,g.strikes,*sum((list(c)for c in g.data),[])]
    g.bit=lambda c:1<<(5*g.slot(c))
    b=f['board']
    h=g.bin(b['hand']);bag=sum(n*g.bit(c)for c,n in b['bag'])
    assert not b['discard']and not b['top']and h+bag==g.bin(f['deck'])
    g.wide=True;g.init=(h,bag,0,*g.x)
    return g
def entry(f):
    readyj()
    g=opt_in(begin(f),f);w=register()
    table={w.math5.tag(c)[0]:(name,w.math5.val(c)) for name,c in get('lottery/prints.json').items()}
    assert sorted(table)==sorted(ZERO)
    table[96]=('GiantRock',(96,0,1,20,0,1))
    g.x[75]=g.x[80]=1
    return add_types(g,f,[table[k]for k in (14,38,72,50,96,18,10,80,82,95,28)])
def extras(g,s,b):
    if not g.count[17]:return g
    # The printed Rampage can be permanently transformed by Primal Force.
    # Refuse to hide it if it is still in any visible zone.
    w=register()
    present=[c for c in w.math5.keys(b)+b['play']+b['top']+b['exhaust']if c['kind']=='Rampage']
    if present:return g
    j=next(j for j,(k,_)in enumerate(g.tags)if k==17)
    assert not ((s[0]|s[1]|s[2])>>(5*j)&31)
    child=copy.copy(g);child.count=g.count.copy();child.count[17]=0
    return child
def menu(g,f):
    # Derive the public command map independently of the math menu.
    v={};b=f['board']
    for i,q in enumerate(f['detail']):
        if q=='EndTurn':a=0
        elif q.startswith('DrinkPotion'):
            assert b['potions']==['StrengthPotion']and 'target: None'in q
            a=82
        elif q.startswith('DiscardPotion'):a=83
        elif q.startswith('PlayCard'):
            j,*rest=map(int,re.findall(r'\d+',q))
            c=b['hand'][j];slot=g.slot(c)
            assert not c['cost_modifiers']and len(rest)==int(c['target']=='Enemy')
            t=rest[0]if rest else 0
            assert 0<=t<4 and slot<25
            a=(1 if slot<16 else 65)+slot*4+t
        else:
            assert q.startswith('CombatResolveChoice')
            if 'None'in q:a=81
            else:
                j=int(re.search(r'\d+',q).group())
                slot=g.slot(b['choice']['options'][j][2])
                a=(65 if slot<16 else 149)+slot
        v.setdefault(a,i)
    return v
def advance(g,s,a,u,hp,nf):
    w=register()
    c,draw,turn,d,ys=u.step(g,s,a)
    paid=sum(max(0,x-y)for x,y in nf['paid'])
    assert sum(n for n,_ in ys)==d
    opts=Counter();issues=[];b=nf.get('board')
    hand=None if not b or b['choice']else g.bin(b['hand'])
    for n,z in ys:
        if c-128*int(not z[123])!=paid:continue
        if not b:
            if any(z[j] for j in (3,4,5,60))and z[123]:continue
            if (min(z[123]+6,z[124])if z[123]else 0)==nf['settled']:opts[None]+=n
            continue
        if z[123]!=b['hp']or (hand is not None and z[0]!=hand):continue
        try:w.project8(g,z,b)
        except (AssertionError,IndexError,ValueError,KeyError):
            if len(issues)<2:issues.append(traceback.format_exc()[-384:])
            continue
        opts[z]+=n
    if len(opts)!=1:
        print('projection',a,len(opts),c,d,paid,issues[:1],flush=True)
        raise AssertionError((a,len(opts),c,d,paid))
    (z,n),=opts.items()
    return z,paid,n,d
@lru_cache(1)
def readyj():
    ready53();w=register()
    src=w.wire7.bind7
    def add():
        src()
        a=w.math5.KINDS
        assert len(a)==253 and a[212:214]==['Wound','Beckon']
        a.append('Jackpot')
    w.wire7.bind7=add;add()
    prev=w.project8;old=w.compare8
    def view(g,s,b):
        if getattr(g,'wide',False):g=extras(g,s,b)
        return prev(g,s,b)
    def compare(g,s,u,f):
        if not getattr(g,'wide',False):return old(g,s,u,f)
        view(g,s,f['board']);v=menu(g,f);legal=u.menu(g,s)
        assert sorted(v)==legal,(sorted(v),legal,f['detail'])
        return v
    w.project8=w.check.project=w.wire7.project7=view
    w.compare8=compare
    from landing import recent
    def step(g,s,a,u,hp,nf):
        if a==0 and 'board'in nf:return recent(g,s,a,u,hp,nf)
        return advance(g,s,a,u,hp,nf)
    ferryhard.visible=step
def run(tag='w2',dst='wheel',keys='47_3,47_4',arms='Leaf Tree Rotate Long'):
    readyj()
    rerun(tag,dst,keys.split(','),entry,arms,script='widegate')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
