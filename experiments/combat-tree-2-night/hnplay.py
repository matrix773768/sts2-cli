"""Slot allocation by observable card family. No opening actions or future orders are read."""
import extend, greet, helloproof
from greet import *
from plainhello import WIDTH,POS
def assign(g,b,cards):
    w=readyh()
    assert not(g.pp or g.gen or g.variants or g.tangled or g.razor or g.sale or g.touch)
    assert not any(g.x[88:104]) and not any(g.x[371:]) and not g.x[21]
    assert not any(c['cost_modifiers']for c in cards)
    assert g.count[251]==1 and (251,0)in g.tags
    assert {k for k,t in g.tags}<=set(COMMON)|{0,1,2,3,4,8,11,24,27,28,31,36,37,56,71,73,130,134,178,251}
    # 16 low identities hold all strike tags, copy-on-play Anger+
    # and glyphs. Additional targeted actions end before slot 29.
    base={k:tuple(c)for k,c in zip(g.tags,g.data,strict=True)}
    assert all(k==c[:2]for k,c in base.items())
    glyph={g.tags[k]:n for k,n in g.marks.items()}
    assert len(glyph)<=1 and set(glyph.values())<={66}
    v=normal();book=dict(zip([*range(12),*range(16,24)],v))
    book.update({12:base[0,0],24:base[1,0],25:base[2,0],29:base[3,0]})
    book[15 if (251,0)in glyph else 26]=base[251,0]
    if (14,1)in base:book[14]=base[14,1]
    occ=Counter(w.math5.tag(c)for c in cards)
    tagged={w.math5.tag(c)for c in cards if int(c['tags'][9:-1])&1}
    req=(tagged|set(glyph))
    for k,c in sorted(base.items(),key=lambda p:(p[0]not in req,p[1][5]!=1,-occ[p[0]],p[0])):
        if c in book.values():continue
        j=next(t for t in range(13,38)if t not in book and (t<16 or k not in req)and (t<29 or c[-1]!=1)and occ[k]<(1<<WIDTH[t]))
        book[j]=c
    reserve=iter(c for c in w.wire6.catalog().values()if c[:2]not in base and c[:2]not in {t[:2]for t in book.values()}and c[0]in {4,11,24,31,50,56,71,73})
    for j in range(max(book)+1):
        if j not in book:book[j]=next(reserve)
    g.data=[book[j]for j in range(len(book))];g.tags=[t[:2]for t in g.data]
    g.names=[w.math5.KINDS[i]+'+'*u for i,u in g.tags];g.greet=True
    g.lookup={(w.math5.KINDS[i],u):j for j,(i,u)in enumerate(g.tags)}
    assert len(g.lookup)==len(g.data) and len(g.tags)<=38
    for k in req:assert g.tags.index(k)<16
    g.x[196:212]=[0]*16;g.marks={g.tags.index(k):v for k,v in glyph.items()}
    for j,v in g.marks.items():g.x[196+j]=v
    mid=sum(1<<g.tags.index(k)for k in tagged|{(13,0),(6,0),(26,0),(12,0)})
    g.x[42:44]=[mid&255,mid>>8]
    g.x[120:122]=[b['hp'],b['max_hp']]
    g.code=[g.enemy,len(g.data),g.strikes,*sum(map(list,g.data),[])]
    g.slot=types.MethodType(place,g);g.bit=types.MethodType(bit,g)
    h=g.bin(b['hand']);bag=sum(g.bit(c)*n for c,n in b['bag'])
    assert h+bag==g.bin(cards)
    assert all(((h+bag)>>p)%(1<<WIDTH[j])==(occ[g.tags[j]]if j<len(g.tags)else 0)for j,p in enumerate(POS))
    g.init=(h,bag,0,*g.x)
    return g
def mapped(g,s,f):
    b=f['board'];v={}
    for i,text in enumerate(f['detail']):
        numbers=list(map(int,re.findall(r'\d+',text)))
        if text=='EndTurn':a=0
        elif text.startswith('DrinkPotion'):
            assert numbers[0]==0
            a=82 if len(numbers)==1 else 84+numbers[1]
        elif text.startswith('DiscardPotion'):a=83
        elif text.startswith('PlayCard'):
            j,*targets=numbers;c=b['hand'][j];slot=g.slot(c)
            if c['kind']in ('Armaments','Havoc'):continue
            assert len(targets)==int(c['target']=='Enemy')
            t=targets[0]if targets else 0
            if targets and g.enemy==111:
                names=[q['kind']for q in b['enemies']]
                t=int(names[t]=='MonsterId("GasBomb")')
            if targets and g.enemy==140:
                t=init().swarm8.active(s)[t]
                if t==4:
                    assert slot<29
                    v.setdefault((102 if slot<16 else 216)+slot,i)
                    continue
            assert t<4 and (slot<29 or not targets)
            a=1+4*slot+t if slot<16 else 65+4*slot+t if slot<29 else 152+slot
        else:
            assert text.startswith('CombatResolveChoice')
            if numbers:
                j=g.slot(b['choice']['options'][numbers[0]][2]);a=j+(65 if j<16 else 184)
            else:a=81
        v.setdefault(a,i)
    return v
@lru_cache(1)
def init():
    w=readyh();greet.POS=helloproof.POS=POS;greet.WIDTH=helloproof.WIDTH=WIDTH
    greet.allowed=mapped
    def project_roll(w,g,s,a,u,hp,nf):
        if g.enemy==140:
            return w.swarm8.joint(g,s,a,u,hp,nf,w.project8)
        return after(w,g,s,a,u,hp,nf)
    greet.after=project_roll
    def free(g,s,c):assert not c['cost_modifiers'] or c['kind']=='Stomp'
    greet.fee=free
    return w
def admit(f):
    w=init();w.wire7.bind7()
    g=w.Game8(f);b=f['board']
    assert g.enemy in (18,19,102,104,105,107,111,113,124,125,126,140)
    assert not any(b[x] for x in ('discard','exhaust','play','top','bottom','choice'))
    assert set(b['potions'])<={'FirePotion','DexterityPotion','ShipInABottle','RadiantTincture'}
    return assign(g,b,f['deck'])
def sample():
    return {q['rank']:dict(q,key=q['rank'])for q in extend.manifest(['card.HelloWorldCard'])}
def configure():
    return dict(Leaf=land(3,0,0),Rotate=land(3,34000,mode=16),Tree=land(3,36000))
def scan(tag='hn1'):
    w=init()
    with closing(Life())as pr,observe(tag)as u:
        for k,r in sample().items():
            try:
                f=match8.open_live(pr,r['prefix'])
                g=admit(f)
                m=w.compare8(g,g.init,u,f)
                print(k,g.enemy,len(g.tags),len(m),flush=True)
            except Exception as e:print(k,exc(e),flush=True)
def run(tag='hn1',dst='hn-a',keys='all',arms='Leaf,Tree,Rotate'):
    w=init();xs=sample();ids=list(xs)if keys=='all'else keys.split(',')
    keep(dst+'/plan.json',dict(tag=tag,keys=','.join(ids),arms={a:asdict(configure()[a])for a in arms.split(',')},code=pin(HOME/'hnplay.py')))
    for k in ids:
        r=xs[k]
        for a in arms.split(','):
            guard();path=f'{dst}/{k}-{a}.gz'
            if (OUT/path).exists():continue
            with service(tag)as h,observe(tag)as u,closing(Life())as pr:
                v=live(h,pr,u,tag,r,a,configure()[a],entry=admit)
                save(path,v)
                print(k,a,v.get('paid'),v.get('won'),round(v['whole']/1e6),len(v.get('steps',[])),sum(t['s'][375]and not t['a']for t in v.get('steps',[])),v.get('error','')[:120],flush=True)
                if not v['ok']:break
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
