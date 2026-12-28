"""Two simultaneously free grants from unequal pools. Check the physical hand and the coupon source."""
from relay3 import *
import copy,re
import market
def enter51(f,control=False):
    ready51()
    g=begin(f)
    assert g.enemy==204 and g.gen and not(g.pp or g.razor or g.touch or g.variants or g.sale or g.marks or g.tangled)
    assert set(f['board']['potions'])=={'ColorlessPotion'} and g.count[76]==1
    assert {k for k,_ in g.tags}<={0,1,2,3,24,27,32,37,38,54,55,76}
    assert set(g.rel)<={'BurningBlood','BoomingConch','JuzuBracelet','BagOfPreparation','Vajra','Pendulum','WarPaint'}
    assert not any(g.x[379:]) and not g.x[38] and not g.x[336] and not any(g.x[136:139])
    assert g.strikes<=15 and len(g.tags)==len(g.data)==14
    g.mixed=True;g.x[381]=14*16+g.strikes
    g.init=(*g.init[:3],*g.x)
    return g
def expand(g,s):
    w=register()
    z=copy.copy(g);z.names=g.names.copy();z.count=g.count.copy();z.tags=g.tags.copy()
    z.data=g.data.copy();z.gen=False;z.mixed=False
    ids=[s[382] if s[27]==18 else s[139],s[385]]
    found=set()
    for i in ids:
        if i==0:continue
        assert (1<=i<=33 or 128<=i<=178) and (i>=128)not in found
        found.add(i>=128)
        if i<128:
            pool=w.wire6.catalog()
            name=list(pool)[i-1];c=pool[name]
        else:
            name,c=market.cards()[i];assert i in market.authority()
        z.count[c[0]]+=1
        if c in z.data:continue
        assert c[:2]not in z.tags
        z.names.append(name);z.tags.append(c[:2]);z.data.append(c)
    assert len(z.data)<=16
    return z
@lru_cache(1)
def ready51():
    ready50();w=register();prev=w.project8;old=w.compare8;last=ferryhard.visible
    def view(g,s,b):
        if not getattr(g,'mixed',False):return prev(g,s,b)
        z=expand(g,s)
        t=list(s);assert not t[144];t[144]=t[386]
        if s[27]==18:
            assert list(s[139:142])==market.ranks(b,128,51)[0]
            t[139:142]=[s[382],0,0];t[27]=t[382]=0
            b=dict(b,choice=None)
        else:assert not s[382]
        try:prev(z,tuple(t),b)
        except (ValueError,KeyError,IndexError)as e:raise AssertionError(str(e))from e
        return z
    def compare(g,s,u,f):
        if not getattr(g,'mixed',False):return old(g,s,u,f)
        z=view(g,s,f['board'])
        if s[27]==18:
            assert f['detail']==['CombatResolveChoice { option: Some('+str(j)+') }'for j in range(3)]+['CombatResolveChoice { option: None }']
            menu={j+98:j for j in range(4)}
        else:
            menu=w.wire6.menu(z,f)
            menu.pop(88,None)
            for idx,line in enumerate(f['detail']):
                if not line.startswith('PlayCard'):continue
                index,*target=map(int,re.findall(r'\d+',line));assert not target or target==[0]
                c=f['board']['hand'][index]
                if [0,13]in c['cost_modifiers']:
                    assert c['cost']==0
                    j=z.slot(c)+1
                    assert j in (s[41],s[386])
                    menu.setdefault(88 if j==s[41]else 93,idx)
                elif c['kind']=='InfernalBlade':menu.setdefault(1+4*z.slot(c),idx)
        assert sorted(menu)==u.menu(g,s),(menu,u.menu(g,s),f['detail'],s[41],s[386])
        return menu
    def step(g,s,a,u,hp,nf):
        if not getattr(g,'mixed',False):return last(g,s,a,u,hp,nf)
        if a==82 and s[29]==52:
            b=nf['board'];assert hp==b['hp']and not nf['paid']
            ids,t=market.ranks(b,128,51)
            ticket,d,*row=map(int,u.call(g,'offer',s,82,*ids))
            assert (ticket,d)==(t,51*50*49)
            compare(g,row,u,nf)
            return tuple(row),0,1,d
        c,draw,turn,d,ys=u.step(g,s,a)
        assert sum(n for n,_ in ys)==d
        paid=sum(max(0,x-y)for x,y in nf['paid'])
        opts=Counter();issues=[]
        for n,z in ys:
            if c-128*int(not z[123])!=paid:continue
            if 'board'not in nf:
                if z[3]and z[123]:continue
                if (min(z[123]+6,z[124])if z[123]else 0)==nf['settled']:opts[None]+=n
                continue
            b=nf['board']
            if b['hp']!=z[123]:continue
            try:
                if not z[27] and expand(g,z).bin(b['hand'])!=z[0]:continue
                view(g,z,b)
            except (KeyError,AssertionError,ValueError,IndexError)as exc:
                if len(issues)<3:issues.append(traceback.format_exc()[-270:])
                continue
            opts[z]+=n
        if len(opts)!=1:
            print('failure',d,c,paid,issues[:2],flush=True)
            raise AssertionError((len(opts),a,draw,turn,c,d,paid))
        (z,n),=opts.items()
        return z,paid,n,d
    w.project8=w.check.project=w.wire7.project7=view
    w.compare8=compare
    ferryhard.visible=step
def run(tag='v48',dst='cross51',arms='Leaf Tree Rotate Long'):
    ready51()
    rerun(tag,dst,['41_9'],enter51,arms,script='crossgift')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
