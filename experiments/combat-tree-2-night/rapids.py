"""Wide retrieval table for attacks on a single opponent. No result is reserved in the ordinary ABI."""
from scatplay import ready,play,prove,get,fresh,AREA,begin,register,observe,Counter,copy,traceback,sys,re,ferryhard
from functools import lru_cache
def pack(g):
    g.bit=lambda c:1<<(5*g.slot(c))
    return g
def gate(f):
    w=setup();w.bind8();b=f['board']
    permitted={'BurningBlood','LostCoffer','UnceasingTop','FestivePopper','JossPaper','RedSkull'}
    assert set(dict(b['relics']))<=permitted and not b['potions']
    card,=[c for c in f['deck']if c['kind']=='AggressionCard']
    assert w.math5.val(card)==(123,0,1,0,0,0)
    assert not any(c['enchantments']or c['cost_modifiers'] for c in f['deck'])
    sel=lambda c:c['kind']!='AggressionCard'
    t=dict(f,deck=list(filter(sel,f['deck'])),board=dict(b,hand=list(filter(sel,b['hand'])),bag=[[c,n]for c,n in b['bag']if sel(c)]))
    g=begin(t)
    assert not(g.razor or g.touch or g.pp or g.sale or g.variants or g.tangled or g.marks)
    assert g.enemy==206 and g.gen and g.count[76]==1 and g.count[51]==1 and g.strikes==6
    assert g.count[3]==1
    desc={c[0]:c for c in g.data}
    assert len(desc)==len(g.data) and set(desc)=={0,1,2,3,7,14,19,26,29,31,43,51,76,52}
    assert all(c[1]==int(k==51)for k,c in desc.items())
    desc[123]=w.math5.val(card)
    g.gen=False;g.rush=True;g.count[123]=1;g.n=len(f['deck'])
    g.data=[]
    def addpair(k):
        base=desc[k]
        up=w.math5.val(w.wire7.levels7()[w.math5.KINDS[k]])
        assert up[:2]==(k,1)
        g.data.extend([base,up])
    for k in (0,2,19,26,29,31,43):addpair(k)
    # Empty sentinels. No copy in any pile, no listener on either.
    g.data.extend([(212,0,0,0,0,0),(66,0,0,0,0,0),desc[52],(52,1,0,9,0,1)])
    addpair(14)
    g.data.extend(desc[k]for k in [1,7,51,76,123,3])
    g.tags=[c[:2]for c in g.data];g.names=[w.math5.KINDS[i]+'+'*u for i,u in g.tags]
    assert len(g.tags)==len(set(g.tags))==26
    g.code=[g.enemy,26,6,*sum(map(list,g.data),[])]
    assert g.x[75]==1 and g.x[37]==1 and not any(g.x[88:104])
    g.x[42:44]=[0xc3,0]
    pack(g)
    h=g.bin(b['hand']);bag=sum(g.bit(c)*n for c,n in b['bag'])
    assert g.bin(f['deck'])==h+bag and not ((h|bag)>>(5*14)&1023)
    g.init=(h,bag,0,*g.x)
    return g
def relation(g,s):
    w=setup()
    if not s[139]:return g
    i=s[139];assert not s[140] and 1<=i<=33
    name,c=list(w.wire6.catalog().items())[i-1]
    up=w.math5.val(w.wire7.levels7()[name])
    v=copy.copy(g);v.tags=g.tags[:];v.names=g.names[:];v.data=g.data[:];v.count=g.count.copy()
    k=c[0];v.count[k]+=1
    if c[:2] in v.tags:
        j=v.tags.index(c[:2])
        assert c==v.data[j]and v.data[j+1]==up
        if k!=14:
            assert j<14 and c[2]==up[2]==1 and list(s[105:107])==[1,1]
            v.sale={c[:2]:[14],up[:2]:[15]}
            v.tags[14:16]=[c[:2],up[:2]];v.data[14:16]=[c,up]
            v.names[14:16]=[name+'/-1',name+'+/-1']
    else:
        v.tags[14:16]=[c[:2],up[:2]];v.data[14:16]=[c,up];v.names[14:16]=[name,name+'+']
    return pack(v)
def native_menu(g,f):
    b=f['board'];v={}
    for j,line in enumerate(f['detail']):
        if line=='EndTurn':a=0
        elif line.startswith('PlayCard'):
            i,*rest=map(int,re.findall(r'\d+',line))
            c=b['hand'][i];k=g.slot(c)
            assert rest==([0]if c['target']=='Enemy'else[])
            assert all(t in (8,13)for p,t in c['cost_modifiers'])
            if [0,13]in c['cost_modifiers']:a=88
            else:
                assert k<25
                a=(1 if k<16 else 65)+4*k
        else:
            assert line.startswith('CombatResolveChoice')
            if 'None'in line:a=81
            else:
                index=int(re.search(r'\d+',line).group())
                k=g.slot(b['choice']['options'][index][2]);a=k+(65 if k<16 else 149)
        v.setdefault(a,j)
    return v
def map_step(w,g,s,a,u,hp,nf):
    cost,_,_,d,seq=u.step(g,s,a)
    paid=sum(max(0,x-y)for x,y in nf['paid']);assert sum(n for n,_ in seq)==d
    opts=Counter();issues=[];b=nf.get('board')
    hand=relation(g,s).bin(b['hand'])if b and a!=157 and not b['choice']else None
    for n,z in seq:
        if cost-128*int(not z[123])!=paid:continue
        if not b:
            if z[3]and z[123]:continue
            if (min(g.maxhp,z[123]+6)if z[123]else 0)==nf['settled']:opts[None]+=n
            continue
        if z[123]!=b['hp']or hand is not None and z[0]!=hand:continue
        try:w.project8(g,z,b)
        except (AssertionError,IndexError,ValueError,KeyError):
            if not issues or z[139]==s[139]:issues.append(traceback.format_exc()[-470:])
            continue
        opts[z]+=n
    if len(opts)!=1:
        print('step',a,len(opts),cost,d,paid,s[139],issues[:1],flush=True)
        raise AssertionError((a,len(opts),cost,d,paid))
    (z,n),=opts.items()
    return z,paid,n,d
@lru_cache(1)
def setup():
    w=ready()
    original=w.project8;compare=w.compare8;edge=w.edge8;step=ferryhard.visible
    def project(g,s,b):
        if getattr(g,'rush',False):
            g=relation(g,s)
            if s[41]:
                assert any(c['cost']==0 and [0,13]in c['cost_modifiers']and g.slot(c)+1==s[41]for c in b['hand'])
                if g.count[27]and s[139]==25:
                    # Confirm the actual price above. The old Stomp+Expect
                    # validator computes only the ordinary (ungranted) price.
                    assert s[41]==15 and g.data[14][0]==27
                    g.count[27]=0
            assert s[163]==dict(b['powers']).get('Aggression',0)
        return original(g,s,b)
    def check(g,s,u,f):
        if not getattr(g,'rush',False):return compare(g,s,u,f)
        project(g,s,f['board'])
        menu=native_menu(relation(g,s),f)
        legal=u.menu(g,s)
        assert sorted(menu)==legal,(sorted(menu),legal,f['detail'])
        return menu
    def advance(g,s,a,u,hp,nf):
        if getattr(g,'rush',False):return map_step(w,g,s,a,u,hp,nf)
        return edge(g,s,a,u,hp,nf)
    def visible(g,s,a,u,hp,nf):
        if getattr(g,'rush',False):return map_step(w,g,s,a,u,hp,nf)
        return step(g,s,a,u,hp,nf)
    w.project8=w.check.project=w.wire7.project7=project
    w.compare8=check;w.edge8=advance;ferryhard.visible=visible
    return w
def run(tag='w6',dst='rapids',arms='Leaf,Rotate,Tree,Press'):
    setup();play(tag,dst,'57_7',gate,arms,script='rapids')
def proof(dst='rapids',label='RAPIDS'):prove(setup(),dst,label,gate)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
